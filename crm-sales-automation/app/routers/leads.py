from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from ..audit import log_audit
from ..database import get_db
from ..models import Customer, Lead, LeadSource, LeadStage, SalesOrder, User
from ..schemas import LeadIn, LeadOut, LeadUpdate, StageTransitionIn
from ..security import Actor, any_role, manager_up
from ..services.csv_io import export_leads_csv, parse_leads_csv
from ..models import FollowUpTask
from ..services.intelligence import lead_score, next_best_action, pipeline_insights
from ..services.pipeline import STAGE_PROBABILITY, validate_transition
from .common import like_pattern, page_params, paginate

router=APIRouter(prefix="/api/leads",tags=["leads"])
SORTS={"created_at":Lead.created_at,"estimated_value":Lead.estimated_value,
       "probability":Lead.probability,"title":Lead.title}

@router.get("")
def list_leads(db:Session=Depends(get_db),actor:Actor=Depends(any_role),
               q:str|None=None,stage:LeadStage|None=None,source:LeadSource|None=None,
               owner_id:int|None=None,sort:str="created_at",desc:bool=True,
               page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
    '''Search/filter/sort/paginate in SQL (indexed stage/owner/created_at).'''
    page,page_size=page_params(page,page_size)
    stmt=select(Lead); count=select(func.count()).select_from(Lead)
    conds=[]
    if q:
        pat=like_pattern(q)
        conds.append(or_(Lead.title.ilike(pat,escape="\\"),
                         Lead.contact_name.ilike(pat,escape="\\"),
                         Lead.email.ilike(pat,escape="\\")))
    if stage: conds.append(Lead.stage==stage)
    if source: conds.append(Lead.source==source)
    if owner_id: conds.append(Lead.owner_id==owner_id)
    for c in conds: stmt=stmt.where(c); count=count.where(c)
    col=SORTS.get(sort,Lead.created_at)
    stmt=stmt.order_by(col.desc() if desc else col.asc()).limit(page_size).offset((page-1)*page_size)
    total=db.scalar(count) or 0
    return paginate([LeadOut.model_validate(x) for x in db.scalars(stmt)],total,page,page_size)

def _check_refs(db:Session,customer_id:int|None,owner_id:int|None):
    if customer_id is not None and not db.get(Customer,customer_id):
        raise HTTPException(404,"Customer not found")
    if owner_id is not None and not db.get(User,owner_id):
        raise HTTPException(404,"Owner (user) not found")

@router.post("",status_code=201,response_model=LeadOut)
def create_lead(payload:LeadIn,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    _check_refs(db,payload.customer_id,payload.owner_id)
    lead=Lead(**payload.model_dump()); db.add(lead); db.flush()
    log_audit(db,actor,"create","lead",lead.id,lead.title); db.commit(); db.refresh(lead)
    return lead

@router.get("/export.csv",response_class=PlainTextResponse)
def export_csv(db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    return PlainTextResponse(export_leads_csv(db.scalars(select(Lead).order_by(Lead.id))),
                             media_type="text/csv")

@router.post("/import")
async def import_csv(request:Request,db:Session=Depends(get_db),actor:Actor=Depends(manager_up)):
    '''Body: raw CSV text with header title,contact_name,email,phone,source,estimated_value,probability'''
    try: text=(await request.body()).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(422,"CSV body must be UTF-8 text")
    rows,errors=parse_leads_csv(text)
    imported=0
    for r in rows:
        line=r.pop("_line")
        # Referenced customer/owner must exist; report the row, keep the rest.
        if r["customer_id"] is not None and not db.get(Customer,r["customer_id"]):
            errors.append(f"line {line}: customer_id {r['customer_id']} not found"); continue
        if r["owner_id"] is not None and not db.get(User,r["owner_id"]):
            errors.append(f"line {line}: owner_id {r['owner_id']} not found"); continue
        db.add(Lead(**r)); imported+=1
    log_audit(db,actor,"csv_import","lead",None,f"imported={imported} errors={len(errors)}")
    db.commit(); return {"imported":imported,"errors":errors}

@router.get("/priority")
def priority_queue(db:Session=Depends(get_db),actor:Actor=Depends(any_role),limit:int=10):
    """Open leads ranked by explainable score, each with a next-best-action."""
    leads=list(db.scalars(select(Lead))); tasks=list(db.scalars(select(FollowUpTask)))
    return pipeline_insights(leads,tasks,top_n=min(max(limit,1),50))["priority_queue"]

@router.get("/{lead_id}/score")
def lead_score_endpoint(lead_id:int,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    lead=db.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"Lead not found")
    tasks=list(db.scalars(select(FollowUpTask).where(FollowUpTask.lead_id==lead_id)))
    return {"lead_id":lead.id,"title":lead.title,"stage":lead.stage.value,
            **lead_score(lead),"next_best_action":next_best_action(lead,tasks)}

@router.get("/{lead_id}",response_model=LeadOut)
def get_lead(lead_id:int,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    lead=db.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"Lead not found")
    return lead

@router.patch("/{lead_id}",response_model=LeadOut)
def update_lead(lead_id:int,payload:LeadUpdate,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    lead=db.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"Lead not found")
    updates=payload.model_dump(exclude_unset=True)
    if "owner_id" in updates: _check_refs(db,None,updates["owner_id"])
    if ("probability" in updates and lead.stage in (LeadStage.WON,LeadStage.LOST)
            and updates["probability"]!= (100 if lead.stage==LeadStage.WON else 0)):
        raise HTTPException(422,"Probability of a Won/Lost lead is fixed at 100/0")
    for k,v in updates.items(): setattr(lead,k,v)
    log_audit(db,actor,"update","lead",lead.id); db.commit(); db.refresh(lead); return lead

@router.post("/{lead_id}/transition",response_model=LeadOut)
def transition(lead_id:int,payload:StageTransitionIn,db:Session=Depends(get_db),
               actor:Actor=Depends(any_role)):
    lead=db.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"Lead not found")
    try: validate_transition(lead.stage,payload.to_stage,payload.lost_reason)
    except ValueError as e: raise HTTPException(422,str(e))
    old=lead.stage; lead.stage=payload.to_stage
    lead.probability=STAGE_PROBABILITY[payload.to_stage]
    if payload.to_stage==LeadStage.LOST: lead.lost_reason=payload.lost_reason
    log_audit(db,actor,"stage_transition","lead",lead.id,f"{old.value} -> {payload.to_stage.value}")
    db.commit(); db.refresh(lead); return lead

@router.delete("/{lead_id}",status_code=204)
def delete_lead(lead_id:int,db:Session=Depends(get_db),actor:Actor=Depends(manager_up)):
    lead=db.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"Lead not found")
    if db.scalar(select(func.count()).select_from(SalesOrder)
                 .where(SalesOrder.lead_id==lead_id)):
        raise HTTPException(409,"Lead has sales orders and cannot be deleted")
    log_audit(db,actor,"delete","lead",lead.id,lead.title); db.delete(lead); db.commit()

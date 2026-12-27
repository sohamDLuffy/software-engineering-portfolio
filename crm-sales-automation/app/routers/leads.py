from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from ..audit import log_audit
from ..database import get_db
from ..models import Lead, LeadSource, LeadStage
from ..schemas import LeadIn, LeadOut, LeadUpdate, StageTransitionIn
from ..security import Actor, any_role, manager_up
from ..services.csv_io import export_leads_csv, parse_leads_csv
from ..services.pipeline import STAGE_PROBABILITY, validate_transition
from .common import page_params, paginate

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
    if q: conds.append(or_(Lead.title.ilike(f"%{q}%"),Lead.contact_name.ilike(f"%{q}%"),
                           Lead.email.ilike(f"%{q}%")))
    if stage: conds.append(Lead.stage==stage)
    if source: conds.append(Lead.source==source)
    if owner_id: conds.append(Lead.owner_id==owner_id)
    for c in conds: stmt=stmt.where(c); count=count.where(c)
    col=SORTS.get(sort,Lead.created_at)
    stmt=stmt.order_by(col.desc() if desc else col.asc()).limit(page_size).offset((page-1)*page_size)
    total=db.scalar(count) or 0
    return paginate([LeadOut.model_validate(x) for x in db.scalars(stmt)],total,page,page_size)

@router.post("",status_code=201,response_model=LeadOut)
def create_lead(payload:LeadIn,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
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
    rows,errors=parse_leads_csv((await request.body()).decode("utf-8-sig"))
    for r in rows: db.add(Lead(**r))
    log_audit(db,actor,"csv_import","lead",None,f"imported={len(rows)} errors={len(errors)}")
    db.commit(); return {"imported":len(rows),"errors":errors}

@router.get("/{lead_id}",response_model=LeadOut)
def get_lead(lead_id:int,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    lead=db.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"Lead not found")
    return lead

@router.patch("/{lead_id}",response_model=LeadOut)
def update_lead(lead_id:int,payload:LeadUpdate,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    lead=db.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"Lead not found")
    for k,v in payload.model_dump(exclude_unset=True).items(): setattr(lead,k,v)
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
    log_audit(db,actor,"delete","lead",lead.id,lead.title); db.delete(lead); db.commit()

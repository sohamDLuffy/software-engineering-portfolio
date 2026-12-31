from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ..audit import log_audit
from ..database import get_db
from ..models import Customer, FollowUpStatus, FollowUpTask, Lead, User
from ..schemas import FollowUpIn, FollowUpOut, FollowUpUpdate
from ..security import Actor, admin_only, any_role
from ..services.followups import escalation_level, is_overdue
from ..services.intelligence import reminders_from_db
from .common import paginate
router=APIRouter(prefix="/api/follow-ups",tags=["follow-ups"])

def _out(t:FollowUpTask)->FollowUpOut:
    o=FollowUpOut.model_validate(t)
    o.is_overdue=is_overdue(t.due_at,t.status); o.escalation=escalation_level(t.due_at,t.status)
    return o

@router.get("/reminders")
def reminders(db:Session=Depends(get_db),actor:Actor=Depends(any_role),horizon_days:int=7):
    """Overdue / due-today / due-soon / upcoming buckets, priority-sorted."""
    return reminders_from_db(db,horizon_days=min(max(horizon_days,0),90))

@router.get("")
def list_followups(db:Session=Depends(get_db),actor:Actor=Depends(any_role),
                   status:FollowUpStatus|None=None,assignee_id:int|None=None,
                   overdue_only:bool=False,page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
    stmt=select(FollowUpTask); count=select(func.count()).select_from(FollowUpTask)
    conds=[]
    if status: conds.append(FollowUpTask.status==status)
    if assignee_id: conds.append(FollowUpTask.assignee_id==assignee_id)
    if overdue_only:
        conds += [FollowUpTask.status==FollowUpStatus.PENDING,
                  FollowUpTask.due_at<datetime.now(timezone.utc)]
    for c in conds: stmt=stmt.where(c); count=count.where(c)
    total=db.scalar(count) or 0
    rows=db.scalars(stmt.order_by(FollowUpTask.due_at).limit(page_size).offset((page-1)*page_size))
    return paginate([_out(x) for x in rows],total,page,page_size)

@router.post("",status_code=201,response_model=FollowUpOut)
def create_followup(payload:FollowUpIn,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    for ref,model,label in ((payload.lead_id,Lead,"Lead"),
                            (payload.customer_id,Customer,"Customer"),
                            (payload.assignee_id,User,"Assignee (user)")):
        if ref is not None and not db.get(model,ref):
            raise HTTPException(404,f"{label} not found")
    t=FollowUpTask(**payload.model_dump()); db.add(t); db.flush()
    log_audit(db,actor,"create","follow_up",t.id,t.title); db.commit(); db.refresh(t); return _out(t)

@router.post("/{task_id}/complete",response_model=FollowUpOut)
def complete(task_id:int,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    t=db.get(FollowUpTask,task_id)
    if not t: raise HTTPException(404,"Follow-up not found")
    if t.status==FollowUpStatus.DONE:
        return _out(t)  # idempotent: keep the original completed_at
    if t.status==FollowUpStatus.CANCELLED:
        raise HTTPException(409,"Cancelled follow-up cannot be completed")
    t.status=FollowUpStatus.DONE; t.completed_at=datetime.now(timezone.utc)
    log_audit(db,actor,"complete","follow_up",t.id); db.commit(); db.refresh(t); return _out(t)


@router.get("/{task_id}",response_model=FollowUpOut)
def get_followup(task_id:int,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    t=db.get(FollowUpTask,task_id)
    if not t: raise HTTPException(404,"Follow-up not found")
    return _out(t)

@router.patch("/{task_id}",response_model=FollowUpOut)
def update_followup(task_id:int,payload:FollowUpUpdate,db:Session=Depends(get_db),
                    actor:Actor=Depends(any_role)):
    t=db.get(FollowUpTask,task_id)
    if not t: raise HTTPException(404,"Follow-up not found")
    updates=payload.model_dump(exclude_unset=True)
    for ref,model,label in ((updates.get("lead_id"),Lead,"Lead"),
                            (updates.get("customer_id"),Customer,"Customer"),
                            (updates.get("assignee_id"),User,"Assignee (user)")):
        if ref is not None and not db.get(model,ref):
            raise HTTPException(404,f"{label} not found")
    for k,v in updates.items(): setattr(t,k,v)
    if updates.get("status")==FollowUpStatus.DONE and t.completed_at is None:
        t.completed_at=datetime.now(timezone.utc)
    if updates.get("status") in (FollowUpStatus.PENDING,FollowUpStatus.CANCELLED):
        t.completed_at=None
    log_audit(db,actor,"update","follow_up",t.id,t.title)
    db.commit(); db.refresh(t); return _out(t)

@router.delete("/{task_id}",status_code=204)
def delete_followup(task_id:int,db:Session=Depends(get_db),actor:Actor=Depends(admin_only)):
    t=db.get(FollowUpTask,task_id)
    if not t: raise HTTPException(404,"Follow-up not found")
    log_audit(db,actor,"delete","follow_up",t.id,t.title); db.delete(t); db.commit()

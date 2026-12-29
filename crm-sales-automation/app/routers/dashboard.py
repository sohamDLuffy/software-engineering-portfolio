from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import AuditLog
from ..schemas import AuditOut
from ..security import Actor, any_role, manager_up
from ..services import dashboard as svc
from ..services.intelligence import insights_from_db
router=APIRouter(prefix="/api/dashboard",tags=["dashboard"])

@router.get("/kpis")
def kpis(db:Session=Depends(get_db),actor:Actor=Depends(any_role)): return svc.kpis(db)
@router.get("/funnel")
def funnel(db:Session=Depends(get_db),actor:Actor=Depends(any_role)): return svc.funnel(db)
@router.get("/top-customers")
def top(db:Session=Depends(get_db),actor:Actor=Depends(any_role),limit:int=5):
    return svc.top_customers(db,min(max(limit,1),50))
@router.get("/monthly-sales")
def monthly(db:Session=Depends(get_db),actor:Actor=Depends(any_role)): return svc.monthly_sales(db)
@router.get("/intelligence")
def intelligence(db:Session=Depends(get_db),actor:Actor=Depends(any_role),
                 stale_days:int=14,top_n:int=5):
    """Lead scores, priority queue, stale/at-risk leads, weighted forecast,
    conversion by source and follow-up reminders in one payload."""
    return insights_from_db(db,stale_days=min(max(stale_days,1),365),
                            top_n=min(max(top_n,1),50))
@router.get("/audit-log",response_model=list[AuditOut])
def audit_log(db:Session=Depends(get_db),actor:Actor=Depends(manager_up),limit:int=50):
    return list(db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc())
                           .limit(min(max(limit,1),200))))

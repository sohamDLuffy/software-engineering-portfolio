from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from sqlalchemy.orm import joinedload, selectinload
from ..models import AuditLog, InventoryItem, OrderLine, SalesOrder
from ..schemas import AuditOut
from ..security import Actor, admin_only, any_role
from ..services import dashboard as svc
from ..services.intelligence import insights_from_db
from ..services.inventory_sales import inventory_sales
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
def audit_log(db:Session=Depends(get_db),actor:Actor=Depends(admin_only),limit:int=50):
    return list(db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc())
                           .limit(min(max(limit,1),200))))

@router.get("/inventory-sales")
def inventory_sales_mis(db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    """Construction MIS: material stock by branch/site, low-stock, margins,
    stock ageing, quotations (Draft) vs sales orders, vendor summary."""
    items=list(db.scalars(select(InventoryItem).options(joinedload(InventoryItem.product))))
    orders=list(db.scalars(select(SalesOrder).options(
        joinedload(SalesOrder.customer),
        selectinload(SalesOrder.lines).joinedload(OrderLine.product))
        .order_by(SalesOrder.created_at.desc())))
    return inventory_sales(items,orders)

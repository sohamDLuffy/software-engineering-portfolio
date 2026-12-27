import uuid
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from ..audit import log_audit
from ..database import get_db
from ..models import Customer, InventoryItem, OrderLine, OrderStatus, Product, SalesOrder
from ..schemas import OrderIn, OrderLineOut, OrderOut, OrderStatusIn
from ..security import Actor, any_role, manager_up
router=APIRouter(prefix="/api/orders",tags=["orders"])

def _out(o:SalesOrder)->OrderOut:
    return OrderOut(id=o.id,order_number=o.order_number,customer_id=o.customer_id,
        lead_id=o.lead_id,owner_id=o.owner_id,status=o.status,total_amount=o.total_amount,
        created_at=o.created_at,lines=[OrderLineOut(id=l.id,product_id=l.product_id,
            quantity=l.quantity,unit_price=l.unit_price,line_total=l.line_total) for l in o.lines])

@router.get("")
def list_orders(db:Session=Depends(get_db),actor:Actor=Depends(any_role),
                status:OrderStatus|None=None,customer_id:int|None=None,
                page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
    stmt=select(SalesOrder).options(selectinload(SalesOrder.lines))  # one extra query, no N+1
    if status: stmt=stmt.where(SalesOrder.status==status)
    if customer_id: stmt=stmt.where(SalesOrder.customer_id==customer_id)
    rows=db.scalars(stmt.order_by(SalesOrder.created_at.desc())
                    .limit(page_size).offset((page-1)*page_size))
    return {"items":[_out(x) for x in rows],"page":page,"page_size":page_size}

@router.post("",status_code=201,response_model=OrderOut)
def create_order(payload:OrderIn,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    if not db.get(Customer,payload.customer_id): raise HTTPException(404,"Customer not found")
    order=SalesOrder(order_number=f"SO-{uuid.uuid4().hex[:8].upper()}",
                     customer_id=payload.customer_id,lead_id=payload.lead_id,
                     owner_id=payload.owner_id,status=OrderStatus.CONFIRMED)
    total=Decimal("0")
    for line in payload.lines:
        product=db.get(Product,line.product_id)
        if not product: raise HTTPException(404,f"Product {line.product_id} not found")
        item=db.scalar(select(InventoryItem).where(InventoryItem.product_id==line.product_id))
        if item is not None:
            if item.available<line.quantity:
                raise HTTPException(422,f"Insufficient stock for {product.sku}: "
                                        f"available={item.available}, requested={line.quantity}")
            item.quantity_reserved+=line.quantity  # reserve on confirm
        price=line.unit_price if line.unit_price is not None else product.unit_price
        ol=OrderLine(product_id=line.product_id,quantity=line.quantity,unit_price=price)
        order.lines.append(ol); total+=ol.line_total
    order.total_amount=total; db.add(order); db.flush()
    log_audit(db,actor,"create","order",order.id,order.order_number)
    db.commit(); db.refresh(order); return _out(order)

@router.patch("/{order_id}/status",response_model=OrderOut)
def set_status(order_id:int,payload:OrderStatusIn,db:Session=Depends(get_db),
               actor:Actor=Depends(manager_up)):
    order=db.get(SalesOrder,order_id)
    if not order: raise HTTPException(404,"Order not found")
    if order.status in (OrderStatus.FULFILLED,OrderStatus.CANCELLED):
        raise HTTPException(422,f"{order.status.value} orders cannot change status")
    order.status=payload.status
    log_audit(db,actor,"status","order",order.id,payload.status.value)
    db.commit(); db.refresh(order); return _out(order)

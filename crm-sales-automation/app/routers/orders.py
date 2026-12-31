import uuid
from collections import Counter
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from ..audit import log_audit
from ..database import get_db
from ..models import (Customer, InventoryItem, Lead, OrderLine, OrderStatus,
                      Product, SalesOrder, User)
from ..schemas import OrderIn, OrderLineOut, OrderOut, OrderStatusIn, OrderUpdate
from ..security import Actor, admin_only, any_role, manager_up
router=APIRouter(prefix="/api/orders",tags=["orders"])

# Stock lifecycle: Draft reserves nothing; Confirmed reserves (available =
# on_hand - reserved can never go negative); Cancelled releases the
# reservation; Fulfilled ships it (on_hand and reserved both drop, so
# available is unchanged). Confirmed -> Draft is not allowed (cancel instead).
ALLOWED_TRANSITIONS={
    OrderStatus.DRAFT:{OrderStatus.CONFIRMED,OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED:{OrderStatus.FULFILLED,OrderStatus.CANCELLED},
    OrderStatus.FULFILLED:set(),
    OrderStatus.CANCELLED:set(),
}

def _out(o:SalesOrder)->OrderOut:
    return OrderOut(id=o.id,order_number=o.order_number,customer_id=o.customer_id,
        customer_name=o.customer.name if o.customer else "",
        lead_id=o.lead_id,owner_id=o.owner_id,status=o.status,total_amount=o.total_amount,
        created_at=o.created_at,lines=[OrderLineOut(id=l.id,product_id=l.product_id,
            quantity=l.quantity,unit_price=l.unit_price,line_total=l.line_total) for l in o.lines])

def _items(db:Session,product_id:int)->list[InventoryItem]:
    return list(db.scalars(select(InventoryItem)
                .where(InventoryItem.product_id==product_id)
                .order_by(InventoryItem.id)))

def _reserve(db:Session,product:Product,qty:int)->None:
    items=_items(db,product.id)
    available=sum(i.available for i in items)
    if not items or available<qty:
        # No inventory record means no stock to sell — previously such
        # products could be ordered in unlimited quantity.
        raise HTTPException(422,f"Insufficient stock for {product.sku}: "
                                f"available={available}, requested={qty}")
    remaining=qty
    for item in items:  # allocate across warehouses, never past available
        take=min(item.available,remaining)
        item.quantity_reserved+=take; remaining-=take
        if not remaining: break

def _release(db:Session,product_id:int,qty:int)->None:
    remaining=qty
    for item in _items(db,product_id):
        give=min(item.quantity_reserved,remaining)
        item.quantity_reserved-=give; remaining-=give
        if not remaining: break

def _ship(db:Session,product:Product,qty:int)->None:
    items=_items(db,product.id)
    if sum(i.quantity_on_hand for i in items)<qty:
        raise HTTPException(422,f"Insufficient on-hand stock to fulfil "
                                f"{product.sku}: requested={qty}")
    remaining=qty
    for item in items:
        ship=min(item.quantity_on_hand,remaining)
        item.quantity_on_hand-=ship
        item.quantity_reserved-=min(item.quantity_reserved,ship)
        remaining-=ship
        if not remaining: break

def _quantities(lines)->Counter:
    """Aggregate per product so duplicate lines are checked as one demand."""
    qty:Counter=Counter()
    for l in lines: qty[l.product_id]+=l.quantity
    return qty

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
    if payload.lead_id is not None and not db.get(Lead,payload.lead_id):
        raise HTTPException(404,"Lead not found")
    if payload.owner_id is not None and not db.get(User,payload.owner_id):
        raise HTTPException(404,"Owner (user) not found")
    products={}
    for line in payload.lines:
        product=db.get(Product,line.product_id)
        if not product: raise HTTPException(404,f"Product {line.product_id} not found")
        products[line.product_id]=product
    if payload.status==OrderStatus.CONFIRMED:
        for product_id,qty in _quantities(payload.lines).items():
            _reserve(db,products[product_id],qty)  # rolls back on 422 (no commit)
    order=SalesOrder(order_number=f"SO-{uuid.uuid4().hex[:12].upper()}",
                     customer_id=payload.customer_id,lead_id=payload.lead_id,
                     owner_id=payload.owner_id,status=payload.status)
    total=Decimal("0")
    for line in payload.lines:
        price=line.unit_price if line.unit_price is not None else products[line.product_id].unit_price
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
    old,new=order.status,payload.status
    if new==old and old in (OrderStatus.DRAFT,OrderStatus.CONFIRMED):
        return _out(order)  # idempotent no-op, stock untouched
    if new not in ALLOWED_TRANSITIONS[old]:
        allowed=", ".join(sorted(s.value for s in ALLOWED_TRANSITIONS[old])) or "none (terminal)"
        raise HTTPException(422,f"Invalid order transition {old.value} -> {new.value}. "
                                f"Allowed: {allowed}")
    quantities=_quantities(order.lines)
    if old==OrderStatus.DRAFT and new==OrderStatus.CONFIRMED:
        for product_id,qty in quantities.items():
            _reserve(db,db.get(Product,product_id),qty)
    elif old==OrderStatus.CONFIRMED and new==OrderStatus.CANCELLED:
        for product_id,qty in quantities.items(): _release(db,product_id,qty)
    elif old==OrderStatus.CONFIRMED and new==OrderStatus.FULFILLED:
        for product_id,qty in quantities.items():
            _ship(db,db.get(Product,product_id),qty)
    order.status=new
    log_audit(db,actor,"status","order",order.id,f"{old.value} -> {new.value}")
    db.commit(); db.refresh(order); return _out(order)


@router.get("/{order_id}",response_model=OrderOut)
def get_order(order_id:int,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    order=db.get(SalesOrder,order_id)
    if not order: raise HTTPException(404,"Quotation/order not found")
    return _out(order)

@router.patch("/{order_id}",response_model=OrderOut)
def update_order(order_id:int,payload:OrderUpdate,db:Session=Depends(get_db),
                 actor:Actor=Depends(any_role)):
    """Edit quotation/order. Draft quotation: client/enquiry/owner/lines all
    editable (no stock reserved). Confirmed order: header only — lines are
    stock-locked, cancel and re-create to change them. Terminal: read-only."""
    order=db.get(SalesOrder,order_id)
    if not order: raise HTTPException(404,"Quotation/order not found")
    if order.status in (OrderStatus.FULFILLED,OrderStatus.CANCELLED):
        raise HTTPException(422,f"{order.status.value} orders are read-only")
    updates=payload.model_dump(exclude_unset=True)
    if updates.get("customer_id") is not None and not db.get(Customer,updates["customer_id"]):
        raise HTTPException(404,"Customer not found")
    if updates.get("lead_id") is not None and not db.get(Lead,updates["lead_id"]):
        raise HTTPException(404,"Lead not found")
    if updates.get("owner_id") is not None and not db.get(User,updates["owner_id"]):
        raise HTTPException(404,"Owner (user) not found")
    if "lines" in updates:
        if order.status!=OrderStatus.DRAFT:
            raise HTTPException(422,"Confirmed order lines are stock-locked; "
                                    "cancel the order and create a new one to change lines")
        products={}
        for line in payload.lines:
            product=db.get(Product,line.product_id)
            if not product: raise HTTPException(404,f"Product {line.product_id} not found")
            products[line.product_id]=product
        order.lines.clear(); db.flush()
        total=Decimal("0")
        for line in payload.lines:
            price=line.unit_price if line.unit_price is not None else products[line.product_id].unit_price
            ol=OrderLine(product_id=line.product_id,quantity=line.quantity,unit_price=price)
            order.lines.append(ol); total+=ol.line_total
        order.total_amount=total
    for k in ("customer_id","lead_id","owner_id"):
        if k in updates: setattr(order,k,updates[k])
    log_audit(db,actor,"update","order",order.id,order.order_number)
    db.commit(); db.refresh(order); return _out(order)

@router.delete("/{order_id}",status_code=204)
def delete_order(order_id:int,db:Session=Depends(get_db),actor:Actor=Depends(admin_only)):
    order=db.get(SalesOrder,order_id)
    if not order: raise HTTPException(404,"Quotation/order not found")
    if order.status==OrderStatus.CONFIRMED:
        raise HTTPException(409,"Confirmed order holds reserved stock; cancel it before deleting")
    if order.status==OrderStatus.FULFILLED:
        raise HTTPException(409,"Fulfilled orders are sales history and cannot be deleted")
    log_audit(db,actor,"delete","order",order.id,order.order_number)
    db.delete(order); db.commit()

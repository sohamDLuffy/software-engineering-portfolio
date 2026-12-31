from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from ..audit import log_audit
from ..database import get_db
from ..models import InventoryItem, Product
from ..schemas import InventoryIn, InventoryOut, ProductIn, StockAdjustIn
from ..security import Actor, any_role, manager_up
from ..services.inventory import adjust
from ..services.inventory_sales import age_days, margin_pct
from .common import like_pattern
router=APIRouter(prefix="/api/inventory",tags=["inventory"])

def _out(item:InventoryItem)->InventoryOut:
    return InventoryOut(id=item.id,product_id=item.product_id,
        sku=item.product.sku if item.product else "",
        product_name=item.product.name if item.product else "",
        warehouse=item.warehouse,quantity_on_hand=item.quantity_on_hand,
        quantity_reserved=item.quantity_reserved,reorder_level=item.reorder_level,
        available=item.available,is_low_stock=item.is_low_stock,
        unit=item.product.unit if item.product else None,
        vendor_name=item.product.vendor_name if item.product else None,
        cost_price=item.product.cost_price if item.product else 0,
        unit_price=item.product.unit_price if item.product else 0,
        margin_pct=margin_pct(item.product.cost_price,item.product.unit_price) if item.product else None,
        received_at=item.received_at,age_days=age_days(item.received_at))

@router.get("")
def list_inventory(db:Session=Depends(get_db),actor:Actor=Depends(any_role),
                   low_stock_only:bool=False,q:str|None=None,
                   page:int=Query(1,ge=1),page_size:int=Query(50,ge=1,le=100)):
    # joinedload avoids N+1 when rendering product name/SKU per row.
    stmt=select(InventoryItem).options(joinedload(InventoryItem.product)).join(Product)
    if q:
        pat=like_pattern(q)
        stmt=stmt.where(Product.name.ilike(pat,escape="\\")|Product.sku.ilike(pat,escape="\\"))
    if low_stock_only:
        stmt=stmt.where(InventoryItem.quantity_on_hand-InventoryItem.quantity_reserved
                        <=InventoryItem.reorder_level)
    rows=list(db.scalars(stmt.order_by(Product.sku).limit(page_size).offset((page-1)*page_size)))
    return {"items":[_out(x) for x in rows],"page":page,"page_size":page_size}

@router.post("/products",status_code=201)
def create_product(payload:ProductIn,db:Session=Depends(get_db),actor:Actor=Depends(manager_up)):
    if db.scalar(select(Product).where(Product.sku==payload.sku)):
        raise HTTPException(409,"SKU already exists")
    p=Product(**payload.model_dump()); db.add(p); db.flush()
    log_audit(db,actor,"create","product",p.id,p.sku); db.commit()
    return {"id":p.id,"sku":p.sku,"name":p.name}

@router.post("",status_code=201,response_model=InventoryOut)
def create_item(payload:InventoryIn,db:Session=Depends(get_db),actor:Actor=Depends(manager_up)):
    if not db.get(Product,payload.product_id): raise HTTPException(404,"Product not found")
    if db.scalar(select(InventoryItem).where(
            InventoryItem.product_id==payload.product_id,
            InventoryItem.warehouse==payload.warehouse)):
        raise HTTPException(409,"Inventory item already exists for this product+warehouse")
    item=InventoryItem(**payload.model_dump()); db.add(item); db.flush()
    log_audit(db,actor,"create","inventory",item.id,
              f"product={payload.product_id} warehouse={payload.warehouse}")
    db.commit(); db.refresh(item)
    return _out(item)

@router.post("/{item_id}/adjust",response_model=InventoryOut)
def adjust_stock(item_id:int,payload:StockAdjustIn,db:Session=Depends(get_db),
                 actor:Actor=Depends(manager_up)):
    item=db.get(InventoryItem,item_id)
    if not item: raise HTTPException(404,"Inventory item not found")
    try: item.quantity_on_hand=adjust(item.quantity_on_hand,item.quantity_reserved,payload.delta)
    except ValueError as e: raise HTTPException(422,str(e))
    log_audit(db,actor,"stock_adjust","inventory",item.id,f"delta={payload.delta}")
    db.commit(); db.refresh(item); return _out(item)

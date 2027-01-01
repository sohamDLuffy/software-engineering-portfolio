from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..audit import log_audit
from ..database import get_db
from ..models import Product, Vendor
from ..schemas import VendorIn, VendorOut, VendorUpdate
from ..security import Actor, admin_only, any_role

router=APIRouter(prefix="/api/vendors",tags=["vendors"])

@router.get("",response_model=list[VendorOut])
def list_vendors(db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    return list(db.scalars(select(Vendor).order_by(Vendor.name)))

@router.post("",status_code=201,response_model=VendorOut)
def create_vendor(payload:VendorIn,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    if db.scalar(select(Vendor).where(Vendor.name==payload.name)):
        raise HTTPException(409,"Vendor name already exists")
    vendor=Vendor(**payload.model_dump()); db.add(vendor); db.flush()
    log_audit(db,actor,"create","vendor",vendor.id,vendor.name); db.commit(); db.refresh(vendor)
    return vendor

@router.patch("/{vendor_id}",response_model=VendorOut)
def update_vendor(vendor_id:int,payload:VendorUpdate,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    vendor=db.get(Vendor,vendor_id)
    if not vendor: raise HTTPException(404,"Vendor not found")
    updates=payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"]!=vendor.name and db.scalar(select(Vendor).where(Vendor.name==updates["name"])):
        raise HTTPException(409,"Vendor name already exists")
    old_name=vendor.name
    for k,v in updates.items(): setattr(vendor,k,v)
    if "name" in updates and updates["name"]!=old_name:
        for product in db.scalars(select(Product).where(Product.vendor_name==old_name)):
            product.vendor_name=updates["name"]
    log_audit(db,actor,"update","vendor",vendor.id,vendor.name)
    db.commit(); db.refresh(vendor); return vendor

@router.delete("/{vendor_id}",status_code=204)
def delete_vendor(vendor_id:int,db:Session=Depends(get_db),actor:Actor=Depends(admin_only)):
    vendor=db.get(Vendor,vendor_id)
    if not vendor: raise HTTPException(404,"Vendor not found")
    for product in db.scalars(select(Product).where(Product.vendor_name==vendor.name)):
        product.vendor_name=None
    log_audit(db,actor,"delete","vendor",vendor.id,vendor.name)
    db.delete(vendor); db.commit()

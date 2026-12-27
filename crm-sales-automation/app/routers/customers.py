from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from ..audit import log_audit
from ..database import get_db
from ..models import Contact, Customer, Lead, SalesOrder, User
from ..schemas import ContactIn, ContactOut, CustomerIn, CustomerOut
from ..security import Actor, any_role, manager_up
from .common import like_pattern, paginate
router=APIRouter(prefix="/api/customers",tags=["customers"])

@router.get("")
def list_customers(db:Session=Depends(get_db),actor:Actor=Depends(any_role),q:str|None=None,
                   industry:str|None=None,page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
    stmt=select(Customer); count=select(func.count()).select_from(Customer)
    if q:
        pat=like_pattern(q)
        c=or_(Customer.name.ilike(pat,escape="\\"),Customer.city.ilike(pat,escape="\\"))
        stmt=stmt.where(c); count=count.where(c)
    if industry: stmt=stmt.where(Customer.industry==industry); count=count.where(Customer.industry==industry)
    total=db.scalar(count) or 0
    rows=db.scalars(stmt.order_by(Customer.name).limit(page_size).offset((page-1)*page_size))
    return paginate([CustomerOut.model_validate(x) for x in rows],total,page,page_size)

@router.post("",status_code=201,response_model=CustomerOut)
def create_customer(payload:CustomerIn,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    if payload.owner_id is not None and not db.get(User,payload.owner_id):
        raise HTTPException(404,"Owner (user) not found")
    c=Customer(**payload.model_dump()); db.add(c); db.flush()
    log_audit(db,actor,"create","customer",c.id,c.name); db.commit(); db.refresh(c); return c

@router.get("/{customer_id}",response_model=CustomerOut)
def get_customer(customer_id:int,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    c=db.get(Customer,customer_id)
    if not c: raise HTTPException(404,"Customer not found")
    return c

@router.post("/contacts",status_code=201,response_model=ContactOut)
def create_contact(payload:ContactIn,db:Session=Depends(get_db),actor:Actor=Depends(any_role)):
    if not db.get(Customer,payload.customer_id): raise HTTPException(404,"Customer not found")
    contact=Contact(**payload.model_dump()); db.add(contact); db.commit(); db.refresh(contact)
    return contact

@router.delete("/{customer_id}",status_code=204)
def delete_customer(customer_id:int,db:Session=Depends(get_db),actor:Actor=Depends(manager_up)):
    c=db.get(Customer,customer_id)
    if not c: raise HTTPException(404,"Customer not found")
    # Contacts cascade, but leads/orders are history: refuse rather than
    # orphaning them (previously a 500 / silent null-out).
    for model,label in ((Lead,"leads"),(SalesOrder,"sales orders")):
        if db.scalar(select(func.count()).select_from(model)
                     .where(model.customer_id==customer_id)):
            raise HTTPException(409,f"Customer has {label} and cannot be deleted")
    log_audit(db,actor,"delete","customer",c.id,c.name); db.delete(c); db.commit()

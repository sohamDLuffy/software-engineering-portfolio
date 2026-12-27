from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from .models import FollowUpStatus, LeadSource, LeadStage, OrderStatus, Priority, UserRole

class ORMModel(BaseModel): model_config=ConfigDict(from_attributes=True)

class UserOut(ORMModel):
    id:int; name:str; email:str; role:UserRole; is_active:bool
class LoginIn(BaseModel):
    email:str; role:UserRole=UserRole.SALES_REP  # stub only — no password check

class CustomerIn(BaseModel):
    name:str=Field(min_length=1,max_length=200); industry:str|None=None
    city:str|None=None; email:str|None=None; phone:str|None=None; owner_id:int|None=None
class CustomerOut(CustomerIn,ORMModel):
    id:int; created_at:datetime
class ContactIn(BaseModel):
    customer_id:int; name:str; email:str|None=None; phone:str|None=None
    title:str|None=None; is_primary:bool=False
class ContactOut(ContactIn,ORMModel): id:int

class LeadIn(BaseModel):
    title:str=Field(min_length=1,max_length=200); customer_id:int|None=None
    contact_name:str|None=None; email:str|None=None; phone:str|None=None
    source:LeadSource=LeadSource.WEB; estimated_value:Decimal=Field(default=Decimal("0"),ge=0)
    probability:int=Field(default=10,ge=0,le=100); owner_id:int|None=None
    expected_close_date:datetime|None=None
class LeadUpdate(BaseModel):
    title:str|None=None; contact_name:str|None=None; email:str|None=None; phone:str|None=None
    estimated_value:Decimal|None=Field(default=None,ge=0)
    probability:int|None=Field(default=None,ge=0,le=100); owner_id:int|None=None
    expected_close_date:datetime|None=None
class LeadOut(LeadIn,ORMModel):
    id:int; stage:LeadStage; lost_reason:str|None=None
    created_at:datetime; updated_at:datetime
class StageTransitionIn(BaseModel):
    to_stage:LeadStage; lost_reason:str|None=None

class FollowUpIn(BaseModel):
    title:str; lead_id:int|None=None; customer_id:int|None=None; assignee_id:int|None=None
    notes:str|None=None; due_at:datetime; priority:Priority=Priority.MEDIUM
class FollowUpOut(FollowUpIn,ORMModel):
    id:int; status:FollowUpStatus; completed_at:datetime|None=None
    created_at:datetime; is_overdue:bool=False; escalation:str="none"

class ProductIn(BaseModel):
    sku:str; name:str; category:str|None=None; unit_price:Decimal=Field(default=Decimal("0"),ge=0)
class InventoryIn(BaseModel):
    product_id:int; warehouse:str="Main"; quantity_on_hand:int=Field(default=0,ge=0)
    quantity_reserved:int=Field(default=0,ge=0); reorder_level:int=Field(default=10,ge=0)
class InventoryOut(ORMModel):
    id:int; product_id:int; sku:str=""; product_name:str=""; warehouse:str
    quantity_on_hand:int; quantity_reserved:int; reorder_level:int
    available:int=0; is_low_stock:bool=False
class StockAdjustIn(BaseModel):
    delta:int  # + receive / - issue; result may not go below reserved or 0

class OrderLineIn(BaseModel):
    product_id:int; quantity:int=Field(gt=0); unit_price:Decimal|None=Field(default=None,ge=0)
class OrderIn(BaseModel):
    customer_id:int; lead_id:int|None=None; owner_id:int|None=None
    lines:list[OrderLineIn]=Field(min_length=1)
class OrderLineOut(ORMModel):
    id:int; product_id:int; quantity:int; unit_price:Decimal; line_total:Decimal=Decimal("0")
class OrderOut(ORMModel):
    id:int; order_number:str; customer_id:int; lead_id:int|None=None; owner_id:int|None=None
    status:OrderStatus; total_amount:Decimal; created_at:datetime; lines:list[OrderLineOut]=[]
class OrderStatusIn(BaseModel): status:OrderStatus

class Page(BaseModel):
    items:list; total:int; page:int; page_size:int; pages:int
class AuditOut(ORMModel):
    id:int; actor:str; role:str; action:str; entity_type:str
    entity_id:int|None=None; details:str|None=None; created_at:datetime

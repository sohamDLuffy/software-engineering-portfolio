from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated
from pydantic import (AfterValidator, BaseModel, ConfigDict, Field,
                      StringConstraints, field_validator, model_validator)
from .models import FollowUpStatus, LeadSource, LeadStage, OrderStatus, Priority, UserRole

# Non-blank text (stripped): "" / "   " titles previously reached the DB and
# then blew up response validation with a 500 after committing.
NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

def _finite(v: Decimal) -> Decimal:
    if not v.is_finite():  # Decimal('NaN')/('Infinity') pass a bare ge=0 check
        raise ValueError("amount must be a finite number")
    return v
Money = Annotated[Decimal, Field(ge=0), AfterValidator(_finite)]

def _to_utc(v: datetime) -> datetime:
    # Normalise to UTC before storage: SQLite drops tzinfo, so storing a
    # +05:30 wall-clock time made overdue checks compare the wrong instant.
    # Naive input is assumed to already be UTC.
    return v.astimezone(timezone.utc) if v.tzinfo else v.replace(tzinfo=timezone.utc)
UtcDateTime = Annotated[datetime, AfterValidator(_to_utc)]

class ORMModel(BaseModel): model_config=ConfigDict(from_attributes=True)

class UserOut(ORMModel):
    id:int; name:str; email:str; role:UserRole; is_active:bool
class LoginIn(BaseModel):
    email:NonEmptyStr; role:UserRole=UserRole.SALES_REP  # stub only — no password check

class CustomerIn(BaseModel):
    name:Annotated[NonEmptyStr,Field(max_length=200)]; industry:str|None=None
    city:str|None=None; email:str|None=None; phone:str|None=None; owner_id:int|None=None
class CustomerOut(CustomerIn,ORMModel):
    id:int; created_at:datetime
class ContactIn(BaseModel):
    customer_id:int; name:Annotated[NonEmptyStr,Field(max_length=160)]
    email:str|None=None; phone:str|None=None
    title:str|None=None; is_primary:bool=False
class ContactOut(ContactIn,ORMModel): id:int

class LeadIn(BaseModel):
    title:Annotated[NonEmptyStr,Field(max_length=200)]; customer_id:int|None=None
    contact_name:str|None=None; email:str|None=None; phone:str|None=None
    source:LeadSource=LeadSource.WEB; estimated_value:Money=Decimal("0")
    probability:int=Field(default=10,ge=0,le=100); owner_id:int|None=None
    expected_close_date:UtcDateTime|None=None
class LeadUpdate(BaseModel):
    # Optional = "leave unchanged" when omitted; explicit null is only
    # allowed for genuinely nullable fields (title/value/probability are
    # NOT NULL columns — null used to 500 on commit).
    title:Annotated[NonEmptyStr,Field(max_length=200)]|None=None
    contact_name:str|None=None; email:str|None=None; phone:str|None=None
    estimated_value:Money|None=None
    probability:int|None=Field(default=None,ge=0,le=100); owner_id:int|None=None
    expected_close_date:UtcDateTime|None=None
    @field_validator("title","estimated_value","probability",mode="before")
    @classmethod
    def _not_null(cls,v):
        if v is None: raise ValueError("field may not be null; omit it to leave unchanged")
        return v
class LeadOut(LeadIn,ORMModel):
    id:int; stage:LeadStage; lost_reason:str|None=None
    created_at:datetime; updated_at:datetime
class StageTransitionIn(BaseModel):
    to_stage:LeadStage; lost_reason:str|None=None

class FollowUpIn(BaseModel):
    title:Annotated[NonEmptyStr,Field(max_length=200)]
    lead_id:int|None=None; customer_id:int|None=None; assignee_id:int|None=None
    notes:str|None=None; due_at:UtcDateTime; priority:Priority=Priority.MEDIUM
class FollowUpOut(FollowUpIn,ORMModel):
    id:int; status:FollowUpStatus; completed_at:datetime|None=None
    created_at:datetime; is_overdue:bool=False; escalation:str="none"

class ProductIn(BaseModel):
    sku:Annotated[NonEmptyStr,Field(max_length=60)]
    name:Annotated[NonEmptyStr,Field(max_length=200)]
    category:str|None=None; unit:str|None=None; vendor_name:str|None=None
    cost_price:Money=Decimal("0"); unit_price:Money=Decimal("0")
class InventoryIn(BaseModel):
    product_id:int; warehouse:NonEmptyStr="Main"
    quantity_on_hand:int=Field(default=0,ge=0)
    quantity_reserved:int=Field(default=0,ge=0); reorder_level:int=Field(default=10,ge=0)
    @model_validator(mode="after")
    def _reserved_le_on_hand(self):
        if self.quantity_reserved>self.quantity_on_hand:
            raise ValueError("quantity_reserved may not exceed quantity_on_hand "
                             "(available stock cannot go negative)")
        return self
class InventoryOut(ORMModel):
    id:int; product_id:int; sku:str=""; product_name:str=""; warehouse:str
    quantity_on_hand:int; quantity_reserved:int; reorder_level:int
    available:int=0; is_low_stock:bool=False
    unit:str|None=None; vendor_name:str|None=None
    cost_price:Decimal=Decimal("0"); unit_price:Decimal=Decimal("0")
    margin_pct:float|None=None; received_at:datetime|None=None; age_days:int|None=None
class StockAdjustIn(BaseModel):
    delta:int  # + receive / - issue; result may not go below reserved or 0

class OrderLineIn(BaseModel):
    product_id:int; quantity:int=Field(gt=0); unit_price:Money|None=None
class OrderIn(BaseModel):
    customer_id:int; lead_id:int|None=None; owner_id:int|None=None
    # Draft = no stock reserved yet; Confirmed (default) reserves stock.
    status:OrderStatus=OrderStatus.CONFIRMED
    lines:list[OrderLineIn]=Field(min_length=1)
    @field_validator("status")
    @classmethod
    def _creatable_status(cls,v):
        if v not in (OrderStatus.DRAFT,OrderStatus.CONFIRMED):
            raise ValueError("orders can only be created as Draft or Confirmed")
        return v
class OrderLineOut(ORMModel):
    id:int; product_id:int; quantity:int; unit_price:Decimal; line_total:Decimal=Decimal("0")
class OrderOut(ORMModel):
    id:int; order_number:str; customer_id:int; customer_name:str=""
    lead_id:int|None=None; owner_id:int|None=None
    status:OrderStatus; total_amount:Decimal; created_at:datetime; lines:list[OrderLineOut]=[]
class OrderStatusIn(BaseModel): status:OrderStatus

class Page(BaseModel):
    items:list; total:int; page:int; page_size:int; pages:int
class AuditOut(ORMModel):
    id:int; actor:str; role:str; action:str; entity_type:str
    entity_id:int|None=None; details:str|None=None; created_at:datetime

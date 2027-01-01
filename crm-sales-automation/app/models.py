'''SQLAlchemy 2.0 models mapping 1:1 to database/schema.sql.
Optimisation notes: indexes on every filter/join column used by list &
dashboard queries (stage, owner, due_at/status, sku, customer, order date);
list endpoints select only needed columns / paginate in SQL, never in Python.
'''
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum as PyEnum
from sqlalchemy import (CheckConstraint, DateTime, Enum, ForeignKey, Index,
                        Integer, Numeric, String, Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def utcnow(): return datetime.now(timezone.utc)

class LeadStage(str, PyEnum):
    NEW="New"; CONTACTED="Contacted"; QUALIFIED="Qualified"; PROPOSAL="Proposal"
    NEGOTIATION="Negotiation"; WON="Won"; LOST="Lost"
class LeadSource(str, PyEnum):
    WEB="Web"; REFERRAL="Referral"; CAMPAIGN="Campaign"; WALK_IN="WalkIn"; OTHER="Other"
class FollowUpStatus(str, PyEnum):
    PENDING="Pending"; DONE="Done"; CANCELLED="Cancelled"
class Priority(str, PyEnum):
    LOW="Low"; MEDIUM="Medium"; HIGH="High"; URGENT="Urgent"
class OrderStatus(str, PyEnum):
    DRAFT="Draft"; CONFIRMED="Confirmed"; FULFILLED="Fulfilled"; CANCELLED="Cancelled"
class UserRole(str, PyEnum):
    ADMIN="Admin"; MANAGER="Manager"; SALES_REP="SalesRep"

class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(120))
    email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
    role:Mapped[UserRole]=mapped_column(Enum(UserRole,native_enum=False,length=20,values_callable=lambda e:[m.value for m in e]),default=UserRole.SALES_REP)
    is_active:Mapped[bool]=mapped_column(default=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class Customer(Base):
    __tablename__="customers"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(200),index=True)
    industry:Mapped[str|None]=mapped_column(String(120),index=True)
    city:Mapped[str|None]=mapped_column(String(120))
    email:Mapped[str|None]=mapped_column(String(255))
    phone:Mapped[str|None]=mapped_column(String(40))
    owner_id:Mapped[int|None]=mapped_column(ForeignKey("users.id"),index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    contacts:Mapped[list["Contact"]]=relationship(back_populates="customer",cascade="all, delete-orphan")
    leads:Mapped[list["Lead"]]=relationship(back_populates="customer")
    orders:Mapped[list["SalesOrder"]]=relationship(back_populates="customer")

class Vendor(Base):
    __tablename__="vendors"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(200),unique=True,index=True)
    category:Mapped[str|None]=mapped_column(String(120))
    contact_name:Mapped[str|None]=mapped_column(String(160))
    email:Mapped[str|None]=mapped_column(String(255))
    phone:Mapped[str|None]=mapped_column(String(40))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class Contact(Base):
    __tablename__="contacts"
    id:Mapped[int]=mapped_column(primary_key=True)
    customer_id:Mapped[int]=mapped_column(ForeignKey("customers.id",ondelete="CASCADE"),index=True)
    name:Mapped[str]=mapped_column(String(160))
    email:Mapped[str|None]=mapped_column(String(255),index=True)
    phone:Mapped[str|None]=mapped_column(String(40))
    title:Mapped[str|None]=mapped_column(String(120))
    is_primary:Mapped[bool]=mapped_column(default=False)
    customer:Mapped[Customer]=relationship(back_populates="contacts")

class Lead(Base):
    __tablename__="leads"
    __table_args__=(
        CheckConstraint("estimated_value >= 0",name="ck_lead_value_nonneg"),
        CheckConstraint("probability BETWEEN 0 AND 100",name="ck_lead_probability"),
        Index("ix_leads_stage_owner","stage","owner_id"),
        Index("ix_leads_stage_created","stage","created_at"),
    )
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(200))
    customer_id:Mapped[int|None]=mapped_column(ForeignKey("customers.id"),index=True)
    contact_name:Mapped[str|None]=mapped_column(String(160))
    email:Mapped[str|None]=mapped_column(String(255),index=True)
    phone:Mapped[str|None]=mapped_column(String(40))
    source:Mapped[LeadSource]=mapped_column(Enum(LeadSource,native_enum=False,length=20,values_callable=lambda e:[m.value for m in e]),default=LeadSource.WEB,index=True)
    stage:Mapped[LeadStage]=mapped_column(Enum(LeadStage,native_enum=False,length=20,values_callable=lambda e:[m.value for m in e]),default=LeadStage.NEW,index=True)
    estimated_value:Mapped[Decimal]=mapped_column(Numeric(14,2),default=Decimal("0"))
    probability:Mapped[int]=mapped_column(Integer,default=10)  # 0..100, schema + CHECK
    owner_id:Mapped[int|None]=mapped_column(ForeignKey("users.id"),index=True)
    expected_close_date:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    lost_reason:Mapped[str|None]=mapped_column(Text)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow,index=True)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow,onupdate=utcnow)
    customer:Mapped[Customer|None]=relationship(back_populates="leads")
    follow_ups:Mapped[list["FollowUpTask"]]=relationship(back_populates="lead",cascade="all, delete-orphan")

class FollowUpTask(Base):
    __tablename__="follow_up_tasks"
    __table_args__=(Index("ix_followups_status_due","status","due_at"),
                    Index("ix_followups_assignee_status_due","assignee_id","status","due_at"))
    id:Mapped[int]=mapped_column(primary_key=True)
    lead_id:Mapped[int|None]=mapped_column(ForeignKey("leads.id",ondelete="CASCADE"),index=True)
    customer_id:Mapped[int|None]=mapped_column(ForeignKey("customers.id"),index=True)
    assignee_id:Mapped[int|None]=mapped_column(ForeignKey("users.id"),index=True)
    title:Mapped[str]=mapped_column(String(200))
    notes:Mapped[str|None]=mapped_column(Text)
    due_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    status:Mapped[FollowUpStatus]=mapped_column(Enum(FollowUpStatus,native_enum=False,length=20,values_callable=lambda e:[m.value for m in e]),default=FollowUpStatus.PENDING,index=True)
    priority:Mapped[Priority]=mapped_column(Enum(Priority,native_enum=False,length=20,values_callable=lambda e:[m.value for m in e]),default=Priority.MEDIUM)
    completed_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    lead:Mapped[Lead|None]=relationship(back_populates="follow_ups")

class Product(Base):
    """Construction material (originally a generic product)."""
    __tablename__="products"
    __table_args__=(CheckConstraint("unit_price >= 0",name="ck_product_price_nonneg"),
                    CheckConstraint("cost_price >= 0",name="ck_product_cost_nonneg"))
    id:Mapped[int]=mapped_column(primary_key=True)
    sku:Mapped[str]=mapped_column(String(60),unique=True,index=True)
    name:Mapped[str]=mapped_column(String(200),index=True)
    category:Mapped[str|None]=mapped_column(String(120),index=True)
    unit:Mapped[str|None]=mapped_column(String(30))  # bag / MT / m3 / pallet / brass
    vendor_name:Mapped[str|None]=mapped_column(String(200),index=True)
    cost_price:Mapped[Decimal]=mapped_column(Numeric(14,2),default=Decimal("0"))
    unit_price:Mapped[Decimal]=mapped_column(Numeric(14,2),default=Decimal("0"))  # selling
    is_active:Mapped[bool]=mapped_column(default=True)
    # One material can be stocked at several branches/sites (warehouse column).
    inventory:Mapped[list["InventoryItem"]]=relationship(back_populates="product",cascade="all, delete-orphan")

class InventoryItem(Base):
    __tablename__="inventory_items"
    __table_args__=(CheckConstraint("quantity_on_hand >= 0",name="ck_stock_nonneg"),
                    CheckConstraint("quantity_reserved >= 0",name="ck_reserved_nonneg"),
                    CheckConstraint("quantity_reserved <= quantity_on_hand",
                                    name="ck_reserved_le_on_hand"),
                    CheckConstraint("reorder_level >= 0",name="ck_reorder_nonneg"),
                    UniqueConstraint("product_id","warehouse",name="uq_product_warehouse"))
    id:Mapped[int]=mapped_column(primary_key=True)
    product_id:Mapped[int]=mapped_column(ForeignKey("products.id",ondelete="CASCADE"),index=True)
    warehouse:Mapped[str]=mapped_column(String(80),default="Main")
    quantity_on_hand:Mapped[int]=mapped_column(Integer,default=0)
    quantity_reserved:Mapped[int]=mapped_column(Integer,default=0)
    reorder_level:Mapped[int]=mapped_column(Integer,default=10)
    received_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))  # stock ageing
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow,onupdate=utcnow)
    product:Mapped[Product]=relationship(back_populates="inventory")
    @property
    def available(self)->int: return self.quantity_on_hand - self.quantity_reserved
    @property
    def is_low_stock(self)->bool: return self.available <= self.reorder_level

class SalesOrder(Base):
    __tablename__="sales_orders"
    __table_args__=(Index("ix_orders_status_created","status","created_at"),
                    CheckConstraint("total_amount >= 0",name="ck_order_total_nonneg"))
    id:Mapped[int]=mapped_column(primary_key=True)
    order_number:Mapped[str]=mapped_column(String(40),unique=True,index=True)
    customer_id:Mapped[int]=mapped_column(ForeignKey("customers.id"),index=True)
    lead_id:Mapped[int|None]=mapped_column(ForeignKey("leads.id"),index=True)
    owner_id:Mapped[int|None]=mapped_column(ForeignKey("users.id"),index=True)
    status:Mapped[OrderStatus]=mapped_column(Enum(OrderStatus,native_enum=False,length=20,values_callable=lambda e:[m.value for m in e]),default=OrderStatus.DRAFT,index=True)
    total_amount:Mapped[Decimal]=mapped_column(Numeric(14,2),default=Decimal("0"))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow,index=True)
    customer:Mapped[Customer]=relationship(back_populates="orders")
    lines:Mapped[list["OrderLine"]]=relationship(back_populates="order",cascade="all, delete-orphan")

class OrderLine(Base):
    __tablename__="order_lines"
    __table_args__=(CheckConstraint("quantity > 0",name="ck_line_qty_pos"),
                    CheckConstraint("unit_price >= 0",name="ck_line_price_nonneg"))
    id:Mapped[int]=mapped_column(primary_key=True)
    order_id:Mapped[int]=mapped_column(ForeignKey("sales_orders.id",ondelete="CASCADE"),index=True)
    product_id:Mapped[int]=mapped_column(ForeignKey("products.id"),index=True)
    quantity:Mapped[int]=mapped_column(Integer)
    unit_price:Mapped[Decimal]=mapped_column(Numeric(14,2))
    order:Mapped[SalesOrder]=relationship(back_populates="lines")
    product:Mapped[Product]=relationship()
    @property
    def line_total(self)->Decimal: return Decimal(self.quantity)*Decimal(self.unit_price)

class AuditLog(Base):
    __tablename__="audit_logs"
    __table_args__=(Index("ix_audit_entity","entity_type","entity_id"),
                    Index("ix_audit_created","created_at"))
    id:Mapped[int]=mapped_column(primary_key=True)
    actor:Mapped[str]=mapped_column(String(160),index=True)
    role:Mapped[str]=mapped_column(String(30))
    action:Mapped[str]=mapped_column(String(80),index=True)
    entity_type:Mapped[str]=mapped_column(String(80))
    entity_id:Mapped[int|None]=mapped_column(Integer)
    details:Mapped[str|None]=mapped_column(Text)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

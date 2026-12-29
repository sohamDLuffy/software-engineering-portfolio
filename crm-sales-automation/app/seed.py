'''Fictional seed data only — invented companies/people, no real customer data.'''
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import (Customer, FollowUpStatus, FollowUpTask, InventoryItem, Lead,
                     LeadSource, LeadStage, OrderLine, OrderStatus, Priority,
                     Product, SalesOrder, User, UserRole)

def seed_demo(db:Session)->bool:
    if db.scalar(select(User.id).limit(1)): return False
    now=datetime.now(timezone.utc)
    admin=User(name="Asha Admin (fictional)",email="admin@example.com",role=UserRole.ADMIN)
    mgr=User(name="Milan Manager (fictional)",email="manager@example.com",role=UserRole.MANAGER)
    rep=User(name="Riya Rep (fictional)",email="rep@example.com",role=UserRole.SALES_REP)
    rep2=User(name="Dev Rep (fictional)",email="dev.rep@example.com",role=UserRole.SALES_REP)
    db.add_all([admin,mgr,rep,rep2]); db.flush()
    customers=[Customer(name=n,industry=i,city=c,email=e,owner_id=rep.id) for n,i,c,e in [
        ("Northwind Traders (fictional)","Retail","Pune","hello@northwind.example"),
        ("BluePeak Logistics (fictional)","Logistics","Thane","ops@bluepeak.example"),
        ("Kite & Co Studio (fictional)","Design","Mumbai","studio@kite.example"),
        ("Sahyadri Foods (fictional)","FMCG","Nashik","sales@sahyadri.example"),
        ("OrbitFit Gyms (fictional)","Fitness","Navi Mumbai","team@orbitfit.example")]]
    db.add_all(customers); db.flush()
    lead_specs=[
        ("POS rollout — 12 stores",0,LeadStage.NEGOTIATION,LeadSource.REFERRAL,"450000",85,rep),
        ("Warehouse tracking pilot",1,LeadStage.PROPOSAL,LeadSource.WEB,"280000",65,rep),
        ("Brand site + CRM enquiry",2,LeadStage.QUALIFIED,LeadSource.CAMPAIGN,"120000",45,rep2),
        ("Distributor onboarding",3,LeadStage.CONTACTED,LeadSource.WALK_IN,"200000",25,rep),
        ("Membership CRM migration",4,LeadStage.NEW,LeadSource.WEB,"95000",10,rep2),
        ("Inventory module renewal",0,LeadStage.WON,LeadSource.REFERRAL,"310000",100,rep),
        ("Legacy billing replacement",1,LeadStage.LOST,LeadSource.OTHER,"150000",0,rep2),
        ("Franchise sales pipeline",4,LeadStage.PROPOSAL,LeadSource.CAMPAIGN,"390000",65,rep)]
    leads=[]
    for i,(t,ci,stage,src,val,prob,owner) in enumerate(lead_specs):
        lead=Lead(title=t,customer_id=customers[ci].id,contact_name=f"Contact {i+1} (fictional)",
                  email=f"lead{i+1}@example.com",source=src,stage=stage,
                  estimated_value=Decimal(val),probability=prob,owner_id=owner.id,
                  expected_close_date=now+timedelta(days=7+i*3),
                  lost_reason="Budget deferred (fictional)" if stage==LeadStage.LOST else None,
                  created_at=now-timedelta(days=20-i*2),
                  # Varied last-touch so scoring/stale detection demo honestly:
                  # the New lead (i=4) has sat untouched for 18 days.
                  updated_at=now-timedelta(days=[0,1,3,6,18,4,9,2][i]))
        leads.append(lead); db.add(lead)
    db.flush()
    db.add_all([
        FollowUpTask(lead_id=leads[0].id,assignee_id=rep.id,title="Send revised commercial terms",
                     due_at=now-timedelta(days=5),priority=Priority.URGENT),
        FollowUpTask(lead_id=leads[1].id,assignee_id=rep.id,title="Confirm pilot success criteria",
                     due_at=now-timedelta(days=1),priority=Priority.HIGH),
        FollowUpTask(lead_id=leads[2].id,assignee_id=rep2.id,title="Discovery call",
                     due_at=now+timedelta(hours=6),priority=Priority.MEDIUM),
        FollowUpTask(lead_id=leads[3].id,assignee_id=rep.id,title="Share distributor price list",
                     due_at=now+timedelta(days=2),priority=Priority.MEDIUM),
        FollowUpTask(lead_id=leads[5].id,assignee_id=rep.id,title="Kickoff scheduling",
                     due_at=now-timedelta(days=2),status=FollowUpStatus.DONE,
                     completed_at=now-timedelta(days=2),priority=Priority.LOW)])
    products=[Product(sku=s,name=n,category=c,unit_price=Decimal(p)) for s,n,c,p in [
        ("SKU-POS-01","POS Terminal (fictional)","Hardware","25000"),
        ("SKU-SCN-02","Barcode Scanner (fictional)","Hardware","4500"),
        ("SKU-LIC-03","CRM Seat Licence / yr (fictional)","Software","12000"),
        ("SKU-SUP-04","Onboarding Pack (fictional)","Services","30000")]]
    db.add_all(products); db.flush()
    for prod,on_hand,reserved,reorder in zip(products,[40,8,500,25],[5,3,40,0],[10,10,50,5]):
        db.add(InventoryItem(product_id=prod.id,quantity_on_hand=on_hand,
                             quantity_reserved=reserved,reorder_level=reorder))
    order=SalesOrder(order_number="SO-DEMO-1001",customer_id=customers[0].id,
                     lead_id=leads[5].id,owner_id=rep.id,status=OrderStatus.CONFIRMED,
                     created_at=now-timedelta(days=4))
    order.lines=[OrderLine(product_id=products[0].id,quantity=8,unit_price=Decimal("25000")),
                 OrderLine(product_id=products[2].id,quantity=10,unit_price=Decimal("11000"))]
    order.total_amount=sum((l.line_total for l in order.lines),Decimal("0"))
    order2=SalesOrder(order_number="SO-DEMO-1002",customer_id=customers[4].id,
                      owner_id=rep2.id,status=OrderStatus.FULFILLED,
                      created_at=now-timedelta(days=35))
    order2.lines=[OrderLine(product_id=products[2].id,quantity=6,unit_price=Decimal("12000"))]
    order2.total_amount=sum((l.line_total for l in order2.lines),Decimal("0"))
    db.add_all([order,order2]); db.commit(); return True

'''Construction-company CRM demo seed — fictional clients/projects/materials.

Converted from the original generic sales CRM demo (leads/customers/products/
warehouses) to construction language: project enquiries, clients, materials,
branch/site stock, vendors, quotations (Draft orders) and sales orders.
No real company or customer data.
'''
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
    mgr=User(name="Milan Manager — Projects (fictional)",email="manager@example.com",role=UserRole.MANAGER)
    rep=User(name="Riya Sales Engineer (fictional)",email="rep@example.com",role=UserRole.SALES_REP)
    rep2=User(name="Dev Site Coordinator (fictional)",email="dev.rep@example.com",role=UserRole.SALES_REP)
    db.add_all([admin,mgr,rep,rep2]); db.flush()
    # Clients (originally generic customers)
    customers=[Customer(name=n,industry=i,city=c,email=e,owner_id=rep.id) for n,i,c,e in [
        ("Shree Ganesh Developers (fictional)","Residential developer","Thane","projects@ganeshdev.example"),
        ("BluePeak Infra Projects (fictional)","Industrial construction","Bhiwandi","site@bluepeak.example"),
        ("MetroNest Realty (fictional)","Commercial developer","Mumbai","build@metronest.example"),
        ("Sahyadri Warehousing (fictional)","Warehouse / logistics park","Nashik","ops@sahyadri.example"),
        ("Sunrise Housing Society (fictional)","Housing society redevelopment","Navi Mumbai","committee@sunrise.example")]]
    db.add_all(customers); db.flush()
    # Project enquiries (originally leads): title, client, stage, source, value, prob, owner
    lead_specs=[
        ("Tower B RCC + finishing package — Thane site",0,LeadStage.NEGOTIATION,LeadSource.REFERRAL,"4500000",85,rep),
        ("Warehouse shed fabrication — Bhiwandi site",1,LeadStage.PROPOSAL,LeadSource.WEB,"2800000",65,rep),
        ("Commercial fit-out enquiry — Andheri",2,LeadStage.QUALIFIED,LeadSource.CAMPAIGN,"1200000",45,rep2),
        ("Dealer onboarding — building materials",3,LeadStage.CONTACTED,LeadSource.WALK_IN,"2000000",25,rep),
        ("Society redevelopment material supply",4,LeadStage.NEW,LeadSource.WEB,"950000",10,rep2),
        ("Clubhouse civil works package",0,LeadStage.WON,LeadSource.REFERRAL,"3100000",100,rep),
        ("Legacy warehouse repair package",1,LeadStage.LOST,LeadSource.OTHER,"1500000",0,rep2),
        ("Township phase-2 material + civil package",4,LeadStage.PROPOSAL,LeadSource.CAMPAIGN,"3900000",65,rep)]
    leads=[]
    for i,(t,ci,stage,src,val,prob,owner) in enumerate(lead_specs):
        lead=Lead(title=t,customer_id=customers[ci].id,contact_name=f"Client contact {i+1} (fictional)",
                  email=f"enquiry{i+1}@example.com",source=src,stage=stage,
                  estimated_value=Decimal(val),probability=prob,owner_id=owner.id,
                  expected_close_date=now+timedelta(days=7+i*3),
                  lost_reason="Budget deferred (fictional)" if stage==LeadStage.LOST else None,
                  created_at=now-timedelta(days=20-i*2),
                  updated_at=now-timedelta(days=[0,1,3,6,18,4,9,2][i]))
        leads.append(lead); db.add(lead)
    db.flush()
    # Site follow-ups
    db.add_all([
        FollowUpTask(lead_id=leads[0].id,assignee_id=rep.id,title="Send revised quotation terms — Tower B",
                     due_at=now-timedelta(days=5),priority=Priority.URGENT),
        FollowUpTask(lead_id=leads[1].id,assignee_id=rep.id,title="Confirm shed fabrication BOQ criteria",
                     due_at=now-timedelta(days=1),priority=Priority.HIGH),
        FollowUpTask(lead_id=leads[2].id,assignee_id=rep2.id,title="Site visit + measurement call",
                     due_at=now+timedelta(hours=6),priority=Priority.MEDIUM),
        FollowUpTask(lead_id=leads[3].id,assignee_id=rep.id,title="Share material price list with dealer",
                     due_at=now+timedelta(days=2),priority=Priority.MEDIUM),
        FollowUpTask(lead_id=leads[5].id,assignee_id=rep.id,title="Project kickoff scheduling",
                     due_at=now-timedelta(days=2),status=FollowUpStatus.DONE,
                     completed_at=now-timedelta(days=2),priority=Priority.LOW)])
    # Materials with vendor + cost/selling price for margin MIS
    products=[Product(sku=s,name=n,category=c,unit=u,vendor_name=v,
                      cost_price=Decimal(cp),unit_price=Decimal(sp)) for s,n,c,u,v,cp,sp in [
        ("MAT-CEM-01","OPC 53 Cement — 50kg bag (fictional)","Cement","bag","UltraBuild Cement Distributors (fictional)","340","380"),
        ("MAT-STL-02","TMT Steel Fe550 (fictional)","Steel","MT","Shree Steel Traders (fictional)","58000","62000"),
        ("MAT-RMC-03","Ready-mix Concrete M25 (fictional)","Concrete","m3","CityMix RMC (fictional)","5900","6500"),
        ("MAT-AAC-04","AAC Blocks 600x200x100 — pallet (fictional)","Blocks","pallet","EcoBlock Industries (fictional)","26000","30000"),
        ("MAT-SND-05","River Sand (fictional)","Aggregates","brass","Riverbed Aggregates (fictional)","5200","6000"),
        ("MAT-PNT-06","Exterior Paint 20L drum (fictional)","Finishing","drum","ColourKart Supplies (fictional)","7800","9200")]]
    db.add_all(products); db.flush()
    # Branch/site stock: (material idx, site, on_hand, reserved, reorder, received days ago)
    # Exactly one low-stock row (TMT steel at Thane) so the alert is unambiguous.
    stock=[
        (0,"Thane Site Store",4200,600,500,12),(0,"Bhiwandi Yard",1800,200,400,45),
        (0,"Navi Mumbai Depot",900,100,300,75),
        (1,"Thane Site Store",8,3,10,20),(1,"Bhiwandi Yard",42,10,10,35),
        (1,"Navi Mumbai Depot",25,5,8,95),
        (2,"Thane Site Store",120,40,50,2),
        (3,"Thane Site Store",250,30,50,55),(3,"Bhiwandi Yard",140,20,40,100),
        (4,"Bhiwandi Yard",180,25,40,65),(4,"Thane Site Store",95,15,30,28),
        (5,"Navi Mumbai Depot",160,20,30,85),(5,"Thane Site Store",110,10,25,15)]
    for pi,site,on_hand,reserved,reorder,age in stock:
        db.add(InventoryItem(product_id=products[pi].id,warehouse=site,
                             quantity_on_hand=on_hand,quantity_reserved=reserved,
                             reorder_level=reorder,received_at=now-timedelta(days=age)))
    # Sales orders (Confirmed/Fulfilled) + quotations (Draft)
    def order(number,ci,lead,owner,status,days_ago,lines):
        o=SalesOrder(order_number=number,customer_id=customers[ci].id,
                     lead_id=leads[lead].id if lead is not None else None,
                     owner_id=owner.id,status=status,created_at=now-timedelta(days=days_ago))
        o.lines=[OrderLine(product_id=products[pi].id,quantity=q,unit_price=Decimal(pr))
                 for pi,q,pr in lines]
        o.total_amount=sum((l.line_total for l in o.lines),Decimal("0"))
        return o
    db.add_all([
        order("SO-DEMO-1001",0,5,rep,OrderStatus.CONFIRMED,4,
              [(0,2000,"380"),(1,20,"62000"),(2,100,"6500"),(3,15,"30000")]),  # 31,00,000
        order("SO-DEMO-1002",4,None,rep2,OrderStatus.FULFILLED,35,
              [(4,60,"6000"),(5,40,"9000")]),  # 7,20,000
        order("QT-DEMO-2001",0,0,rep,OrderStatus.DRAFT,3,
              [(1,30,"61000"),(0,3000,"375")]),  # quotation 29,55,000
        order("QT-DEMO-2002",1,1,rep,OrderStatus.DRAFT,6,
              [(1,25,"61500"),(2,80,"6400")])])  # quotation 20,49,500
    db.commit(); return True

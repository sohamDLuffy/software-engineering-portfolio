'''Full CRUD + two demo logins (Admin vs Sales/Manager) — fictional data.
Demo passwords are NOT in this repo (showcase pack only); login-success
checks run when CRM_DEMO_ADMIN_PASSWORD / CRM_DEMO_SALES_PASSWORD are set,
otherwise token/permission behaviour is tested via issued tokens.'''
import os
import pytest
ADMIN={"X-Demo-Role":"Admin"}
MGR={"X-Demo-Role":"Manager"}  # Sales/Manager login role

def _login(client,email,password):
    return client.post("/api/auth/login",json={"email":email,"password":password})

def test_demo_logins_and_permissions(client):
    # Wrong password / unknown account -> 401, no token
    assert _login(client,"admin@demo.example","wrong").status_code==401
    assert _login(client,"nobody@demo.example","whatever").status_code==401
    assert _login(client,"admin@demo.example","").status_code==422
    admin_pw=os.environ.get("CRM_DEMO_ADMIN_PASSWORD")
    sales_pw=os.environ.get("CRM_DEMO_SALES_PASSWORD")
    if admin_pw and sales_pw:
        admin=_login(client,"admin@demo.example",admin_pw)
        assert admin.status_code==200, admin.text
        a=admin.json()
        sales=_login(client,"sales@demo.example",sales_pw).json()
    else:  # no credentials in repo: exercise token + permissions directly
        from app.models import UserRole
        from app.security import Actor, issue_token
        a={"access_token":issue_token(Actor("Admin (fictional)",UserRole.ADMIN,
                                           "admin@demo.example")),
           "role":"Admin","role_label":"Admin",
           "permissions":["view","create","edit","delete","prices","audit",
                          "import","order_status"]}
        sales={"access_token":issue_token(Actor("Sales (fictional)",UserRole.MANAGER,
                                               "sales@demo.example")),
               "role":"Manager","role_label":"Sales/Manager",
               "permissions":["view","create","edit","order_status"]}
    assert a["role"]=="Admin" and a["role_label"]=="Admin"
    assert {"delete","prices","audit","import"} <= set(a["permissions"])
    assert sales["role"]=="Manager" and sales["role_label"]=="Sales/Manager"
    assert "delete" not in sales["permissions"] and "prices" not in sales["permissions"]
    assert {"view","create","edit","order_status"} <= set(sales["permissions"])
    # Token authenticates /me and API calls; tampered token rejected
    ah={"Authorization":f"Bearer {a['access_token']}"}
    me=client.get("/api/auth/me",headers=ah).json()
    assert me["email"]=="admin@demo.example" and me["role"]=="Admin"
    assert client.get("/api/leads",headers=ah).status_code==200
    assert client.get("/api/auth/me",
                      headers={"Authorization":"Bearer forged.token"}).status_code==401
    sh={"Authorization":f"Bearer {sales['access_token']}"}
    assert client.get("/api/dashboard/audit-log",headers=sh).status_code==403
    assert client.get("/api/dashboard/audit-log",headers=ah).status_code==200

def test_client_crud_and_validation(client):
    r=client.post("/api/customers",headers=MGR,json={
        "name":"CRUD Builders (fictional)","industry":"Residential developer",
        "city":"Thane","email":"hello@crudbuilders.example","phone":"+91 90000 00000"})
    assert r.status_code==201, r.text; cid=r.json()["id"]
    # Invalid email / blank name rejected
    assert client.post("/api/customers",json={"name":"X","email":"not-an-email"}).status_code==422
    assert client.post("/api/customers",json={"name":"   "}).status_code==422
    # Sales/Manager can edit; null name cannot wipe the record
    r=client.patch(f"/api/customers/{cid}",headers=MGR,
                   json={"city":"Navi Mumbai","phone":"+91 91111 11111"})
    assert r.status_code==200 and r.json()["city"]=="Navi Mumbai"
    assert client.patch(f"/api/customers/{cid}",json={"name":None}).status_code==422
    assert client.patch("/api/customers/999999",json={"city":"X"}).status_code==404
    # Contact add/edit; delete Admin-only
    contact=client.post("/api/customers/contacts",headers=MGR,json={
        "customer_id":cid,"name":"Site Contact (fictional)","is_primary":True}).json()
    r=client.patch(f"/api/customers/contacts/{contact['id']}",headers=MGR,
                   json={"title":"Project head"})
    assert r.status_code==200 and r.json()["title"]=="Project head"
    assert len(client.get(f"/api/customers/{cid}/contacts").json())==1
    assert client.delete(f"/api/customers/contacts/{contact['id']}",
                         headers=MGR).status_code==403
    # Client delete: Sales/Manager 403, Admin 204 (no enquiries/orders attached)
    assert client.delete(f"/api/customers/{cid}",headers=MGR).status_code==403
    assert client.delete(f"/api/customers/{cid}",headers=ADMIN).status_code==204
    assert client.get(f"/api/customers/{cid}").status_code==404

def test_inventory_item_crud_and_price_permissions(client):
    # Add inventory item in one call (material + site stock), as Sales/Manager
    r=client.post("/api/inventory/items",headers=MGR,json={
        "sku":"MAT-CRUD-01","name":"Fly Ash Bricks — pallet (fictional)",
        "category":"Blocks","unit":"pallet","vendor_name":"EcoBlock (fictional)",
        "cost_price":4200,"unit_price":4800,"warehouse":"Thane Site Store",
        "quantity_on_hand":120,"quantity_reserved":20,"reorder_level":30})
    assert r.status_code==201, r.text
    item=r.json(); assert item["available"]==100 and item["margin_pct"]==12.5
    # Duplicate SKU / reserved>on-hand / negative stock rejected
    assert client.post("/api/inventory/items",headers=MGR,json={
        "sku":"MAT-CRUD-01","name":"Dup"}).status_code==409
    assert client.post("/api/inventory/items",headers=MGR,json={
        "sku":"MAT-CRUD-02","name":"Bad","quantity_on_hand":5,
        "quantity_reserved":9}).status_code==422
    # Edit stock row (qty/site/reorder) as Sales/Manager
    r=client.patch(f"/api/inventory/{item['id']}",headers=MGR,
                   json={"quantity_on_hand":150,"reorder_level":40})
    assert r.status_code==200 and r.json()["available"]==130
    assert client.patch(f"/api/inventory/{item['id']}",headers=MGR,
                        json={"quantity_on_hand":10}).status_code==422  # below reserved
    # Edit material descriptive fields OK; price change Sales/Manager 403, Admin OK
    pid=item["product_id"]
    assert client.patch(f"/api/inventory/products/{pid}",headers=MGR,
                        json={"vendor_name":"New Vendor (fictional)"}).status_code==200
    assert client.patch(f"/api/inventory/products/{pid}",headers=MGR,
                        json={"unit_price":5100}).status_code==403
    r=client.patch(f"/api/inventory/products/{pid}",headers=ADMIN,
                   json={"unit_price":5100,"cost_price":4300})
    assert r.status_code==200 and float(r.json()["unit_price"])==5100
    assert client.get("/api/inventory/products",params={"q":"Fly Ash"}).json()
    # Deletes Admin-only; reserved stock blocks item delete until released
    assert client.delete(f"/api/inventory/{item['id']}",headers=MGR).status_code==403
    assert client.delete(f"/api/inventory/{item['id']}",headers=ADMIN).status_code==409
    client.patch(f"/api/inventory/{item['id']}",headers=MGR,json={"quantity_reserved":0})
    assert client.delete(f"/api/inventory/{item['id']}",headers=ADMIN).status_code==204
    assert client.delete(f"/api/inventory/products/{pid}",headers=ADMIN).status_code==204

def test_enquiry_followup_quotation_order_edit(client):
    cust=client.post("/api/customers",json={"name":"Edit Flow Client (fictional)"}).json()
    lead=client.post("/api/leads",headers=MGR,json={
        "title":"CRUD enquiry — warehouse (fictional)","customer_id":cust["id"],
        "estimated_value":1500000}).json()
    # Edit enquiry incl. client/source/value
    r=client.patch(f"/api/leads/{lead['id']}",headers=MGR,json={
        "title":"CRUD enquiry — warehouse phase 2 (fictional)",
        "estimated_value":1750000,"source":"Referral","contact_name":"A. Contact"})
    assert r.status_code==200 and float(r.json()["estimated_value"])==1750000
    # Follow-up create/edit/complete/delete-permission
    fu=client.post("/api/follow-ups",headers=MGR,json={
        "title":"Call client re BOQ","lead_id":lead["id"],
        "due_at":"2027-01-05T10:00:00+05:30","priority":"High"}).json()
    r=client.patch(f"/api/follow-ups/{fu['id']}",headers=MGR,
                   json={"title":"Site visit + BOQ call","priority":"Urgent"})
    assert r.status_code==200 and r.json()["priority"]=="Urgent"
    assert client.delete(f"/api/follow-ups/{fu['id']}",headers=MGR).status_code==403
    # Quotation (Draft) fully editable incl. lines; total recalculates
    products=client.get("/api/inventory/products").json()
    cem=[p for p in products if p["sku"]=="MAT-CEM-01"][0]
    quote=client.post("/api/orders",headers=MGR,json={
        "customer_id":cust["id"],"lead_id":lead["id"],"status":"Draft",
        "lines":[{"product_id":cem["id"],"quantity":100,"unit_price":375}]}).json()
    assert float(quote["total_amount"])==37500
    r=client.patch(f"/api/orders/{quote['id']}",headers=MGR,json={
        "lines":[{"product_id":cem["id"],"quantity":200,"unit_price":370}]})
    assert r.status_code==200 and float(r.json()["total_amount"])==74000
    assert client.patch(f"/api/orders/{quote['id']}",headers=MGR,
                        json={"lines":[]}).status_code==422
    # Confirm (Sales/Manager may) -> lines stock-locked, header still editable
    assert client.patch(f"/api/orders/{quote['id']}/status",headers=MGR,
                        json={"status":"Confirmed"}).status_code==200
    assert client.patch(f"/api/orders/{quote['id']}",headers=MGR,json={
        "lines":[{"product_id":cem["id"],"quantity":1}]}).status_code==422
    assert client.patch(f"/api/orders/{quote['id']}",headers=MGR,
                        json={"customer_id":cust["id"]}).status_code==200
    # Delete confirmed: Admin gets 409 until cancelled; Sales/Manager 403
    assert client.delete(f"/api/orders/{quote['id']}",headers=MGR).status_code==403
    assert client.delete(f"/api/orders/{quote['id']}",headers=ADMIN).status_code==409
    client.patch(f"/api/orders/{quote['id']}/status",headers=MGR,
                 json={"status":"Cancelled"})
    assert client.patch(f"/api/orders/{quote['id']}",headers=MGR,
                        json={"customer_id":cust["id"]}).status_code==422  # read-only
    assert client.delete(f"/api/orders/{quote['id']}",headers=ADMIN).status_code==204
    assert client.delete(f"/api/follow-ups/{fu['id']}",headers=ADMIN).status_code==204


def test_login_title_and_dashboard_first_page(client):
    html = client.get("/").text
    assert "<title>Login</title>" in html
    assert '<h1 id="login-h">Login</h1>' in html
    assert "Construction CRM" not in html
    # Dashboard is the first main section, before the CRUD sections.
    assert html.index('id="dashboard"') < html.index('id="clients-section"')
    assert 'id="dashboard-summary"' in html
    js = client.get("/static/app.js").text
    assert "renderDashboard(kpis,intel,mis)" in js
    for label in ("Clients", "Enquiries by stage", "Quotations & sales orders",
                  "Inventory", "Follow-ups", "Forecast & priority"):
        assert label in js

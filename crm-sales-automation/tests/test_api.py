'''End-to-end API tests against fictional seed (SQLite temp DB).'''
def test_health_and_dashboard(client):
    assert client.get("/health").json()=={"status":"ok"}
    k=client.get("/api/dashboard/kpis").json()
    assert k["total_leads"]==8 and k["won"]==1 and k["conversion_rate_pct"]==50.0
    assert k["overdue_follow_ups"]==2 and k["low_stock_items"]==1
    funnel=client.get("/api/dashboard/funnel").json()
    assert [f["stage"] for f in funnel][0]=="New"
    assert sum(f["leads"] for f in funnel)==8
def test_leads_search_filter_pagination(client):
    d=client.get("/api/leads",params={"stage":"Proposal","page_size":1}).json()
    assert d["total"]==2 and len(d["items"])==1 and d["pages"]==2
    d=client.get("/api/leads",params={"q":"Tower"}).json()
    assert d["total"]==1
def test_lead_transition_validation(client):
    lead=client.post("/api/leads",json={"title":"Test lead (fictional)"}).json()
    bad=client.post(f"/api/leads/{lead['id']}/transition",json={"to_stage":"Won"})
    assert bad.status_code==422
    ok=client.post(f"/api/leads/{lead['id']}/transition",json={"to_stage":"Contacted"})
    assert ok.status_code==200 and ok.json()["probability"]==25
def test_delete_is_admin_only(client):
    lead=client.post("/api/leads",json={"title":"Delete me (fictional)"}).json()
    assert client.delete(f"/api/leads/{lead['id']}").status_code==403  # SalesRep
    assert client.delete(f"/api/leads/{lead['id']}",
                         headers={"X-Demo-Role":"Manager"}).status_code==403  # Sales/Manager
    r=client.delete(f"/api/leads/{lead['id']}",headers={"X-Demo-Role":"Admin"})
    assert r.status_code==204
def test_csv_export_and_import(client):
    csv_text=client.get("/api/leads/export.csv").text
    assert csv_text.startswith("id,title,")
    r=client.post("/api/leads/import",
                  content="title,source,estimated_value\nImported lead (fictional),Web,50000\n",
                  headers={"X-Demo-Role":"Admin","Content-Type":"text/csv"})
    assert r.json()=={"imported":1,"errors":[]}
def test_overdue_and_low_stock_endpoints(client):
    f=client.get("/api/follow-ups",params={"overdue_only":True}).json()
    assert f["total"]==2 and all(x["is_overdue"] for x in f["items"])
    inv=client.get("/api/inventory",params={"low_stock_only":True}).json()
    assert len(inv["items"])==1 and inv["items"][0]["sku"]=="MAT-STL-02"
def test_order_reserves_stock_and_rejects_oversell(client):
    inv=client.get("/api/inventory").json()["items"]
    scanner=[i for i in inv if i["sku"]=="MAT-STL-02" and i["warehouse"]=="Thane Site Store"][0]
    too_many=client.post("/api/orders",json={"customer_id":1,"lines":[
        {"product_id":scanner["product_id"],"quantity":999}]})
    assert too_many.status_code==422
    ok=client.post("/api/orders",json={"customer_id":1,"lines":[
        {"product_id":scanner["product_id"],"quantity":2}]})
    assert ok.status_code==201 and float(ok.json()["total_amount"])==124000.0

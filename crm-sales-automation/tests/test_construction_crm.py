'''Construction conversion: clients, enquiries, material/site stock,
quotations vs sales orders, margins and ageing MIS.'''
def test_clients_module(client):
    d=client.get("/api/customers",params={"page_size":100}).json()
    assert d["total"]>=5
    names=[c["name"] for c in d["items"]]
    assert any("Shree Ganesh Developers" in n for n in names)
    assert all("fictional" in n for n in names)

def test_inventory_sales_mis(client):
    m=client.get("/api/dashboard/inventory-sales").json()
    sites={s["site"] for s in m["by_site"]}
    assert sites=={"Thane Site Store","Bhiwandi Yard","Navi Mumbai Depot"}
    assert m["totals"]["low_stock_rows"]==1
    assert m["low_stock"][0]["sku"]=="MAT-STL-02"
    assert m["low_stock"][0]["site"]=="Thane Site Store"
    # margins: cement (380-340)/380 = 10.5%
    cement=[r for r in m["materials"] if r["sku"]=="MAT-CEM-01"][0]
    assert cement["margin_pct"]==10.5 and cement["vendor"]
    # ageing buckets cover old stock
    buckets={a["bucket"] for a in m["ageing"]}
    assert "90d+" in buckets and "0-30d" in buckets
    # quotations are Draft, sales orders Confirmed/Fulfilled
    assert {"QT-DEMO-2001","QT-DEMO-2002"} <= {q["order_number"] for q in m["quotations"]}
    assert {"SO-DEMO-1001","SO-DEMO-1002"} <= {o["order_number"] for o in m["sales_orders"]}
    assert m["totals"]["quotation_value"]>=5004500.0
    assert all(o["margin_pct"] is not None for o in m["sales_orders"])
    assert len(m["vendors"])>=5

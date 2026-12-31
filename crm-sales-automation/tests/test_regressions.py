'''Regression tests for bugs found in audit (stock lifecycle, FK orphans,
CSV round-trip/poison values, timezone overdue, null PATCH, auth matrix,
KPI SQL vs Python recomputation). Uses the shared seeded client; every
assertion is either on entities created here or recomputed dynamically,
so test order/mutations from earlier files do not matter.'''
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.models import FollowUpStatus as FS
from app.models import LeadStage as S
from app.services.csv_io import export_leads_csv, parse_leads_csv
from app.services.followups import escalation_level, is_overdue
from app.services.pipeline import can_transition

MGR = {"X-Demo-Role": "Manager"}
ADMIN = {"X-Demo-Role": "Admin"}
REP = {"X-Demo-Role": "SalesRep"}


def _product_with_stock(client, sku, on_hand, reorder=0):
    p = client.post("/api/inventory/products",
                    json={"sku": sku, "name": sku, "unit_price": "10"}, headers=MGR)
    assert p.status_code == 201, p.text
    pid = p.json()["id"]
    inv = client.post("/api/inventory",
                      json={"product_id": pid, "quantity_on_hand": on_hand,
                            "reorder_level": reorder}, headers=MGR)
    assert inv.status_code == 201, inv.text
    return pid, inv.json()["id"]


def _stock(client, sku):
    items = client.get("/api/inventory", params={"page_size": 100}).json()["items"]
    return [i for i in items if i["sku"] == sku][0]


# ---------------------------------------------------------------- pipeline
def test_pipeline_transition_matrix_exhaustive():
    expected = {
        S.NEW: {S.CONTACTED, S.LOST},
        S.CONTACTED: {S.NEW, S.QUALIFIED, S.LOST},
        S.QUALIFIED: {S.CONTACTED, S.PROPOSAL, S.LOST},
        S.PROPOSAL: {S.QUALIFIED, S.NEGOTIATION, S.LOST},
        S.NEGOTIATION: {S.PROPOSAL, S.WON, S.LOST},
        S.WON: set(), S.LOST: set(),
    }
    for frm in S:
        for to in S:
            assert can_transition(frm, to) == (to in expected[frm]), (frm, to)


def test_escalation_boundaries():
    now = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
    assert not is_overdue(now, FS.PENDING, now)               # due exactly now
    assert escalation_level(now, FS.PENDING, now) == "due_soon"
    assert escalation_level(now + timedelta(hours=24), FS.PENDING, now) == "due_soon"
    assert escalation_level(now + timedelta(hours=24, seconds=1), FS.PENDING, now) == "none"
    assert escalation_level(now - timedelta(days=3), FS.PENDING, now) == "overdue"
    assert escalation_level(now - timedelta(days=3, seconds=1), FS.PENDING, now) == "escalated"
    assert escalation_level(now - timedelta(days=7), FS.PENDING, now) == "escalated"
    assert escalation_level(now - timedelta(days=7, seconds=1), FS.PENDING, now) == "critical"
    assert escalation_level(now - timedelta(days=30), FS.CANCELLED, now) == "none"


# --------------------------------------------------------------------- CSV
def test_csv_rejects_non_finite_and_bad_stage():
    rows, errors = parse_leads_csv(
        "title,estimated_value,stage\n"
        "NaN lead,NaN,New\nInf lead,Infinity,New\nNeg,-5,New\n"
        "Bad stage,10,Sideways\nLost no reason,10,Lost\n")
    assert rows == [] and len(errors) == 5


def test_csv_case_insensitive_and_stage_probability_default():
    rows, errors = parse_leads_csv(
        "title,source,stage\nLower,web,won\nWalk,walkin,Qualified\n")
    assert errors == []
    assert rows[0]["stage"] is S.WON and rows[0]["probability"] == 100
    assert rows[1]["probability"] == 45  # Qualified default, not flat 10


def test_csv_export_import_roundtrip_unit():
    class L: pass
    lead = L()
    lead.id = 7; lead.title = "Round, trip"; lead.contact_name = "C"
    lead.email = "e@example.com"; lead.phone = "123"
    from app.models import LeadSource
    lead.source = LeadSource.REFERRAL; lead.stage = S.LOST
    lead.estimated_value = Decimal("42000.50"); lead.probability = 0
    lead.owner_id = 3; lead.customer_id = 2
    lead.lost_reason = "Budget deferred"; lead.created_at = "2026-01-01"
    rows, errors = parse_leads_csv(export_leads_csv([lead]))
    assert errors == [] and len(rows) == 1
    r = rows[0]
    assert (r["title"], r["stage"], r["lost_reason"]) == ("Round, trip", S.LOST, "Budget deferred")
    assert r["estimated_value"] == Decimal("42000.50")
    assert r["customer_id"] == 2 and r["owner_id"] == 3


def test_csv_import_api_guards(client):
    assert client.post("/api/leads/import", content=b"title\n\xff\xfe\n",
                       headers=ADMIN).status_code == 422
    assert client.post("/api/leads/import", content="title\nX\n",
                       headers=MGR).status_code == 403  # import is Admin-only
    r = client.post("/api/leads/import", headers=ADMIN, content=(
        "title,stage,customer_id\nGhost customer,New,999999\n"
        "Regression imported won,Won,\n"))
    body = r.json()
    assert body["imported"] == 1 and len(body["errors"]) == 1
    won = client.get("/api/leads", params={"q": "Regression imported won"}).json()
    assert won["items"][0]["stage"] == "Won"  # stage survives import now


def test_csv_full_export_reimport_preserves_stages(client):
    before = Counter(l["stage"] for l in
                     client.get("/api/leads", params={"page_size": 100}).json()["items"])
    exported = client.get("/api/leads/export.csv").text
    r = client.post("/api/leads/import", content=exported, headers=ADMIN).json()
    assert r["errors"] == [] and r["imported"] == sum(before.values())
    after = Counter(l["stage"] for l in
                    client.get("/api/leads", params={"page_size": 100}).json()["items"])
    for stage, n in before.items():
        assert after[stage] == 2 * n, stage


# ------------------------------------------------------------------- stock
def test_stock_lifecycle_reserve_cancel_fulfil(client):
    pid, _ = _product_with_stock(client, "SKU-REG-LIFE", on_hand=10, reorder=2)
    o1 = client.post("/api/orders", json={"customer_id": 1, "lines": [
        {"product_id": pid, "quantity": 6}]}).json()
    s = _stock(client, "SKU-REG-LIFE")
    assert (s["quantity_on_hand"], s["quantity_reserved"], s["available"]) == (10, 6, 4)
    # Oversell, including duplicate lines aggregated (2+3 > 4 available)
    assert client.post("/api/orders", json={"customer_id": 1, "lines": [
        {"product_id": pid, "quantity": 5}]}).status_code == 422
    assert client.post("/api/orders", json={"customer_id": 1, "lines": [
        {"product_id": pid, "quantity": 2},
        {"product_id": pid, "quantity": 3}]}).status_code == 422
    assert _stock(client, "SKU-REG-LIFE")["quantity_reserved"] == 6  # unchanged
    o2 = client.post("/api/orders", json={"customer_id": 1, "lines": [
        {"product_id": pid, "quantity": 4}]}).json()  # exactly available
    assert _stock(client, "SKU-REG-LIFE")["available"] == 0
    # Cancel releases the reservation
    r = client.patch(f"/api/orders/{o2['id']}/status",
                     json={"status": "Cancelled"}, headers=MGR)
    assert r.status_code == 200
    s = _stock(client, "SKU-REG-LIFE")
    assert (s["quantity_reserved"], s["available"]) == (6, 4)
    # Fulfil ships: on_hand and reserved drop, available unchanged
    r = client.patch(f"/api/orders/{o1['id']}/status",
                     json={"status": "Fulfilled"}, headers=MGR)
    assert r.status_code == 200
    s = _stock(client, "SKU-REG-LIFE")
    assert (s["quantity_on_hand"], s["quantity_reserved"], s["available"]) == (4, 0, 4)
    # Terminal orders cannot move again
    for target in ("Cancelled", "Confirmed", "Draft", "Fulfilled"):
        assert client.patch(f"/api/orders/{o1['id']}/status",
                            json={"status": target}, headers=MGR).status_code == 422


def test_draft_order_reserves_only_on_confirm(client):
    pid, _ = _product_with_stock(client, "SKU-REG-DRAFT", on_hand=5)
    draft = client.post("/api/orders", json={
        "customer_id": 1, "status": "Draft",
        "lines": [{"product_id": pid, "quantity": 3}]}).json()
    assert _stock(client, "SKU-REG-DRAFT")["quantity_reserved"] == 0
    assert client.post("/api/orders", json={
        "customer_id": 1, "status": "Fulfilled",
        "lines": [{"product_id": pid, "quantity": 1}]}).status_code == 422
    ok = client.patch(f"/api/orders/{draft['id']}/status",
                      json={"status": "Confirmed"}, headers=MGR)
    assert ok.status_code == 200
    assert _stock(client, "SKU-REG-DRAFT")["quantity_reserved"] == 3
    # Confirmed -> Draft would strand the reservation: rejected
    assert client.patch(f"/api/orders/{draft['id']}/status",
                        json={"status": "Draft"}, headers=MGR).status_code == 422
    # Same-status is an idempotent no-op (no double reservation)
    assert client.patch(f"/api/orders/{draft['id']}/status",
                        json={"status": "Confirmed"}, headers=MGR).status_code == 200
    assert _stock(client, "SKU-REG-DRAFT")["quantity_reserved"] == 3


def test_order_without_inventory_record_cannot_oversell(client):
    p = client.post("/api/inventory/products", headers=MGR, json={
        "sku": "SKU-REG-NOSTOCK", "name": "No stock row", "unit_price": "10"}).json()
    r = client.post("/api/orders", json={"customer_id": 1, "lines": [
        {"product_id": p["id"], "quantity": 1}]})
    assert r.status_code == 422


def test_inventory_guards(client):
    pid, item_id = _product_with_stock(client, "SKU-REG-GUARD", on_hand=3)
    # reserved > on_hand => available would go negative
    p2 = client.post("/api/inventory/products", headers=MGR, json={
        "sku": "SKU-REG-GUARD2", "name": "g2", "unit_price": "1"}).json()
    assert client.post("/api/inventory", headers=MGR, json={
        "product_id": p2["id"], "quantity_on_hand": 2,
        "quantity_reserved": 5}).status_code == 422
    # duplicate product+warehouse is a 409, not a 500
    assert client.post("/api/inventory", headers=MGR, json={
        "product_id": pid, "quantity_on_hand": 1}).status_code == 409
    # adjust below zero / below reserved
    assert client.post(f"/api/inventory/{item_id}/adjust",
                       json={"delta": -4}, headers=MGR).status_code == 422
    assert client.post(f"/api/inventory/{item_id}/adjust",
                       json={"delta": 2}, headers=MGR).status_code == 200
    assert _stock(client, "SKU-REG-GUARD")["quantity_on_hand"] == 5


# -------------------------------------------------------------- FK / deletes
def test_orphan_references_rejected(client):
    assert client.post("/api/leads", json={
        "title": "orphan", "customer_id": 999999}).status_code == 404
    assert client.post("/api/leads", json={
        "title": "orphan", "owner_id": 999999}).status_code == 404
    assert client.post("/api/customers", json={
        "name": "orphan", "owner_id": 999999}).status_code == 404
    assert client.post("/api/follow-ups", json={
        "title": "orphan", "lead_id": 999999,
        "due_at": "2999-01-01T00:00:00Z"}).status_code == 404
    assert client.post("/api/orders", json={
        "customer_id": 1, "lead_id": 999999,
        "lines": [{"product_id": 1, "quantity": 1}]}).status_code == 404


def test_delete_conflicts_are_409_not_500(client):
    cust = client.post("/api/customers", json={"name": "Regression Cust"}).json()
    lead = client.post("/api/leads", json={
        "title": "Regression cust lead", "customer_id": cust["id"]}).json()
    assert client.delete(f"/api/customers/{cust['id']}",
                         headers=ADMIN).status_code == 409
    pid, _ = _product_with_stock(client, "SKU-REG-DEL", on_hand=5)
    order = client.post("/api/orders", json={
        "customer_id": cust["id"], "lead_id": lead["id"],
        "lines": [{"product_id": pid, "quantity": 1}]})
    assert order.status_code == 201
    assert client.delete(f"/api/leads/{lead['id']}", headers=ADMIN).status_code == 409
    assert client.get(f"/api/customers/{cust['id']}").status_code == 200


def test_lead_patch_null_empty_and_terminal_probability(client):
    lead = client.post("/api/leads", json={"title": "Patch regression"}).json()
    for payload in ({"title": None}, {"title": ""}, {"title": "   "},
                    {"estimated_value": None}, {"probability": None}):
        assert client.patch(f"/api/leads/{lead['id']}",
                            json=payload).status_code == 422, payload
    assert client.get(f"/api/leads/{lead['id']}").json()["title"] == "Patch regression"
    client.post(f"/api/leads/{lead['id']}/transition",
                json={"to_stage": "Lost", "lost_reason": "no budget"})
    assert client.patch(f"/api/leads/{lead['id']}",
                        json={"probability": 99}).status_code == 422
    assert client.get(f"/api/leads/{lead['id']}").json()["probability"] == 0


# --------------------------------------------------------------- follow-ups
def test_followup_timezone_overdue_and_idempotent_complete(client):
    ist = timezone(timedelta(hours=5, minutes=30))
    due_ist = (datetime.now(timezone.utc) - timedelta(hours=1)).astimezone(ist)
    fu = client.post("/api/follow-ups", json={
        "title": "TZ regression", "due_at": due_ist.isoformat()})
    assert fu.status_code == 201, fu.text
    body = fu.json()
    assert body["is_overdue"] is True and body["escalation"] == "overdue"
    overdue = client.get("/api/follow-ups",
                         params={"overdue_only": True, "page_size": 100}).json()
    assert body["id"] in [x["id"] for x in overdue["items"]]
    done1 = client.post(f"/api/follow-ups/{body['id']}/complete").json()
    done2 = client.post(f"/api/follow-ups/{body['id']}/complete").json()
    assert done1["completed_at"] == done2["completed_at"]  # not overwritten


# -------------------------------------------------------------------- auth
def test_auth_role_matrix(client):
    lead = client.post("/api/leads", json={"title": "Auth regression"}).json()
    cust = client.post("/api/customers", json={"name": "Auth Cust"}).json()
    pid, item_id = _product_with_stock(client, "SKU-REG-AUTH", on_hand=5)
    order = client.post("/api/orders", json={"customer_id": 1, "lines": [
        {"product_id": pid, "quantity": 1}]}).json()
    # SalesRep: read/create allowed, privileged actions forbidden
    assert client.get("/api/leads", headers=REP).status_code == 200
    for resp in (
        client.delete(f"/api/leads/{lead['id']}", headers=REP),
        client.delete(f"/api/customers/{cust['id']}", headers=REP),
        client.post("/api/leads/import", content="title\nX\n", headers=REP),
        client.post("/api/inventory/products", headers=REP,
                    json={"sku": "SKU-REG-AUTH2", "name": "x"}),
        client.post("/api/inventory", headers=REP, json={"product_id": pid}),
        client.post(f"/api/inventory/{item_id}/adjust",
                    json={"delta": 1}, headers=REP),
        client.patch(f"/api/orders/{order['id']}/status",
                     json={"status": "Cancelled"}, headers=REP),
        client.get("/api/dashboard/audit-log", headers=REP),
    ):
        assert resp.status_code == 403, resp.text
    # Sales/Manager: operational work yes; audit/deletes/import are Admin-only
    assert client.get("/api/dashboard/audit-log", headers=MGR).status_code == 403
    assert client.get("/api/dashboard/audit-log", headers=ADMIN).status_code == 200
    assert client.get("/api/auth/me", headers={"X-Demo-Role": "manager"}).json()["role"] == "Manager"
    assert client.get("/api/auth/me", headers={"X-Demo-Role": "SuperUser"}).status_code == 400
    assert client.delete(f"/api/leads/{lead['id']}", headers=ADMIN).status_code == 204
    assert client.delete(f"/api/customers/{cust['id']}", headers=MGR).status_code == 403
    assert client.delete(f"/api/customers/{cust['id']}", headers=ADMIN).status_code == 204
    assert client.patch(f"/api/orders/{order['id']}/status",
                        json={"status": "Cancelled"}, headers=MGR).status_code == 200


# ------------------------------------------------------- KPI vs recomputation
def test_kpi_sql_matches_python_recomputation(client):
    leads = client.get("/api/leads", params={"page_size": 100}).json()
    assert leads["total"] <= 100
    items = leads["items"]
    won = [l for l in items if l["stage"] == "Won"]
    lost = [l for l in items if l["stage"] == "Lost"]
    open_leads = [l for l in items if l["stage"] not in ("Won", "Lost")]
    overdue = client.get("/api/follow-ups",
                         params={"overdue_only": True, "page_size": 100}).json()["total"]
    low = len(client.get("/api/inventory",
                         params={"low_stock_only": True, "page_size": 100}).json()["items"])
    k = client.get("/api/dashboard/kpis").json()
    assert k["total_leads"] == len(items)
    assert k["won"] == len(won) and k["lost"] == len(lost)
    assert k["open_leads"] == len(open_leads)
    closed = len(won) + len(lost)
    assert k["conversion_rate_pct"] == (round(100 * len(won) / closed, 1) if closed else 0.0)
    assert k["open_pipeline_value"] == round(
        sum(float(l["estimated_value"]) for l in open_leads), 2)
    assert k["won_value"] == round(sum(float(l["estimated_value"]) for l in won), 2)
    assert k["overdue_follow_ups"] == overdue
    assert k["low_stock_items"] == low
    # Funnel recomputation
    funnel = {f["stage"]: f for f in client.get("/api/dashboard/funnel").json()}
    counts = Counter(l["stage"] for l in items)
    for stage, f in funnel.items():
        assert f["leads"] == counts.get(stage, 0), stage
    # Top customers + monthly sales recomputed from orders
    orders = client.get("/api/orders", params={"page_size": 100}).json()["items"]
    revenue = defaultdict(float); monthly = defaultdict(float)
    for o in orders:
        if o["status"] in ("Confirmed", "Fulfilled"):
            revenue[o["customer_id"]] += float(o["total_amount"])
            monthly[o["created_at"][:7]] += float(o["total_amount"])
    for row in client.get("/api/dashboard/top-customers",
                          params={"limit": 50}).json():
        assert row["revenue"] == pytest.approx(revenue.get(row["id"], 0.0))
    got_monthly = {m["month"]: m["revenue"]
                   for m in client.get("/api/dashboard/monthly-sales").json()}
    assert got_monthly.keys() == monthly.keys()
    for month, rev in monthly.items():
        assert got_monthly[month] == pytest.approx(rev)


def test_search_wildcards_are_literal(client):
    client.post("/api/leads", json={"title": "100%_deal regression"})
    hits = client.get("/api/leads", params={"q": "%", "page_size": 100}).json()["items"]
    assert hits and all("%" in h["title"] for h in hits)
    hits = client.get("/api/leads", params={"q": "_deal"}).json()["items"]
    assert [h["title"] for h in hits] == ["100%_deal regression"]


def test_smoke_all_get_endpoints(client):
    for path in ("/health", "/", "/static/app.js", "/static/styles.css",
                 "/api/leads", "/api/customers", "/api/follow-ups",
                 "/api/inventory", "/api/orders", "/api/dashboard/kpis",
                 "/api/dashboard/funnel", "/api/dashboard/top-customers",
                 "/api/dashboard/monthly-sales", "/api/auth/me", "/docs",
                 "/openapi.json"):
        assert client.get(path).status_code == 200, path
    assert client.get("/api/dashboard/audit-log", headers=ADMIN).status_code == 200
    assert client.get("/api/leads/999999").status_code == 404
    assert client.get("/api/customers/999999").status_code == 404

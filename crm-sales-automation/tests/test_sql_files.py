'''database/*.sql must actually execute: schema + seed + all reporting
queries, with KPI results matching a Python recomputation from raw rows,
and CHECK/FK constraints rejecting invalid data.'''
import sqlite3
from pathlib import Path

import pytest

DB_DIR = Path(__file__).resolve().parent.parent / "database"


@pytest.fixture()
def sql_db(tmp_path):
    conn = sqlite3.connect(tmp_path / "crm.db")
    conn.executescript((DB_DIR / "schema.sql").read_text())
    conn.executescript((DB_DIR / "seed.sql").read_text())
    yield conn
    conn.close()


def test_schema_seed_queries_execute(sql_db):
    # All 10 reporting queries run without error against schema+seed.
    sql_db.executescript((DB_DIR / "queries.sql").read_text())
    tables = {r[0] for r in sql_db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "customers", "contacts", "leads", "follow_up_tasks",
            "products", "inventory_items", "sales_orders", "order_lines",
            "audit_logs"} <= tables


def test_sql_kpis_match_python_recomputation(sql_db):
    leads = sql_db.execute(
        "SELECT stage, estimated_value FROM leads").fetchall()
    won = [v for s, v in leads if s == "Won"]
    lost = [v for s, v in leads if s == "Lost"]
    open_value = sum(v for s, v in leads if s not in ("Won", "Lost"))
    overdue = sql_db.execute(
        "SELECT COUNT(*) FROM follow_up_tasks WHERE status='Pending' "
        "AND due_at < CURRENT_TIMESTAMP").fetchone()[0]
    low = sql_db.execute(
        "SELECT COUNT(*) FROM inventory_items WHERE "
        "quantity_on_hand - quantity_reserved <= reorder_level").fetchone()[0]
    # Query 1 from queries.sql, verbatim shape
    row = sql_db.execute("""
        SELECT (SELECT COUNT(*) FROM leads),
               (SELECT COUNT(*) FROM leads WHERE stage='Won'),
               (SELECT COUNT(*) FROM leads WHERE stage='Lost'),
               (SELECT COALESCE(SUM(estimated_value),0) FROM leads
                  WHERE stage NOT IN ('Won','Lost')),
               (SELECT COALESCE(SUM(estimated_value),0) FROM leads
                  WHERE stage='Won'),
               (SELECT COUNT(*) FROM follow_up_tasks
                  WHERE status='Pending' AND due_at < CURRENT_TIMESTAMP),
               (SELECT COUNT(*) FROM inventory_items
                  WHERE quantity_on_hand - quantity_reserved <= reorder_level)
    """).fetchone()
    assert row == (len(leads), len(won), len(lost), open_value,
                   sum(won), overdue, low)
    assert (len(leads), len(won), len(lost), overdue, low) == (8, 1, 1, 2, 1)
    # Seed consistency: Lost lead has a reason, Done follow-up completed_at
    assert sql_db.execute("SELECT lost_reason FROM leads WHERE stage='Lost'"
                          ).fetchone()[0]
    assert sql_db.execute("SELECT completed_at FROM follow_up_tasks "
                          "WHERE status='Done'").fetchone()[0]


def test_sql_constraints_reject_invalid_rows(sql_db):
    bad = [
        # reserved > on_hand: available must never go negative
        "INSERT INTO inventory_items(product_id,warehouse,quantity_on_hand,"
        "quantity_reserved) VALUES(1,'X',1,5)",
        "INSERT INTO leads(title,stage) VALUES('x','Sideways')",
        "INSERT INTO leads(title,probability) VALUES('x',101)",
        "INSERT INTO leads(title,estimated_value) VALUES('x',-1)",
        "INSERT INTO leads(title,customer_id) VALUES('x',999999)",  # FK
        "INSERT INTO products(sku,name,unit_price) VALUES('SKU-POS-01','dup',1)",
        "INSERT INTO order_lines(order_id,product_id,quantity,unit_price) "
        "VALUES(1,1,0,10)",
    ]
    for stmt in bad:
        with pytest.raises(sqlite3.IntegrityError):
            sql_db.execute(stmt)
        sql_db.rollback()

"""Lead scoring, reminders, forecast KPIs, next-best-action (pure + API)."""
from datetime import datetime, timedelta, timezone

from app.models import FollowUpStatus, LeadSource, LeadStage, Priority
from app.services.intelligence import (follow_up_reminders, lead_score,
                                       next_best_action, pipeline_insights)

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)


def lead(**kw):
    base = {"id": 1, "title": "Deal (fictional)", "stage": LeadStage.PROPOSAL,
            "source": LeadSource.WEB, "estimated_value": 280000, "probability": 65,
            "email": "a@example.com", "phone": "123", "owner_id": 1, "customer_id": 1,
            "created_at": NOW - timedelta(days=10), "updated_at": NOW,
            "expected_close_date": NOW + timedelta(days=10)}
    return {**base, **kw}


def task(**kw):
    base = {"id": 1, "title": "Call", "lead_id": 1, "assignee_id": 1,
            "status": FollowUpStatus.PENDING, "priority": Priority.MEDIUM,
            "due_at": NOW + timedelta(days=1)}
    return {**base, **kw}


def test_score_components_sum_and_grade():
    s = lead_score(lead(), NOW)
    assert s["score"] == round(sum(s["components"].values()))
    assert 0 <= s["score"] <= 100 and s["grade"] in ("hot", "warm")
    assert s["reasons"]  # explainable, never a bare number


def test_score_rewards_stage_value_recency():
    hot = lead_score(lead(stage=LeadStage.NEGOTIATION, probability=85,
                          estimated_value=900000), NOW)["score"]
    cold = lead_score(lead(stage=LeadStage.NEW, probability=10, estimated_value=1000,
                           updated_at=NOW - timedelta(days=29),
                           email=None, phone=None, owner_id=None,
                           customer_id=None), NOW)
    assert hot > cold["score"] and cold["grade"] == "cold"
    assert any("Missing email" in r for r in cold["reasons"])


def test_score_terminal_leads_are_not_ranked():
    assert lead_score(lead(stage=LeadStage.WON), NOW)["score"] == 100
    assert lead_score(lead(stage=LeadStage.LOST), NOW)["grade"] == "lost"


def test_score_value_is_log_scaled_not_linear():
    a = lead_score(lead(estimated_value=10000), NOW)["components"]["value"]
    b = lead_score(lead(estimated_value=100000), NOW)["components"]["value"]
    c = lead_score(lead(estimated_value=1000000), NOW)["components"]["value"]
    assert 0 < a < b < c <= 30 and (c - b) < (b - a) + 5  # diminishing returns


def test_reminders_bucket_and_sort_by_priority():
    tasks = [task(id=1, due_at=NOW - timedelta(days=5), priority=Priority.LOW),
             task(id=2, due_at=NOW - timedelta(days=1), priority=Priority.URGENT),
             task(id=3, due_at=NOW + timedelta(hours=3)),
             task(id=4, due_at=NOW + timedelta(days=3)),
             task(id=5, due_at=NOW + timedelta(days=30)),
             task(id=6, due_at=NOW - timedelta(days=9), status=FollowUpStatus.DONE)]
    r = follow_up_reminders(tasks, NOW, horizon_days=7)
    assert r["counts"] == {"overdue": 2, "due_today": 1, "due_soon": 1, "upcoming": 1}
    assert r["action_needed"] == 3
    assert r["overdue"][0]["id"] == 2  # urgent first, not merely oldest
    assert r["overdue"][0]["days_overdue"] == 1


def test_next_best_action_priority_order():
    overdue = next_best_action(lead(), [task(due_at=NOW - timedelta(days=5))], NOW)
    assert overdue["priority"] == "urgent" and "overdue" in overdue["action"].lower()
    stale = next_best_action(lead(updated_at=NOW - timedelta(days=20)), [task()], NOW)
    assert "Re-engage" in stale["action"]
    no_task = next_best_action(lead(), [], NOW)
    assert "Schedule" in no_task["action"]
    fresh_new = next_best_action(lead(stage=LeadStage.NEW, probability=10), [task()], NOW)
    assert "first contact" in fresh_new["action"]
    assert "kickoff" in next_best_action(lead(stage=LeadStage.WON), [], NOW)["action"]


def test_pipeline_insights_forecast_stale_and_conversion():
    leads = [lead(id=1),  # proposal 280k @65% closing in 10d
             lead(id=2, stage=LeadStage.WON, probability=100, estimated_value=100000),
             lead(id=3, stage=LeadStage.LOST, probability=0, estimated_value=50000),
             lead(id=4, stage=LeadStage.NEW, probability=10, estimated_value=200000,
                  updated_at=NOW - timedelta(days=20),
                  expected_close_date=NOW - timedelta(days=2),
                  source=LeadSource.REFERRAL)]
    out = pipeline_insights(leads, [task(lead_id=4, due_at=NOW - timedelta(days=1))], NOW)
    k = out["kpis"]
    assert k["conversion_rate_pct"] == 50.0 and k["open_leads"] == 2
    assert k["stale_leads"] == 1 and out["stale_leads"][0]["id"] == 4
    assert k["at_risk_value"] == 200000
    assert out["forecast"]["weighted_open_pipeline"] == 280000 * .65 + 200000 * .10
    assert out["forecast"]["next_30_days"]["leads"] == 1
    assert out["forecast"]["close_date_passed"]["leads"] == 1
    assert out["priority_queue"][0]["id"] == 1  # higher score first
    assert out["priority_queue"][0]["next_best_action"]["action"]
    web = next(s for s in out["conversion_by_source"] if s["source"] == "Web")
    assert web["conversion_rate_pct"] == 50.0


def test_pipeline_insights_empty_is_safe():
    out = pipeline_insights([], [], NOW)
    assert out["kpis"]["conversion_rate_pct"] is None  # no fake 0% with no data
    assert out["forecast"]["weighted_open_pipeline"] == 0
    assert out["priority_queue"] == []


def test_intelligence_endpoints(client):
    intel = client.get("/api/dashboard/intelligence").json()
    assert intel["kpis"]["total_leads"] >= 8
    assert intel["forecast"]["weighted_open_pipeline"] > 0
    assert intel["reminders"]["counts"]["overdue"] >= 1  # fictional seed
    queue = client.get("/api/leads/priority?limit=3").json()
    assert 1 <= len(queue) <= 3
    assert queue == sorted(queue, key=lambda r: -r["score"])
    first = client.get("/api/leads?page_size=1").json()["items"][0]
    scored = client.get(f"/api/leads/{first['id']}/score").json()
    assert 0 <= scored["score"] <= 100 and scored["next_best_action"]["action"]
    assert client.get("/api/leads/999999/score").status_code == 404
    rem = client.get("/api/follow-ups/reminders").json()
    assert rem["action_needed"] == rem["counts"]["overdue"] + rem["counts"]["due_today"]

"""Proactive sales intelligence: lead scoring, follow-up reminders,
pipeline KPIs/forecast and next-best-action suggestions.

Pure functions take plain dicts (or ORM objects via the *_from_db adapters)
and an explicit ``now`` so every rule is unit-testable without a database
or a wall clock. Scoring is transparent and explainable — each score
returns its component breakdown and human-readable reasons, never a
black-box number. All demo data feeding this is fictional.
"""
import math
from datetime import datetime, timedelta, timezone

from ..models import FollowUpStatus, LeadStage, Priority
from .followups import escalation_level
from .pipeline import OPEN, STAGE_PROBABILITY, is_terminal

# Score weights (sum 100): stage momentum dominates, then deal size,
# then how recently the lead was touched, then contactability.
STAGE_POINTS = {LeadStage.NEW: 6, LeadStage.CONTACTED: 14, LeadStage.QUALIFIED: 24,
                LeadStage.PROPOSAL: 32, LeadStage.NEGOTIATION: 40,
                LeadStage.WON: 40, LeadStage.LOST: 0}
VALUE_POINTS_MAX = 30        # log-scaled so one huge deal can't swamp the score
VALUE_LOG_CEILING = 6.0      # log10(1_000_000) -> full value points at ~10 lakh
RECENCY_POINTS_MAX = 20
CONTACT_POINTS_MAX = 10
STALE_DAYS_DEFAULT = 14
_PRIORITY_RANK = {Priority.URGENT: 0, Priority.HIGH: 1, Priority.MEDIUM: 2, Priority.LOW: 3}


def _aware(dt):
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _get(obj, key, default=None):
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _stage(lead) -> LeadStage:
    s = _get(lead, "stage", LeadStage.NEW)
    return s if isinstance(s, LeadStage) else LeadStage(s)


def _value(lead) -> float:
    try:
        v = float(_get(lead, "estimated_value", 0) or 0)
    except (TypeError, ValueError):
        return 0.0
    return v if math.isfinite(v) and v > 0 else 0.0


def _probability(lead) -> int:
    p = _get(lead, "probability")
    if p is None:
        return STAGE_PROBABILITY[_stage(lead)]
    return max(0, min(100, int(p)))


def _last_touch(lead):
    return _aware(_get(lead, "updated_at") or _get(lead, "created_at"))


def lead_score(lead, now=None) -> dict:
    """0-100 score from stage/status, deal value, recency, contactability.

    Won leads score 100 and Lost 0 by definition (closed, not ranked);
    open leads are graded hot (>=70) / warm (>=45) / cold.
    """
    now = _aware(now or datetime.now(timezone.utc))
    stage = _stage(lead)
    if stage is LeadStage.WON:
        return {"score": 100, "grade": "won", "components": {"stage": 40, "value": 30,
                "recency": 20, "contactability": 10}, "reasons": ["Deal already won"]}
    if stage is LeadStage.LOST:
        return {"score": 0, "grade": "lost",
                "components": {"stage": 0, "value": 0, "recency": 0, "contactability": 0},
                "reasons": ["Deal lost — excluded from prioritisation"]}

    reasons = []
    stage_pts = STAGE_POINTS[stage]
    reasons.append(f"{stage.value} stage ({_probability(lead)}% win probability)")

    value = _value(lead)
    value_pts = round(VALUE_POINTS_MAX * min(1.0, math.log10(value + 1) / VALUE_LOG_CEILING), 1) \
        if value else 0.0
    if value:
        reasons.append(f"Estimated value {value:,.0f}")

    touched = _last_touch(lead)
    if touched is None:
        recency_pts, age_days = RECENCY_POINTS_MAX / 2, None
        reasons.append("No activity timestamp — recency assumed neutral")
    else:
        age_days = max(0.0, (now - touched).total_seconds() / 86400)
        # Full points when fresh, linearly to zero at 30 days untouched.
        recency_pts = round(RECENCY_POINTS_MAX * max(0.0, 1 - age_days / 30), 1)
        reasons.append("Touched today" if age_days < 1 else
                       f"Last touched {int(age_days)}d ago")

    contact_pts = sum(2.5 for f in ("email", "phone", "owner_id", "customer_id")
                      if _get(lead, f))
    missing = [f for f in ("email", "phone") if not _get(lead, f)]
    if missing:
        reasons.append("Missing " + " and ".join(missing) + " — harder to reach")

    components = {"stage": stage_pts, "value": value_pts,
                  "recency": recency_pts, "contactability": contact_pts}
    score = int(round(sum(components.values())))
    grade = "hot" if score >= 70 else "warm" if score >= 45 else "cold"
    return {"score": score, "grade": grade, "components": components,
            "age_days": None if age_days is None else round(age_days, 1),
            "reasons": reasons}


def next_best_action(lead, follow_ups=(), now=None) -> dict:
    """One concrete suggestion, most urgent rule first."""
    now = _aware(now or datetime.now(timezone.utc))
    stage = _stage(lead)
    if stage is LeadStage.WON:
        return {"action": "Schedule kickoff / onboarding", "priority": "low",
                "due_in_days": 3, "reason": "Deal won — protect the handover"}
    if stage is LeadStage.LOST:
        return {"action": "Log loss review; set a re-engagement date", "priority": "low",
                "due_in_days": 30, "reason": "Lost deals resurface when budgets reset"}

    pending = [t for t in follow_ups
               if (_get(t, "status") in (FollowUpStatus.PENDING, "Pending"))]
    overdue = sorted((t for t in pending if _aware(_get(t, "due_at")) < now),
                     key=lambda t: _aware(_get(t, "due_at")))
    if overdue:
        t = overdue[0]
        days = (now - _aware(_get(t, "due_at"))).days
        return {"action": f"Do overdue follow-up now: {_get(t, 'title')}",
                "priority": "urgent" if days > 3 else "high", "due_in_days": 0,
                "reason": f"Follow-up is {days}d overdue "
                          f"({escalation_level(_get(t, 'due_at'), FollowUpStatus.PENDING, now)})"}

    close = _aware(_get(lead, "expected_close_date"))
    if close and close < now:
        return {"action": "Confirm a realistic close date with the customer",
                "priority": "high", "due_in_days": 1,
                "reason": "Expected close date has passed with the deal still open"}

    touched = _last_touch(lead)
    age = (now - touched).days if touched else None
    if age is not None and age >= STALE_DAYS_DEFAULT:
        return {"action": "Re-engage: short check-in with a useful update",
                "priority": "high", "due_in_days": 1,
                "reason": f"No activity for {age} days (stale at {STALE_DAYS_DEFAULT}d)"}

    if not pending:
        return {"action": "Schedule the next follow-up before this goes cold",
                "priority": "medium", "due_in_days": 2,
                "reason": "Open lead with no pending follow-up task"}

    stage_actions = {
        LeadStage.NEW: ("Make first contact (call beats email)", "high", 1,
                        "New leads go cold fast — speed to first touch matters"),
        LeadStage.CONTACTED: ("Book a discovery call and qualify budget/timeline",
                              "medium", 3, "Contact made; qualification is the gate"),
        LeadStage.QUALIFIED: ("Send proposal with clear next steps", "medium", 3,
                              "Qualified — momentum is highest right after discovery"),
        LeadStage.PROPOSAL: ("Walk the customer through the proposal live",
                             "high", 2, "Proposals sent cold stall; present it instead"),
        LeadStage.NEGOTIATION: ("Agree the closing plan: terms, sign-off, date",
                                "high", 2, "In negotiation — pin down who signs and when"),
    }
    action, priority, due, reason = stage_actions[stage]
    return {"action": action, "priority": priority, "due_in_days": due, "reason": reason}


def follow_up_reminders(tasks, now=None, horizon_days: int = 7) -> dict:
    """Bucket pending follow-ups: overdue / due_today / due_soon / upcoming.

    Sorted inside each bucket by priority then due time, so the first row
    is always the thing to do first. Done/cancelled tasks never appear.
    """
    now = _aware(now or datetime.now(timezone.utc))
    horizon = now + timedelta(days=max(0, horizon_days))
    buckets = {"overdue": [], "due_today": [], "due_soon": [], "upcoming": []}
    for t in tasks:
        status = _get(t, "status")
        if status not in (FollowUpStatus.PENDING, "Pending"):
            continue
        due = _aware(_get(t, "due_at"))
        if due is None:
            continue
        priority = _get(t, "priority", Priority.MEDIUM)
        if isinstance(priority, str):
            priority = Priority(priority)
        row = {"id": _get(t, "id"), "title": _get(t, "title"),
               "lead_id": _get(t, "lead_id"), "assignee_id": _get(t, "assignee_id"),
               "due_at": due.isoformat(), "priority": priority.value,
               "escalation": escalation_level(due, FollowUpStatus.PENDING, now),
               "days_overdue": max(0, (now - due).days) if due < now else 0}
        if due < now:
            buckets["overdue"].append(row)
        elif due.date() == now.date():
            buckets["due_today"].append(row)
        elif due <= horizon:
            buckets["due_soon"].append(row)
        else:
            buckets["upcoming"].append(row)
    for rows in buckets.values():
        rows.sort(key=lambda r: (_PRIORITY_RANK[Priority(r["priority"])], r["due_at"]))
    return {"generated_at": now.isoformat(), "horizon_days": horizon_days,
            "counts": {k: len(v) for k, v in buckets.items()},
            "action_needed": len(buckets["overdue"]) + len(buckets["due_today"]),
            **buckets}


def pipeline_insights(leads, follow_ups=(), now=None,
                      stale_days: int = STALE_DAYS_DEFAULT, top_n: int = 5) -> dict:
    """Dashboard KPIs: conversion, weighted revenue forecast, stale/at-risk
    leads, score mix, per-source conversion and the priority queue."""
    now = _aware(now or datetime.now(timezone.utc))
    leads = list(leads)
    by_lead_tasks = {}
    for t in follow_ups:
        by_lead_tasks.setdefault(_get(t, "lead_id"), []).append(t)

    won = [l for l in leads if _stage(l) is LeadStage.WON]
    lost = [l for l in leads if _stage(l) is LeadStage.LOST]
    open_leads = [l for l in leads if _stage(l) in OPEN]
    closed = len(won) + len(lost)

    def weighted(rows):
        return round(sum(_value(l) * _probability(l) / 100 for l in rows), 2)

    forecast = {"weighted_open_pipeline": weighted(open_leads),
                "open_pipeline_value": round(sum(_value(l) for l in open_leads), 2),
                "won_value": round(sum(_value(l) for l in won), 2)}
    for label, days in (("next_30_days", 30), ("next_90_days", 90)):
        due = [l for l in open_leads
               if (c := _aware(_get(l, "expected_close_date"))) is not None
               and now <= c <= now + timedelta(days=days)]
        forecast[label] = {"leads": len(due), "weighted_value": weighted(due),
                           "gross_value": round(sum(_value(l) for l in due), 2)}
    overdue_close = [l for l in open_leads
                     if (c := _aware(_get(l, "expected_close_date"))) is not None and c < now]
    forecast["close_date_passed"] = {"leads": len(overdue_close),
                                     "weighted_value": weighted(overdue_close)}

    scored, stale = [], []
    for l in open_leads:
        s = lead_score(l, now)
        row = {"id": _get(l, "id"), "title": _get(l, "title"),
               "stage": _stage(l).value, "estimated_value": _value(l),
               "probability": _probability(l), "score": s["score"], "grade": s["grade"],
               "age_days": s.get("age_days"),
               "next_best_action": next_best_action(
                   l, by_lead_tasks.get(_get(l, "id"), ()), now)}
        scored.append(row)
        if s.get("age_days") is not None and s["age_days"] >= stale_days:
            stale.append(row)
    stale.sort(key=lambda r: -(r["age_days"] or 0))
    priority_queue = sorted(scored, key=lambda r: (-r["score"], -r["estimated_value"]))[:top_n]

    reminders = follow_up_reminders(follow_ups, now)
    overdue_lead_ids = {r["lead_id"] for r in reminders["overdue"]}
    at_risk = [r for r in scored if r in stale or r["id"] in overdue_lead_ids]

    sources = {}
    for l in leads:
        src = _get(l, "source")
        name = src.value if hasattr(src, "value") else str(src or "Other")
        bucket = sources.setdefault(name, {"source": name, "leads": 0, "won": 0, "lost": 0})
        bucket["leads"] += 1
        if _stage(l) is LeadStage.WON:
            bucket["won"] += 1
        elif _stage(l) is LeadStage.LOST:
            bucket["lost"] += 1
    for b in sources.values():
        done = b["won"] + b["lost"]
        b["conversion_rate_pct"] = round(100 * b["won"] / done, 1) if done else None

    ages = [r["age_days"] for r in scored if r["age_days"] is not None]
    return {
        "generated_at": now.isoformat(),
        "kpis": {
            "total_leads": len(leads), "open_leads": len(open_leads),
            "won": len(won), "lost": len(lost),
            "conversion_rate_pct": round(100 * len(won) / closed, 1) if closed else None,
            "avg_open_deal_value": round(forecast["open_pipeline_value"] / len(open_leads), 2)
                                   if open_leads else 0.0,
            "avg_days_since_touch": round(sum(ages) / len(ages), 1) if ages else None,
            "stale_leads": len(stale), "stale_days_threshold": stale_days,
            "at_risk_value": round(sum(r["estimated_value"] for r in at_risk), 2),
            "overdue_follow_ups": reminders["counts"]["overdue"],
            "due_today_follow_ups": reminders["counts"]["due_today"],
        },
        "forecast": forecast,
        "score_mix": {g: sum(1 for r in scored if r["grade"] == g)
                      for g in ("hot", "warm", "cold")},
        "stale_leads": stale[:top_n],
        "priority_queue": priority_queue,
        "conversion_by_source": sorted(sources.values(),
                                       key=lambda b: -b["leads"]),
        "reminders": reminders,
    }


# --- DB adapters (demo scale: rows are loaded, rules stay in one place) ---
def insights_from_db(db, stale_days: int = STALE_DAYS_DEFAULT, top_n: int = 5) -> dict:
    from sqlalchemy import select
    from ..models import FollowUpTask, Lead
    leads = list(db.scalars(select(Lead)))
    tasks = list(db.scalars(select(FollowUpTask)))
    return pipeline_insights(leads, tasks, stale_days=stale_days, top_n=top_n)


def reminders_from_db(db, horizon_days: int = 7) -> dict:
    from sqlalchemy import select
    from ..models import FollowUpTask
    return follow_up_reminders(list(db.scalars(select(FollowUpTask))),
                               horizon_days=horizon_days)

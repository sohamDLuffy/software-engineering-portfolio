from datetime import datetime, timedelta, timezone
from app.models import FollowUpStatus as FS
from app.services.followups import escalation_level, is_overdue
NOW=datetime(2026,1,15,12,0,tzinfo=timezone.utc)
def test_overdue_only_when_pending_and_past():
    assert is_overdue(NOW-timedelta(hours=1),FS.PENDING,NOW)
    assert not is_overdue(NOW+timedelta(hours=1),FS.PENDING,NOW)
    assert not is_overdue(NOW-timedelta(days=9),FS.DONE,NOW)
def test_escalation_ladder():
    assert escalation_level(NOW+timedelta(days=3),FS.PENDING,NOW)=="none"
    assert escalation_level(NOW+timedelta(hours=5),FS.PENDING,NOW)=="due_soon"
    assert escalation_level(NOW-timedelta(days=1),FS.PENDING,NOW)=="overdue"
    assert escalation_level(NOW-timedelta(days=5),FS.PENDING,NOW)=="escalated"
    assert escalation_level(NOW-timedelta(days=10),FS.PENDING,NOW)=="critical"
    assert escalation_level(NOW-timedelta(days=10),FS.DONE,NOW)=="none"

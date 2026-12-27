from datetime import datetime, timezone
from ..models import FollowUpStatus

def _aware(dt:datetime)->datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
def is_overdue(due_at:datetime,status:FollowUpStatus,now:datetime|None=None)->bool:
    now=_aware(now or datetime.now(timezone.utc))
    return status==FollowUpStatus.PENDING and _aware(due_at)<now
def escalation_level(due_at:datetime,status:FollowUpStatus,now:datetime|None=None)->str:
    '''none | due_soon (<=24h) | overdue (1-3d) | escalated (>3d, manager) | critical (>7d)'''
    now=_aware(now or datetime.now(timezone.utc)); due=_aware(due_at)
    if status!=FollowUpStatus.PENDING: return "none"
    delta=(now-due).total_seconds()/86400
    if delta>7: return "critical"
    if delta>3: return "escalated"
    if delta>0: return "overdue"
    if delta>=-1: return "due_soon"
    return "none"

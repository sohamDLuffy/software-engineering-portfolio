from sqlalchemy.orm import Session
from .models import AuditLog
from .security import Actor

def log_audit(db:Session,actor:Actor,action:str,entity_type:str,
              entity_id:int|None=None,details:str|None=None)->None:
    db.add(AuditLog(actor=actor.name,role=actor.role.value,action=action,
                    entity_type=entity_type,entity_id=entity_id,details=details))

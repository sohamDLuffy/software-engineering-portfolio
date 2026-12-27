'''Auth stub: returns a clearly-labelled demo token. No passwords are checked
or stored. Replace with JWT/OIDC before any real deployment.'''
from fastapi import APIRouter, Depends
from ..schemas import LoginIn
from ..security import Actor, any_role
router=APIRouter(prefix="/api/auth",tags=["auth"])
@router.post("/login")
def login(payload:LoginIn):
    return {"access_token":"DEMO-STUB-TOKEN-NOT-SECURE","token_type":"bearer",
            "email":payload.email,"role":payload.role.value,
            "note":"Stub only: send X-Demo-Role: Admin|Manager|SalesRep on API calls."}
@router.get("/me")
def me(actor:Actor=Depends(any_role)): return {"user":actor.name,"role":actor.role.value}

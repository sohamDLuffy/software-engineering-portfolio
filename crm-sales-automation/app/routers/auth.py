'''Demo login: two fictional accounts (Admin, Sales/Manager).
Credentials live only in the director showcase pack; passwords are checked
against PBKDF2 hashes in app/security.py and a signed token is returned.'''
from fastapi import APIRouter, Depends, HTTPException
from ..schemas import LoginIn, LoginOut
from ..security import Actor, ROLE_LABEL, any_role, issue_token, verify_demo_login
router=APIRouter(prefix="/api/auth",tags=["auth"])

def _out(actor:Actor,token:str|None=None):
    return {"access_token":token or "","token_type":"bearer","email":actor.email,
            "name":actor.name,"role":actor.role.value,
            "role_label":ROLE_LABEL[actor.role],"permissions":actor.permissions}

@router.post("/login",response_model=LoginOut)
def login(payload:LoginIn):
    actor=verify_demo_login(payload.email,payload.password)
    if actor is None:
        raise HTTPException(401,"Invalid email or password")
    return _out(actor,issue_token(actor))

@router.get("/me")
def me(actor:Actor=Depends(any_role)):
    return {"user":actor.name,"email":actor.email,"role":actor.role.value,
            "role_label":ROLE_LABEL[actor.role],"permissions":actor.permissions}

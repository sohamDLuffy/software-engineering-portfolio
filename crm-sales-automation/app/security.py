'''Demo login + role policies for the construction CRM.

Two fictional demo logins (credentials are handed out only in the director
showcase pack — never in this repo or the UI):
  * Admin          — full access: create/edit/delete, material prices,
                     CSV import, audit log.
  * Sales/Manager  — day-to-day work: view, add and edit clients, project
                     enquiries, follow-ups, quotations/orders and material
                     stock, confirm orders; NO deletes, NO price changes,
                     NO CSV import, NO audit log.
Passwords are stored only as PBKDF2 hashes below; login returns a short-lived
HMAC-signed token (Authorization: Bearer …). This is demo-grade auth for a
portfolio showcase with fictional data — production would use JWT/OIDC +
a real user table; the per-endpoint policies would stay the same shape.
Legacy X-Demo-Role/X-Demo-User headers still work for API tests/scripts.
'''
import base64, hashlib, hmac, json, os, time
from fastapi import Depends, Header, HTTPException
from .models import UserRole

PERMISSIONS={
    UserRole.ADMIN:["view","create","edit","delete","prices","audit","import","order_status"],
    UserRole.MANAGER:["view","create","edit","order_status"],  # Sales/Manager login
    UserRole.SALES_REP:["view","create","edit"],
}
ROLE_LABEL={UserRole.ADMIN:"Admin",UserRole.MANAGER:"Sales/Manager",
            UserRole.SALES_REP:"SalesRep"}

# Fictional demo accounts: email -> (display name, role, salt, pbkdf2 hash)
_DEMO_ACCOUNTS={
    "admin@demo.example":("Asha Admin (fictional)",UserRole.ADMIN,
        "crm-demo-admin-salt",
        "51b26048a8631eb08f1c14a7febe246f029f24d624f0fdf5d3b298cbae0bde0a"),
    "sales@demo.example":("Milan Sales Manager (fictional)",UserRole.MANAGER,
        "crm-demo-sales-salt",
        "4828ef4d5a72be236310815667f274c393aa1f576974349801d2682e2981a0e9"),
}
_SECRET=os.environ.get("CRM_DEMO_SECRET","demo-only-secret-change-in-production").encode()
TOKEN_TTL_SECONDS=8*3600

class Actor:
    def __init__(self,name:str,role:UserRole,email:str|None=None):
        self.name=name; self.role=role; self.email=email or name
    @property
    def permissions(self): return PERMISSIONS[self.role]
    def can(self,permission:str): return permission in self.permissions

def verify_demo_login(email:str,password:str)->Actor|None:
    acct=_DEMO_ACCOUNTS.get(email.strip().lower())
    if not acct: return None
    name,role,salt,expected=acct
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt.encode(),120_000).hex()
    if not hmac.compare_digest(digest,expected): return None
    return Actor(name,role,email.strip().lower())

def _b64(raw:bytes)->str: return base64.urlsafe_b64encode(raw).decode().rstrip("=")
def issue_token(actor:Actor)->str:
    payload={"sub":actor.email,"name":actor.name,"role":actor.role.value,
             "exp":int(time.time())+TOKEN_TTL_SECONDS}
    body=_b64(json.dumps(payload,separators=(",",":")).encode())
    sig=_b64(hmac.new(_SECRET,body.encode(),hashlib.sha256).digest())
    return f"{body}.{sig}"

def _actor_from_token(token:str)->Actor:
    try:
        body,sig=token.split(".",1)
        expected=_b64(hmac.new(_SECRET,body.encode(),hashlib.sha256).digest())
        if not hmac.compare_digest(sig,expected): raise ValueError
        payload=json.loads(base64.urlsafe_b64decode(body+"="*(-len(body)%4)))
        if payload["exp"]<time.time(): raise HTTPException(401,"Session expired — log in again")
        return Actor(payload["name"],UserRole(payload["role"]),payload["sub"])
    except HTTPException: raise
    except Exception: raise HTTPException(401,"Invalid session token — log in again")

def get_actor(authorization:str|None=Header(default=None),
              x_demo_user:str=Header(default="demo.rep@example.com"),
              x_demo_role:str|None=Header(default=None))->Actor:
    if authorization:
        if not authorization.lower().startswith("bearer "):
            raise HTTPException(401,"Use Authorization: Bearer <token>")
        return _actor_from_token(authorization[7:].strip())
    # Legacy demo header is OFF by default: without it anyone could bypass
    # the login by sending X-Demo-Role: Admin. Tests opt in explicitly via
    # CRM_ALLOW_DEMO_HEADERS=1 (see tests/conftest.py).
    if os.environ.get("CRM_ALLOW_DEMO_HEADERS")!="1":
        raise HTTPException(401,"Log in first")
    x_demo_role=x_demo_role or "SalesRep"  # test-mode default only
    role={r.value.lower():r for r in UserRole}.get(x_demo_role.strip().lower())
    if role is None:
        raise HTTPException(400,f"Unknown role {x_demo_role!r}; use Admin|Manager|SalesRep")
    return Actor(x_demo_user,role)

def require_roles(*roles:UserRole):
    def dep(actor:Actor=Depends(get_actor))->Actor:
        if actor.role not in roles:
            raise HTTPException(403,f"Role {ROLE_LABEL[actor.role]} not allowed; "
                                    f"needs {[ROLE_LABEL[r] for r in roles]}")
        return actor
    return dep

# Convenience policies
any_role = require_roles(UserRole.ADMIN,UserRole.MANAGER,UserRole.SALES_REP)
manager_up = require_roles(UserRole.ADMIN,UserRole.MANAGER)  # Admin + Sales/Manager
admin_only = require_roles(UserRole.ADMIN)

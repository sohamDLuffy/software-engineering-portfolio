'''Role auth STUB for demo/portfolio use.
Reads X-Demo-User / X-Demo-Role headers (default: demo SalesRep).
Production would replace this with real JWT/OIDC + password hashing;
endpoint role policies below would stay the same shape.
'''
from fastapi import Depends, Header, HTTPException
from .models import UserRole

class Actor:
    def __init__(self,name:str,role:UserRole): self.name=name; self.role=role

def get_actor(x_demo_user:str=Header(default="demo.rep@example.com"),
              x_demo_role:str=Header(default="SalesRep"))->Actor:
    # Case-insensitive ('manager', 'SALESREP' work); unknown roles still 400.
    role={r.value.lower():r for r in UserRole}.get(x_demo_role.strip().lower())
    if role is None:
        raise HTTPException(400,f"Unknown role {x_demo_role!r}; use Admin|Manager|SalesRep")
    return Actor(x_demo_user,role)

def require_roles(*roles:UserRole):
    def dep(actor:Actor=Depends(get_actor))->Actor:
        if actor.role not in roles:
            raise HTTPException(403,f"Role {actor.role.value} not allowed; needs {[r.value for r in roles]}")
        return actor
    return dep

# Convenience policies
any_role = require_roles(UserRole.ADMIN,UserRole.MANAGER,UserRole.SALES_REP)
manager_up = require_roles(UserRole.ADMIN,UserRole.MANAGER)
admin_only = require_roles(UserRole.ADMIN)

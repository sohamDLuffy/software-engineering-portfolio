from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import IntegrityError
from fastapi.staticfiles import StaticFiles
from .database import Base, SessionLocal, engine
from .routers import auth, customers, dashboard, followups, inventory, leads, orders, vendors
from .seed import seed_demo

STATIC=Path(__file__).parent/"static"

@asynccontextmanager
async def lifespan(app:FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db: seed_demo(db)  # fictional demo data, first run only
    yield

app=FastAPI(title="CRM Sales Automation (clean-room recreation)",version="1.0.0",
            description="Leads pipeline, follow-ups, inventory, orders, SQL dashboard. "
                        "Fictional seed data. Auth is a demo role stub.",lifespan=lifespan)
for r in (leads.router,customers.router,followups.router,inventory.router,
          orders.router,dashboard.router,auth.router,vendors.router):
    app.include_router(r)

@app.exception_handler(IntegrityError)
async def integrity_error_handler(request:Request, exc:IntegrityError):
    # Safety net (routers validate references/conflicts explicitly first):
    # a DB constraint violation is a client conflict, never a bare 500.
    # The get_db dependency closes/rolls back the session afterwards.
    return JSONResponse(status_code=409,
                        content={"detail":"Database constraint conflict "
                                          "(duplicate or still-referenced record)"})

@app.get("/health",tags=["meta"])
def health(): return {"status":"ok"}

@app.get("/",include_in_schema=False)
def index(): return FileResponse(STATIC/"index.html")

@app.get("/crm/{page}",include_in_schema=False)
def crm_page(page:str):
    if page not in {"overview","clients","enquiries","orders","inventory","mis","followups"}:
        return JSONResponse(status_code=404,content={"detail":"CRM page not found"})
    return FileResponse(STATIC/"index.html")

app.mount("/static",StaticFiles(directory=STATIC),name="static")

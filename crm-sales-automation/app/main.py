from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .database import Base, SessionLocal, engine
from .routers import auth, customers, dashboard, followups, inventory, leads, orders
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
          orders.router,dashboard.router,auth.router):
    app.include_router(r)

@app.get("/health",tags=["meta"])
def health(): return {"status":"ok"}

@app.get("/",include_in_schema=False)
def index(): return FileResponse(STATIC/"index.html")

app.mount("/static",StaticFiles(directory=STATIC),name="static")

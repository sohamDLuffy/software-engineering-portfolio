import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# SQLite demo default. PostgreSQL example:
#   DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/crm
# SQL Server example (original resume stack; needs pyodbc + ODBC Driver 18):
#   DATABASE_URL=mssql+pyodbc://user:pass@localhost:1433/crm?driver=ODBC+Driver+18+for+SQL+Server
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./crm_demo.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _sqlite_fk_on(dbapi_conn, _record):
        # SQLite does not enforce foreign keys unless asked, per connection.
        # Without this, orphan customer_id/owner_id/... rows were accepted
        # even though database/schema.sql declares the FKs.
        cur = dbapi_conn.cursor(); cur.execute("PRAGMA foreign_keys=ON"); cur.close()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

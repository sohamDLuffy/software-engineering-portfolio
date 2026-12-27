import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# SQLite demo default. PostgreSQL example:
#   DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/crm
# SQL Server example (original resume stack; needs pyodbc + ODBC Driver 18):
#   DATABASE_URL=mssql+pyodbc://user:pass@localhost:1433/crm?driver=ODBC+Driver+18+for+SQL+Server
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./crm_demo.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

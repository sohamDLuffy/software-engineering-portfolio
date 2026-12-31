import os, tempfile
# Point the app at a throwaway SQLite file BEFORE importing app modules.
_tmp=tempfile.mkdtemp(prefix="crm-test-")
os.environ["DATABASE_URL"]=f"sqlite:///{_tmp}/test.db"
os.environ["CRM_ALLOW_DEMO_HEADERS"]="1"  # tests use X-Demo-Role; prod login only
import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:  # lifespan: create tables + fictional seed
        yield c

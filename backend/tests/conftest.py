import contextlib
import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

with tempfile.NamedTemporaryFile(prefix="mchina_test_", suffix=".db", delete=False) as _tmp_db:
    _TMP_DB_PATH = _tmp_db.name

# Force isolated test configuration before importing config/database/main
# (os.environ takes precedence over backend/.env in pydantic-settings).
os.environ["ENV"] = "test"
os.environ["SECRET_KEY"] = "test-only-secret-key-not-for-production-0123456789"
os.environ["ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB_PATH}"
os.environ["REDIS_URL"] = "redis://127.0.0.1:6399/0"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:5173, http://127.0.0.1:5173"
os.environ["ADMIN_EMAIL"] = ""
os.environ["ADMIN_PASSWORD"] = ""
os.environ["ENABLE_BACKGROUND_TASKS"] = "false"

import database  # noqa: E402
import main  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _cleanup_test_db():
    yield
    database.engine.dispose()
    with contextlib.suppress(OSError):
        os.unlink(_TMP_DB_PATH)


@pytest.fixture()
def client():
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _reset_tables():
    database.Base.metadata.drop_all(bind=database.engine)
    database.Base.metadata.create_all(bind=database.engine)
    yield

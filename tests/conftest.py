import os, pytest
from fastapi.testclient import TestClient

os.environ.update({
    "ZUKO_API_KEY": "test-key-123",
    "ZUKO_GROQ_API_KEY": "gsk_test",
    "ZUKO_CEREBRAS_API_KEY": "csk-test",
    "ZUKO_OPENROUTER_API_KEY": "sk-or-test",
    "ZUKO_DB_PATH": ":memory:",
    "ZUKO_LOG_LEVEL": "WARNING",
})


@pytest.fixture(autouse=True)
def _clear():
    from config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client():
    from main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    return {"X-API-Key": "test-key-123"}

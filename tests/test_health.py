import json

from django.db import OperationalError
from django.test import RequestFactory

from core.views import health


def test_health_returns_ok_when_database_is_available(monkeypatch):
    monkeypatch.setattr("core.views.connection.ensure_connection", lambda: None)
    response = health(RequestFactory().get("/api/health/"))
    assert response.status_code == 200
    assert json.loads(response.content)["status"] == "ok"
    assert json.loads(response.content)["database"] == "connected"


def test_health_returns_service_unavailable_when_database_is_down(monkeypatch):
    def fail_connection():
        raise OperationalError("database unavailable")

    monkeypatch.setattr("core.views.connection.ensure_connection", fail_connection)
    response = health(RequestFactory().get("/api/health/"))
    assert response.status_code == 503
    assert json.loads(response.content)["status"] == "unhealthy"
    assert json.loads(response.content)["database"] == "unavailable"

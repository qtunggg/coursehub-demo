"""Test middleware DEMO_READ_ONLY không cần database.

Request bị chặn trả 403 trước khi tới route, nên không chạm PostgreSQL.
"""

import pytest
from fastapi.testclient import TestClient

from backend.app import main

BODY = {"student_id": "22000004", "class_section_id": "WEB-01"}


@pytest.fixture
def client():
    with TestClient(main.app) as test_client:
        yield test_client


def test_post_is_blocked_when_read_only(client, monkeypatch):
    monkeypatch.setenv("DEMO_READ_ONLY", "1")
    response = client.post("/enrollments", json=BODY)
    assert response.status_code == 403
    assert response.json() == {"detail": "Public demo: read-only mode"}


def test_delete_is_blocked_when_read_only(client, monkeypatch):
    monkeypatch.setenv("DEMO_READ_ONLY", "1")
    response = client.delete("/enrollments/22000004/WEB-01")
    assert response.status_code == 403


def test_get_is_allowed_when_read_only(client, monkeypatch):
    monkeypatch.setenv("DEMO_READ_ONLY", "1")
    assert client.get("/").status_code == 200


def test_write_reaches_validation_when_guard_disabled(client, monkeypatch):
    # Mặc định tắt: body sai vẫn được FastAPI xử lý (422), chứng minh guard không chặn.
    monkeypatch.delenv("DEMO_READ_ONLY", raising=False)
    response = client.post("/enrollments", json={})
    assert response.status_code == 422

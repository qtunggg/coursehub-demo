"""HTTP test cho GET /sections qua FastAPI TestClient, thay engine bằng bản giả.

Chứng minh: query parameter được FastAPI parse đúng, route gọi filter_sections,
tên trường và thứ tự giữ nguyên, kết quả rỗng là 200 + [].
Chưa chứng minh: SQL/view thật trên PostgreSQL, Nginx, POST/DELETE, row lock.
"""

import pytest
from fastapi.testclient import TestClient

from backend.app import main

DB_ROWS = [
    {"class_id": "DM-01", "course_code": "INT2205", "capacity": 2, "enrolled": 2, "remaining": 0},
    {"class_id": "PY-01", "course_code": "INT2206", "capacity": 2, "enrolled": 1, "remaining": 1},
    {"class_id": "WEB-01", "course_code": "INT2204", "capacity": 3, "enrolled": 3, "remaining": 0},
    {"class_id": "WEB-02", "course_code": "INT2204", "capacity": 2, "enrolled": 0, "remaining": 2},
]
FIELDS = {"class_id", "course_code", "capacity", "enrolled", "remaining"}


class FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def mappings(self):
        return self

    def all(self):
        return list(self._rows)


class FakeConnection:
    def __init__(self, executed):
        self.executed = executed

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, statement, parameters=None):
        sql = str(statement)
        self.executed.append(sql)
        rows = DB_ROWS
        # Mô phỏng WHERE remaining > 0 đã có từ Buổi 3 trong câu SQL của route.
        if "remaining > 0" in sql:
            rows = [row for row in rows if row["remaining"] > 0]
        return FakeResult(rows)


class FakeEngine:
    def __init__(self):
        self.executed = []

    def connect(self):
        return FakeConnection(self.executed)


@pytest.fixture
def client(monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(main, "engine", fake)
    with TestClient(main.app) as test_client:
        test_client.fake_engine = fake
        yield test_client


def class_ids(response):
    return [row["class_id"] for row in response.json()]


def test_no_params_keeps_old_list_order_and_fields(client):
    response = client.get("/sections")
    assert response.status_code == 200
    assert class_ids(response) == ["DM-01", "PY-01", "WEB-01", "WEB-02"]
    assert all(set(row) == FIELDS for row in response.json())


def test_available_only_true_returns_only_remaining_positive(client):
    response = client.get("/sections", params={"available_only": "true"})
    assert response.status_code == 200
    assert class_ids(response) == ["PY-01", "WEB-02"]
    assert all(row["remaining"] > 0 for row in response.json())


def test_course_code_is_trimmed_and_case_insensitive(client):
    response = client.get("/sections", params={"course_code": "  int2204 "})
    assert response.status_code == 200
    assert class_ids(response) == ["WEB-01", "WEB-02"]


def test_combined_filters(client):
    response = client.get(
        "/sections", params={"course_code": "INT2204", "available_only": "true"}
    )
    assert response.status_code == 200
    assert class_ids(response) == ["WEB-02"]


def test_unknown_course_code_is_200_and_empty_list(client):
    response = client.get("/sections", params={"course_code": "INT9999"})
    assert response.status_code == 200
    assert response.json() == []


def test_invalid_boolean_is_rejected_by_fastapi(client):
    response = client.get("/sections", params={"available_only": "maybe"})
    assert response.status_code == 422


def test_openapi_lists_both_optional_query_params():
    params = main.app.openapi()["paths"]["/sections"]["get"]["parameters"]
    by_name = {param["name"]: param for param in params}
    assert set(by_name) == {"course_code", "available_only"}
    assert all(param["in"] == "query" for param in params)
    assert not any(param.get("required") for param in params)

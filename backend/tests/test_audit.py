import uuid
from datetime import datetime, timedelta, timezone

import jwt


def _register(client, name="Audit User"):
    email = f"audit-{uuid.uuid4().hex[:10]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "strongpass123"},
    )
    assert response.status_code == 200, response.text
    return response.json(), email


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_cors_preflight_allows_frontend_origin(client):
    origin = "https://lifeweave-frontend.onrender.com"
    response = client.options(
        "/api/auth/login",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200, response.text
    assert response.headers["access-control-allow-origin"] == origin
    assert response.headers["access-control-allow-credentials"] == "true"
    allowed_headers = response.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed_headers
    assert "content-type" in allowed_headers
    assert "POST" in response.headers["access-control-allow-methods"]


def test_cors_rejects_unknown_origin(client):
    response = client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_health_with_cors_origin(client):
    origin = "https://lifeweave-frontend.onrender.com"
    response = client.get("/health", headers={"Origin": origin})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert response.json()["database"] in {"sqlite", "postgresql"}


def test_duplicate_registration_and_bad_login(client):
    data, email = _register(client)

    duplicate = client.post(
        "/api/auth/register",
        json={"name": "Another", "email": email.upper(), "password": "strongpass123"},
    )
    assert duplicate.status_code == 409

    bad = client.post(
        "/api/auth/login",
        json={"email": email, "password": "wrong-password"},
    )
    assert bad.status_code == 401

    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=_auth("not-a-token")).status_code == 401


def test_tokens_require_exp_and_valid_signature(client):
    data, _ = _register(client)
    from app.config import SECRET_KEY

    no_exp = jwt.encode(
        {"sub": str(data["user"]["id"])}, SECRET_KEY, algorithm="HS256"
    )
    assert client.get("/api/auth/me", headers=_auth(no_exp)).status_code == 401

    expired = jwt.encode(
        {
            "sub": str(data["user"]["id"]),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        SECRET_KEY,
        algorithm="HS256",
    )
    assert client.get("/api/auth/me", headers=_auth(expired)).status_code == 401


def test_task_deadline_is_normalized_to_utc(client):
    data, _ = _register(client)
    headers = _auth(data["access_token"])

    created = client.post(
        "/api/planner/tasks",
        json={
            "title": "UTC deadline check",
            "deadline": "2030-01-01T10:00:00+05:30",
            "priority": 2,
        },
        headers=headers,
    )
    assert created.status_code == 200, created.text
    assert created.json()["deadline"] == "2030-01-01T04:30:00+00:00"


def test_user_data_isolation(client):
    user_a, _ = _register(client, "User A")
    user_b, _ = _register(client, "User B")
    headers_a = _auth(user_a["access_token"])
    headers_b = _auth(user_b["access_token"])

    task = client.post(
        "/api/planner/tasks", json={"title": "Private task"}, headers=headers_a
    ).json()
    expense = client.post(
        "/api/expenses",
        json={"title": "Private lunch", "amount": 120},
        headers=headers_a,
    ).json()
    memory = client.post(
        "/api/memory", json={"content": "Private memory"}, headers=headers_a
    ).json()
    upload = client.post(
        "/api/documents/upload",
        files={"file": ("private.txt", b"Private document content for user A.", "text/plain")},
        headers=headers_a,
    ).json()

    # User B sees nothing from user A.
    assert client.get("/api/planner/tasks", headers=headers_b).json() == []
    assert client.get("/api/expenses", headers=headers_b).json() == []
    assert client.get("/api/memory", headers=headers_b).json() == []
    assert client.get("/api/documents", headers=headers_b).json() == []
    assert client.get("/api/expenses/summary", headers=headers_b).json()["total"] == 0

    # Cross-user mutations are blocked.
    assert (
        client.patch(
            f"/api/planner/tasks/{task['id']}/toggle", headers=headers_b
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/memory/{memory['id']}/approve", headers=headers_b
        ).status_code
        == 404
    )
    assert client.get(f"/api/documents/{upload['id']}", headers=headers_b).status_code == 404

    client.delete(f"/api/expenses/{expense['id']}", headers=headers_b)
    client.delete(f"/api/memory/{memory['id']}", headers=headers_b)
    client.delete(f"/api/documents/{upload['id']}", headers=headers_b)
    client.delete(f"/api/planner/tasks/{task['id']}", headers=headers_b)

    # User A's data is untouched.
    assert len(client.get("/api/planner/tasks", headers=headers_a).json()) == 1
    assert len(client.get("/api/expenses", headers=headers_a).json()) == 1
    assert len(client.get("/api/memory", headers=headers_a).json()) == 1
    assert len(client.get("/api/documents", headers=headers_a).json()) == 1


def test_input_validation(client):
    data, _ = _register(client)
    headers = _auth(data["access_token"])

    short_password = client.post(
        "/api/auth/register",
        json={"name": "Short", "email": "short@example.com", "password": "abc"},
    )
    assert short_password.status_code == 422

    assert (
        client.post(
            "/api/planner/tasks", json={"title": "   "}, headers=headers
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/expenses",
            json={"title": "Bad amount", "amount": -10},
            headers=headers,
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/assistant/chat", json={"message": "   "}, headers=headers
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/memory", json={"content": "  "}, headers=headers
        ).status_code
        == 422
    )
    assert (
        client.get("/api/expenses/summary?month=2026-13", headers=headers).status_code
        == 400
    )

    bad_type = client.post(
        "/api/documents/upload",
        files={"file": ("script.exe", b"nope", "application/octet-stream")},
        headers=headers,
    )
    assert bad_type.status_code == 415

    empty = client.post(
        "/api/documents/upload",
        files={"file": ("empty.txt", b"", "text/plain")},
        headers=headers,
    )
    assert empty.status_code == 422

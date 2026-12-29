import uuid
from datetime import datetime, timedelta


def _register(client):
    email = f"user-{uuid.uuid4().hex[:10]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": email, "password": "strongpass123"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    return data["access_token"], email


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] in {"sqlite", "postgresql"}


def test_requires_authentication(client):
    assert client.get("/api/planner/tasks").status_code == 401


def test_auth_and_me(client):
    token, email = _register(client)

    response = client.get("/api/auth/me", headers=_auth(token))
    assert response.status_code == 200
    assert response.json()["email"] == email

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "strongpass123"},
    )
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"


def test_task_and_schedule_flow(client):
    token, _ = _register(client)
    headers = _auth(token)

    deadline = (datetime.now() + timedelta(hours=3)).isoformat()

    created = client.post(
        "/api/planner/tasks",
        json={"title": "Submit record", "deadline": deadline, "priority": 3},
        headers=headers,
    )
    assert created.status_code == 200, created.text
    task_id = created.json()["id"]

    listed = client.get("/api/planner/tasks", headers=headers)
    assert listed.status_code == 200
    assert [t["id"] for t in listed.json()] == [task_id]

    toggled = client.patch(f"/api/planner/tasks/{task_id}/toggle", headers=headers)
    assert toggled.status_code == 200
    assert toggled.json()["done"] is True

    schedule = client.get("/api/planner/schedule", headers=headers)
    assert schedule.status_code == 200
    assert schedule.json()["schedule"] == []


def test_assistant_task_and_expense_flow(client):
    token, _ = _register(client)
    headers = _auth(token)

    task = client.post(
        "/api/assistant/chat",
        json={"message": "remind me to submit record tomorrow", "language": "en"},
        headers=headers,
    )
    assert task.status_code == 200
    assert task.json()["intent"] == "task"

    expense = client.post(
        "/api/assistant/chat",
        json={"message": "spent 250 on lunch", "language": "en"},
        headers=headers,
    )
    assert expense.status_code == 200
    assert expense.json()["intent"] == "expense"

    summary = client.get("/api/expenses/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["total"] == 250
    assert summary.json()["by_category"][0]["category"] == "Food"


def test_memory_requires_approval(client):
    token, _ = _register(client)
    headers = _auth(token)

    chat = client.post(
        "/api/assistant/chat",
        json={"message": "remember that I prefer morning workouts", "language": "en"},
        headers=headers,
    )
    assert chat.status_code == 200
    assert chat.json()["intent"] == "memory"

    memories = client.get("/api/memory", headers=headers).json()
    assert len(memories) == 1
    assert memories[0]["approved"] is False

    approved = client.patch(
        f"/api/memory/{memories[0]['id']}/approve", headers=headers
    )
    assert approved.status_code == 200
    assert approved.json()["approved"] is True

    recall = client.post(
        "/api/assistant/chat",
        json={"message": "what do you remember about me", "language": "en"},
        headers=headers,
    )
    assert recall.status_code == 200
    assert "morning workouts" in recall.json()["reply"]


def test_document_upload_and_delete(client):
    token, _ = _register(client)
    headers = _auth(token)

    text = (
        "LIFEWEAVE is a personal assistance platform. "
        "It summarizes documents and organizes expenses. "
        "The planner schedules tasks around your day."
    )

    upload = client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", text.encode("utf-8"), "text/plain")},
        headers=headers,
    )
    assert upload.status_code == 200, upload.text
    doc_id = upload.json()["id"]
    assert upload.json()["summary"]

    listed = client.get("/api/documents", headers=headers).json()
    assert len(listed) == 1

    deleted = client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert deleted.status_code == 200
    assert client.get("/api/documents", headers=headers).json() == []


def test_openapi_schema_builds(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/auth/login" in response.json()["paths"]

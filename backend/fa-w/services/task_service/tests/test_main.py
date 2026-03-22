from fastapi.testclient import TestClient


def test_task_post(client: TestClient):
    response = client.post("/api/tasks", json={"title": "Test task", "priority": 3})
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test task"
    assert data["priority"] == 3
    assert data["completed"] is False
    assert "id" in data
    assert "created_at" in data
    assert "_id" not in data


def test_task_post_missing_title(client: TestClient):
    response = client.post("/api/tasks", json={})
    assert response.status_code == 422


def test_task_post_requires_json_content_type(client: TestClient):
    response = client.post(
        "/api/tasks",
        content='{"title": "oops"}',
        headers={"Content-Type": "text/plain"},
    )
    assert response.status_code == 415
    assert "application/json" in response.json()["detail"]


def test_task_post_ignores_public_id(client: TestClient):
    response = client.post(
        "/api/tasks", json={"title": "Sneaky", "public_id": "my-custom-id"}
    )
    assert response.status_code == 201
    assert response.json()["id"] != "my-custom-id"


def test_task_get(client: TestClient):
    response = client.post("/api/tasks", json={"title": "Fetch me"})
    task_id = response.json()["id"]

    response = client.get(f"/api/tasks/{task_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Fetch me"


def test_task_get_not_found(client: TestClient):
    response = client.get("/api/tasks/nonexistent")
    assert response.status_code == 404


def test_task_post_and_get(client: TestClient):
    response = client.post("/api/tasks", json={"title": "Another task"})
    task_id = response.json()["id"]

    resp = client.get("/api/tasks?page_size=100&page=1").json()
    assert any(t["id"] == task_id for t in resp["items"])


def test_task_set_completed(client: TestClient):
    response = client.post("/api/tasks", json={"title": "Complete me"})
    task_id = response.json()["id"]
    assert response.json()["completed"] is False

    response = client.patch(f"/api/tasks/{task_id}", json={"completed": True})
    assert response.status_code == 200
    assert response.json()["completed"] is True

    response = client.patch(f"/api/tasks/{task_id}", json={"completed": False})
    assert response.json()["completed"] is False


def test_task_set_completed_not_found(client: TestClient):
    response = client.patch("/api/tasks/nonexistent", json={"completed": True})
    assert response.status_code == 404


def test_task_delete(client: TestClient):
    response = client.post("/api/tasks", json={"title": "Delete me"})
    task_id = response.json()["id"]

    response = client.delete(f"/api/tasks/{task_id}")
    assert response.status_code == 204

    resp = client.get("/api/tasks?page_size=100").json()
    assert not any(t["id"] == task_id for t in resp["items"])


def test_task_delete_decreases_total(client: TestClient):
    for i in range(3):
        client.post("/api/tasks", json={"title": f"Task {i}"})

    resp = client.get("/api/tasks").json()
    assert resp["total"] == 3

    task_id = resp["items"][0]["id"]
    response = client.delete(f"/api/tasks/{task_id}")
    assert response.status_code == 204

    resp = client.get("/api/tasks").json()
    assert resp["total"] == 2
    assert not any(t["id"] == task_id for t in resp["items"])


def test_task_delete_not_found(client: TestClient):
    response = client.delete("/api/tasks/nonexistent")
    assert response.status_code == 404


def test_tasks_pagination(client: TestClient):
    for i in range(5):
        client.post("/api/tasks", json={"title": f"Page task {i}"})

    resp = client.get("/api/tasks?page=1&page_size=2").json()
    assert resp["page"] == 1
    assert resp["page_size"] == 2
    assert len(resp["items"]) == 2
    assert resp["total"] == 5

    resp2 = client.get("/api/tasks?page=2&page_size=2").json()
    assert resp2["page"] == 2
    ids_page1 = {t["id"] for t in resp["items"]}
    ids_page2 = {t["id"] for t in resp2["items"]}
    assert ids_page1.isdisjoint(ids_page2)


def test_tasks_pagination_invalid(client: TestClient):
    response = client.get("/api/tasks?page=0")
    assert response.status_code == 422


# ── Users ───────────────────────────────────────────────────────────


def _make_user(
    username="alice",
    email="alice@example.com",
    full_name="Alice Smith",
    role="operator",
):
    return {
        "username": username,
        "email": email,
        "role": role,
        "profile": {"full_name": full_name},
    }


def test_user_post(client: TestClient):
    response = client.post("/api/users", json=_make_user())
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert data["profile"]["full_name"] == "Alice Smith"
    assert "id" in data
    assert "created_at" in data
    assert "_id" not in data


def test_user_post_missing_fields(client: TestClient):
    response = client.post("/api/users", json={})
    assert response.status_code == 422

    response = client.post("/api/users", json={"username": "bob"})
    assert response.status_code == 422


def test_user_post_duplicate_username(client: TestClient):
    client.post("/api/users", json=_make_user())
    response = client.post(
        "/api/users",
        json=_make_user(email="other@example.com"),
    )
    assert response.status_code == 409


def test_user_post_duplicate_email(client: TestClient):
    client.post("/api/users", json=_make_user())
    response = client.post(
        "/api/users",
        json=_make_user(username="bob"),
    )
    assert response.status_code == 409


def test_user_post_ignores_public_id(client: TestClient):
    response = client.post(
        "/api/users",
        json={**_make_user(), "public_id": "my-custom-id"},
    )
    assert response.status_code == 201
    assert response.json()["id"] != "my-custom-id"


def test_user_get(client: TestClient):
    create_resp = client.post("/api/users", json=_make_user())
    user_id = create_resp.json()["id"]

    response = client.get(f"/api/users/{user_id}")
    assert response.status_code == 200
    assert response.json()["username"] == "alice"


def test_user_get_not_found(client: TestClient):
    response = client.get("/api/users/nonexistent")
    assert response.status_code == 404


def test_user_post_and_list(client: TestClient):
    client.post("/api/users", json=_make_user())
    client.post("/api/users", json=_make_user(username="bob", email="bob@example.com"))

    resp = client.get("/api/users").json()
    assert resp["total"] == 2
    assert len(resp["items"]) == 2


def test_user_patch_username(client: TestClient):
    create_resp = client.post("/api/users", json=_make_user())
    user_id = create_resp.json()["id"]

    response = client.patch(f"/api/users/{user_id}", json={"username": "alice2"})
    assert response.status_code == 200
    assert response.json()["username"] == "alice2"
    assert response.json()["email"] == "alice@example.com"


def test_user_patch_profile(client: TestClient):
    create_resp = client.post("/api/users", json=_make_user())
    user_id = create_resp.json()["id"]

    response = client.patch(
        f"/api/users/{user_id}",
        json={"profile": {"full_name": "Alice Jones"}},
    )
    assert response.status_code == 200
    assert response.json()["profile"]["full_name"] == "Alice Jones"


def test_user_patch_duplicate_username(client: TestClient):
    client.post("/api/users", json=_make_user())
    resp = client.post("/api/users", json=_make_user(username="bob", email="bob@example.com"))
    bob_id = resp.json()["id"]

    response = client.patch(f"/api/users/{bob_id}", json={"username": "alice"})
    assert response.status_code == 409


def test_user_patch_duplicate_email(client: TestClient):
    client.post("/api/users", json=_make_user())
    resp = client.post("/api/users", json=_make_user(username="bob", email="bob@example.com"))
    bob_id = resp.json()["id"]

    response = client.patch(f"/api/users/{bob_id}", json={"email": "alice@example.com"})
    assert response.status_code == 409


def test_user_patch_no_changes(client: TestClient):
    create_resp = client.post("/api/users", json=_make_user())
    user_id = create_resp.json()["id"]

    response = client.patch(f"/api/users/{user_id}", json={})
    assert response.status_code == 200
    assert response.json()["username"] == "alice"


def test_user_patch_empty_profile(client: TestClient):
    create_resp = client.post("/api/users", json=_make_user())
    user_id = create_resp.json()["id"]

    response = client.patch(f"/api/users/{user_id}", json={"profile": {}})
    assert response.status_code == 200
    assert response.json()["profile"]["full_name"] == "Alice Smith"


def test_user_patch_not_found(client: TestClient):
    response = client.patch("/api/users/nonexistent", json={"username": "x"})
    assert response.status_code == 404


def test_user_delete(client: TestClient):
    create_resp = client.post("/api/users", json=_make_user())
    user_id = create_resp.json()["id"]

    response = client.delete(f"/api/users/{user_id}")
    assert response.status_code == 204

    resp = client.get("/api/users").json()
    assert resp["total"] == 0


def test_user_delete_not_found(client: TestClient):
    response = client.delete("/api/users/nonexistent")
    assert response.status_code == 404


def test_users_pagination(client: TestClient):
    for i in range(5):
        client.post(
            "/api/users",
            json=_make_user(username=f"user{i}", email=f"user{i}@example.com"),
        )

    resp = client.get("/api/users?page=1&page_size=2").json()
    assert resp["page"] == 1
    assert resp["page_size"] == 2
    assert len(resp["items"]) == 2
    assert resp["total"] == 5

    resp2 = client.get("/api/users?page=2&page_size=2").json()
    assert resp2["page"] == 2
    ids_page1 = {u["id"] for u in resp["items"]}
    ids_page2 = {u["id"] for u in resp2["items"]}
    assert ids_page1.isdisjoint(ids_page2)


def test_users_pagination_invalid(client: TestClient):
    response = client.get("/api/users?page=0")
    assert response.status_code == 422

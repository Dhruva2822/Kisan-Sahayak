"""Tests for authentication, authorization, and farm management isolation."""


def _register_user(client, email: str, name: str = "Ramesh Kumar"):
    return client.post(
        "/api/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPassword123",
            "state": "Telangana",
            "district": "Warangal",
            "preferred_language": "en",
        },
    )


def test_register_login_and_profile(client):
    reg = _register_user(client, "ramesh@example.com")
    assert reg.status_code == 201
    data = reg.json()
    assert data["access_token"]
    assert data["user"]["email"] == "ramesh@example.com"

    dup = _register_user(client, "ramesh@example.com")
    assert dup.status_code == 409

    login = client.post(
        "/api/auth/login",
        json={"email": "ramesh@example.com", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Ramesh Kumar"

    upd = client.put(
        "/api/auth/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={"preferred_language": "te", "district": "Karimnagar"},
    )
    assert upd.status_code == 200
    assert upd.json()["preferred_language"] == "te"
    assert upd.json()["district"] == "Karimnagar"


def test_farm_crud_and_user_isolation(client):
    r1 = _register_user(client, "farmer1@example.com", "Farmer One")
    r2 = _register_user(client, "farmer2@example.com", "Farmer Two")
    t1 = r1.json()["access_token"]
    t2 = r2.json()["access_token"]

    created = client.post(
        "/api/farms",
        headers={"Authorization": f"Bearer {t1}"},
        json={
            "name": "Green Valley Plot",
            "state": "Telangana",
            "district": "Nalgonda",
            "area_hectares": 2.5,
            "soil_type": "Red Loamy",
            "primary_crop": "Rice",
            "season": "Kharif",
        },
    )
    assert created.status_code == 201
    farm_id = created.json()["id"]

    # Farmer 2 must not see or modify Farmer 1's farm
    list2 = client.get("/api/farms", headers={"Authorization": f"Bearer {t2}"})
    assert list2.status_code == 200
    assert list2.json() == []

    forbidden_put = client.put(
        f"/api/farms/{farm_id}",
        headers={"Authorization": f"Bearer {t2}"},
        json={"name": "Hijacked Farm"},
    )
    assert forbidden_put.status_code == 404

    forbidden_del = client.delete(
        f"/api/farms/{farm_id}",
        headers={"Authorization": f"Bearer {t2}"},
    )
    assert forbidden_del.status_code == 404

    # Farmer 1 can update and add crop record
    upd = client.put(
        f"/api/farms/{farm_id}",
        headers={"Authorization": f"Bearer {t1}"},
        json={"area_hectares": 3.0},
    )
    assert upd.status_code == 200
    assert upd.json()["area_hectares"] == 3.0

    crop = client.post(
        f"/api/farms/{farm_id}/crops",
        headers={"Authorization": f"Bearer {t1}"},
        json={
            "crop_name": "Rice",
            "season": "Kharif",
            "crop_year": 2026,
            "area_hectares": 3.0,
        },
    )
    assert crop.status_code == 201

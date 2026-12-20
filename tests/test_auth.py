from conftest import PASSWORD, login, register


def test_register_and_login(client):
    assert register(client).status_code == 201
    response = login(client)
    assert response.status_code == 200
    assert "access_token" in response.get_json()


def test_register_rejects_duplicate_email(client):
    register(client)
    response = register(client, email="ADA@example.com")
    assert response.status_code == 409


def test_register_requires_all_fields(client):
    response = client.post("/register", json={"email": "a@b.co"})
    assert response.status_code == 400


def test_register_without_json_body_is_a_400_not_a_crash(client):
    assert client.post("/register").status_code == 400


def test_register_rejects_bad_email_and_mismatch(client):
    assert register(client, email="not-an-email").status_code == 400
    assert register(client, confirm_password="Different99").status_code == 400


def test_register_rejects_weak_passwords(client):
    for weak in ("short1A", "alllowercase1", "ALLUPPERCASE1", "NoNumbersHere", "Ada12345A"):
        assert register(client, email=f"{weak}@example.com", password=weak).status_code == 400


def test_login_rejects_wrong_password_and_unknown_user(client):
    register(client)
    assert login(client, password="Wrong1234x").status_code == 401
    assert login(client, email="nobody@example.com").status_code == 401
    assert client.post("/login").status_code == 400


def test_password_is_stored_hashed(client, app):
    from app.models import User
    register(client)
    user = User.query.filter_by(email="ada@example.com").one()
    assert user.password != PASSWORD
    assert user.password.startswith("$2")


def test_update_profile(client, auth):
    response = client.put("/update-profile", json={"first_name": "Adaeze"}, headers=auth)
    assert response.status_code == 200
    # token keeps working after the email changes because it identifies the user by id
    client.put("/update-profile", json={"email": "new@example.com"}, headers=auth)
    assert client.put("/update-profile", json={"last_name": "Eze"}, headers=auth).status_code == 200
    assert login(client, "new@example.com").status_code == 200


def test_update_profile_requires_a_field_and_unique_email(client, auth):
    register(client, email="taken@example.com")
    assert client.put("/update-profile", json={}, headers=auth).status_code == 400
    assert client.put("/update-profile", json={"email": "taken@example.com"}, headers=auth).status_code == 409


def test_protected_routes_need_a_token(client):
    assert client.get("/users").status_code == 401
    assert client.put("/update-profile", json={"first_name": "x"}).status_code == 401
    assert client.post("/api/v1/income", json={"income": 1}).status_code == 401


def test_users_is_admin_only(client, auth, admin_auth):
    assert client.get("/users", headers=auth).status_code == 403
    response = client.get("/users", headers=admin_auth)
    assert response.status_code == 200
    emails = {u["email"] for u in response.get_json()["users"]}
    assert emails == {"ada@example.com", "boss@example.com"}
    assert "password" not in response.get_json()["users"][0]


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}

def test_register_login_and_me(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "correct horse battery staple",
        },
    )
    assert response.status_code == 201
    assert response.json()["username"] == "alice"
    assert "hashed_password" not in response.json()

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "correct horse battery staple"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_invalid_login_is_rejected(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "correct horse battery staple",
        },
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "wrong password"},
    )
    assert response.status_code == 401


def test_duplicate_email_is_rejected(client):
    payload = {
        "username": "alice",
        "email": "alice@example.com",
        "password": "correct horse battery staple",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201

    payload["username"] = "alice2"
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


def test_swagger_uses_bearer_tokens_and_protected_endpoints_require_them(client):
    schema = client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["HTTPBearer"] == {
        "type": "http",
        "scheme": "bearer",
    }
    assert schema["paths"]["/api/v1/items"]["post"]["security"] == [{"HTTPBearer": []}]

    for headers in ({}, {"Authorization": "Bearer invalid"}):
        response = client.get("/api/v1/users/me", headers=headers)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"

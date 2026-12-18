def register_and_login(client, username, email):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "correct horse battery staple",
        },
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "correct horse battery staple"},
    )
    return response.json()["access_token"]


def test_registration_bootstraps_personal_organization(client):
    token = register_and_login(client, "alice", "alice@example.com")
    response = client.get(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "alice's workspace"


def test_user_can_select_only_organizations_they_belong_to(client):
    alice = register_and_login(client, "alice", "alice@example.com")
    bob = register_and_login(client, "bob", "bob@example.com")

    alice_orgs = client.get(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {alice}"},
    ).json()
    bob_orgs = client.get(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {bob}"},
    ).json()

    assert (
        client.get(
            "/api/v1/items",
            headers={
                "Authorization": f"Bearer {alice}",
                "X-Organization-ID": str(bob_orgs[0]["id"]),
            },
        ).status_code
        == 404
    )

    assert (
        client.get(
            "/api/v1/items",
            headers={
                "Authorization": f"Bearer {alice}",
                "X-Organization-ID": str(alice_orgs[0]["id"]),
            },
        ).status_code
        == 200
    )


def test_multiple_organizations_require_explicit_selection(client):
    token = register_and_login(client, "alice", "alice@example.com")
    created = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Second workspace"},
    )
    assert created.status_code == 201

    response = client.get(
        "/api/v1/items",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert "X-Organization-ID" in response.json()["detail"]


def test_items_are_scoped_to_the_selected_organization(client):
    token = register_and_login(client, "alice", "alice@example.com")
    first_org = client.get(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {token}"},
    ).json()[0]
    second_org = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Second workspace"},
    ).json()

    created = client.post(
        "/api/v1/items",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Organization-ID": str(first_org["id"]),
        },
        json={"name": "Tenant one item", "price_cents": 100},
    )
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert created.json()["organization_id"] == first_org["id"]

    hidden = client.get(
        f"/api/v1/items/{item_id}",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Organization-ID": str(second_org["id"]),
        },
    )
    assert hidden.status_code == 404

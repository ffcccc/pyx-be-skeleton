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


def test_items_are_isolated_by_owner(client):
    alice = register_and_login(client, "alice", "alice@example.com")
    bob = register_and_login(client, "bob", "bob@example.com")

    created = client.post(
        "/api/v1/items",
        headers={"Authorization": f"Bearer {alice}"},
        json={"name": "Alice item", "price_cents": 1250},
    )
    assert created.status_code == 201
    item_id = created.json()["id"]

    alice_items = client.get(
        "/api/v1/items",
        headers={"Authorization": f"Bearer {alice}"},
    )
    assert [item["id"] for item in alice_items.json()] == [item_id]

    bob_items = client.get(
        "/api/v1/items",
        headers={"Authorization": f"Bearer {bob}"},
    )
    assert bob_items.json() == []

    hidden = client.get(
        f"/api/v1/items/{item_id}",
        headers={"Authorization": f"Bearer {bob}"},
    )
    assert hidden.status_code == 404


def test_money_is_integer_cents(client):
    token = register_and_login(client, "alice", "alice@example.com")
    response = client.post(
        "/api/v1/items",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Book", "price_cents": 1999, "tax": "22.00"},
    )
    assert response.status_code == 201
    assert response.json()["price_cents"] == 1999

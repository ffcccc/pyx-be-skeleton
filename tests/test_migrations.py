from alembic.config import Config
from sqlalchemy import create_engine, text

from alembic import command
from app.core.config import get_settings


def test_existing_users_and_items_are_backfilled_into_personal_organizations(
    tmp_path,
    monkeypatch,
):
    database_url = f"sqlite:///{tmp_path / 'upgrade.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()

    config = Config("alembic.ini")
    command.upgrade(config, "0001_initial")

    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users (id, username, email, hashed_password) "
                    "VALUES (42, 'legacy-user', 'legacy@example.com', 'hashed')"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO items (id, owner_id, name, price_cents) "
                    "VALUES (100, 42, 'legacy item', 2500)"
                )
            )

        get_settings.cache_clear()
        command.upgrade(config, "head")

        with engine.connect() as connection:
            organization = (
                connection.execute(
                    text("SELECT id, slug FROM organizations WHERE slug = 'user-42-workspace'")
                )
                .mappings()
                .one()
            )
            membership = (
                connection.execute(
                    text(
                        "SELECT user_id, organization_id, role, status "
                        "FROM memberships WHERE user_id = 42"
                    )
                )
                .mappings()
                .one()
            )
            item = (
                connection.execute(text("SELECT organization_id FROM items WHERE id = 100"))
                .mappings()
                .one()
            )

        assert organization["id"] == membership["organization_id"]
        assert organization["slug"] == "user-42-workspace"
        assert membership["user_id"] == 42
        assert membership["role"] == "owner"
        assert membership["status"] == "active"
        assert item["organization_id"] == organization["id"]
    finally:
        engine.dispose()
        get_settings.cache_clear()

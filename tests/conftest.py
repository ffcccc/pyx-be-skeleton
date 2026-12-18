import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.database import get_db
from app.features.organizations.models import Permission, Role
from app.main import create_app
from app.models.base import Base


@pytest.fixture
def db() -> Generator[Session, None, None]:
    database_url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    engine_options = {"pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        engine_options["connect_args"] = {"check_same_thread": False}
        if database_url in {"sqlite://", "sqlite:///:memory:"}:
            engine_options["poolclass"] = StaticPool

    engine = create_engine(database_url, **engine_options)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = session_factory()
    try:
        _seed_authorization_catalog(session)
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def _seed_authorization_catalog(session: Session) -> None:
    # PostgreSQL CI runs Alembic before pytest against the same database.
    if session.scalar(select(Role.id).limit(1)) is not None:
        return

    descriptions = {
        "items.read": "Read items in the active organization",
        "items.create": "Create items in the active organization",
        "items.delete": "Delete owned items in the active organization",
        "organization.manage": "Manage organization settings and membership",
    }
    permissions = {
        code: Permission(code=code, description=description)
        for code, description in descriptions.items()
    }
    all_permissions = list(permissions.values())
    session.add_all(
        [
            *all_permissions,
            Role(name="owner", description="Organization owner", permissions=all_permissions),
            Role(
                name="admin", description="Organization administrator", permissions=all_permissions
            ),
            Role(
                name="member",
                description="Standard organization member",
                permissions=[permissions["items.read"], permissions["items.create"]],
            ),
        ]
    )
    session.commit()


@pytest.fixture
def client(db: Session) -> Generator[TestClient, None, None]:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

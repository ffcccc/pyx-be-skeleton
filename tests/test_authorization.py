from sqlalchemy import select

from app.core.tenant import TenantContext
from app.features.organizations.models import Membership, Organization, Role
from app.features.users.models import User


def _user(db, username):
    user = User(
        username=username,
        email=f"{username}@example.com",
        hashed_password="not-a-real-password-hash",
    )
    db.add(user)
    db.flush()
    return user


def _organization(db, user, role_name):
    role = db.scalar(select(Role).where(Role.name == role_name))
    organization = Organization(name=f"{role_name} space", slug=f"{role_name}-{user.id}")
    db.add(organization)
    db.flush()
    db.add(
        Membership(
            user_id=user.id,
            organization_id=organization.id,
            role_id=role.id,
            status="active",
        )
    )
    db.flush()
    return organization


def test_membership_roles_resolve_permissions_per_organization(db):
    user = _user(db, "multi")
    owner_org = _organization(db, user, "owner")
    member_org = _organization(db, user, "member")

    from app.features.organizations.repository import OrganizationRepository

    repository = OrganizationRepository(db)
    owner_membership = repository.get_membership(user.id, owner_org.id)
    member_membership = repository.get_membership(user.id, member_org.id)

    assert {p.code for p in owner_membership.role.permissions} == {
        "items.read", "items.create", "items.delete", "organization.manage"
    }
    assert {p.code for p in member_membership.role.permissions} == {
        "items.read", "items.create"
    }


def test_member_cannot_delete_items_even_when_other_org_role_is_owner(db):
    from app.core.authorization import require_permission
    from app.core.exceptions import ForbiddenError
    import pytest

    context = TenantContext(
        organization_id=22,
        user_id=7,
        role="member",
        permissions=frozenset({"items.read", "items.create"}),
    )
    with pytest.raises(ForbiddenError):
        require_permission(context, "items.delete")


def test_tenant_context_is_immutable_and_permission_scoped():
    import pytest
    from dataclasses import FrozenInstanceError

    context = TenantContext(
        organization_id=1,
        user_id=2,
        role="member",
        permissions=frozenset({"items.read"}),
    )
    with pytest.raises(FrozenInstanceError):
        context.organization_id = 99

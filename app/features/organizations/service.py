import re
from uuid import uuid4

from sqlalchemy.orm import Session

from app.features.organizations.models import Membership, Organization
from app.features.organizations.repository import OrganizationRepository


class OrganizationService:
    def __init__(self, organizations: OrganizationRepository, db: Session):
        self.organizations = organizations
        self.db = db

    def bootstrap_for_user(self, user_id: int, username: str) -> Organization:
        """Create a starter organization inside the registration transaction."""
        return self._create_for_user(user_id, f"{username}'s workspace", commit=False)

    def create_for_user(self, user_id: int, name: str) -> Organization:
        return self._create_for_user(user_id, name, commit=True)

    def list_for_user(self, user_id: int) -> list[Organization]:
        return self.organizations.list_for_user(user_id)

    def _create_for_user(self, user_id: int, name: str, commit: bool) -> Organization:
        slug_base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "organization"
        slug = f"{slug_base[:100]}-{uuid4().hex[:8]}"
        owner_role = self.organizations.get_role_by_name("owner")
        if owner_role is None:
            raise RuntimeError("Default owner role has not been seeded; run database migrations")
        organization = self.organizations.create(Organization(name=name, slug=slug, is_active=True))
        self.db.flush()
        self.organizations.add_membership(
            Membership(
                user_id=user_id,
                organization_id=organization.id,
                role_id=owner_role.id,
                status="active",
            )
        )
        if commit:
            self.db.commit()
            self.db.refresh(organization)
        return organization

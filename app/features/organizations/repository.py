from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.features.organizations.models import Membership, Organization, Role


class OrganizationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, organization: Organization) -> Organization:
        self.db.add(organization)
        return organization

    def add_membership(self, membership: Membership) -> Membership:
        self.db.add(membership)
        return membership

    def get_role_by_name(self, name: str) -> Role | None:
        return self.db.scalar(select(Role).where(Role.name == name))

    def list_for_user(self, user_id: int) -> list[Organization]:
        statement = (
            select(Organization)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(
                Membership.user_id == user_id,
                Membership.status == "active",
                Organization.is_active.is_(True),
            )
            .order_by(Organization.id)
        )
        return list(self.db.scalars(statement))

    def list_memberships_for_user(self, user_id: int) -> list[Membership]:
        statement = (
            select(Membership)
            .options(
                joinedload(Membership.organization),
                joinedload(Membership.role).selectinload(Role.permissions),
            )
            .where(Membership.user_id == user_id, Membership.status == "active")
            .order_by(Membership.organization_id)
        )
        return list(self.db.scalars(statement))

    def get_membership(self, user_id: int, organization_id: int) -> Membership | None:
        statement = (
            select(Membership)
            .options(
                joinedload(Membership.organization),
                joinedload(Membership.role).selectinload(Role.permissions),
            )
            .where(
                Membership.user_id == user_id,
                Membership.organization_id == organization_id,
            )
        )
        return self.db.scalar(statement)

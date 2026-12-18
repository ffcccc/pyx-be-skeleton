"""Add organizations, memberships and tenant scope to items.

Revision ID: 0002_multitenant_foundations
Revises: 0001_initial
"""

import sqlalchemy as sa

from alembic import op

revision = "0002_multitenant_foundations"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"], unique=True)

    op.create_table(
        "memberships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=30), server_default="owner", nullable=False),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "organization_id", name="uq_memberships_user_organization"),
    )
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"])
    op.create_index("ix_memberships_organization_id", "memberships", ["organization_id"])

    # Backfill one personal organization for each existing user before making
    # items.organization_id mandatory. This keeps existing item ownership intact.
    bind = op.get_bind()
    users = bind.execute(sa.text("SELECT id, username FROM users ORDER BY id")).mappings()
    for user in users:
        organization_id = bind.execute(
            sa.text(
                "INSERT INTO organizations (name, slug, is_active) "
                "VALUES (:name, :slug, :active) RETURNING id"
            ),
            {
                "name": f"{user['username']}'s workspace",
                "slug": f"user-{user['id']}-workspace",
                "active": True,
            },
        ).scalar_one()
        bind.execute(
            sa.text(
                "INSERT INTO memberships (user_id, organization_id, role, status) "
                "VALUES (:user_id, :organization_id, 'owner', 'active')"
            ),
            {"user_id": user["id"], "organization_id": organization_id},
        )

    op.add_column("items", sa.Column("organization_id", sa.Integer(), nullable=True))
    bind.execute(
        sa.text(
            "UPDATE items SET organization_id = ("
            "SELECT memberships.organization_id FROM memberships "
            "WHERE memberships.user_id = items.owner_id)"
        )
    )
    with op.batch_alter_table("items") as batch_op:
        batch_op.alter_column("organization_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key(
            "fk_items_organization_id_organizations",
            "organizations",
            ["organization_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_index("ix_items_organization_id", ["organization_id"])


def downgrade() -> None:
    with op.batch_alter_table("items") as batch_op:
        batch_op.drop_index("ix_items_organization_id")
        batch_op.drop_constraint(
            "fk_items_organization_id_organizations",
            type_="foreignkey",
        )
        batch_op.drop_column("organization_id")
    op.drop_index("ix_memberships_organization_id", table_name="memberships")
    op.drop_index("ix_memberships_user_id", table_name="memberships")
    op.drop_table("memberships")
    op.drop_index("ix_organizations_slug", table_name="organizations")
    op.drop_table("organizations")

"""Normalize organization membership roles and permissions.

Revision ID: 0003_roles_permissions
Revises: 0002_multitenant_foundations
"""

import sqlalchemy as sa

from alembic import op

revision = "0003_roles_permissions"
down_revision = "0002_multitenant_foundations"
branch_labels = None
depends_on = None

PERMISSIONS = [
    ("items.read", "Read items in the active organization"),
    ("items.create", "Create items in the active organization"),
    ("items.delete", "Delete owned items in the active organization"),
    ("organization.manage", "Manage organization settings and membership"),
]
ROLES = {
    "owner": ("Organization owner", [code for code, _ in PERMISSIONS]),
    "admin": ("Organization administrator", [code for code, _ in PERMISSIONS]),
    "member": ("Standard organization member", ["items.read", "items.create"]),
}


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(50), nullable=False, unique=True),
        sa.Column("description", sa.String(255), nullable=False),
    )
    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.String(255), nullable=False),
    )
    op.create_table(
        "role_permissions",
        sa.Column(
            "role_id",
            sa.Integer(),
            sa.ForeignKey("roles.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "permission_id",
            sa.Integer(),
            sa.ForeignKey("permissions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    bind = op.get_bind()
    for code, description in PERMISSIONS:
        bind.execute(
            sa.text("INSERT INTO permissions (code, description) VALUES (:code, :description)"),
            {"code": code, "description": description},
        )
    for name, (description, _) in ROLES.items():
        bind.execute(
            sa.text("INSERT INTO roles (name, description) VALUES (:name, :description)"),
            {"name": name, "description": description},
        )
    for role_name, (_, permission_codes) in ROLES.items():
        role_id = bind.execute(
            sa.text("SELECT id FROM roles WHERE name = :name"), {"name": role_name}
        ).scalar_one()
        for code in permission_codes:
            permission_id = bind.execute(
                sa.text("SELECT id FROM permissions WHERE code = :code"), {"code": code}
            ).scalar_one()
            bind.execute(
                sa.text(
                    "INSERT INTO role_permissions (role_id, permission_id) "
                    "VALUES (:role_id, :permission_id)"
                ),
                {"role_id": role_id, "permission_id": permission_id},
            )

    op.add_column("memberships", sa.Column("role_id", sa.Integer(), nullable=True))
    for legacy_name in ("owner", "admin", "member"):
        role_id = bind.execute(
            sa.text("SELECT id FROM roles WHERE name = :name"), {"name": legacy_name}
        ).scalar_one()
        bind.execute(
            sa.text("UPDATE memberships SET role_id = :role_id WHERE role = :legacy_name"),
            {"role_id": role_id, "legacy_name": legacy_name},
        )
    member_id = bind.execute(sa.text("SELECT id FROM roles WHERE name = 'member'")).scalar_one()
    bind.execute(
        sa.text("UPDATE memberships SET role_id = :role_id WHERE role_id IS NULL"),
        {"role_id": member_id},
    )
    with op.batch_alter_table("memberships") as batch_op:
        batch_op.alter_column("role_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key("fk_memberships_role_id_roles", "roles", ["role_id"], ["id"])
        batch_op.create_index("ix_memberships_role_id", ["role_id"])
        batch_op.drop_column("role")

    op.add_column(
        "users",
        sa.Column("is_platform_admin", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    bind.execute(sa.text("UPDATE users SET is_platform_admin = true WHERE role = 'admin'"))
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("role")


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("role", sa.String(30), nullable=False, server_default="user")
        )
    bind = op.get_bind()
    bind.execute(sa.text("UPDATE users SET role = 'admin' WHERE is_platform_admin = true"))
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("is_platform_admin")

    with op.batch_alter_table("memberships") as batch_op:
        batch_op.add_column(
            sa.Column("role", sa.String(30), nullable=False, server_default="member")
        )
    for name in ("owner", "admin", "member"):
        bind.execute(
            sa.text(
                "UPDATE memberships SET role = :name WHERE role_id = "
                "(SELECT id FROM roles WHERE name = :name)"
            ),
            {"name": name},
        )
    with op.batch_alter_table("memberships") as batch_op:
        batch_op.drop_index("ix_memberships_role_id")
        batch_op.drop_constraint("fk_memberships_role_id_roles", type_="foreignkey")
        batch_op.drop_column("role_id")
    op.drop_table("role_permissions")
    op.drop_table("permissions")
    op.drop_table("roles")

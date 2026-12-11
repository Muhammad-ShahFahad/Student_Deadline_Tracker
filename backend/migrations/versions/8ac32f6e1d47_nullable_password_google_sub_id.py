"""allow passwordless Google accounts

Revision ID: 8ac32f6e1d47
Revises: ed510440170b
Create Date: 2026-12-11 12:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8ac32f6e1d47"
down_revision: Union[str, Sequence[str], None] = "ed510440170b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(length=255),
            nullable=True,
        )
        batch_op.add_column(
            sa.Column("google_sub_id", sa.String(length=255), nullable=True),
        )
        batch_op.create_index(
            "ix_users_google_sub_id",
            ["google_sub_id"],
            unique=True,
        )


def downgrade() -> None:
    connection = op.get_bind()
    passwordless_users = connection.execute(
        sa.text("SELECT COUNT(*) FROM users WHERE hashed_password IS NULL"),
    ).scalar_one()
    if passwordless_users:
        raise RuntimeError(
            "Cannot downgrade while passwordless Google accounts exist.",
        )

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_google_sub_id")
        batch_op.drop_column("google_sub_id")
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(length=255),
            nullable=False,
        )

"""add pending email verification codes

Revision ID: f68a2d4c190b
Revises: 8ac32f6e1d47
Create Date: 2026-12-11 15:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f68a2d4c190b"
down_revision: Union[str, Sequence[str], None] = "8ac32f6e1d47"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "email_verifications" in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        "email_verifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_email_verifications_user_id"),
    )
    op.create_index(
        "ix_email_verifications_id",
        "email_verifications",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    if "email_verifications" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_table("email_verifications")

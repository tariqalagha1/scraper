"""Add run progress and error_message fields.

Revision ID: 20260322_0001
Revises:
Create Date: 2026-03-22 15:30:00
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20260322_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("runs", sa.Column("progress", sa.Integer(), nullable=False, server_default=sa.text("0")))
    op.add_column("runs", sa.Column("error_message", sa.Text(), nullable=True))
    op.execute(sa.text("UPDATE runs SET progress = 0 WHERE progress IS NULL"))
    op.execute(sa.text("UPDATE runs SET error_message = error WHERE error_message IS NULL AND error IS NOT NULL"))
    op.alter_column("runs", "progress", server_default=None)


def downgrade() -> None:
    op.drop_column("runs", "error_message")
    op.drop_column("runs", "progress")

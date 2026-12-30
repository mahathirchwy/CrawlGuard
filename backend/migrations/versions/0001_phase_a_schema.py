"""Create Phase A dataset and pipeline observability schema."""
from alembic import op

from app.db.base import Base
from app import models  # noqa: F401

revision = "0001_phase_a_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())

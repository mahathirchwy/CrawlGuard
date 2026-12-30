"""Initial schema revision retained for databases created during Phase A."""

revision = "0001_phase_a_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The original Phase A revision used metadata.create_all(). New installs
    # create the current schema in 0002; existing installs already have these
    # original tables and are upgraded there as well.
    pass


def downgrade() -> None:
    pass

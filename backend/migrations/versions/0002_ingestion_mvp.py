"""Add ingestion, incident, version and benchmark MVP fields."""
from alembic import op
import sqlalchemy as sa

from app.db.base import Base
from app import models  # noqa: F401

revision = "0002_ingestion_mvp"
down_revision = "0001_phase_a_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("companies"):
        Base.metadata.create_all(bind=bind)
        return

    for table_name in ("companies", "employees", "job_postings", "website_technologies", "mobile_apps", "developer_repositories"):
        existing = {column["name"] for column in sa.inspect(bind).get_columns(table_name)}
        if "source_updated_at" not in existing:
            op.add_column(table_name, sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True))
            op.create_index(f"ix_{table_name}_source_updated_at", table_name, ["source_updated_at"])

    batch_columns = {column["name"] for column in sa.inspect(bind).get_columns("ingestion_batches")}
    additions = (
        sa.Column("inserted_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplicate_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rejected_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("idempotency_key", sa.String(160), nullable=True),
        sa.Column("replay_of", sa.Uuid(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    for column in additions:
        if column.name not in batch_columns:
            op.add_column("ingestion_batches", column)
    if "idempotency_key" not in {index["name"] for index in sa.inspect(bind).get_indexes("ingestion_batches")}:
        op.create_index("uq_ingestion_idempotency_key", "ingestion_batches", ["idempotency_key"], unique=True)

    incident_columns = {column["name"] for column in sa.inspect(bind).get_columns("validation_incidents")}
    for column in (
        sa.Column("category", sa.String(60), nullable=False, server_default="validation"),
        sa.Column("record_id", sa.Uuid(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    ):
        if column.name not in incident_columns:
            op.add_column("validation_incidents", column)
    op.create_index("ix_validation_incidents_category", "validation_incidents", ["category"], if_not_exists=True)
    op.create_index("ix_validation_incidents_record_id", "validation_incidents", ["record_id"], if_not_exists=True)

    version_columns = {column["name"] for column in sa.inspect(bind).get_columns("record_versions")}
    for column in (
        sa.Column("change_type", sa.String(30), nullable=False, server_default="created"),
        sa.Column("before_snapshot", sa.JSON(), nullable=True),
    ):
        if column.name not in version_columns:
            op.add_column("record_versions", column)

    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("benchmark_runs"):
        op.drop_table("benchmark_runs")
    for table_name, column_names in (
        ("record_versions", ("before_snapshot", "change_type")),
        ("validation_incidents", ("resolved_at", "record_id", "category")),
        ("ingestion_batches", ("error_message", "payload", "replay_of", "idempotency_key", "attempt", "rejected_count", "duplicate_count", "updated_count", "inserted_count")),
        ("developer_repositories", ("source_updated_at",)),
        ("mobile_apps", ("source_updated_at",)),
        ("website_technologies", ("source_updated_at",)),
        ("job_postings", ("source_updated_at",)),
        ("employees", ("source_updated_at",)),
        ("companies", ("source_updated_at",)),
    ):
        if not sa.inspect(bind).has_table(table_name):
            continue
        existing = {column["name"] for column in sa.inspect(bind).get_columns(table_name)}
        with op.batch_alter_table(table_name) as batch:
            for column_name in column_names:
                if column_name in existing:
                    batch.drop_column(column_name)

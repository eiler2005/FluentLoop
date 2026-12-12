"""EPIC-31: isolate private conversation reports from assessed practice."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_epic31"
down_revision = "0004_epic25"
branch_labels = None
depends_on = None


def _create(name: str, *columns: sa.schema.SchemaItem) -> None:
    if not sa.inspect(op.get_bind()).has_table(name):
        op.create_table(
            name,
            sa.Column("id", sa.Integer, primary_key=True),
            *columns,
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def _owner(*, unique: bool = False) -> sa.Column:
    return sa.Column(
        "user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False, unique=unique
    )


def upgrade() -> None:
    _create(
        "talk_profiles",
        _owner(unique=True),
        sa.Column("revision", sa.Integer, nullable=False),
    )
    _create(
        "talk_connections",
        _owner(unique=True),
        sa.Column("subject", sa.String(256), unique=True),
        sa.Column("binding", sa.String(64), nullable=False, unique=True),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("review", sa.Boolean, nullable=False),
        sa.Column("challenge_hash", sa.String(64), unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("pending_subject", sa.String(256), unique=True),
        sa.Column("pending_scopes", sa.String(256)),
    )
    _create(
        "talk_reports",
        _owner(),
        sa.Column("session_ref", sa.String(128), nullable=False),
        sa.Column("connection", sa.String(128), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("receipt", sa.String(64), nullable=False, unique=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("local_day", sa.Date, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("payload", sa.JSON, nullable=False),
        sa.Column("context_ok", sa.Boolean, nullable=False),
        sa.UniqueConstraint("user_id", "session_ref", name="uq_talk_session"),
        sa.UniqueConstraint("user_id", "id", name="uq_talk_report_owner"),
    )
    _create(
        "talk_observations",
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("report_id", sa.Integer, nullable=False),
        sa.Column("turn", sa.String(64), nullable=False),
        sa.Column("key", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("heard", sa.String(160), nullable=False),
        sa.Column("better", sa.String(160), nullable=False),
        sa.Column("certainty", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id", "report_id"], ["talk_reports.user_id", "talk_reports.id"]
        ),
        sa.UniqueConstraint("report_id", "turn", name="uq_talk_observation_turn"),
    )
    _create(
        "talk_patterns",
        _owner(),
        sa.Column("key", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("confidence", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("event_count", sa.Integer, nullable=False),
        sa.Column("basis", sa.JSON, nullable=False),
        sa.UniqueConstraint("user_id", "key", "kind", name="uq_talk_pattern"),
    )
    for table, index, columns in (
        ("talk_reports", "ix_talk_reports_history", ["user_id", "status", "ended_at"]),
        (
            "talk_observations",
            "ix_talk_observations_rule",
            ["user_id", "key", "kind", "status"],
        ),
    ):
        indexes = sa.inspect(op.get_bind()).get_indexes(table)
        if index not in {i["name"] for i in indexes}:
            op.create_index(index, table, columns)


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    for name in (
        "talk_patterns",
        "talk_observations",
        "talk_reports",
        "talk_connections",
        "talk_profiles",
    ):
        if inspector.has_table(name):
            op.drop_table(name)

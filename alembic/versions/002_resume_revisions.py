"""Add resume_revisions table."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_resume_revisions"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "resume_revisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_description_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("original_text", sa.Text(), nullable=False),
        sa.Column("improved_text", sa.Text(), nullable=False),
        sa.Column("improved_parsed_data", postgresql.JSONB(), nullable=True),
        sa.Column("original_ats_score", sa.Float(), nullable=False),
        sa.Column("improved_ats_score", sa.Float(), nullable=False),
        sa.Column("ai_confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("job_match_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("recommendations", postgresql.JSONB(), nullable=True),
        sa.Column("missing_keywords", postgresql.JSONB(), nullable=True),
        sa.Column("comparison_data", postgresql.JSONB(), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_resume_revisions_resume_id", "resume_revisions", ["resume_id"])
    op.create_index("ix_resume_revisions_job_description_id", "resume_revisions", ["job_description_id"])
    op.create_index("ix_resume_revisions_user_id", "resume_revisions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_resume_revisions_user_id", table_name="resume_revisions")
    op.drop_index("ix_resume_revisions_job_description_id", table_name="resume_revisions")
    op.drop_index("ix_resume_revisions_resume_id", table_name="resume_revisions")
    op.drop_table("resume_revisions")

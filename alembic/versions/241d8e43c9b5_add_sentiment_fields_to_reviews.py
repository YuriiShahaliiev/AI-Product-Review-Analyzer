"""add sentiment fields to reviews

Revision ID: 241d8e43c9b5
Revises: 2879e4d88732
Create Date: 2026-12-09 17:25:57.936965

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "241d8e43c9b5"
down_revision: Union[str, Sequence[str], None] = "2879e4d88732"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


review_sentiment = postgresql.ENUM(
    "positive",
    "neutral",
    "negative",
    name="review_sentiment",
    create_type=False,
)


def upgrade() -> None:
    """Upgrade schema."""
    review_sentiment.create(op.get_bind(), checkfirst=True)

    op.add_column(
        "reviews",
        sa.Column(
            "sentiment",
            review_sentiment,
            nullable=True,
        ),
    )
    op.add_column(
        "reviews",
        sa.Column(
            "analyzed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("reviews", "analyzed_at")
    op.drop_column("reviews", "sentiment")

    review_sentiment.drop(op.get_bind(), checkfirst=True)

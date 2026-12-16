from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.apps.core.base_models import Base
from app.apps.reviews.enums import Sentiment


class Review(Base):
    __tablename__ = "reviews"

    __table_args__ = (
        CheckConstraint(
            "rating BETWEEN 1 AND 5",
            name="ck_reviews_rating",
        ),
        UniqueConstraint(
            "external_id",
            name="uq_reviews_external_id",
        ),
    )

    external_id: Mapped[str] = mapped_column(String(50))
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        index=True,
    )
    title: Mapped[str | None] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text)
    rating: Mapped[int] = mapped_column(SmallInteger)
    review_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )
    username: Mapped[str | None] = mapped_column(String(100))
    num_helpful: Mapped[int | None] = mapped_column(Integer)
    do_recommend: Mapped[bool | None] = mapped_column(Boolean)
    sentiment: Mapped[Sentiment | None] = mapped_column(
        Enum(
            Sentiment,
            name="review_sentiment",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=True,
    )

    analyzed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

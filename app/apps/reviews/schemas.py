from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.apps.core.base_schemas import (
    BaseSchema,
    PaginationSchema,
    SortingSchema,
)
from app.apps.reviews.enums import Sentiment


class ReviewSchema(BaseSchema):
    external_id: str
    product_id: int
    title: str | None
    text: str
    rating: int
    review_date: datetime | None
    username: str | None
    num_helpful: int | None
    do_recommend: bool | None
    sentiment: Sentiment | None
    analyzed_at: datetime | None


class ReviewFilterSchema(PaginationSchema, SortingSchema):
    rating: int | None = Field(default=None, ge=1, le=5)
    do_recommend: bool | None = None
    sentiment: Sentiment | None = None
    sort_by: Literal[
        "id",
        "rating",
        "review_date",
        "num_helpful",
        "created_at",
    ] = "id"


class ReviewQuerySchema(ReviewFilterSchema):
    product_id: int | None = Field(default=None, ge=1)


class ProductReviewQuerySchema(ReviewFilterSchema):
    limit: int = Field(default=500, ge=1, le=500)


class SentimentAnalysisResponse(BaseModel):
    sentiment: Sentiment


class ReviewSentimentSchema(BaseModel):
    review_id: int
    sentiment: Sentiment
    analyzed_at: datetime


class BatchSentimentResponse(BaseModel):
    processed: int = Field(ge=0)
    positive: int = Field(ge=0)
    neutral: int = Field(ge=0)
    negative: int = Field(ge=0)
    failed: int = Field(ge=0)

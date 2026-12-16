from typing import Literal

from pydantic import BaseModel

from app.apps.core.base_schemas import (
    BaseSchema,
    PaginationSchema,
    SortingSchema,
    UpdatedAtSchemaMixin,
)
from app.apps.llm.schemas import ProductSummarySchema


class ProductSchema(UpdatedAtSchemaMixin, BaseSchema):
    external_id: str
    name: str | None
    asins: str | None
    brand: str
    category: str
    categories: str
    manufacturer: str


class ProductQuerySchema(PaginationSchema, SortingSchema):
    brand: str | None = None
    category: str | None = None
    manufacturer: str | None = None

    sort_by: Literal[
        "id",
        "name",
        "brand",
        "category",
        "manufacturer",
        "created_at",
        "updated_at",
    ] = "id"


class SentimentStatisticsSchema(BaseModel):
    positive: int
    neutral: int
    negative: int


class ProductInsightsSchema(BaseModel):
    product_id: int
    total_reviews: int
    analyzed_reviews: int
    average_rating: float | None
    sentiment: SentimentStatisticsSchema
    analysis: ProductSummarySchema | None = None

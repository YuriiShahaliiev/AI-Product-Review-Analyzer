from typing import Literal

from app.apps.core.base_schemas import (
    BaseSchema,
    PaginationSchema,
    SortingSchema,
    UpdatedAtSchemaMixin,
)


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

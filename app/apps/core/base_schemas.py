from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class UpdatedAtSchemaMixin(BaseModel):
    updated_at: datetime


class PaginationSchema(BaseModel):
    limit: int = Field(default=20, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class SortingSchema(BaseModel):
    sort_order: Literal["asc", "desc"] = "asc"

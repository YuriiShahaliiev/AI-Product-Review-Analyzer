from enum import StrEnum

from pydantic import BaseModel, Field


class Sentiment(StrEnum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class ReviewAnalysisSchema(BaseModel):
    sentiment: Sentiment
    pros: list[str] = Field(description="Product advantages")
    cons: list[str] = Field(description="Product disadvantages")
    summary: str = Field(description="Short review summary")


class ProductSummarySchema(BaseModel):
    pros: list[str]
    cons: list[str]
    summary: str

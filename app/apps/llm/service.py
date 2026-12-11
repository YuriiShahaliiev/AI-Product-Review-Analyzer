import json

from app.apps.llm.client import get_openai_client
from app.apps.llm.prompt_builder import (
    PRODUCT_SUMMARY_PROMPT,
    REVIEW_ANALYSIS_PROMPT,
    SENTIMENT_ANALYSIS_PROMPT,
)
from app.apps.llm.schemas import (
    ProductSummarySchema,
    ReviewAnalysisSchema,
)
from app.apps.reviews.schemas import SentimentAnalysisResponse


async def analyze_review(
    text: str,
    title: str | None = None,
) -> ReviewAnalysisSchema:
    review_text = f"Title: {title or ''}\nReview: {text}"

    client = get_openai_client()

    return await client.analyze(
        instructions=REVIEW_ANALYSIS_PROMPT,
        text=review_text,
        response_schema=ReviewAnalysisSchema,
    )


async def analyze_sentiment(
    text: str,
    title: str | None = None,
) -> SentimentAnalysisResponse:
    review_text = f"Title: {title or ''}\nReview: {text}"

    client = get_openai_client()

    return await client.analyze(
        instructions=SENTIMENT_ANALYSIS_PROMPT,
        text=review_text,
        response_schema=SentimentAnalysisResponse,
    )


async def generate_product_summary(
    product_name: str | None,
    statistics: dict,
    reviews: list[dict],
) -> ProductSummarySchema:
    payload = {
        "product_name": product_name,
        "statistics": statistics,
        "sampled_reviews": reviews,
    }

    client = get_openai_client()

    return await client.analyze(
        instructions=PRODUCT_SUMMARY_PROMPT,
        text=json.dumps(
            payload,
            ensure_ascii=False,
            default=str,
        ),
        response_schema=ProductSummarySchema,
    )

from app.apps.llm.client import get_openai_client
from app.apps.llm.prompt_builder import (
    REVIEW_ANALYSIS_PROMPT,
    SENTIMENT_ANALYSIS_PROMPT,
)
from app.apps.llm.schemas import ReviewAnalysisSchema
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

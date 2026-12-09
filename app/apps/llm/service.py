from app.apps.llm.client import get_openai_client
from app.apps.llm.prompt_builder import REVIEW_ANALYSIS_PROMPT
from app.apps.llm.schemas import ReviewAnalysisSchema


async def analyze_review(
    text: str,
    title: str | None = None,
) -> ReviewAnalysisSchema:
    review_text = f"Title: {title or ''}\nReview: {text}"

    client = get_openai_client()

    return await client.analyze(
        instructions=REVIEW_ANALYSIS_PROMPT,
        text=review_text,
    )

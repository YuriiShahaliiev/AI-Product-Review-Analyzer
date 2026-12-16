from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.core.dependencies import get_async_session
from app.apps.reviews.repository import ReviewRepository
from app.apps.reviews.schemas import (
    BatchSentimentResponse,
    ReviewQuerySchema,
    ReviewSchema,
    ReviewSentimentSchema,
)
from app.apps.reviews.service import ReviewService

router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"],
)


@router.get("", response_model=list[ReviewSchema])
async def get_reviews(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    query: Annotated[ReviewQuerySchema, Query()],
):
    repository = ReviewRepository(session)
    return await repository.get_all(query)


@router.get("/{review_id}", response_model=ReviewSchema)
async def get_review(
    review_id: int,
    session: Annotated[AsyncSession, Depends(get_async_session)],
):
    repository = ReviewRepository(session)
    review = await repository.get_by_id(review_id)

    if review is None:
        raise HTTPException(
            status_code=404,
            detail="Review not found",
        )

    return review


@router.post(
    "/{review_id}/sentiment",
    response_model=ReviewSentimentSchema,
)
async def analyze_review_sentiment(
    review_id: int,
    session: Annotated[AsyncSession, Depends(get_async_session)],
):
    service = ReviewService(session)
    review = await service.analyze_review_sentiment(review_id)

    if review is None:
        raise HTTPException(
            status_code=404,
            detail="Review not found",
        )

    return ReviewSentimentSchema(
        review_id=review.id,
        sentiment=review.sentiment,
        analyzed_at=review.analyzed_at,
    )


@router.post(
    "/sentiment/batch",
    response_model=BatchSentimentResponse,
)
async def analyze_batch_sentiment(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    service = ReviewService(session)

    return await service.analyze_batch_sentiment(limit)

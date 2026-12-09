from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.core.dependencies import get_async_session
from app.apps.reviews.repository import ReviewRepository
from app.apps.reviews.schemas import (
    ReviewQuerySchema,
    ReviewSchema,
)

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

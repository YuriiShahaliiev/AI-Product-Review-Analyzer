from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.core.dependencies import get_async_session
from app.apps.products.repository import ProductRepository
from app.apps.products.schemas import (
    ProductInsightsSchema,
    ProductQuerySchema,
    ProductSchema,
)
from app.apps.products.service import ProductService
from app.apps.reviews.repository import ReviewRepository
from app.apps.reviews.schemas import (
    ProductReviewQuerySchema,
    ReviewSchema,
)

router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


@router.get("", response_model=list[ProductSchema])
async def get_products(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    query: Annotated[ProductQuerySchema, Query()],
):
    repository = ProductRepository(session)
    return await repository.get_all(query)


@router.get("/{product_id}", response_model=ProductSchema)
async def get_product(
    product_id: int,
    session: Annotated[AsyncSession, Depends(get_async_session)],
):
    repository = ProductRepository(session)
    product = await repository.get_by_id(product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return product


@router.get("/{product_id}/reviews", response_model=list[ReviewSchema])
async def get_product_reviews(
    product_id: int,
    session: Annotated[AsyncSession, Depends(get_async_session)],
    query: Annotated[ProductReviewQuerySchema, Query()],
):
    product_repository = ProductRepository(session)
    product = await product_repository.get_by_id(product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    review_repository = ReviewRepository(session)

    return await review_repository.get_by_product_id(
        product_id=product_id,
        query=query,
    )


@router.get(
    "/{product_id}/insights",
    response_model=ProductInsightsSchema,
)
async def get_product_insights(
    product_id: int,
    session: Annotated[AsyncSession, Depends(get_async_session)],
):
    service = ProductService(session)

    insights = await service.get_insights(product_id)

    if insights is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return insights


@router.post(
    "/{product_id}/insights/summary",
    response_model=ProductInsightsSchema,
)
async def generate_product_insights_summary(
    product_id: int,
    session: Annotated[AsyncSession, Depends(get_async_session)],
):
    service = ProductService(session)

    insights = await service.get_insights(
        product_id=product_id,
        include_summary=True,
    )

    if insights is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return insights

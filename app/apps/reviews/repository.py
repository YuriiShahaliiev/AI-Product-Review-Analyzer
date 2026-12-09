from datetime import UTC, datetime

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.core.query_utils import (
    apply_filters,
    apply_pagination,
    apply_sorting,
)
from app.apps.reviews.enums import Sentiment
from app.apps.reviews.models import Review
from app.apps.reviews.schemas import (
    ProductReviewQuerySchema,
    ReviewFilterSchema,
    ReviewQuerySchema,
)


class ReviewRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _apply_query(
        stmt: Select,
        query: ReviewFilterSchema,
    ) -> Select:
        conditions = []

        if query.rating is not None:
            conditions.append(Review.rating == query.rating)

        if query.do_recommend is not None:
            conditions.append(Review.do_recommend == query.do_recommend)

        if query.sentiment is not None:
            conditions.append(Review.sentiment == query.sentiment)

        stmt = apply_filters(stmt, conditions)

        sort_column = getattr(Review, query.sort_by)
        stmt = apply_sorting(stmt, sort_column, query.sort_order)

        if query.sort_by != "id":
            stmt = stmt.order_by(Review.id.asc())

        return apply_pagination(stmt, query.limit, query.offset)

    async def get_all(
        self,
        query: ReviewQuerySchema,
    ) -> list[Review]:
        stmt = select(Review)

        if query.product_id is not None:
            stmt = stmt.where(Review.product_id == query.product_id)

        stmt = self._apply_query(stmt, query)

        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_by_id(self, review_id: int) -> Review | None:
        return await self.session.get(Review, review_id)

    async def get_by_product_id(
        self,
        product_id: int,
        query: ProductReviewQuerySchema,
    ) -> list[Review]:
        stmt = select(Review).where(Review.product_id == product_id)

        stmt = self._apply_query(stmt, query)

        result = await self.session.scalars(stmt)
        return list(result.all())

    async def update_sentiment(
        self,
        review: Review,
        sentiment: Sentiment,
    ) -> Review:
        review.sentiment = sentiment
        review.analyzed_at = datetime.now(UTC)

        await self.session.flush()

        return review

    async def get_unanalyzed_reviews(
        self,
        limit: int,
    ) -> list[Review]:
        stmt = (
            select(Review)
            .where(Review.sentiment.is_(None))
            .order_by(Review.id.asc())
            .limit(limit)
        )

        result = await self.session.scalars(stmt)

        return list(result.all())

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.llm.service import analyze_sentiment
from app.apps.reviews.enums import Sentiment
from app.apps.reviews.models import Review
from app.apps.reviews.repository import ReviewRepository
from app.apps.reviews.schemas import BatchSentimentResponse

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ReviewRepository(session)

    async def analyze_review_sentiment(
        self,
        review_id: int,
    ) -> Review | None:
        review = await self.repository.get_by_id(review_id)

        if review is None:
            return None

        if review.sentiment is not None:
            return review

        result = await analyze_sentiment(
            text=review.text,
            title=review.title,
        )

        try:
            review = await self.repository.update_sentiment(
                review=review,
                sentiment=result.sentiment,
            )

            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        await self.session.refresh(review)

        return review

    async def analyze_batch_sentiment(
        self,
        limit: int,
    ) -> BatchSentimentResponse:
        reviews = await self.repository.get_unanalyzed_reviews(limit)
        review_ids = [review.id for review in reviews]

        counts = {
            Sentiment.POSITIVE: 0,
            Sentiment.NEUTRAL: 0,
            Sentiment.NEGATIVE: 0,
        }

        failed = 0

        for review_id in review_ids:
            try:
                review = await self.analyze_review_sentiment(review_id)

                if review is None or review.sentiment is None:
                    failed += 1
                    continue

                counts[review.sentiment] += 1

            except Exception:
                await self.session.rollback()
                logger.exception(
                    "Sentiment analysis failed for review %s",
                    review_id,
                )
                failed += 1

        return BatchSentimentResponse(
            processed=sum(counts.values()),
            positive=counts[Sentiment.POSITIVE],
            neutral=counts[Sentiment.NEUTRAL],
            negative=counts[Sentiment.NEGATIVE],
            failed=failed,
        )

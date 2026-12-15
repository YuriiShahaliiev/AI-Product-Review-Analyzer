from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.llm.schemas import ProductSummarySchema
from app.apps.llm.service import generate_product_summary
from app.apps.products.repository import ProductRepository
from app.apps.products.schemas import (
    ProductInsightsSchema,
    SentimentStatisticsSchema,
)
from app.apps.reviews.enums import Sentiment
from app.apps.reviews.repository import ReviewRepository


class ProductService:
    REVIEWS_PER_SENTIMENT = 20
    MAX_REVIEW_LENGTH = 1000

    def __init__(self, session: AsyncSession):
        self.session = session
        self.product_repository = ProductRepository(session)
        self.review_repository = ReviewRepository(session)

    async def _prepare_sampled_reviews(
        self,
        product_id: int,
    ) -> list[dict]:
        sampled_reviews = []

        for sentiment in Sentiment:
            reviews = await self.review_repository.get_reviews_by_sentiment(
                product_id=product_id,
                sentiment=sentiment,
                limit=self.REVIEWS_PER_SENTIMENT,
            )

            for review in reviews:
                sampled_reviews.append(
                    {
                        "sentiment": sentiment.value,
                        "rating": review.rating,
                        "text": review.text[: self.MAX_REVIEW_LENGTH],
                    }
                )

        return sampled_reviews

    async def get_insights(
        self,
        product_id: int,
        include_summary: bool = False,
    ) -> ProductInsightsSchema | None:
        product = await self.product_repository.get_by_id(product_id)

        if product is None:
            return None

        statistics = await self.review_repository.get_review_statistics(
            product_id
        )

        analysis = None

        if include_summary and statistics["analyzed_reviews"] > 0:
            if (
                product.analysis_summary is not None
                and product.analyzed_reviews_count
                == statistics["analyzed_reviews"]
            ):
                analysis = ProductSummarySchema.model_validate(
                    product.analysis_summary
                )
            else:
                sampled_reviews = await self._prepare_sampled_reviews(
                    product_id
                )

                if sampled_reviews:
                    analysis = await generate_product_summary(
                        product_name=product.name,
                        statistics=statistics,
                        reviews=sampled_reviews,
                    )

                    try:
                        await self.product_repository.update_analysis_summary(
                            product=product,
                            summary=analysis,
                            analyzed_reviews_count=statistics[
                                "analyzed_reviews"
                            ],
                        )

                        await self.session.commit()
                    except Exception:
                        await self.session.rollback()
                        raise

        return ProductInsightsSchema(
            product_id=product_id,
            total_reviews=statistics["total_reviews"],
            analyzed_reviews=statistics["analyzed_reviews"],
            average_rating=statistics["average_rating"],
            sentiment=SentimentStatisticsSchema(
                positive=statistics["positive"],
                neutral=statistics["neutral"],
                negative=statistics["negative"],
            ),
            analysis=analysis,
        )

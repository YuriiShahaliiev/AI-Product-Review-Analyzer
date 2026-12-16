import asyncio
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import create_engine, select, update

from app.apps.llm.client import OpenAIClient
from app.apps.llm.prompt_builder import (
    REVIEW_ANALYSIS_PROMPT,
    SENTIMENT_ANALYSIS_PROMPT,
)
from app.apps.llm.schemas import (
    ProductSummarySchema,
    ReviewAnalysisSchema,
    Sentiment,
)
from app.apps.llm.service import analyze_review, analyze_sentiment
from app.apps.products.models import Product
from app.apps.reviews.models import Review
from app.apps.reviews.schemas import SentimentAnalysisResponse
from app.main import app
from app.settings import settings

client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_products():
    response = client.get("/products", params={"brand": "Sony"})

    assert response.status_code == 200

    products = response.json()

    assert len(products) == 1
    assert products[0]["external_id"] == "TEST-P001"
    assert products[0]["name"] == "Wireless Headphones"
    assert products[0]["brand"] == "Sony"


def test_get_product_reviews():
    response = client.get("/products", params={"brand": "Sony"})

    assert response.status_code == 200

    product_id = response.json()[0]["id"]

    response = client.get(
        f"/products/{product_id}/reviews",
        params={"sort_by": "rating", "sort_order": "desc"},
    )

    assert response.status_code == 200

    reviews = response.json()

    assert len(reviews) == 2
    assert reviews[0]["rating"] == 5
    assert reviews[1]["rating"] == 2
    assert all(review["product_id"] == product_id for review in reviews)


def test_invalid_product_limit():
    response = client.get("/products", params={"limit": 0})

    assert response.status_code == 422


def test_invalid_review_rating():
    response = client.get("/reviews", params={"rating": 6})

    assert response.status_code == 422


def test_review_analysis_schema():
    analysis = ReviewAnalysisSchema(
        sentiment="positive",
        pros=["Battery life"],
        cons=["Slow charging"],
        summary="Good product with slow charging.",
    )

    assert analysis.sentiment == Sentiment.POSITIVE
    assert analysis.pros == ["Battery life"]
    assert analysis.cons == ["Slow charging"]
    assert analysis.summary == "Good product with slow charging."


def test_invalid_sentiment():
    with pytest.raises(ValidationError):
        ReviewAnalysisSchema(
            sentiment="unknown",
            pros=[],
            cons=[],
            summary="Invalid sentiment.",
        )


def test_openai_client(monkeypatch):
    monkeypatch.setattr(
        settings,
        "OPENAI_API_KEY",
        SecretStr("test-api-key"),
    )

    expected = ReviewAnalysisSchema(
        sentiment="positive",
        pros=["Battery life"],
        cons=[],
        summary="Good battery life.",
    )

    mock_response = Mock(
        status="completed",
        output_parsed=expected,
    )

    with patch("app.apps.llm.client.AsyncOpenAI") as mock_openai:
        mock_parse = AsyncMock(return_value=mock_response)
        mock_openai.return_value.responses.parse = mock_parse

        client = OpenAIClient()

        result = asyncio.run(
            client.analyze(
                instructions=REVIEW_ANALYSIS_PROMPT,
                text="Great battery life.",
                response_schema=ReviewAnalysisSchema,
            )
        )
        assert result == expected

        mock_parse.assert_awaited_once_with(
            model=settings.OPENAI_MODEL,
            instructions=REVIEW_ANALYSIS_PROMPT,
            input="Great battery life.",
            text_format=ReviewAnalysisSchema,
            max_output_tokens=settings.OPENAI_MAX_OUTPUT_TOKENS,
            store=False,
        )


def test_analyze_review_service():
    expected = ReviewAnalysisSchema(
        sentiment="negative",
        pros=[],
        cons=["Screen quality"],
        summary="Poor screen quality.",
    )

    with patch("app.apps.llm.service.get_openai_client") as mock_get_client:
        mock_client = mock_get_client.return_value
        mock_client.analyze = AsyncMock(return_value=expected)

        result = asyncio.run(
            analyze_review(
                text="The screen is terrible.",
                title="Bad screen",
            )
        )

        assert result == expected

        mock_get_client.assert_called_once_with()

    mock_client.analyze.assert_awaited_once_with(
        instructions=REVIEW_ANALYSIS_PROMPT,
        text="Title: Bad screen\nReview: The screen is terrible.",
        response_schema=ReviewAnalysisSchema,
    )


@pytest.mark.parametrize(
    "sentiment",
    ["positive", "neutral", "negative"],
)
def test_sentiment_analysis_schema(sentiment):
    result = SentimentAnalysisResponse(sentiment=sentiment)

    assert result.sentiment == sentiment


def test_analyze_sentiment_service():
    expected = SentimentAnalysisResponse(
        sentiment="positive",
    )

    with patch("app.apps.llm.service.get_openai_client") as mock_get_client:
        mock_client = mock_get_client.return_value
        mock_client.analyze = AsyncMock(return_value=expected)

        result = asyncio.run(
            analyze_sentiment(
                text="Great battery life.",
                title="Great product",
            )
        )

        assert result == expected

        mock_get_client.assert_called_once_with()

        mock_client.analyze.assert_awaited_once_with(
            instructions=SENTIMENT_ANALYSIS_PROMPT,
            text="Title: Great product\nReview: Great battery life.",
            response_schema=SentimentAnalysisResponse,
        )


@pytest.fixture
def unanalyzed_review():
    response = client.get("/reviews", params={"limit": 1})

    assert response.status_code == 200
    assert response.json()

    review = response.json()[0]
    review_id = review["id"]

    engine = create_engine(settings.DATABASE_URL)

    def reset_sentiment():
        with engine.begin() as connection:
            connection.execute(
                update(Review)
                .where(Review.id == review_id)
                .values(
                    sentiment=None,
                    analyzed_at=None,
                )
            )

    try:
        reset_sentiment()
        yield review
    finally:
        try:
            reset_sentiment()
        finally:
            engine.dispose()


@pytest.fixture
def unanalyzed_product(unanalyzed_review):
    product_id = unanalyzed_review["product_id"]

    engine = create_engine(settings.DATABASE_URL)

    def reset_analysis():
        with engine.begin() as connection:
            connection.execute(
                update(Product)
                .where(Product.id == product_id)
                .values(
                    analysis_summary=None,
                    analyzed_at=None,
                    analyzed_reviews_count=None,
                )
            )

    try:
        reset_analysis()
        yield unanalyzed_review
    finally:
        try:
            reset_analysis()
        finally:
            engine.dispose()


def test_analyze_review_sentiment(unanalyzed_review):
    review_id = unanalyzed_review["id"]

    expected = SentimentAnalysisResponse(
        sentiment="positive",
    )

    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
        return_value=expected,
    ) as mock_analyze:
        response = client.post(f"/reviews/{review_id}/sentiment")

        assert response.status_code == 200

        result = response.json()

        assert result["review_id"] == review_id
        assert result["sentiment"] == "positive"
        assert result["analyzed_at"] is not None

        mock_analyze.assert_awaited_once_with(
            text=unanalyzed_review["text"],
            title=unanalyzed_review["title"],
        )


def test_sentiment_persistence(unanalyzed_review):
    review_id = unanalyzed_review["id"]

    expected = SentimentAnalysisResponse(
        sentiment="negative",
    )

    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
        return_value=expected,
    ):
        response = client.post(f"/reviews/{review_id}/sentiment")

        assert response.status_code == 200

        analysis = response.json()

    response = client.get(f"/reviews/{review_id}")

    assert response.status_code == 200

    review = response.json()

    assert review["sentiment"] == "negative"
    assert review["analyzed_at"] == analysis["analyzed_at"]


def test_cached_sentiment(unanalyzed_review):
    review_id = unanalyzed_review["id"]

    expected = SentimentAnalysisResponse(
        sentiment="neutral",
    )

    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
        return_value=expected,
    ) as mock_analyze:
        first_response = client.post(f"/reviews/{review_id}/sentiment")

        second_response = client.post(f"/reviews/{review_id}/sentiment")

        assert first_response.status_code == 200
        assert second_response.status_code == 200

        assert first_response.json()["sentiment"] == "neutral"
        assert first_response.json() == second_response.json()

        mock_analyze.assert_awaited_once()


def test_analyze_review_not_found():
    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
    ) as mock_analyze:
        response = client.post("/reviews/999999999/sentiment")

        assert response.status_code == 404
        assert response.json() == {
            "detail": "Review not found",
        }

        mock_analyze.assert_not_awaited()


def test_sentiment_filtering(unanalyzed_review):
    review_id = unanalyzed_review["id"]

    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
    ) as mock_analyze:
        mock_analyze.return_value = SentimentAnalysisResponse(
            sentiment=Sentiment.POSITIVE,
        )

        response = client.post(f"/reviews/{review_id}/sentiment")

    assert response.status_code == 200

    response = client.get(
        "/reviews",
        params={"sentiment": "positive"},
    )

    assert response.status_code == 200

    reviews = response.json()

    assert any(review["id"] == review_id for review in reviews)
    assert all(review["sentiment"] == "positive" for review in reviews)


def test_batch_sentiment_analysis(unanalyzed_review):
    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
    ) as mock_analyze:
        mock_analyze.return_value = SentimentAnalysisResponse(
            sentiment=Sentiment.POSITIVE,
        )

        response = client.post(
            "/reviews/sentiment/batch",
            params={"limit": 1},
        )

    assert response.status_code == 200
    assert response.json() == {
        "processed": 1,
        "positive": 1,
        "neutral": 0,
        "negative": 0,
        "failed": 0,
    }

    mock_analyze.assert_awaited_once()

    response = client.get(f"/reviews/{unanalyzed_review['id']}")

    assert response.status_code == 200
    assert response.json()["sentiment"] == "positive"


def test_get_product_insights():
    response = client.get("/products", params={"brand": "Sony"})

    assert response.status_code == 200

    product_id = response.json()[0]["id"]

    with patch(
        "app.apps.products.service.generate_product_summary",
        new_callable=AsyncMock,
    ) as mock_summary:
        response = client.get(f"/products/{product_id}/insights")

    assert response.status_code == 200

    result = response.json()

    assert result["product_id"] == product_id
    assert result["total_reviews"] == 2
    assert result["average_rating"] == 3.5
    assert result["analysis"] is None

    assert result["analyzed_reviews"] == sum(result["sentiment"].values())

    mock_summary.assert_not_awaited()


def test_product_insights_not_found():
    response = client.get("/products/999999999/insights")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Product not found",
    }


def test_generate_product_summary(unanalyzed_product):
    review_id = unanalyzed_product["id"]
    product_id = unanalyzed_product["product_id"]

    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
        return_value=SentimentAnalysisResponse(
            sentiment="positive",
        ),
    ):
        response = client.post(f"/reviews/{review_id}/sentiment")

    assert response.status_code == 200

    expected = ProductSummarySchema(
        pros=["Good sound quality"],
        cons=["Limited battery life"],
        summary="Customers appreciate the sound quality.",
    )

    with patch(
        "app.apps.products.service.generate_product_summary",
        new_callable=AsyncMock,
        return_value=expected,
    ) as mock_summary:
        response = client.post(f"/products/{product_id}/insights/summary")

    assert response.status_code == 200

    result = response.json()

    assert result["product_id"] == product_id
    assert result["analyzed_reviews"] >= 1
    assert result["sentiment"]["positive"] >= 1
    assert result["analysis"] == expected.model_dump()

    mock_summary.assert_awaited_once()


def test_product_summary_not_found():
    with patch(
        "app.apps.products.service.generate_product_summary",
        new_callable=AsyncMock,
    ) as mock_summary:
        response = client.post("/products/999999999/insights/summary")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Product not found",
    }

    mock_summary.assert_not_awaited()


def test_product_summary_persistence(unanalyzed_product):
    review_id = unanalyzed_product["id"]
    product_id = unanalyzed_product["product_id"]

    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
        return_value=SentimentAnalysisResponse(
            sentiment="positive",
        ),
    ):
        response = client.post(f"/reviews/{review_id}/sentiment")

    assert response.status_code == 200

    expected = ProductSummarySchema(
        pros=["Good sound quality"],
        cons=["Limited battery life"],
        summary="Good headphones with limited battery life.",
    )

    with patch(
        "app.apps.products.service.generate_product_summary",
        new_callable=AsyncMock,
        return_value=expected,
    ):
        response = client.post(f"/products/{product_id}/insights/summary")

    assert response.status_code == 200

    engine = create_engine(settings.DATABASE_URL)

    try:
        with engine.connect() as connection:
            result = connection.execute(
                select(
                    Product.analysis_summary,
                    Product.analyzed_at,
                    Product.analyzed_reviews_count,
                ).where(Product.id == product_id)
            ).one()

        assert result.analysis_summary == expected.model_dump()
        assert result.analyzed_at is not None
        assert (
            result.analyzed_reviews_count
            == response.json()["analyzed_reviews"]
        )
    finally:
        engine.dispose()


def test_product_summary_reuse(unanalyzed_product):
    review_id = unanalyzed_product["id"]
    product_id = unanalyzed_product["product_id"]

    with patch(
        "app.apps.reviews.service.analyze_sentiment",
        new_callable=AsyncMock,
        return_value=SentimentAnalysisResponse(
            sentiment="positive",
        ),
    ):
        response = client.post(f"/reviews/{review_id}/sentiment")

    assert response.status_code == 200

    expected = ProductSummarySchema(
        pros=["Good sound quality"],
        cons=[],
        summary="Customers appreciate the sound quality.",
    )

    with patch(
        "app.apps.products.service.generate_product_summary",
        new_callable=AsyncMock,
        return_value=expected,
    ) as mock_summary:
        first_response = client.post(
            f"/products/{product_id}/insights/summary"
        )

        second_response = client.post(
            f"/products/{product_id}/insights/summary"
        )

        get_response = client.get(f"/products/{product_id}/insights")

        assert first_response.status_code == 200
        assert second_response.status_code == 200
        assert get_response.status_code == 200

        assert first_response.json()["analysis"] == expected.model_dump()
        assert first_response.json() == second_response.json()
        assert first_response.json() == get_response.json()

        mock_summary.assert_awaited_once()


def test_product_summary_invalidation(unanalyzed_product):
    review_id = unanalyzed_product["id"]
    product_id = unanalyzed_product["product_id"]

    engine = create_engine(settings.DATABASE_URL)

    try:
        with engine.begin() as connection:
            second_review = connection.execute(
                select(
                    Review.id,
                    Review.sentiment,
                    Review.analyzed_at,
                )
                .where(
                    Review.product_id == product_id,
                    Review.id != review_id,
                )
                .limit(1)
            ).one()

            second_review_id = second_review.id

            connection.execute(
                update(Review)
                .where(Review.id == second_review_id)
                .values(
                    sentiment=None,
                    analyzed_at=None,
                )
            )

        first_summary = ProductSummarySchema(
            pros=["Good sound quality"],
            cons=[],
            summary="Positive customer feedback.",
        )

        second_summary = ProductSummarySchema(
            pros=["Good sound quality"],
            cons=["Limited battery life"],
            summary="Mixed customer feedback.",
        )

        with (
            patch(
                "app.apps.reviews.service.analyze_sentiment",
                new_callable=AsyncMock,
                side_effect=[
                    SentimentAnalysisResponse(sentiment="positive"),
                    SentimentAnalysisResponse(sentiment="negative"),
                ],
            ),
            patch(
                "app.apps.products.service.generate_product_summary",
                new_callable=AsyncMock,
                side_effect=[first_summary, second_summary],
            ) as mock_summary,
        ):
            response = client.post(f"/reviews/{review_id}/sentiment")
            assert response.status_code == 200

            first_response = client.post(
                f"/products/{product_id}/insights/summary"
            )

            assert first_response.status_code == 200
            assert (
                first_response.json()["analysis"] == first_summary.model_dump()
            )

            response = client.post(f"/reviews/{second_review_id}/sentiment")
            assert response.status_code == 200

            second_response = client.post(
                f"/products/{product_id}/insights/summary"
            )

            assert second_response.status_code == 200
            assert (
                second_response.json()["analysis"]
                == second_summary.model_dump()
            )

            assert (
                second_response.json()["analyzed_reviews"]
                == first_response.json()["analyzed_reviews"] + 1
            )

            assert mock_summary.await_count == 2

        with engine.connect() as connection:
            result = connection.execute(
                select(
                    Product.analysis_summary,
                    Product.analyzed_reviews_count,
                ).where(Product.id == product_id)
            ).one()

        assert result.analysis_summary == second_summary.model_dump()
        assert (
            result.analyzed_reviews_count
            == second_response.json()["analyzed_reviews"]
        )

    finally:
        try:
            if "second_review" in locals():
                with engine.begin() as connection:
                    connection.execute(
                        update(Review)
                        .where(Review.id == second_review.id)
                        .values(
                            sentiment=second_review.sentiment,
                            analyzed_at=second_review.analyzed_at,
                        )
                    )
        finally:
            engine.dispose()

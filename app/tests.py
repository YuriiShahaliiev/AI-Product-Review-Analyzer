import asyncio
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from app.apps.llm.client import OpenAIClient
from app.apps.llm.prompt_builder import REVIEW_ANALYSIS_PROMPT
from app.apps.llm.schemas import ReviewAnalysisSchema, Sentiment
from app.apps.llm.service import analyze_review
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
        )

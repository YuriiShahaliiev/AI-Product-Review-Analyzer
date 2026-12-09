from fastapi.testclient import TestClient

from app.main import app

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

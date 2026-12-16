from fastapi import FastAPI

from app.apps.products.router import router as products_router
from app.apps.reviews.router import router as reviews_router
from app.settings import settings

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)

app.include_router(products_router)
app.include_router(reviews_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}

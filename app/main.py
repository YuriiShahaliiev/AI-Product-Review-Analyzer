from fastapi import FastAPI

from app.settings import settings

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}

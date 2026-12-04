from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class CoreSettings(BaseSettings):
    APP_NAME: str = "AI Product Review Analyzer"
    DEBUG: bool = False


class DatabaseSettings(BaseSettings):
    DATABASE_URL: str


class Settings(CoreSettings, DatabaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

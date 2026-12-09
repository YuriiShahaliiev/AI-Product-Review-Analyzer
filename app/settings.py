from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class CoreSettings(BaseSettings):
    APP_NAME: str = "AI Product Review Analyzer"
    DEBUG: bool = False


class DatabaseSettings(BaseSettings):
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None


class LLMSettings(BaseSettings):
    OPENAI_API_KEY: SecretStr | None = None
    OPENAI_MODEL: str = "gpt-6-luna"
    OPENAI_TIMEOUT: float = 30.0
    OPENAI_MAX_RETRIES: int = 1
    OPENAI_MAX_OUTPUT_TOKENS: int = 500


class Settings(CoreSettings, DatabaseSettings, LLMSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

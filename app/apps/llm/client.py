from functools import lru_cache

from openai import AsyncOpenAI
from pydantic import BaseModel

from app.settings import settings


class OpenAIClient:
    def __init__(self) -> None:
        if settings.OPENAI_API_KEY is None:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY.get_secret_value(),
            timeout=settings.OPENAI_TIMEOUT,
            max_retries=settings.OPENAI_MAX_RETRIES,
        )

    async def analyze[T: BaseModel](
        self,
        instructions: str,
        text: str,
        response_schema: type[T],
    ) -> T:
        response = await self.client.responses.parse(
            model=settings.OPENAI_MODEL,
            instructions=instructions,
            input=text,
            text_format=response_schema,
            max_output_tokens=settings.OPENAI_MAX_OUTPUT_TOKENS,
            store=False,
        )

        if response.status != "completed" or response.output_parsed is None:
            raise RuntimeError(
                "OpenAI returned an incomplete or invalid response"
            )

        return response.output_parsed


@lru_cache
def get_openai_client() -> OpenAIClient:
    return OpenAIClient()

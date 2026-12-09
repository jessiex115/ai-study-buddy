"""Provider contract, local configuration, and adapters."""
import os
from dataclasses import dataclass
from typing import Literal, Protocol

import logging
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .prompts import TASKS, Task


class Settings(BaseModel):
    model: str = Field(default="gemini-3.5-flash-lite", pattern=r"^gemini-[a-z0-9.-]{1,64}$")
    temperature: float | None = Field(default=None, ge=0, le=2)
    timeout_ms: int = Field(default=20000, ge=100, le=60000)
    max_output_tokens: int = Field(default=4096, ge=128, le=8192)
    attempts: int = Field(default=2, ge=1, le=3)

    @classmethod
    def load(cls) -> "Settings":
        return cls(**{k: os.environ["STUDYBUDDY_LLM_" + k.upper()] for k in cls.model_fields
                      if "STUDYBUDDY_LLM_" + k.upper() in os.environ})


class Request(BaseModel):
    operation: Literal["probe", "assessment", "report"]
    evidence: list[str] = Field(default_factory=list, max_length=9)


@dataclass(frozen=True)
class Reply:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class Provider(Protocol):
    name: str
    available: bool

    def generate(self, request: Request, settings: Settings) -> Reply: ...


class ProviderError(Exception):
    pass


class Gemini:
    name = "gemini"

    def __init__(self, key: str):
        self._key = key
        self.available = bool(key)

    def generate(self, request: Request, settings: Settings) -> Reply:
        task: Task = TASKS[request.operation]
        try:
            client = genai.Client(api_key=self._key, http_options=types.HttpOptions(
                timeout=settings.timeout_ms, retry_options=types.HttpRetryOptions(attempts=1)))
            try:
                response = client.models.generate_content(
                    model=settings.model, contents=request.model_dump_json(include={"evidence"}) if request.evidence else "{}",
                    config=types.GenerateContentConfig(system_instruction=task.instructions,
                        response_mime_type="application/json", response_json_schema=task.schema.model_json_schema(),
                        temperature=settings.temperature, max_output_tokens=settings.max_output_tokens))
                usage = getattr(response, "usage_metadata", None)
                return Reply(response.text or "", getattr(usage, "prompt_token_count", None),
                             getattr(usage, "candidates_token_count", None), getattr(usage, "total_token_count", None))
            finally:
                try:
                    client.close()
                except Exception:
                    logging.getLogger(__name__).warning("Gemini client cleanup failed")
        except Exception as error:
            code = getattr(error, "code", None)
            category = {401:"authentication", 403:"authentication", 429:"rate_limit", 408:"timeout", 504:"timeout"}.get(code, "provider_failure")
            if isinstance(error, TimeoutError) or type(error).__name__ in {"ReadTimeout","ConnectTimeout","WriteTimeout","PoolTimeout"}:
                category = "timeout"
            raise ProviderError(category) from None


class MockProvider:
    name = "mock"
    available = True

    def __init__(self, replies: list[Reply | ProviderError]):
        self.replies = iter(replies)

    def generate(self, request: Request, settings: Settings) -> Reply:
        result = next(self.replies)
        if isinstance(result, ProviderError):
            raise result
        return result

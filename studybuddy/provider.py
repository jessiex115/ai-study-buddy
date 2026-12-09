"""Gemini text generation boundary."""
from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"

def generate_ai_text(prompt: str, api_key: str, thinking_level: str = "low") -> str:
    """Generate text using Gemini's generateContent API."""



    if not api_key:
        raise RuntimeError(
            "Gemini API key not configured in Streamlit Secrets"
        )

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=20000,
            retry_options=types.HttpRetryOptions(attempts=1)
        ),
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(
                thinking_level=thinking_level
            )
        ),
    )

    return response.text or ""

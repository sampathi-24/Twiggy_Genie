import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from google import genai
from google.genai import types
from app.core.config import settings


def test_gemini_connection():
    if not settings.GEMINI_API_KEY:
        print("ERROR: Gemini API key is missing.")
        return

    print("Initializing Gemini client...")

    client = genai.Client(
        api_key=settings.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=30000),
    )

    print(f"Testing model: {settings.GEMINI_MODEL}")
    print("Sending a small request...")

    try:
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents="Reply with only: Twiggy Genie is ready!",
            config=types.GenerateContentConfig(
                max_output_tokens=30,
            ),
        )

        print("\nGemini response:")
        print(response.text)
        print("\nSUCCESS: Gemini API is working!")

    except Exception as error:
        print("\nGemini API request failed.")
        print(f"Error type: {type(error).__name__}")
        print(f"Details: {error}")


if __name__ == "__main__":
    test_gemini_connection()
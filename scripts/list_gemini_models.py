import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from google import genai
from app.core.config import settings


def main():
    if not settings.GEMINI_API_KEY:
        print("ERROR: Gemini API key is missing.")
        return

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    print("Checking available Gemini models...\n")

    try:
        for model in client.models.list():
            actions = getattr(model, "supported_actions", []) or []

            if "generateContent" in actions:
                print(f"Model: {model.name}")
                print(f"Supported actions: {actions}")
                print("-" * 50)

    except Exception as error:
        print(f"Model listing failed: {type(error).__name__}")
        print(error)


if __name__ == "__main__":
    main()
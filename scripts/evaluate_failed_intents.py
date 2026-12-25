
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.evaluate_genie import (
    DATA_FILE,
    evaluate_intent,
    build_error_result,
    save_reports,
)

TARGET_IDS = {"17", "24", "34", "38"}


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        intents = json.load(file)

    selected_intents = [
        intent
        for intent in intents
        if str(intent.get("id")) in TARGET_IDS
    ]

    found_ids = {str(intent.get("id")) for intent in selected_intents}
    missing_ids = TARGET_IDS - found_ids

    if missing_ids:
        raise RuntimeError(
            f"These intent IDs were not found: {sorted(missing_ids)}"
        )

    print("=" * 65)
    print("TWIGGY GENIE - FAILED INTENTS RE-EVALUATION")
    print("=" * 65)
    print(f"Selected intents: {len(selected_intents)}")
    print(f"Intent IDs: {', '.join(sorted(found_ids))}")
    print("Order placement: DISABLED")
    print("=" * 65)

    results = []

    for index, intent in enumerate(selected_intents, start=1):
        print(f"\nProgress: {index}/{len(selected_intents)}")
        started = time.perf_counter()

        try:
            result = evaluate_intent(intent)
        except Exception as error:
            elapsed = time.perf_counter() - started
            print(f"ERROR: {error}")
            result = build_error_result(intent, error, elapsed)

        results.append(result)

    save_reports(results)


if __name__ == "__main__":
    main()

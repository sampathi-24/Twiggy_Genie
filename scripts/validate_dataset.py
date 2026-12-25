
import csv
import json
from collections import Counter
from pathlib import Path

# Project directories
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"


def load_json(filename):
    path = DATA_DIR / filename
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_csv(filename):
    path = DATA_DIR / filename
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def check_unique_ids(records, label):
    ids = [record["id"] for record in records]
    duplicates = [item for item, count in Counter(ids).items() if count > 1]

    if duplicates:
        print(f"FAIL: Duplicate {label} IDs: {duplicates[:5]}")
        return False

    print(f"PASS: All {label} IDs are unique.")
    return True


def main():
    errors = []

    print("=" * 55)
    print("       TWIGGY GENIE DATASET VALIDATION")
    print("=" * 55)

    # Load JSON files
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")
    intents = load_json("intents.json")

    # Load CSV files
    restaurants_csv = load_csv("restaurants.csv")
    dishes_csv = load_csv("dishes.csv")

    print("\n1. RECORD COUNTS")
    print("-" * 55)

    print(f"Restaurants JSON: {len(restaurants)}")
    print(f"Restaurants CSV:  {len(restaurants_csv)}")
    print(f"Dishes JSON:      {len(dishes)}")
    print(f"Dishes CSV:       {len(dishes_csv)}")
    print(f"Sample intents:   {len(intents)}")

    expected_counts = [
        (len(restaurants), 120, "Restaurants JSON"),
        (len(restaurants_csv), 120, "Restaurants CSV"),
        (len(dishes), 3000, "Dishes JSON"),
        (len(dishes_csv), 3000, "Dishes CSV"),
        (len(intents), 40, "Intents"),
    ]

    for actual, expected, label in expected_counts:
        if actual != expected:
            errors.append(
                f"{label}: expected {expected}, found {actual}"
            )

    print("\n2. ID VALIDATION")
    print("-" * 55)

    if not check_unique_ids(restaurants, "restaurant"):
        errors.append("Duplicate restaurant IDs")

    if not check_unique_ids(dishes, "dish"):
        errors.append("Duplicate dish IDs")

    restaurant_ids = {r["id"] for r in restaurants}
    dish_ids = {d["id"] for d in dishes}

    if "R001" not in restaurant_ids or "R120" not in restaurant_ids:
        errors.append("Restaurant ID range is incorrect")
    else:
        print("PASS: Restaurant ID boundaries are correct.")

    if "D0001" not in dish_ids or "D3000" not in dish_ids:
        errors.append("Dish ID range is incorrect")
    else:
        print("PASS: Dish ID boundaries are correct.")

    # Check JSON and CSV ID consistency
    if restaurant_ids != {r["id"] for r in restaurants_csv}:
        errors.append("Restaurant JSON/CSV IDs do not match")
    else:
        print("PASS: Restaurant JSON and CSV IDs match.")

    if dish_ids != {d["id"] for d in dishes_csv}:
        errors.append("Dish JSON/CSV IDs do not match")
    else:
        print("PASS: Dish JSON and CSV IDs match.")

    print("\n3. DISH-RESTAURANT RELATIONSHIPS")
    print("-" * 55)

    dish_counts = Counter(d["restaurant_id"] for d in dishes)

    missing_restaurants = {
        d["restaurant_id"] for d in dishes
    } - restaurant_ids

    if missing_restaurants:
        errors.append(
            f"Dishes reference unknown restaurants: {missing_restaurants}"
        )
    else:
        print("PASS: Every dish references an existing restaurant.")

    incorrect_counts = {
        restaurant_id: count
        for restaurant_id, count in dish_counts.items()
        if count != 25
    }

    if len(dish_counts) != 120 or incorrect_counts:
        errors.append(
            f"Expected 25 dishes per restaurant. "
            f"Incorrect counts: {incorrect_counts}"
        )
    else:
        print("PASS: Every restaurant has exactly 25 dishes.")

    print("\n4. CITY VALIDATION")
    print("-" * 55)

    cities = sorted({r["city"] for r in restaurants})

    print(f"Cities found ({len(cities)}): {', '.join(cities)}")

    if len(cities) != 6:
        errors.append(f"Expected 6 cities, found {len(cities)}")

    print("\n5. REQUIRED FIELD VALIDATION")
    print("-" * 55)

    restaurant_fields = {
        "id", "name", "city", "cuisine", "description",
        "lat", "lng", "rating", "open_hours",
        "is_open", "price_band"
    }

    dish_fields = {
        "id", "restaurant_id", "name", "veg_type",
        "jain_friendly", "spice_level", "allergens",
        "price", "prep_minutes", "rating"
    }

    intent_fields = {"id", "profile", "text", "expect"}

    for label, records, required in [
        ("Restaurant", restaurants, restaurant_fields),
        ("Dish", dishes, dish_fields),
        ("Intent", intents, intent_fields),
    ]:
        missing = required - set(records[0].keys())

        if missing:
            errors.append(f"{label} missing fields: {missing}")
        else:
            print(f"PASS: {label} required fields are present.")

    print("\n" + "=" * 55)

    if errors:
        print("DATASET VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
    else:
        print("ALL DATASET VALIDATIONS PASSED!")
        print("Official dataset is ready for development.")

    print("=" * 55)


if __name__ == "__main__":
    main()

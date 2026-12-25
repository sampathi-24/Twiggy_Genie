
import json
import sys
from pathlib import Path

from sqlalchemy import select

# Add project root to Python path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.core.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish


DATA_DIR = BASE_DIR / "data"


def load_json(filename):
    file_path = DATA_DIR / filename

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    print("Creating database tables...")

    Base.metadata.create_all(bind=engine)

    restaurants_data = load_json("restaurants.json")
    dishes_data = load_json("dishes.json")

    db = SessionLocal()

    try:
        print("Loading restaurants...")

        existing_restaurant_ids = set(
            db.scalars(select(Restaurant.id)).all()
        )

        new_restaurants = [
            Restaurant(**restaurant)
            for restaurant in restaurants_data
            if restaurant["id"] not in existing_restaurant_ids
        ]

        db.add_all(new_restaurants)
        db.commit()

        print(f"Restaurants inserted: {len(new_restaurants)}")

        print("Loading dishes...")

        existing_dish_ids = set(
            db.scalars(select(Dish.id)).all()
        )

        new_dishes = [
            Dish(**dish)
            for dish in dishes_data
            if dish["id"] not in existing_dish_ids
        ]

        db.add_all(new_dishes)
        db.commit()

        print(f"Dishes inserted: {len(new_dishes)}")

        restaurant_count = db.query(Restaurant).count()
        dish_count = db.query(Dish).count()

        print("\nDatabase seeding completed!")
        print(f"Total restaurants: {restaurant_count}")
        print(f"Total dishes: {dish_count}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()

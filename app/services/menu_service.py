from sqlalchemy.orm import Session

from app.models import Dish, Restaurant, User
from app.services.allergen_service import allergens_conflict


def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    user: User,
    max_price: int | None = None,
):
    """Return menu dishes permitted by diet, Jain preference, allergens and price."""
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

    if not restaurant:
        return None

    dishes = (
        db.query(Dish)
        .filter(Dish.restaurant_id == restaurant_id)
        .all()
    )

    allowed_types = {
        "veg": ["veg"],
        "jain": ["veg"],
        "eggetarian": ["veg", "egg"],
        "nonveg": ["veg", "egg", "nonveg"],
    }
    permitted_types = allowed_types.get(user.diet, [])
    filtered_dishes = []

    for dish in dishes:
        if dish.veg_type not in permitted_types:
            continue

        if user.diet == "jain" and not dish.jain_friendly:
            continue

        if allergens_conflict(user.allergens, dish.allergens):
            continue

        if max_price is not None and dish.price > max_price:
            continue

        filtered_dishes.append(dish)

    return sorted(
        filtered_dishes,
        key=lambda dish: dish.rating,
        reverse=True,
    )

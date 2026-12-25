from sqlalchemy.orm import Session

from app.models import Restaurant, Dish


def search_restaurants(
    db: Session,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    is_open: bool | None = None,
    max_price_band: int | None = None,
    diet: str | None = None,
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(
            Restaurant.city.ilike(city.strip())
        )

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    if is_open is not None:
        query = query.filter(
            Restaurant.is_open == is_open
        )

    if max_price_band is not None:
        query = query.filter(
            Restaurant.price_band <= max_price_band
        )

    if diet in ("veg", "jain"):
        query = query.filter(
            Restaurant.dishes.any(
                Dish.veg_type == "veg"
            )
        )

    if diet == "jain":
        query = query.filter(
            Restaurant.dishes.any(
                Dish.jain_friendly.is_(True)
            )
        )

    return query.order_by(
        Restaurant.rating.desc()
    ).all()
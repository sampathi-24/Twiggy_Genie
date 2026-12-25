from sqlalchemy.orm import Session, joinedload

from app.models import Cart, CartItem, Dish, User
from app.services.allergen_service import allergens_conflict


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = (
        db.query(Cart)
        .filter(
            Cart.user_id == user.id,
            Cart.status == "active",
        )
        .first()
    )

    if cart:
        return cart

    cart = Cart(user_id=user.id, status="active")
    db.add(cart)
    db.commit()
    db.refresh(cart)
    return cart


def validate_dish_for_user(dish: Dish, user: User):
    allowed_types = {
        "veg": ["veg"],
        "jain": ["veg"],
        "eggetarian": ["veg", "egg"],
        "nonveg": ["veg", "egg", "nonveg"],
    }

    if dish.veg_type not in allowed_types.get(user.diet, []):
        raise ValueError("Dish does not match your dietary preference")

    if user.diet == "jain" and not dish.jain_friendly:
        raise ValueError("This dish is not Jain-friendly")

    if allergens_conflict(user.allergens, dish.allergens):
        raise ValueError("Dish contains an allergen from your profile")


def get_cart(db: Session, user: User):
    cart = get_or_create_cart(db, user)
    cart = (
        db.query(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.dish))
        .filter(Cart.id == cart.id)
        .first()
    )

    items = []
    for item in cart.items:
        items.append({
            "dish_id": item.dish_id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "total_price": item.quantity * item.unit_price,
        })

    return {
        "cart_id": cart.id,
        "items": items,
        "item_count": sum(item["quantity"] for item in items),
        "subtotal": sum(item["total_price"] for item in items),
    }


def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
):
    if quantity < 1 or quantity > 20:
        raise ValueError("Quantity must be between 1 and 20")

    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise ValueError("Dish not found")

    validate_dish_for_user(dish, user)
    cart = get_or_create_cart(db, user)

    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id,
        )
        .first()
    )

    if cart_item:
        if cart_item.quantity + quantity > 20:
            raise ValueError("Maximum quantity per dish is 20")
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
            unit_price=dish.price,
        )
        db.add(cart_item)

    db.commit()
    return get_cart(db, user)


def update_cart_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int,
):
    if quantity < 1 or quantity > 20:
        raise ValueError("Quantity must be between 1 and 20")

    cart = get_or_create_cart(db, user)
    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
        .first()
    )

    if not cart_item:
        raise ValueError("Dish is not in your cart")

    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise ValueError("Dish not found")

    validate_dish_for_user(dish, user)
    cart_item.quantity = quantity
    db.commit()
    return get_cart(db, user)


def remove_from_cart(
    db: Session,
    user: User,
    dish_id: str,
):
    cart = get_or_create_cart(db, user)
    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
        .first()
    )

    if not cart_item:
        raise ValueError("Dish is not in your cart")

    db.delete(cart_item)
    db.commit()
    return get_cart(db, user)


def clear_cart(db: Session, user: User):
    cart = get_or_create_cart(db, user)
    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
    db.commit()
    return get_cart(db, user)

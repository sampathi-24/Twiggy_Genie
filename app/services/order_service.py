
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session, joinedload

from app.models import (
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation,
    Restaurant,
    User,
)
from app.services.cart_service import validate_dish_for_user


SIMULATED_DELIVERY_FEE = 30
SIMULATED_TRAVEL_MINUTES = 20
CONFIRMATION_EXPIRY_MINUTES = 5
ADDITIONAL_CONFIRMATION_LIMIT = 2000


def preview_order(
    db: Session,
    user: User,
    delivery_address: str | None = None,
):
    cart = (
        db.query(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish)
        )
        .filter(
            Cart.user_id == user.id,
            Cart.status == "active",
        )
        .first()
    )

    if not cart or not cart.items:
        raise ValueError("Your cart is empty")

    restaurant_ids = {
        item.dish.restaurant_id
        for item in cart.items
    }

    if len(restaurant_ids) != 1:
        raise ValueError(
            "Please order from one restaurant at a time"
        )

    restaurant_id = next(iter(restaurant_ids))

    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

    if not restaurant:
        raise ValueError("Restaurant not found")

    if not restaurant.is_open:
        raise ValueError("This restaurant is currently unavailable")

    # Always use the authenticated user's saved profile address.
    # Ignore addresses supplied by Gemini or restaurant data.
    address = (user.address or "").strip()

    if not address:
        raise ValueError(
            "Please provide a delivery address before ordering"
        )

    items = []
    subtotal = 0
    maximum_prep_minutes = 0

    for cart_item in cart.items:
        dish = cart_item.dish

        validate_dish_for_user(dish, user)

        item_total = cart_item.quantity * cart_item.unit_price

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": cart_item.quantity,
            "unit_price": cart_item.unit_price,
            "total_price": item_total,
        })

        subtotal += item_total
        maximum_prep_minutes = max(
            maximum_prep_minutes,
            dish.prep_minutes,
        )

    delivery_fee = SIMULATED_DELIVERY_FEE
    total_amount = subtotal + delivery_fee

    estimated_delivery_minutes = (
        maximum_prep_minutes + SIMULATED_TRAVEL_MINUTES
    )

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES)
    )

    confirmation = OrderConfirmation(
        user_id=user.id,
        cart_id=cart.id,
        restaurant_id=restaurant.id,
        delivery_address=address,
        items=items,
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total_amount=total_amount,
        estimated_delivery_minutes=estimated_delivery_minutes,
        expires_at=expires_at,
    )

    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)

    return {
        "confirmation_id": confirmation.id,
        "expires_in_seconds": CONFIRMATION_EXPIRY_MINUTES * 60,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": items,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total_amount": total_amount,
        "estimated_delivery_minutes": estimated_delivery_minutes,
        "delivery_address": address,
    }


def place_order(
    db: Session,
    user: User,
    confirmation_id: str,
    confirm_over_2000: bool = False,
):
    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.id == confirmation_id,
            OrderConfirmation.user_id == user.id,
        )
        .first()
    )

    if not confirmation:
        raise ValueError("Invalid order confirmation ID")

    if confirmation.used_at is not None:
        raise ValueError(
            "This confirmation ID has already been used"
        )

    now = datetime.now(timezone.utc)
    expiry = confirmation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if now >= expiry:
        raise ValueError("Order confirmation has expired")

    cart = (
        db.query(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish)
        )
        .filter(
            Cart.id == confirmation.cart_id,
            Cart.user_id == user.id,
            Cart.status == "active",
        )
        .first()
    )

    if not cart or not cart.items:
        raise ValueError(
            "Your cart is no longer available. Please preview again."
        )

    current_items = [
        {
            "dish_id": item.dish_id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "total_price": item.quantity * item.unit_price,
        }
        for item in cart.items
    ]

    if current_items != confirmation.items:
        raise ValueError(
            "Your cart has changed. Please preview your order again."
        )

    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == confirmation.restaurant_id)
        .first()
    )

    if not restaurant or not restaurant.is_open:
        raise ValueError(
            "This restaurant is currently unavailable"
        )

    if len({
        item.dish.restaurant_id
        for item in cart.items
    }) != 1:
        raise ValueError(
            "Please order from one restaurant at a time"
        )

    for cart_item in cart.items:
        validate_dish_for_user(cart_item.dish, user)

    # Ensure the saved address has not changed since preview.
    current_address = (user.address or "").strip()

    if not current_address:
        raise ValueError(
            "Please provide a delivery address before ordering"
        )

    if confirmation.delivery_address != current_address:
        raise ValueError(
            "Your saved delivery address has changed. Please preview again."
        )

    if (
        confirmation.total_amount > ADDITIONAL_CONFIRMATION_LIMIT
        and not confirm_over_2000
    ):
        raise ValueError(
            "Additional confirmation is required for orders above ₹2,000"
        )

    try:
        order = Order(
            user_id=user.id,
            restaurant_id=confirmation.restaurant_id,
            status="PLACED",
            delivery_address=current_address,
            subtotal=confirmation.subtotal,
            delivery_fee=confirmation.delivery_fee,
            total_amount=confirmation.total_amount,
            estimated_delivery_minutes=(
                confirmation.estimated_delivery_minutes
            ),
        )

        db.add(order)
        db.flush()

        for item in confirmation.items:
            order_item = OrderItem(
                order_id=order.id,
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                total_price=item["total_price"],
            )

            db.add(order_item)

        confirmation.used_at = now
        cart.status = "checked_out"

        db.commit()
        db.refresh(order)

        return {
            "order_id": order.id,
            "restaurant_id": order.restaurant_id,
            "status": order.status,
            "delivery_address": order.delivery_address,
            "items": confirmation.items,
            "subtotal": order.subtotal,
            "delivery_fee": order.delivery_fee,
            "total_amount": order.total_amount,
            "estimated_delivery_minutes": (
                order.estimated_delivery_minutes
            ),
        }

    except Exception:
        db.rollback()
        raise


from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.models import Order


STATUS_TIMELINE = [
    (0, "PLACED"),
    (10, "ACCEPTED"),
    (20, "PREPARING"),
    (40, "OUT_FOR_DELIVERY"),
    (60, "DELIVERED"),
]


def update_order_status(order: Order):
    # Never change a cancelled or delivered order.
    if order.status in ("CANCELLED", "DELIVERED"):
        return order.status

    now = datetime.now(timezone.utc)
    created_at = order.created_at

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    elapsed_seconds = (now - created_at).total_seconds()

    new_status = "PLACED"

    for threshold, status in STATUS_TIMELINE:
        if elapsed_seconds >= threshold:
            new_status = status

    order.status = new_status

    return order.status


def get_order_response(order: Order):
    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "delivery_address": order.delivery_address,
        "items": [
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "total_price": item.total_price,
            }
            for item in order.items
        ],
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "total_amount": order.total_amount,
        "estimated_delivery_minutes": (
            order.estimated_delivery_minutes
        ),
    }


def track_order(
    db: Session,
    user_id: str,
    order_id: str,
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(
            Order.id == order_id,
            Order.user_id == user_id,
        )
        .first()
    )

    if not order:
        raise ValueError("Order not found")

    update_order_status(order)

    db.commit()
    db.refresh(order)

    return get_order_response(order)


def cancel_order(
    db: Session,
    user_id: str,
    order_id: str,
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(
            Order.id == order_id,
            Order.user_id == user_id,
        )
        .first()
    )

    if not order:
        raise ValueError("Order not found")

    update_order_status(order)

    if order.status == "CANCELLED":
        raise ValueError("This order is already cancelled")

    if order.status == "DELIVERED":
        raise ValueError("Delivered orders cannot be cancelled")

    if order.status == "OUT_FOR_DELIVERY":
        raise ValueError(
            "Orders cannot be cancelled after they are out for delivery"
        )

    order.status = "CANCELLED"

    db.commit()
    db.refresh(order)

    return get_order_response(order)

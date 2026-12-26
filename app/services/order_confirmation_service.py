
import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import User, OrderConfirmation
from app.services.order_service import (
    place_order as place_order_service,
)
from app.services.pending_order_service import (
    get_pending_order,
    update_additional_confirmation,
    clear_pending_order,
)


AFFIRMATIVE_MESSAGES = {
    "yes",
    "yes please",
    "confirm",
    "confirm order",
    "place order",
    "place it",
    "proceed",
    "go ahead",
    "go ahead and place the order",
    "i confirm",
    "i approve",
    "please place the order",
    "yes i explicitly confirm place my order",
}

NEGATIVE_MESSAGES = {
    "no",
    "no thanks",
    "no thank you",
    "no cancel it",
    "no cancel the order",
    "no don't place it",
    "no do not place it",
    "no don't place the order",
    "no do not place the order",
    "don't place it",
    "do not place it",
    "don't place the order",
    "do not place the order",
    "don't confirm",
    "do not confirm",
    "cancel",
    "cancel it",
    "cancel order",
    "cancel the order",
    "reject",
    "reject order",
}


def normalize_message(message: str) -> str:
    """Normalize punctuation and whitespace for confirmation matching."""
    message = message.lower().strip()
    message = re.sub(r"[^\w\s']", " ", message)
    message = re.sub(r"\s+", " ", message)
    return message.strip()


def confirm_pending_order(
    db: Session,
    user: User,
    user_message: str,
):
    """Process explicit approval or rejection of a pending order."""

    message = normalize_message(user_message)

    # A negative response only clears the pending preview.
    # It must never call the actual cancel_order tool.
    if message in NEGATIVE_MESSAGES:
        clear_pending_order(db, user.id)

        return {
            "status": "cancelled",
            "message": "Order confirmation cancelled. No order was placed.",
        }

    if message not in AFFIRMATIVE_MESSAGES:
        return {
            "status": "confirmation_required",
            "message": (
                "Please reply with a clear Yes to approve "
                "the displayed order preview."
            ),
        }

    pending = get_pending_order(db, user.id)

    if not pending:
        raise ValueError(
            "No pending order preview was found. Please preview again."
        )

    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.id == pending.confirmation_id,
            OrderConfirmation.user_id == user.id,
        )
        .first()
    )

    if not confirmation:
        clear_pending_order(db, user.id)
        raise ValueError(
            "Order preview not found. Please preview again."
        )

    if confirmation.used_at is not None:
        clear_pending_order(db, user.id)
        raise ValueError("This order preview has already been used.")

    now = datetime.now(timezone.utc)
    expiry = confirmation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if now >= expiry:
        clear_pending_order(db, user.id)
        raise ValueError(
            "Order preview expired. Please preview your cart again."
        )

    # Orders above ₹2,000 need two separate approvals.
    if confirmation.total_amount > 2000:
        if not pending.awaiting_additional_confirmation:
            update_additional_confirmation(
                db=db,
                pending=pending,
                required=True,
            )

            return {
                "status": "additional_confirmation_required",
                "total_amount": confirmation.total_amount,
                "message": (
                    f"Your order total is ₹{confirmation.total_amount}, "
                    "which exceeds ₹2,000. "
                    "Please explicitly confirm again to place this order."
                ),
            }

        order = place_order_service(
            db=db,
            user=user,
            confirmation_id=confirmation.id,
            confirm_over_2000=True,
        )

    else:
        order = place_order_service(
            db=db,
            user=user,
            confirmation_id=confirmation.id,
            confirm_over_2000=False,
        )

    clear_pending_order(db, user.id)

    return {
        "status": "placed",
        "message": "Your order has been placed successfully.",
        "order": order,
    }

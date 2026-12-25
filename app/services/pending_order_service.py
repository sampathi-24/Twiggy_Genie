from sqlalchemy.orm import Session

from app.models import PendingOrderAction


def save_pending_order(
    db: Session,
    user_id: str,
    confirmation_id: str,
):
    """Save or replace the user's pending order confirmation."""

    pending = (
        db.query(PendingOrderAction)
        .filter(PendingOrderAction.user_id == user_id)
        .first()
    )

    if pending:
        pending.confirmation_id = confirmation_id
        pending.awaiting_additional_confirmation = False
    else:
        pending = PendingOrderAction(
            user_id=user_id,
            confirmation_id=confirmation_id,
            awaiting_additional_confirmation=False,
        )
        db.add(pending)

    db.commit()
    db.refresh(pending)

    return pending


def get_pending_order(db: Session, user_id: str):
    """Get the authenticated user's pending order."""

    return (
        db.query(PendingOrderAction)
        .filter(PendingOrderAction.user_id == user_id)
        .first()
    )


def update_additional_confirmation(
    db: Session,
    pending: PendingOrderAction,
    required: bool,
):
    """Update whether an additional confirmation is required."""

    pending.awaiting_additional_confirmation = required
    db.commit()
    db.refresh(pending)

    return pending


def clear_pending_order(db: Session, user_id: str):
    """Remove the user's pending order after completion or cancellation."""

    pending = get_pending_order(db, user_id)

    if pending:
        db.delete(pending)
        db.commit()

    return True
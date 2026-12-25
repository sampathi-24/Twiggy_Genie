import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User

from app.services.genie_agent import (
    run_genie_agent,
    GeminiQuotaError,
    GeminiUnavailableError,
)

from app.services.pending_order_service import (
    get_pending_order,
    clear_pending_order,
)

from app.services.order_confirmation_service import (
    AFFIRMATIVE_MESSAGES,
    NEGATIVE_MESSAGES,
    normalize_message,
    confirm_pending_order,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/genie",
    tags=["Genie"],
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login",
)


class GenieChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=2000,
    )


def find_genie_error(exc):
    """Find Gemini-specific errors inside nested exception groups."""
    if isinstance(exc, (GeminiQuotaError, GeminiUnavailableError)):
        return exc

    if isinstance(exc, BaseExceptionGroup):
        for nested_exception in exc.exceptions:
            found = find_genie_error(nested_exception)
            if found is not None:
                return found

    cause = exc.__cause__
    if cause is not None:
        found = find_genie_error(cause)
        if found is not None:
            return found

    context = exc.__context__
    if context is not None:
        found = find_genie_error(context)
        if found is not None:
            return found

    return None


@router.post("/chat")
async def genie_chat(
    request: GenieChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    token: str = Depends(oauth2_scheme),
):
    message = request.message.strip()
    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    normalized = normalize_message(message)
    pending = get_pending_order(db=db, user_id=current_user.id)

    # Preserve the existing explicit confirmation/rejection workflow.
    if pending and (
        normalized in AFFIRMATIVE_MESSAGES
        or normalized in NEGATIVE_MESSAGES
    ):
        try:
            result = confirm_pending_order(
                db=db,
                user=current_user,
                user_message=message,
            )

            if result["status"] == "placed":
                order = result["order"]
                return {
                    "reply": result["message"],
                    "status": result["status"],
                    "order": {
                        "order_id": order.id,
                        "status": order.status,
                        "delivery_address": order.delivery_address,
                        "subtotal": order.subtotal,
                        "delivery_fee": order.delivery_fee,
                        "total_amount": order.total_amount,
                        "estimated_delivery_minutes": order.estimated_delivery_minutes,
                        "items": [
                            {
                                "dish_name": item.dish_name,
                                "quantity": item.quantity,
                                "unit_price": item.unit_price,
                                "total_price": item.total_price,
                            }
                            for item in order.items
                        ],
                    },
                }

            return {
                "reply": result["message"],
                "status": result["status"],
                "total_amount": result.get("total_amount"),
            }

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            ) from exc

    # An unrelated message invalidates the previous preview as before.
    if pending:
        clear_pending_order(db=db, user_id=current_user.id)

    try:
        result = await run_genie_agent(
            user_message=message,
            access_token=token,
            profile_context={
                "diet": current_user.diet,
                "allergens": current_user.allergens or [],
            },
        )
        return result

    except Exception as exc:
        genie_error = find_genie_error(exc)

        if isinstance(genie_error, GeminiQuotaError):
            logger.warning("Gemini quota limit reached: %s", genie_error)
            raise HTTPException(
                status_code=429,
                detail=str(genie_error),
                headers={"Retry-After": "60"},
            ) from exc

        if isinstance(genie_error, GeminiUnavailableError):
            logger.warning("Gemini temporarily unavailable: %s", genie_error)
            raise HTTPException(
                status_code=503,
                detail=str(genie_error),
                headers={"Retry-After": "15"},
            ) from exc

        logger.exception("Genie agent failed:")
        raise HTTPException(
            status_code=500,
            detail=(
                "Genie could not process your message. "
                "Please try again."
            ),
        ) from exc

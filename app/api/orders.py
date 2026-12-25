
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User
from app.schemas.order import (
    OrderPreviewRequest,
    OrderPreviewResponse,
    PlaceOrderRequest,
    OrderResponse,
)
from app.services.order_service import (
    preview_order,
    place_order,
)
from app.services.tracking_service import (
    track_order,
    cancel_order,
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"],
)


@router.post(
    "/preview",
    response_model=OrderPreviewResponse,
)
def preview_order_endpoint(
    data: OrderPreviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return preview_order(
            db=db,
            user=current_user,
            delivery_address=data.delivery_address,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post(
    "/place",
    response_model=OrderResponse,
)
def place_order_endpoint(
    data: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return place_order(
            db=db,
            user=current_user,
            confirmation_id=data.confirmation_id,
            confirm_over_2000=data.confirm_over_2000,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
)
def track_order_endpoint(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return track_order(
            db=db,
            user_id=current_user.id,
            order_id=order_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.post(
    "/{order_id}/cancel",
    response_model=OrderResponse,
)
def cancel_order_endpoint(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return cancel_order(
            db=db,
            user_id=current_user.id,
            order_id=order_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

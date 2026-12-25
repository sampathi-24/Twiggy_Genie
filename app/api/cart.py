
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User
from app.schemas.cart import (
    AddToCartRequest,
    UpdateCartItemRequest,
    CartResponse,
)
from app.services.cart_service import (
    add_to_cart,
    get_cart,
    update_cart_item,
    remove_from_cart,
    clear_cart,
)


router = APIRouter(prefix="/api/cart", tags=["Cart"])


@router.post("/items", response_model=CartResponse)
def add_cart_item(
    data: AddToCartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return add_to_cart(
            db=db,
            user=current_user,
            dish_id=data.dish_id,
            quantity=data.quantity,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_cart(db=db, user=current_user)


@router.put("/items/{dish_id}", response_model=CartResponse)
def update_cart_item_endpoint(
    dish_id: str,
    data: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return update_cart_item(
            db=db,
            user=current_user,
            dish_id=dish_id,
            quantity=data.quantity,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.delete("/items/{dish_id}", response_model=CartResponse)
def remove_cart_item_endpoint(
    dish_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return remove_from_cart(
            db=db,
            user=current_user,
            dish_id=dish_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.delete("/", response_model=CartResponse)
def clear_cart_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return clear_cart(db=db, user=current_user)

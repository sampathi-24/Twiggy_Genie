
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User
from app.schemas.dish import DishResponse
from app.services.menu_service import get_restaurant_menu


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menu"],
)


@router.get("/{restaurant_id}/menu", response_model=list[DishResponse])
def get_menu_endpoint(
    restaurant_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dishes = get_restaurant_menu(
        db=db,
        restaurant_id=restaurant_id,
        user=current_user,
    )

    if dishes is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    return dishes

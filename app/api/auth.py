
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    TokenResponse,
)
from app.services.auth_service import register_user, login_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(data: UserRegister, db: Session = Depends(get_db)):
    try:
        user, token = register_user(db, data)

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": user,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    try:
        user, token = login_user(db, data)

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": user,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error),
        )

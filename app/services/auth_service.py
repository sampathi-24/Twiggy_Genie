
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)


def register_user(db: Session, data: UserRegister):
    existing_user = (
        db.query(User)
        .filter(User.email == data.email)
        .first()
    )

    if existing_user:
        raise ValueError("Email is already registered")

    user = User(
        email=str(data.email).lower(),
        password_hash=hash_password(data.password),
        city=data.city,
        address=data.address,
        lat=data.lat,
        lng=data.lng,
        diet=data.diet,
        allergens=data.allergens,
        budget=data.budget,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)

    return user, token


def login_user(db: Session, data: UserLogin):
    user = (
        db.query(User)
        .filter(User.email == str(data.email).lower())
        .first()
    )

    if not user or not verify_password(
        data.password,
        user.password_hash,
    ):
        raise ValueError("Invalid email or password")

    token = create_access_token(user.id)

    return user, token

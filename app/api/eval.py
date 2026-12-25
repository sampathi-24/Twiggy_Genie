import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password, create_access_token
from app.models import User
from app.schemas.eval import EvalTokenRequest, EvalTokenResponse


router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"],
)


@router.post(
    "/token",
    response_model=EvalTokenResponse,
)
def create_eval_token(
    data: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    try:
        unique_id = str(uuid.uuid4())

        user = User(
            id=unique_id,
            email=f"eval-{unique_id}@gmail.com",
            password_hash=hash_password(str(uuid.uuid4())),
            city=data.city.strip(),
            address="",
            diet=data.diet,
            allergens=data.allergens,
            budget=data.budget,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        token = create_access_token(user.id)

        return {
            "access_token": token,
            "token_type": "bearer",
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create evaluation token",
        )
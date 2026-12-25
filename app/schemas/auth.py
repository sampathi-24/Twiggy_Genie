
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ConfigDict


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    city: str = Field(min_length=2, max_length=100)
    address: str = Field(default="", max_length=500)
    lat: float | None = None
    lng: float | None = None
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    budget: int = Field(default=500, gt=0, le=100000)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    city: str
    address: str
    diet: str
    allergens: list[str]
    budget: int

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

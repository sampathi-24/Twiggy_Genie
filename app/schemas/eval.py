from typing import Literal

from pydantic import BaseModel, Field


class EvalTokenRequest(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: int = Field(default=500, gt=0, le=100000)


class EvalTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
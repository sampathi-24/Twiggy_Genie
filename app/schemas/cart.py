
from pydantic import BaseModel, Field


class AddToCartRequest(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1, le=20)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=20)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    total_price: int


class CartResponse(BaseModel):
    cart_id: str
    items: list[CartItemResponse]
    item_count: int
    subtotal: int

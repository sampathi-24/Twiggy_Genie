
from pydantic import BaseModel, Field


class OrderPreviewRequest(BaseModel):
    delivery_address: str | None = Field(
        default=None,
        max_length=500,
    )


class OrderItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    total_price: int


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    expires_in_seconds: int
    restaurant_id: str
    restaurant_name: str
    items: list[OrderItemResponse]
    subtotal: int
    delivery_fee: int
    total_amount: int
    estimated_delivery_minutes: int
    delivery_address: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1)
    confirm_over_2000: bool = False


class OrderResponse(BaseModel):
    order_id: str
    restaurant_id: str
    status: str
    delivery_address: str
    items: list[OrderItemResponse]
    subtotal: int
    delivery_fee: int
    total_amount: int
    estimated_delivery_minutes: int

from pydantic import (
    BaseModel,
    EmailStr,
    ConfigDict,
    Field,
    field_validator,
)


class AddressUpdateRequest(BaseModel):
    address: str = Field(
        min_length=5,
        max_length=500,
    )

    @field_validator("address")
    @classmethod
    def validate_address(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Delivery address cannot be empty.")

        return value


class UserProfileResponse(BaseModel):
    id: str
    email: EmailStr
    city: str
    address: str
    diet: str
    allergens: list[str]
    budget: int

    model_config = ConfigDict(from_attributes=True)
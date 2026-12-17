from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

# Numeric columns come back as Decimal; expose them as plain floats in JSON.
Money = Annotated[float, BeforeValidator(float)]


class PackageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    destination: str
    country: str
    category: str
    duration_days: int
    price: Money
    seats_total: int
    seats_left: int
    start_date: date
    description: str


class BookingCreate(BaseModel):
    package_id: int
    customer_name: str = Field(min_length=2, max_length=120)
    customer_email: str = Field(min_length=5, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str = Field(min_length=7, max_length=20, pattern=r"^\+?[0-9\s-]{7,20}$")
    travelers: int = Field(ge=1, le=20)


class BookingOut(BaseModel):
    id: int
    reference: str
    package_id: int
    package_title: str
    customer_name: str
    customer_email: str
    phone: str
    travelers: int
    total_price: Money
    status: str
    created_at: datetime

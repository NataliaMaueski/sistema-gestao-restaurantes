from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TableCreate(BaseModel):
    number: int = Field(gt=0)
    seats: int = Field(default=4, gt=0, le=30)


class TableStatusUpdate(BaseModel):
    status: Literal["livre", "ocupada", "reservada", "conta"]


class TableOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    number: int
    seats: int
    status: str


class MenuItemCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = ""
    price: Decimal = Field(gt=0)
    category: str = Field(min_length=2, max_length=80)


class MenuItemOut(MenuItemCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    active: bool


class ReservationCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=160)
    table_id: int
    people: int = Field(default=2, gt=0, le=30)
    reserved_at: datetime
    notes: str = ""


class ReservationOut(ReservationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str


class OrderCreate(BaseModel):
    table_id: int
    waiter: str = "Equipe do salão"


class OrderItemCreate(BaseModel):
    menu_item_id: int
    quantity: int = Field(default=1, gt=0, le=99)
    note: str = ""


class OrderItemQuantityUpdate(BaseModel):
    quantity: int = Field(ge=0, le=99)


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    menu_item_id: int
    quantity: int
    note: str
    unit_price: Decimal
    kitchen_status: str


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    table_id: int
    waiter: str
    status: str
    opened_at: datetime
    closed_at: datetime | None
    payment_method: str | None
    subtotal: Decimal | None
    service_fee: Decimal | None
    total: Decimal | None
    items: list[OrderItemOut]


class KitchenStatusUpdate(BaseModel):
    status: Literal["novo", "preparando", "pronto", "entregue"]


class CloseOrder(BaseModel):
    payment_method: Literal["Pix", "Cartão de crédito", "Cartão de débito", "Dinheiro"]
    service_fee_rate: Decimal = Field(default=Decimal("0.10"), ge=0, le=1)

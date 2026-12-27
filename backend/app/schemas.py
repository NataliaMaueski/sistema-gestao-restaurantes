from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TableCreate(BaseModel):
    unit_id: int = 1
    number: int = Field(gt=0)
    seats: int = Field(default=4, gt=0, le=30)


class TableStatusUpdate(BaseModel):
    status: Literal["livre", "ocupada", "reservada", "conta"]


class TableOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    unit_id: int
    number: int
    seats: int
    status: str


class MenuItemCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    name_en: str = Field(default="", max_length=160)
    description: str = ""
    description_en: str = ""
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
    unit_id: int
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


class IngredientCreate(BaseModel):
    unit_id: int = 1
    name: str = Field(min_length=2, max_length=160)
    unit: Literal["kg", "g", "L", "ml", "un", "cx", "pct"] = "un"
    current_stock: Decimal = Field(default=Decimal("0"), ge=0)
    min_stock: Decimal = Field(default=Decimal("0"), ge=0)
    cost_per_unit: Decimal = Field(default=Decimal("0"), ge=0)


class IngredientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    unit: Literal["kg", "g", "L", "ml", "un", "cx", "pct"] | None = None
    min_stock: Decimal | None = Field(default=None, ge=0)
    cost_per_unit: Decimal | None = Field(default=None, ge=0)
    active: bool | None = None


class IngredientOut(IngredientCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    active: bool
    low_stock: bool = False
    stock_value: Decimal = Decimal("0")


class StockMovementCreate(BaseModel):
    movement_type: Literal["entrada", "saida", "ajuste"]
    quantity: Decimal
    reason: str = ""


class StockMovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ingredient_id: int
    movement_type: str
    quantity: Decimal
    reason: str
    order_item_id: int | None
    created_at: datetime


class RecipeItemIn(BaseModel):
    ingredient_id: int
    quantity: Decimal = Field(gt=0)


class RecipeReplace(BaseModel):
    items: list[RecipeItemIn]


class RecipeItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    menu_item_id: int
    ingredient_id: int
    quantity: Decimal


class FinancialEntryCreate(BaseModel):
    unit_id: int = 1
    entry_type: Literal["receita", "despesa"]
    category: str = Field(default="Outros", min_length=2, max_length=100)
    description: str = Field(min_length=2, max_length=240)
    amount: Decimal = Field(gt=0)
    due_date: datetime
    status: Literal["pendente", "pago"] = "pendente"
    payment_method: str | None = None


class FinancialEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    unit_id: int
    entry_type: str
    category: str
    description: str
    amount: Decimal
    due_date: datetime
    paid_at: datetime | None
    status: str
    payment_method: str | None
    order_id: int | None
    created_at: datetime
    overdue: bool = False


class SettleEntry(BaseModel):
    payment_method: Literal["Pix", "Cartão de crédito", "Cartão de débito", "Dinheiro", "Boleto", "Transferência"]


class CashSessionOpen(BaseModel):
    unit_id: int = 1
    opened_by: str = "Equipe do caixa"
    opening_amount: Decimal = Field(default=Decimal("0"), ge=0)


class CashSessionClose(BaseModel):
    unit_id: int = 1
    closed_by: str = "Equipe do caixa"
    counted_amount: Decimal = Field(ge=0)


class CashSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    unit_id: int
    opened_by: str
    opened_at: datetime
    opening_amount: Decimal
    closed_by: str | None
    closed_at: datetime | None
    expected_amount: Decimal | None
    counted_amount: Decimal | None
    difference: Decimal | None
    status: str


class UnitCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    city: str = ""
    address: str = ""
    phone: str = ""


class UnitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    city: str | None = None
    address: str | None = None
    phone: str | None = None
    active: bool | None = None


class UnitOut(UnitCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    active: bool


class UserCreate(BaseModel):
    unit_id: int | None = None
    name: str = Field(min_length=2, max_length=160)
    email: str = Field(min_length=5, max_length=200)
    role: Literal["admin", "gerente", "atendente", "cozinha", "caixa"] = "atendente"
    password: str = Field(min_length=8, max_length=200)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    unit_id: int | None
    name: str
    email: str
    role: str
    active: bool


class UnitMenuPriceUpdate(BaseModel):
    price: Decimal = Field(gt=0)
    active: bool = True


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=200)
    password: str = Field(min_length=1, max_length=200)


class ChangePassword(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=200)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    unit_id: int | None = None
    role: Literal["admin", "gerente", "atendente", "cozinha", "caixa"] | None = None
    active: bool | None = None


class AdminResetPassword(BaseModel):
    new_password: str = Field(min_length=8, max_length=200)


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None
    user_email: str
    role: str
    unit_id: int | None
    action: str
    method: str
    path: str
    status_code: int
    ip_address: str
    details: str
    created_at: datetime


class PublicMenuItemOut(BaseModel):
    id: int
    name: str
    name_en: str
    description: str
    description_en: str
    category: str
    category_en: str
    price: Decimal


class PublicMenuOut(BaseModel):
    unit: UnitOut
    items: list[PublicMenuItemOut]

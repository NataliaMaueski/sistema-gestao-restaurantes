from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class RestaurantTable(Base):
    __tablename__ = "restaurant_tables"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, nullable=False, default=1, index=True)
    number = Column(Integer, nullable=False, index=True)
    seats = Column(Integer, nullable=False, default=4)
    status = Column(String(30), nullable=False, default="livre")

    reservations = relationship("Reservation", back_populates="table")
    orders = relationship("Order", back_populates="table")


class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    name_en = Column(String(160), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    description_en = Column(Text, nullable=False, default="")
    price = Column(Numeric(10, 2), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    active = Column(Boolean, nullable=False, default=True)


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(160), nullable=False)
    table_id = Column(Integer, ForeignKey("restaurant_tables.id"), nullable=False)
    people = Column(Integer, nullable=False, default=2)
    reserved_at = Column(DateTime(timezone=True), nullable=False)
    notes = Column(Text, nullable=False, default="")
    status = Column(String(30), nullable=False, default="confirmada")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    table = relationship("RestaurantTable", back_populates="reservations")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, nullable=False, default=1, index=True)
    table_id = Column(Integer, ForeignKey("restaurant_tables.id"), nullable=False)
    waiter = Column(String(120), nullable=False, default="Equipe do salão")
    status = Column(String(30), nullable=False, default="aberta", index=True)
    opened_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    payment_method = Column(String(40), nullable=True)
    subtotal = Column(Numeric(10, 2), nullable=True)
    service_fee = Column(Numeric(10, 2), nullable=True)
    total = Column(Numeric(10, 2), nullable=True)

    table = relationship("RestaurantTable", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    note = Column(Text, nullable=False, default="")
    unit_price = Column(Numeric(10, 2), nullable=False)
    kitchen_status = Column(String(30), nullable=False, default="pendente", index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    stock_deducted = Column(Boolean, nullable=False, default=False)

    order = relationship("Order", back_populates="items")
    menu_item = relationship("MenuItem")


class Ingredient(Base):
    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, nullable=False, default=1, index=True)
    name = Column(String(160), nullable=False, index=True)
    unit = Column(String(20), nullable=False, default="un")
    current_stock = Column(Numeric(12, 3), nullable=False, default=0)
    min_stock = Column(Numeric(12, 3), nullable=False, default=0)
    cost_per_unit = Column(Numeric(10, 2), nullable=False, default=0)
    active = Column(Boolean, nullable=False, default=True)

    recipe_items = relationship("RecipeItem", back_populates="ingredient")
    movements = relationship("StockMovement", back_populates="ingredient")


class RecipeItem(Base):
    __tablename__ = "recipe_items"

    id = Column(Integer, primary_key=True, index=True)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False, index=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id"), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)

    menu_item = relationship("MenuItem")
    ingredient = relationship("Ingredient", back_populates="recipe_items")


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, index=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id"), nullable=False, index=True)
    movement_type = Column(String(30), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    reason = Column(Text, nullable=False, default="")
    order_item_id = Column(Integer, nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    ingredient = relationship("Ingredient", back_populates="movements")


class FinancialEntry(Base):
    __tablename__ = "financial_entries"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, nullable=False, default=1, index=True)
    entry_type = Column(String(20), nullable=False, index=True)
    category = Column(String(100), nullable=False, default="Outros")
    description = Column(String(240), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    due_date = Column(DateTime(timezone=True), nullable=False)
    paid_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="pendente", index=True)
    payment_method = Column(String(40), nullable=True)
    order_id = Column(Integer, nullable=True, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class CashSession(Base):
    __tablename__ = "cash_sessions"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, nullable=False, default=1, index=True)
    opened_by = Column(String(120), nullable=False, default="Equipe do caixa")
    opened_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    opening_amount = Column(Numeric(12, 2), nullable=False, default=0)
    closed_by = Column(String(120), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    expected_amount = Column(Numeric(12, 2), nullable=True)
    counted_amount = Column(Numeric(12, 2), nullable=True)
    difference = Column(Numeric(12, 2), nullable=True)
    status = Column(String(20), nullable=False, default="aberta", index=True)


class Unit(Base):
    __tablename__ = "units"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), unique=True, nullable=False)
    city = Column(String(120), nullable=False, default="")
    address = Column(String(240), nullable=False, default="")
    phone = Column(String(40), nullable=False, default="")
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class UserAccount(Base):
    __tablename__ = "user_accounts"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, nullable=True, index=True)
    name = Column(String(160), nullable=False)
    email = Column(String(200), unique=True, nullable=False, index=True)
    role = Column(String(40), nullable=False, default="atendente")
    password_hash = Column(String(300), nullable=True)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class UnitMenuPrice(Base):
    __tablename__ = "unit_menu_prices"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=False, index=True)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False, index=True)
    price = Column(Numeric(10, 2), nullable=False)
    active = Column(Boolean, nullable=False, default=True)


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user_accounts.id"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    user = relationship("UserAccount")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    user_email = Column(String(200), nullable=False, default="")
    role = Column(String(40), nullable=False, default="")
    unit_id = Column(Integer, nullable=True, index=True)
    action = Column(String(120), nullable=False, index=True)
    method = Column(String(10), nullable=False)
    path = Column(String(300), nullable=False)
    status_code = Column(Integer, nullable=False)
    ip_address = Column(String(80), nullable=False, default="")
    details = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

from contextlib import asynccontextmanager
import contextvars
import json
import csv
from datetime import date, datetime, time, timedelta, timezone
import io
from decimal import Decimal
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response as FastAPIResponse
from sqlalchemy import func, inspect, text
from sqlalchemy.orm import Session, joinedload

from .auth import hash_password, hash_token, new_session_token, verify_password
from .database import Base, SessionLocal, engine, get_db
from .models import CashSession, FinancialEntry, Ingredient, MenuItem, Order, OrderItem, RecipeItem, Reservation, RestaurantTable, StockMovement, AuditLog, AuthSession, Unit, UnitMenuPrice, UserAccount
from .schemas import (
    AdminResetPassword,
    AuditLogOut,
    CashSessionClose,
    ChangePassword,
    CashSessionOpen,
    CashSessionOut,
    CloseOrder,
    FinancialEntryCreate,
    FinancialEntryOut,
    IngredientCreate,
    IngredientOut,
    IngredientUpdate,
    KitchenStatusUpdate,
    LoginRequest,
    MenuItemCreate,
    MenuItemOut,
    OrderCreate,
    OrderItemCreate,
    OrderItemQuantityUpdate,
    OrderOut,
    PublicMenuOut,
    RecipeItemOut,
    RecipeReplace,
    ReservationCreate,
    ReservationOut,
    SettleEntry,
    StockMovementCreate,
    StockMovementOut,
    TableCreate,
    TableOut,
    TableStatusUpdate,
    UnitCreate,
    UnitMenuPriceUpdate,
    UnitOut,
    UnitUpdate,
    UserCreate,
    UserOut,
    UserUpdate,
)
from .seed import seed_database

FRONTEND_INDEX = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    migrations = {
        "order_items": [("stock_deducted", "BOOLEAN NOT NULL DEFAULT 0")],
        "restaurant_tables": [("unit_id", "INTEGER NOT NULL DEFAULT 1")],
        "orders": [("unit_id", "INTEGER NOT NULL DEFAULT 1")],
        "ingredients": [("unit_id", "INTEGER NOT NULL DEFAULT 1")],
        "financial_entries": [("unit_id", "INTEGER NOT NULL DEFAULT 1")],
        "cash_sessions": [("unit_id", "INTEGER NOT NULL DEFAULT 1")],
        "user_accounts": [("password_hash", "VARCHAR(300)")],
        "menu_items": [
            ("name_en", "VARCHAR(160) NOT NULL DEFAULT ''"),
            ("description_en", "TEXT NOT NULL DEFAULT ''"),
        ],
    }
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table, columns in migrations.items():
            existing = {column["name"] for column in inspector.get_columns(table)}
            for column, definition in columns:
                if column not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}"))
    with SessionLocal() as db:
        seed_database(db)
    yield


app = FastAPI(
    title="Sistema de Gestão para Restaurantes",
    description="API modular para operação, estoque, financeiro, relatórios e multiunidade.",
    version="0.2.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

current_user_context: contextvars.ContextVar[dict | None] = contextvars.ContextVar(
    "current_user", default=None
)


def audit_action(method: str, path: str, status_code: int) -> str:
    if path == "/api/auth/login":
        return "login_sucesso" if status_code < 400 else "login_negado"
    if path == "/api/auth/logout":
        return "logout"
    if path == "/api/auth/change-password":
        return "troca_senha"
    if status_code in {401, 403}:
        return "acesso_negado"
    if path.startswith("/api/users"):
        return "gestao_usuario"
    if path.startswith("/api/units"):
        return "gestao_unidade"
    if "/close" in path and "/api/orders/" in path:
        return "fechamento_comanda"
    if path.startswith("/api/finance"):
        return "financeiro"
    if path.startswith(("/api/ingredients", "/api/stock")) or "/recipe" in path:
        return "estoque"
    if path.startswith("/api/orders"):
        return "comanda"
    if path.startswith("/api/reservations"):
        return "reserva"
    if path.startswith("/api/kitchen"):
        return "cozinha"
    return "alteracao"


def write_audit(request: Request, status_code: int, user: dict | None = None, details: str = "") -> None:
    try:
        with SessionLocal() as db:
            db.add(AuditLog(
                user_id=user.get("id") if user else None,
                user_email=user.get("email", "") if user else "",
                role=user.get("role", "") if user else "",
                unit_id=user.get("unit_id") if user else None,
                action=audit_action(request.method, request.url.path, status_code),
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                ip_address=request.client.host if request.client else "",
                details=details,
            ))
            db.commit()
    except Exception:
        pass


def role_allowed(user: dict, method: str, path: str) -> bool:
    role = user["role"]
    if role == "admin":
        return True
    if path.startswith("/api/auth/"):
        return True
    if path == "/api/units" and method == "GET":
        return True
    if path.startswith(("/api/units", "/api/users", "/api/audit")):
        return False
    if path.startswith(("/api/ingredients", "/api/stock")) or "/recipe" in path:
        return role == "gerente"
    if path.startswith(("/api/finance", "/api/reports")):
        return role in {"gerente", "caixa"}
    if path.startswith("/api/kitchen/items") and method == "PATCH":
        return role in {"gerente", "cozinha"}
    if path.endswith("/close") and "/api/orders/" in path:
        return role in {"gerente", "caixa"}
    if path == "/api/menu" and method == "POST":
        return role == "gerente"
    if path.startswith("/api/tables") and method in {"POST", "PATCH"}:
        return role == "gerente"
    if method in {"POST", "PATCH", "PUT", "DELETE"}:
        return role in {"gerente", "atendente", "caixa"}
    return True


@app.middleware("http")
async def authentication_middleware(request: Request, call_next):
    path = request.url.path
    if not path.startswith("/api/") or path == "/api/auth/login" or path.startswith("/api/public/"):
        return await call_next(request)
    authorization = request.headers.get("authorization", "")
    token = authorization[7:] if authorization.lower().startswith("bearer ") else ""
    if not token:
        write_audit(request, 401, details="Sem token de sessão")
        return JSONResponse(status_code=401, content={"detail": "Faça login para continuar"})
    with SessionLocal() as db:
        session = (
            db.query(AuthSession)
            .options(joinedload(AuthSession.user))
            .filter_by(token_hash=hash_token(token))
            .first()
        )
        now = datetime.now(timezone.utc)
        expires = session.expires_at if session else None
        if expires and expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if not session or session.revoked_at or expires <= now or not session.user.active:
            write_audit(request, 401, details="Sessão inválida, expirada ou usuário inativo")
            return JSONResponse(status_code=401, content={"detail": "Sessão expirada. Faça login novamente"})
        user = {
            "id": session.user.id, "unit_id": session.user.unit_id,
            "name": session.user.name, "email": session.user.email,
            "role": session.user.role,
        }
    if not role_allowed(user, request.method, path):
        write_audit(request, 403, user, "Função sem permissão para a área")
        return JSONResponse(status_code=403, content={"detail": "Seu usuário não tem permissão para esta área"})
    if user["role"] != "admin":
        requested_unit = request.query_params.get("unit_id")
        if requested_unit and int(requested_unit) != user["unit_id"]:
            write_audit(request, 403, user, "Tentativa de acessar outra unidade")
            return JSONResponse(status_code=403, content={"detail": "Você só pode acessar a sua unidade"})
        if request.method in {"POST", "PATCH", "PUT"}:
            body = await request.body()
            request._body = body
            try:
                payload = json.loads(body) if body else {}
            except json.JSONDecodeError:
                payload = {}
            body_unit = payload.get("unit_id") if isinstance(payload, dict) else None
            if body_unit is not None and int(body_unit) != user["unit_id"]:
                write_audit(request, 403, user, "Tentativa de alterar outra unidade")
                return JSONResponse(status_code=403, content={"detail": "Você só pode acessar a sua unidade"})
    token_context = current_user_context.set(user)
    try:
        response = await call_next(request)
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            write_audit(request, response.status_code, user)
        return response
    finally:
        current_user_context.reset(token_context)


def check_unit_access(unit_id: int) -> None:
    user = current_user_context.get()
    if user and user["role"] != "admin" and user["unit_id"] != unit_id:
        raise HTTPException(status_code=403, detail="Você só pode acessar a sua unidade")


def get_table_or_404(db: Session, table_id: int) -> RestaurantTable:
    table = db.get(RestaurantTable, table_id)
    if not table:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")
    check_unit_access(table.unit_id)
    return table


def get_order_or_404(db: Session, order_id: int) -> Order:
    order = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.menu_item))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Comanda não encontrada")
    check_unit_access(order.unit_id)
    return order


def open_order_for_table(db: Session, table_id: int) -> Order | None:
    return (
        db.query(Order)
        .filter(Order.table_id == table_id, Order.status.in_(["aberta", "conta"]))
        .order_by(Order.opened_at.desc())
        .first()
    )


def ingredient_out(ingredient: Ingredient) -> IngredientOut:
    data = IngredientOut.model_validate(ingredient)
    data.low_stock = ingredient.current_stock <= ingredient.min_stock
    data.stock_value = (ingredient.current_stock * ingredient.cost_per_unit).quantize(Decimal("0.01"))
    return data


def apply_stock_delta(db: Session, item: OrderItem, quantity_delta: int, reason: str) -> None:
    """quantity_delta positivo consome estoque; negativo devolve."""
    if quantity_delta == 0:
        return
    recipe = db.query(RecipeItem).filter_by(menu_item_id=item.menu_item_id).all()
    order = db.get(Order, item.order_id)
    for recipe_item in recipe:
        base_ingredient = db.get(Ingredient, recipe_item.ingredient_id)
        if not base_ingredient:
            continue
        ingredient = (
            db.query(Ingredient)
            .filter_by(unit_id=order.unit_id if order else 1, name=base_ingredient.name)
            .first()
            or base_ingredient
        )
        movement_quantity = -(recipe_item.quantity * Decimal(quantity_delta))
        ingredient.current_stock += movement_quantity
        db.add(StockMovement(
            ingredient_id=ingredient.id,
            movement_type="venda" if quantity_delta > 0 else "estorno",
            quantity=movement_quantity,
            reason=reason,
            order_item_id=item.id,
        ))


def financial_entry_out(entry: FinancialEntry) -> FinancialEntryOut:
    data = FinancialEntryOut.model_validate(entry)
    due = entry.due_date
    if due.tzinfo is None:
        due = due.replace(tzinfo=timezone.utc)
    data.overdue = entry.status == "pendente" and due < datetime.now(timezone.utc)
    return data


@app.get("/", include_in_schema=False)
def root():
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX)
    return {"message": "Sistema de Gestão para Restaurantes API"}


@app.get("/cardapio", include_in_schema=False)
def public_menu_page():
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX)
    return {"message": "Cardápio virtual"}


@app.get("/health", tags=["Sistema"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/dashboard", tags=["Operação"])
def dashboard(unit_id: int | None = None, db: Session = Depends(get_db)):
    today = datetime.now(timezone.utc).date()
    sales_query = db.query(func.coalesce(func.sum(Order.total), 0)).filter(
        Order.status == "fechada", func.date(Order.closed_at) == today
    )
    tables_query = db.query(RestaurantTable)
    kitchen_query = db.query(OrderItem).join(Order, OrderItem.order_id == Order.id).filter(
        OrderItem.kitchen_status.in_(["novo", "preparando"])
    )
    if unit_id:
        sales_query = sales_query.filter(Order.unit_id == unit_id)
        tables_query = tables_query.filter(RestaurantTable.unit_id == unit_id)
        kitchen_query = kitchen_query.filter(Order.unit_id == unit_id)
    sales = sales_query.scalar()
    return {
        "mesas_livres": tables_query.filter(RestaurantTable.status == "livre").count(),
        "mesas_ocupadas": tables_query.filter(
            RestaurantTable.status.in_(["ocupada", "conta"])
        ).count(),
        "pedidos_cozinha": kitchen_query.count(),
        "vendas_fechadas_hoje": Decimal(sales),
    }


@app.get("/api/tables", response_model=list[TableOut], tags=["Mesas"])
def list_tables(unit_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(RestaurantTable)
    if unit_id:
        query = query.filter(RestaurantTable.unit_id == unit_id)
    return query.order_by(RestaurantTable.unit_id, RestaurantTable.number).all()


@app.post("/api/tables", response_model=TableOut, status_code=201, tags=["Mesas"])
def create_table(payload: TableCreate, db: Session = Depends(get_db)):
    if db.query(RestaurantTable).filter_by(unit_id=payload.unit_id, number=payload.number).first():
        raise HTTPException(status_code=409, detail="Já existe uma mesa com este número")
    table = RestaurantTable(**payload.model_dump())
    db.add(table)
    db.commit()
    db.refresh(table)
    return table


@app.patch("/api/tables/{table_id}/status", response_model=TableOut, tags=["Mesas"])
def update_table_status(
    table_id: int, payload: TableStatusUpdate, db: Session = Depends(get_db)
):
    table = get_table_or_404(db, table_id)
    table.status = payload.status
    db.commit()
    db.refresh(table)
    return table


@app.get("/api/menu", response_model=list[MenuItemOut], tags=["Cardápio"])
def list_menu(category: str | None = None, unit_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(MenuItem).filter_by(active=True)
    if category:
        query = query.filter(MenuItem.category == category)
    items = query.order_by(MenuItem.category, MenuItem.name).all()
    prices = {}
    if unit_id:
        prices = {
            price.menu_item_id: price
            for price in db.query(UnitMenuPrice).filter_by(unit_id=unit_id).all()
        }
    result = []
    for item in items:
        unit_price = prices.get(item.id)
        if unit_price and not unit_price.active:
            continue
        data = MenuItemOut.model_validate(item)
        if unit_price:
            data.price = unit_price.price
        result.append(data)
    return result


@app.post("/api/menu", response_model=MenuItemOut, status_code=201, tags=["Cardápio"])
def create_menu_item(payload: MenuItemCreate, db: Session = Depends(get_db)):
    item = MenuItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/reservations", response_model=list[ReservationOut], tags=["Reservas"])
def list_reservations(unit_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Reservation).join(
        RestaurantTable, Reservation.table_id == RestaurantTable.id
    ).filter(Reservation.status == "confirmada")
    if unit_id:
        query = query.filter(RestaurantTable.unit_id == unit_id)
    return query.order_by(Reservation.reserved_at).all()


@app.post(
    "/api/reservations", response_model=ReservationOut, status_code=201, tags=["Reservas"]
)
def create_reservation(payload: ReservationCreate, db: Session = Depends(get_db)):
    table = get_table_or_404(db, payload.table_id)
    if table.status != "livre":
        raise HTTPException(status_code=409, detail="A mesa selecionada não está livre")
    reservation = Reservation(**payload.model_dump())
    table.status = "reservada"
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


@app.post("/api/reservations/{reservation_id}/check-in", response_model=OrderOut, tags=["Reservas"])
def reservation_check_in(reservation_id: int, db: Session = Depends(get_db)):
    reservation = db.get(Reservation, reservation_id)
    if not reservation or reservation.status != "confirmada":
        raise HTTPException(status_code=404, detail="Reserva ativa não encontrada")
    table = get_table_or_404(db, reservation.table_id)
    reservation.status = "atendida"
    table.status = "ocupada"
    order = open_order_for_table(db, table.id)
    if not order:
        order = Order(unit_id=table.unit_id, table_id=table.id)
        db.add(order)
    db.commit()
    db.refresh(order)
    return get_order_or_404(db, order.id)


@app.post("/api/reservations/{reservation_id}/cancel", response_model=ReservationOut, tags=["Reservas"])
def cancel_reservation(reservation_id: int, db: Session = Depends(get_db)):
    reservation = db.get(Reservation, reservation_id)
    if not reservation or reservation.status != "confirmada":
        raise HTTPException(status_code=404, detail="Reserva ativa não encontrada")
    reservation.status = "cancelada"
    table = get_table_or_404(db, reservation.table_id)
    if not open_order_for_table(db, table.id):
        table.status = "livre"
    db.commit()
    db.refresh(reservation)
    return reservation


@app.get("/api/orders", response_model=list[OrderOut], tags=["Comandas"])
def list_orders(status: str | None = None, unit_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Order).options(joinedload(Order.items))
    if status:
        query = query.filter(Order.status == status)
    if unit_id:
        query = query.filter(Order.unit_id == unit_id)
    return query.order_by(Order.opened_at.desc()).all()


@app.post("/api/orders", response_model=OrderOut, status_code=201, tags=["Comandas"])
def create_or_get_order(payload: OrderCreate, db: Session = Depends(get_db)):
    table = get_table_or_404(db, payload.table_id)
    order = open_order_for_table(db, table.id)
    if order:
        return get_order_or_404(db, order.id)
    order = Order(unit_id=table.unit_id, table_id=table.id, waiter=payload.waiter)
    table.status = "ocupada"
    db.add(order)
    db.commit()
    db.refresh(order)
    return get_order_or_404(db, order.id)


@app.get("/api/orders/{order_id}", response_model=OrderOut, tags=["Comandas"])
def get_order(order_id: int, db: Session = Depends(get_db)):
    return get_order_or_404(db, order_id)


@app.post("/api/orders/{order_id}/items", response_model=OrderOut, status_code=201, tags=["Comandas"])
def add_order_item(order_id: int, payload: OrderItemCreate, db: Session = Depends(get_db)):
    order = get_order_or_404(db, order_id)
    if order.status == "fechada":
        raise HTTPException(status_code=409, detail="A comanda já está fechada")
    menu_item = db.get(MenuItem, payload.menu_item_id)
    if not menu_item or not menu_item.active:
        raise HTTPException(status_code=404, detail="Item do cardápio não encontrado")
    unit_price = (
        db.query(UnitMenuPrice)
        .filter_by(unit_id=order.unit_id, menu_item_id=menu_item.id, active=True)
        .first()
    )
    effective_price = unit_price.price if unit_price else menu_item.price
    existing = next(
        (
            item
            for item in order.items
            if item.menu_item_id == payload.menu_item_id
            and item.note == payload.note
            and item.kitchen_status == "pendente"
        ),
        None,
    )
    if existing:
        existing.quantity += payload.quantity
    else:
        db.add(
            OrderItem(
                order_id=order.id,
                menu_item_id=menu_item.id,
                quantity=payload.quantity,
                note=payload.note,
                unit_price=effective_price,
            )
        )
    order.status = "aberta"
    order.table.status = "ocupada"
    db.commit()
    return get_order_or_404(db, order.id)


@app.patch("/api/orders/{order_id}/items/{item_id}", response_model=OrderOut, tags=["Comandas"])
def update_order_item_quantity(
    order_id: int,
    item_id: int,
    payload: OrderItemQuantityUpdate,
    db: Session = Depends(get_db),
):
    order = get_order_or_404(db, order_id)
    item = next((entry for entry in order.items if entry.id == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item da comanda não encontrado")
    if item.stock_deducted:
        apply_stock_delta(
            db, item, payload.quantity - item.quantity,
            f"Ajuste de quantidade na comanda {order.id}",
        )
    if payload.quantity == 0:
        db.delete(item)
    else:
        item.quantity = payload.quantity
    db.commit()
    return get_order_or_404(db, order.id)


@app.delete("/api/orders/{order_id}/items/{item_id}", status_code=204, tags=["Comandas"])
def delete_order_item(order_id: int, item_id: int, db: Session = Depends(get_db)):
    order = get_order_or_404(db, order_id)
    item = next((entry for entry in order.items if entry.id == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item da comanda não encontrado")
    if item.stock_deducted:
        apply_stock_delta(db, item, -item.quantity, f"Item removido da comanda {order.id}")
    db.delete(item)
    db.commit()
    return Response(status_code=204)


@app.post("/api/orders/{order_id}/send-to-kitchen", response_model=OrderOut, tags=["Cozinha"])
def send_order_to_kitchen(order_id: int, db: Session = Depends(get_db)):
    order = get_order_or_404(db, order_id)
    pending = [item for item in order.items if item.kitchen_status == "pendente"]
    if not pending:
        raise HTTPException(status_code=409, detail="Não há itens pendentes para enviar")
    now = datetime.now(timezone.utc)
    for item in pending:
        item.kitchen_status = "novo"
        item.sent_at = now
        if not item.stock_deducted:
            apply_stock_delta(db, item, item.quantity, f"Venda da comanda {order.id}")
            item.stock_deducted = True
    db.commit()
    return get_order_or_404(db, order.id)


@app.get("/api/kitchen/tickets", tags=["Cozinha"])
def kitchen_tickets(unit_id: int | None = None, db: Session = Depends(get_db)):
    query = (
        db.query(OrderItem)
        .options(joinedload(OrderItem.menu_item), joinedload(OrderItem.order))
        .join(Order, OrderItem.order_id == Order.id)
        .filter(OrderItem.kitchen_status.in_(["novo", "preparando", "pronto"]))
    )
    if unit_id:
        query = query.filter(Order.unit_id == unit_id)
    items = query.order_by(OrderItem.sent_at).all()
    tickets: dict[int, dict] = {}
    for item in items:
        ticket = tickets.setdefault(
            item.order_id,
            {
                "order_id": item.order_id,
                "table_id": item.order.table_id,
                "unit_id": item.order.unit_id,
                "status": item.kitchen_status,
                "sent_at": item.sent_at,
                "items": [],
            },
        )
        ticket["items"].append(
            {
                "id": item.id,
                "name": item.menu_item.name,
                "quantity": item.quantity,
                "note": item.note,
                "status": item.kitchen_status,
            }
        )
    return list(tickets.values())


@app.patch("/api/kitchen/items/{item_id}/status", tags=["Cozinha"])
def update_kitchen_item_status(
    item_id: int, payload: KitchenStatusUpdate, db: Session = Depends(get_db)
):
    item = db.get(OrderItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item do pedido não encontrado")
    item.kitchen_status = payload.status
    db.commit()
    return {"id": item.id, "status": item.kitchen_status}


@app.post("/api/orders/{order_id}/request-bill", response_model=OrderOut, tags=["Comandas"])
def request_bill(order_id: int, db: Session = Depends(get_db)):
    order = get_order_or_404(db, order_id)
    if order.status == "fechada":
        raise HTTPException(status_code=409, detail="A comanda já está fechada")
    order.status = "conta"
    order.table.status = "conta"
    db.commit()
    return get_order_or_404(db, order.id)


@app.post("/api/orders/{order_id}/close", response_model=OrderOut, tags=["Comandas"])
def close_order(order_id: int, payload: CloseOrder, db: Session = Depends(get_db)):
    order = get_order_or_404(db, order_id)
    if order.status == "fechada":
        raise HTTPException(status_code=409, detail="A comanda já está fechada")
    if not order.items:
        raise HTTPException(status_code=409, detail="Não é possível fechar uma comanda vazia")
    subtotal = sum((item.unit_price * item.quantity for item in order.items), Decimal("0"))
    service_fee = (subtotal * payload.service_fee_rate).quantize(Decimal("0.01"))
    order.subtotal = subtotal
    order.service_fee = service_fee
    order.total = subtotal + service_fee
    order.payment_method = payload.payment_method
    order.status = "fechada"
    order.closed_at = datetime.now(timezone.utc)
    order.table.status = "livre"
    if not db.query(FinancialEntry).filter_by(order_id=order.id).first():
        db.add(FinancialEntry(
            unit_id=order.unit_id, entry_type="receita", category="Vendas",
            description=f"Comanda {order.id} · Mesa {order.table.number}",
            amount=order.total, due_date=order.closed_at, paid_at=order.closed_at,
            status="pago", payment_method=payload.payment_method, order_id=order.id,
        ))
    db.commit()
    return get_order_or_404(db, order.id)


@app.get("/api/stock/dashboard", tags=["Estoque"])
def stock_dashboard(unit_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Ingredient).filter_by(active=True)
    if unit_id:
        query = query.filter(Ingredient.unit_id == unit_id)
    ingredients = query.all()
    today = datetime.now(timezone.utc).date()
    return {
        "insumos": len(ingredients),
        "abaixo_do_minimo": sum(1 for i in ingredients if i.current_stock <= i.min_stock),
        "valor_em_estoque": sum(
            (i.current_stock * i.cost_per_unit for i in ingredients), Decimal("0")
        ).quantize(Decimal("0.01")),
        "movimentacoes_hoje": (
            db.query(StockMovement)
            .join(Ingredient, StockMovement.ingredient_id == Ingredient.id)
            .filter(func.date(StockMovement.created_at) == today)
            .filter(Ingredient.unit_id == unit_id if unit_id else True)
            .count()
        ),
    }


@app.get("/api/ingredients", response_model=list[IngredientOut], tags=["Estoque"])
def list_ingredients(low_stock: bool = False, unit_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Ingredient).filter_by(active=True)
    if unit_id:
        query = query.filter(Ingredient.unit_id == unit_id)
    ingredients = query.order_by(Ingredient.name).all()
    if low_stock:
        ingredients = [i for i in ingredients if i.current_stock <= i.min_stock]
    return [ingredient_out(i) for i in ingredients]


@app.post("/api/ingredients", response_model=IngredientOut, status_code=201, tags=["Estoque"])
def create_ingredient(payload: IngredientCreate, db: Session = Depends(get_db)):
    if db.query(Ingredient).filter_by(unit_id=payload.unit_id, name=payload.name).first():
        raise HTTPException(status_code=409, detail="Já existe um insumo com este nome")
    ingredient = Ingredient(**payload.model_dump())
    db.add(ingredient)
    db.flush()
    if ingredient.current_stock:
        db.add(StockMovement(
            ingredient_id=ingredient.id, movement_type="entrada",
            quantity=ingredient.current_stock, reason="Estoque inicial",
        ))
    db.commit()
    db.refresh(ingredient)
    return ingredient_out(ingredient)


@app.patch("/api/ingredients/{ingredient_id}", response_model=IngredientOut, tags=["Estoque"])
def update_ingredient(
    ingredient_id: int, payload: IngredientUpdate, db: Session = Depends(get_db)
):
    ingredient = db.get(Ingredient, ingredient_id)
    if not ingredient:
        raise HTTPException(status_code=404, detail="Insumo não encontrado")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ingredient, field, value)
    db.commit()
    db.refresh(ingredient)
    return ingredient_out(ingredient)


@app.post(
    "/api/ingredients/{ingredient_id}/movements",
    response_model=IngredientOut,
    tags=["Estoque"],
)
def create_stock_movement(
    ingredient_id: int, payload: StockMovementCreate, db: Session = Depends(get_db)
):
    ingredient = db.get(Ingredient, ingredient_id)
    if not ingredient:
        raise HTTPException(status_code=404, detail="Insumo não encontrado")
    if payload.movement_type == "entrada":
        if payload.quantity <= 0:
            raise HTTPException(status_code=422, detail="A entrada precisa ser maior que zero")
        delta = payload.quantity
    elif payload.movement_type == "saida":
        if payload.quantity <= 0:
            raise HTTPException(status_code=422, detail="A saída precisa ser maior que zero")
        delta = -payload.quantity
    else:
        if payload.quantity == 0:
            raise HTTPException(status_code=422, detail="O ajuste não pode ser zero")
        delta = payload.quantity
    ingredient.current_stock += delta
    db.add(StockMovement(
        ingredient_id=ingredient.id, movement_type=payload.movement_type,
        quantity=delta, reason=payload.reason or payload.movement_type.capitalize(),
    ))
    db.commit()
    db.refresh(ingredient)
    return ingredient_out(ingredient)


@app.get("/api/stock/movements", response_model=list[StockMovementOut], tags=["Estoque"])
def list_stock_movements(limit: int = 50, unit_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(StockMovement).join(Ingredient, StockMovement.ingredient_id == Ingredient.id)
    if unit_id:
        query = query.filter(Ingredient.unit_id == unit_id)
    return (
        query.order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .limit(min(max(limit, 1), 200))
        .all()
    )


@app.get("/api/menu/{menu_item_id}/recipe", response_model=list[RecipeItemOut], tags=["Estoque"])
def get_recipe(menu_item_id: int, db: Session = Depends(get_db)):
    if not db.get(MenuItem, menu_item_id):
        raise HTTPException(status_code=404, detail="Item do cardápio não encontrado")
    return db.query(RecipeItem).filter_by(menu_item_id=menu_item_id).all()


@app.put("/api/menu/{menu_item_id}/recipe", response_model=list[RecipeItemOut], tags=["Estoque"])
def replace_recipe(
    menu_item_id: int, payload: RecipeReplace, db: Session = Depends(get_db)
):
    if not db.get(MenuItem, menu_item_id):
        raise HTTPException(status_code=404, detail="Item do cardápio não encontrado")
    for item in payload.items:
        if not db.get(Ingredient, item.ingredient_id):
            raise HTTPException(status_code=404, detail="Insumo da ficha técnica não encontrado")
    db.query(RecipeItem).filter_by(menu_item_id=menu_item_id).delete()
    recipe = [
        RecipeItem(menu_item_id=menu_item_id, ingredient_id=item.ingredient_id, quantity=item.quantity)
        for item in payload.items
    ]
    db.add_all(recipe)
    db.commit()
    return db.query(RecipeItem).filter_by(menu_item_id=menu_item_id).all()


@app.get("/api/finance/dashboard", tags=["Financeiro"])
def finance_dashboard(unit_id: int | None = None, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    entries_query = db.query(FinancialEntry).filter(FinancialEntry.status != "cancelado")
    if unit_id:
        entries_query = entries_query.filter(FinancialEntry.unit_id == unit_id)
    entries = entries_query.all()

    def total(entry_type: str, status: str, period: str | None = None) -> Decimal:
        value = Decimal("0")
        for entry in entries:
            if entry.entry_type != entry_type or entry.status != status:
                continue
            reference = entry.paid_at if status == "pago" else entry.due_date
            if reference is None:
                continue
            if reference.tzinfo is None:
                reference = reference.replace(tzinfo=timezone.utc)
            if period == "today" and reference.date() != now.date():
                continue
            if period == "month" and (reference.year, reference.month) != (now.year, now.month):
                continue
            value += entry.amount
        return value.quantize(Decimal("0.01"))

    by_payment: dict[str, Decimal] = {}
    for entry in entries:
        if entry.entry_type == "receita" and entry.status == "pago" and entry.paid_at:
            paid_at = entry.paid_at
            if paid_at.tzinfo is None:
                paid_at = paid_at.replace(tzinfo=timezone.utc)
            if paid_at.date() == now.date():
                method = entry.payment_method or "Não informado"
                by_payment[method] = by_payment.get(method, Decimal("0")) + entry.amount

    receitas_mes = total("receita", "pago", "month")
    despesas_mes = total("despesa", "pago", "month")
    return {
        "receitas_hoje": total("receita", "pago", "today"),
        "despesas_hoje": total("despesa", "pago", "today"),
        "receitas_mes": receitas_mes,
        "despesas_mes": despesas_mes,
        "resultado_mes": receitas_mes - despesas_mes,
        "a_receber": total("receita", "pendente"),
        "a_pagar": total("despesa", "pendente"),
        "vencidas": sum(
            1 for entry in entries
            if entry.status == "pendente"
            and (entry.due_date.replace(tzinfo=timezone.utc) if entry.due_date.tzinfo is None else entry.due_date) < now
        ),
        "receitas_por_pagamento_hoje": {
            method: value.quantize(Decimal("0.01")) for method, value in by_payment.items()
        },
    }


@app.get("/api/finance/entries", response_model=list[FinancialEntryOut], tags=["Financeiro"])
def list_financial_entries(
    entry_type: str | None = None, status: str | None = None,
    unit_id: int | None = None, db: Session = Depends(get_db)
):
    query = db.query(FinancialEntry)
    if unit_id:
        query = query.filter(FinancialEntry.unit_id == unit_id)
    if entry_type:
        query = query.filter(FinancialEntry.entry_type == entry_type)
    if status:
        query = query.filter(FinancialEntry.status == status)
    entries = query.order_by(FinancialEntry.due_date, FinancialEntry.id).all()
    return [financial_entry_out(entry) for entry in entries]


@app.post(
    "/api/finance/entries", response_model=FinancialEntryOut, status_code=201, tags=["Financeiro"]
)
def create_financial_entry(payload: FinancialEntryCreate, db: Session = Depends(get_db)):
    entry = FinancialEntry(**payload.model_dump())
    if entry.status == "pago":
        entry.paid_at = datetime.now(timezone.utc)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return financial_entry_out(entry)


@app.post(
    "/api/finance/entries/{entry_id}/settle",
    response_model=FinancialEntryOut,
    tags=["Financeiro"],
)
def settle_financial_entry(
    entry_id: int, payload: SettleEntry, db: Session = Depends(get_db)
):
    entry = db.get(FinancialEntry, entry_id)
    if not entry or entry.status != "pendente":
        raise HTTPException(status_code=404, detail="Lançamento pendente não encontrado")
    entry.status = "pago"
    entry.paid_at = datetime.now(timezone.utc)
    entry.payment_method = payload.payment_method
    db.commit()
    db.refresh(entry)
    return financial_entry_out(entry)


@app.post(
    "/api/finance/entries/{entry_id}/cancel",
    response_model=FinancialEntryOut,
    tags=["Financeiro"],
)
def cancel_financial_entry(entry_id: int, db: Session = Depends(get_db)):
    entry = db.get(FinancialEntry, entry_id)
    if not entry or entry.status == "cancelado":
        raise HTTPException(status_code=404, detail="Lançamento ativo não encontrado")
    if entry.order_id:
        raise HTTPException(status_code=409, detail="Venda de comanda não pode ser cancelada por aqui")
    entry.status = "cancelado"
    db.commit()
    db.refresh(entry)
    return financial_entry_out(entry)


@app.get("/api/finance/cash-flow", tags=["Financeiro"])
def cash_flow(days: int = 30, unit_id: int | None = None, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    entries_query = db.query(FinancialEntry).filter(FinancialEntry.status == "pendente")
    if unit_id:
        entries_query = entries_query.filter(FinancialEntry.unit_id == unit_id)
    entries = entries_query.order_by(FinancialEntry.due_date).all()
    grouped: dict[str, dict] = {}
    for entry in entries:
        due = entry.due_date
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        if due.date() > (now.date().fromordinal(now.date().toordinal() + min(max(days, 1), 365))):
            continue
        day = grouped.setdefault(
            due.date().isoformat(),
            {"date": due.date().isoformat(), "receitas": Decimal("0"), "despesas": Decimal("0")},
        )
        day["receitas" if entry.entry_type == "receita" else "despesas"] += entry.amount
    result = []
    for day in grouped.values():
        day["saldo"] = day["receitas"] - day["despesas"]
        result.append(day)
    return result


@app.get("/api/finance/cash-session/current", response_model=CashSessionOut | None, tags=["Financeiro"])
def current_cash_session(unit_id: int = 1, db: Session = Depends(get_db)):
    return (
        db.query(CashSession)
        .filter_by(status="aberta", unit_id=unit_id)
        .order_by(CashSession.opened_at.desc())
        .first()
    )


@app.post(
    "/api/finance/cash-session/open",
    response_model=CashSessionOut,
    status_code=201,
    tags=["Financeiro"],
)
def open_cash_session(payload: CashSessionOpen, db: Session = Depends(get_db)):
    if db.query(CashSession).filter_by(status="aberta", unit_id=payload.unit_id).first():
        raise HTTPException(status_code=409, detail="Já existe um caixa aberto")
    session = CashSession(**payload.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@app.post(
    "/api/finance/cash-session/close", response_model=CashSessionOut, tags=["Financeiro"]
)
def close_cash_session(payload: CashSessionClose, db: Session = Depends(get_db)):
    session = (
        db.query(CashSession)
        .filter_by(status="aberta", unit_id=payload.unit_id)
        .order_by(CashSession.opened_at.desc())
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Nenhum caixa aberto")
    cash_entries = (
        db.query(FinancialEntry)
        .filter(
            FinancialEntry.status == "pago",
            FinancialEntry.payment_method == "Dinheiro",
            FinancialEntry.unit_id == session.unit_id,
            FinancialEntry.paid_at >= session.opened_at,
        )
        .all()
    )
    expected = session.opening_amount
    for entry in cash_entries:
        expected += entry.amount if entry.entry_type == "receita" else -entry.amount
    session.closed_by = payload.closed_by
    session.closed_at = datetime.now(timezone.utc)
    session.expected_amount = expected.quantize(Decimal("0.01"))
    session.counted_amount = payload.counted_amount
    session.difference = (payload.counted_amount - expected).quantize(Decimal("0.01"))
    session.status = "fechada"
    db.commit()
    db.refresh(session)
    return session


def report_period(start: date | None, end: date | None):
    today = datetime.now(timezone.utc).date()
    end_date = end or today
    start_date = start or (end_date - timedelta(days=29))
    if start_date > end_date:
        raise HTTPException(status_code=422, detail="A data inicial não pode ser maior que a final")
    return (
        datetime.combine(start_date, time.min, tzinfo=timezone.utc),
        datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc),
        start_date,
        end_date,
    )


def closed_orders(db: Session, start: date | None, end: date | None, unit_id: int | None = None):
    start_at, end_at, start_date, end_date = report_period(start, end)
    query = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.menu_item), joinedload(Order.table))
        .filter(Order.status == "fechada", Order.closed_at >= start_at, Order.closed_at < end_at)
    )
    if unit_id:
        query = query.filter(Order.unit_id == unit_id)
    orders = query.order_by(Order.closed_at).all()
    return orders, start_date, end_date


@app.get("/api/reports/sales", tags=["Relatórios"])
def sales_report(start: date | None = None, end: date | None = None, unit_id: int | None = None, db: Session = Depends(get_db)):
    orders, start_date, end_date = closed_orders(db, start, end, unit_id)
    total = sum((order.total or Decimal("0") for order in orders), Decimal("0"))
    subtotal = sum((order.subtotal or Decimal("0") for order in orders), Decimal("0"))
    service_fees = sum((order.service_fee or Decimal("0") for order in orders), Decimal("0"))
    items_sold = sum(item.quantity for order in orders for item in order.items)

    by_day: dict[str, dict] = {}
    by_payment: dict[str, dict] = {}
    for order in orders:
        closed_at = order.closed_at
        if closed_at.tzinfo is None:
            closed_at = closed_at.replace(tzinfo=timezone.utc)
        day_key = closed_at.date().isoformat()
        day = by_day.setdefault(day_key, {"date": day_key, "orders": 0, "total": Decimal("0")})
        day["orders"] += 1
        day["total"] += order.total or Decimal("0")
        method = order.payment_method or "Não informado"
        payment = by_payment.setdefault(method, {"payment_method": method, "orders": 0, "total": Decimal("0")})
        payment["orders"] += 1
        payment["total"] += order.total or Decimal("0")

    return {
        "start": start_date,
        "end": end_date,
        "total_sales": total.quantize(Decimal("0.01")),
        "subtotal": subtotal.quantize(Decimal("0.01")),
        "service_fees": service_fees.quantize(Decimal("0.01")),
        "orders": len(orders),
        "items_sold": items_sold,
        "average_ticket": (total / len(orders)).quantize(Decimal("0.01")) if orders else Decimal("0"),
        "by_day": sorted(by_day.values(), key=lambda item: item["date"]),
        "by_payment": sorted(by_payment.values(), key=lambda item: item["total"], reverse=True),
    }


@app.get("/api/reports/products", tags=["Relatórios"])
def products_report(start: date | None = None, end: date | None = None, unit_id: int | None = None, db: Session = Depends(get_db)):
    orders, _, _ = closed_orders(db, start, end, unit_id)
    products: dict[int, dict] = {}
    for order in orders:
        for item in order.items:
            product = products.setdefault(item.menu_item_id, {
                "menu_item_id": item.menu_item_id,
                "name": item.menu_item.name,
                "category": item.menu_item.category,
                "quantity": 0,
                "revenue": Decimal("0"),
            })
            product["quantity"] += item.quantity
            product["revenue"] += item.unit_price * item.quantity
    return sorted(products.values(), key=lambda item: (item["quantity"], item["revenue"]), reverse=True)


@app.get("/api/reports/tables", tags=["Relatórios"])
def tables_report(start: date | None = None, end: date | None = None, unit_id: int | None = None, db: Session = Depends(get_db)):
    orders, _, _ = closed_orders(db, start, end, unit_id)
    tables: dict[int, dict] = {}
    for order in orders:
        table = tables.setdefault(order.table_id, {
            "table_id": order.table_id, "table_number": order.table.number,
            "orders": 0, "total": Decimal("0"),
        })
        table["orders"] += 1
        table["total"] += order.total or Decimal("0")
    for table in tables.values():
        table["average_ticket"] = (table["total"] / table["orders"]).quantize(Decimal("0.01"))
    return sorted(tables.values(), key=lambda item: item["total"], reverse=True)


@app.get("/api/reports/waiters", tags=["Relatórios"])
def waiters_report(start: date | None = None, end: date | None = None, unit_id: int | None = None, db: Session = Depends(get_db)):
    orders, _, _ = closed_orders(db, start, end, unit_id)
    waiters: dict[str, dict] = {}
    for order in orders:
        waiter = waiters.setdefault(order.waiter, {
            "waiter": order.waiter, "orders": 0, "items": 0, "total": Decimal("0"),
        })
        waiter["orders"] += 1
        waiter["items"] += sum(item.quantity for item in order.items)
        waiter["total"] += order.total or Decimal("0")
    for waiter in waiters.values():
        waiter["average_ticket"] = (waiter["total"] / waiter["orders"]).quantize(Decimal("0.01"))
    return sorted(waiters.values(), key=lambda item: item["total"], reverse=True)


@app.get("/api/reports/export.csv", tags=["Relatórios"])
def export_sales_csv(start: date | None = None, end: date | None = None, unit_id: int | None = None, db: Session = Depends(get_db)):
    orders, start_date, end_date = closed_orders(db, start, end, unit_id)
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["comanda", "data_fechamento", "mesa", "atendente", "pagamento", "subtotal", "taxa_servico", "total", "itens"])
    for order in orders:
        writer.writerow([
            order.id,
            order.closed_at.isoformat() if order.closed_at else "",
            order.table.number,
            order.waiter,
            order.payment_method or "",
            str(order.subtotal or Decimal("0")).replace(".", ","),
            str(order.service_fee or Decimal("0")).replace(".", ","),
            str(order.total or Decimal("0")).replace(".", ","),
            sum(item.quantity for item in order.items),
        ])
    filename = f"vendas-{start_date.isoformat()}-a-{end_date.isoformat()}.csv"
    return Response(
        content="\ufeff" + output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/units", response_model=list[UnitOut], tags=["Rede"])
def list_units(db: Session = Depends(get_db)):
    return db.query(Unit).filter_by(active=True).order_by(Unit.id).all()


@app.post("/api/units", response_model=UnitOut, status_code=201, tags=["Rede"])
def create_unit(payload: UnitCreate, db: Session = Depends(get_db)):
    if db.query(Unit).filter_by(name=payload.name).first():
        raise HTTPException(status_code=409, detail="Já existe uma unidade com este nome")
    unit = Unit(**payload.model_dump())
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit


@app.patch("/api/units/{unit_id}", response_model=UnitOut, tags=["Rede"])
def update_unit(unit_id: int, payload: UnitUpdate, db: Session = Depends(get_db)):
    unit = db.get(Unit, unit_id)
    if not unit:
        raise HTTPException(status_code=404, detail="Unidade não encontrada")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(unit, field, value)
    db.commit()
    db.refresh(unit)
    return unit


@app.get("/api/units/dashboard", tags=["Rede"])
def network_dashboard(db: Session = Depends(get_db)):
    today = datetime.now(timezone.utc).date()
    units = db.query(Unit).filter_by(active=True).order_by(Unit.id).all()
    result = []
    for unit in units:
        orders_today = db.query(Order).filter(
            Order.unit_id == unit.id, Order.status == "fechada",
            func.date(Order.closed_at) == today,
        ).all()
        open_orders = db.query(Order).filter(
            Order.unit_id == unit.id, Order.status.in_(["aberta", "conta"])
        ).count()
        occupied = db.query(RestaurantTable).filter(
            RestaurantTable.unit_id == unit.id,
            RestaurantTable.status.in_(["ocupada", "conta"]),
        ).count()
        tables = db.query(RestaurantTable).filter_by(unit_id=unit.id).count()
        low_stock = sum(
            1 for ingredient in db.query(Ingredient).filter_by(unit_id=unit.id, active=True).all()
            if ingredient.current_stock <= ingredient.min_stock
        )
        pending = db.query(FinancialEntry).filter_by(unit_id=unit.id, status="pendente").all()
        result.append({
            "unit_id": unit.id,
            "name": unit.name,
            "city": unit.city,
            "sales_today": sum((o.total or Decimal("0") for o in orders_today), Decimal("0")).quantize(Decimal("0.01")),
            "orders_today": len(orders_today),
            "open_orders": open_orders,
            "occupied_tables": occupied,
            "tables": tables,
            "low_stock": low_stock,
            "a_receber": sum((e.amount for e in pending if e.entry_type == "receita"), Decimal("0")).quantize(Decimal("0.01")),
            "a_pagar": sum((e.amount for e in pending if e.entry_type == "despesa"), Decimal("0")).quantize(Decimal("0.01")),
            "users": db.query(UserAccount).filter_by(unit_id=unit.id, active=True).count(),
        })
    return {
        "units": result,
        "sales_today": sum((unit["sales_today"] for unit in result), Decimal("0")),
        "open_orders": sum(unit["open_orders"] for unit in result),
        "low_stock": sum(unit["low_stock"] for unit in result),
    }


@app.get("/api/users", response_model=list[UserOut], tags=["Rede"])
def list_users(unit_id: int | None = None, include_inactive: bool = False, db: Session = Depends(get_db)):
    query = db.query(UserAccount)
    if not include_inactive:
        query = query.filter_by(active=True)
    if unit_id is not None:
        query = query.filter((UserAccount.unit_id == unit_id) | (UserAccount.unit_id.is_(None)))
    return query.order_by(UserAccount.role, UserAccount.name).all()


@app.post("/api/users", response_model=UserOut, status_code=201, tags=["Rede"])
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    if payload.unit_id and not db.get(Unit, payload.unit_id):
        raise HTTPException(status_code=404, detail="Unidade não encontrada")
    if db.query(UserAccount).filter_by(email=payload.email).first():
        raise HTTPException(status_code=409, detail="Já existe um usuário com este e-mail")
    data = payload.model_dump()
    password = data.pop("password")
    user = UserAccount(**data, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.get("/api/units/{unit_id}/menu", tags=["Rede"])
def unit_menu(unit_id: int, db: Session = Depends(get_db)):
    if not db.get(Unit, unit_id):
        raise HTTPException(status_code=404, detail="Unidade não encontrada")
    prices = {
        price.menu_item_id: price
        for price in db.query(UnitMenuPrice).filter_by(unit_id=unit_id).all()
    }
    return [
        {
            "menu_item_id": item.id,
            "name": item.name,
            "category": item.category,
            "base_price": item.price,
            "unit_price": prices[item.id].price if item.id in prices else item.price,
            "active": prices[item.id].active if item.id in prices else True,
        }
        for item in db.query(MenuItem).filter_by(active=True).order_by(MenuItem.category, MenuItem.name).all()
    ]


@app.put("/api/units/{unit_id}/menu/{menu_item_id}", tags=["Rede"])
def update_unit_menu_price(
    unit_id: int, menu_item_id: int, payload: UnitMenuPriceUpdate,
    db: Session = Depends(get_db),
):
    if not db.get(Unit, unit_id):
        raise HTTPException(status_code=404, detail="Unidade não encontrada")
    if not db.get(MenuItem, menu_item_id):
        raise HTTPException(status_code=404, detail="Item do cardápio não encontrado")
    price = (
        db.query(UnitMenuPrice)
        .filter_by(unit_id=unit_id, menu_item_id=menu_item_id)
        .first()
    )
    if price:
        price.price = payload.price
        price.active = payload.active
    else:
        price = UnitMenuPrice(
            unit_id=unit_id, menu_item_id=menu_item_id,
            price=payload.price, active=payload.active,
        )
        db.add(price)
    db.commit()
    return {
        "unit_id": unit_id, "menu_item_id": menu_item_id,
        "price": price.price, "active": price.active,
    }


def user_payload(user: UserAccount) -> dict:
    return {
        "id": user.id, "unit_id": user.unit_id, "name": user.name,
        "email": user.email, "role": user.role, "active": user.active,
    }


@app.post("/api/auth/login", tags=["Autenticação"])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(UserAccount).filter_by(email=payload.email.lower().strip()).first()
    if not user or not user.active or not verify_password(payload.password, user.password_hash):
        write_audit(request, 401, {"email": payload.email.lower().strip()}, "E-mail ou senha incorretos")
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos")
    token = new_session_token()
    expires_at = datetime.now(timezone.utc) + timedelta(hours=12)
    db.add(AuthSession(
        user_id=user.id, token_hash=hash_token(token), expires_at=expires_at,
    ))
    db.commit()
    write_audit(request, 200, user_payload(user), "Login realizado")
    return {"access_token": token, "token_type": "bearer", "expires_at": expires_at, "user": user_payload(user)}


@app.get("/api/auth/me", tags=["Autenticação"])
def me(db: Session = Depends(get_db)):
    current = current_user_context.get()
    user = db.get(UserAccount, current["id"]) if current else None
    if not user:
        raise HTTPException(status_code=401, detail="Faça login para continuar")
    return user_payload(user)


@app.post("/api/auth/logout", tags=["Autenticação"])
def logout(request: Request, db: Session = Depends(get_db)):
    authorization = request.headers.get("authorization", "")
    token = authorization[7:] if authorization.lower().startswith("bearer ") else ""
    session = db.query(AuthSession).filter_by(token_hash=hash_token(token)).first()
    if session and not session.revoked_at:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "ok"}


@app.post("/api/auth/change-password", tags=["Autenticação"])
def change_password(payload: ChangePassword, db: Session = Depends(get_db)):
    current = current_user_context.get()
    user = db.get(UserAccount, current["id"]) if current else None
    if not user or not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Senha atual incorreta")
    user.password_hash = hash_password(payload.new_password)
    db.query(AuthSession).filter(
        AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)
    ).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()
    return {"status": "ok", "message": "Senha alterada. Faça login novamente."}


@app.patch("/api/users/{user_id}", response_model=UserOut, tags=["Rede"])
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.get(UserAccount, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    current = current_user_context.get()
    data = payload.model_dump(exclude_unset=True)
    if current and current["id"] == user.id and data.get("active") is False:
        raise HTTPException(status_code=409, detail="Você não pode desativar o próprio usuário")
    if user.role == "admin" and (data.get("active") is False or data.get("role") not in {None, "admin"}):
        active_admins = db.query(UserAccount).filter_by(role="admin", active=True).count()
        if active_admins <= 1:
            raise HTTPException(status_code=409, detail="A rede precisa manter pelo menos um admin ativo")
    if data.get("unit_id") and not db.get(Unit, data["unit_id"]):
        raise HTTPException(status_code=404, detail="Unidade não encontrada")
    for field, value in data.items():
        setattr(user, field, value)
    if data.get("active") is False:
        db.query(AuthSession).filter(
            AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)
        ).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/users/{user_id}/reset-password", tags=["Rede"])
def reset_user_password(
    user_id: int, payload: AdminResetPassword, db: Session = Depends(get_db)
):
    user = db.get(UserAccount, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    user.password_hash = hash_password(payload.new_password)
    db.query(AuthSession).filter(
        AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)
    ).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()
    return {"status": "ok", "message": f"Senha de {user.name} redefinida."}


@app.get("/api/audit", response_model=list[AuditLogOut], tags=["Auditoria"])
def list_audit_logs(
    limit: int = 100, action: str | None = None, user_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    return (
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(min(max(limit, 1), 500))
        .all()
    )


CATEGORY_EN = {
    "Entradas": "Starters",
    "Pratos principais": "Main courses",
    "Sobremesas": "Desserts",
    "Bebidas": "Drinks",
}


@app.get("/api/public/units", response_model=list[UnitOut], tags=["Cardápio virtual"])
def public_units(db: Session = Depends(get_db)):
    return db.query(Unit).filter_by(active=True).order_by(Unit.id).all()


@app.get("/api/public/menu", response_model=PublicMenuOut, tags=["Cardápio virtual"])
def public_menu(unit_id: int | None = None, db: Session = Depends(get_db)):
    unit = (
        db.get(Unit, unit_id)
        if unit_id
        else db.query(Unit).filter_by(active=True).order_by(Unit.id).first()
    )
    if not unit or not unit.active:
        raise HTTPException(status_code=404, detail="Unidade não encontrada")
    prices = {
        row.menu_item_id: row.price
        for row in db.query(UnitMenuPrice).filter_by(unit_id=unit.id).all()
    }
    items = (
        db.query(MenuItem)
        .filter_by(active=True)
        .order_by(MenuItem.category, MenuItem.name)
        .all()
    )
    return {
        "unit": unit,
        "items": [
            {
                "id": item.id,
                "name": item.name,
                "name_en": item.name_en or item.name,
                "description": item.description,
                "description_en": item.description_en or item.description,
                "category": item.category,
                "category_en": CATEGORY_EN.get(item.category, item.category),
                "price": prices.get(item.id, item.price),
            }
            for item in items
        ],
    }


@app.get("/api/public/tables/{table_id}/qr.svg", tags=["Cardápio virtual"])
def table_qr_code(table_id: int, request: Request, db: Session = Depends(get_db)):
    table = db.get(RestaurantTable, table_id)
    if not table:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")
    try:
        import segno
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Gerador de QR Code não instalado") from exc
    menu_url = (
        f"{str(request.base_url).rstrip('/')}/cardapio"
        f"?unit={table.unit_id}&table={table.number}"
    )
    output = io.BytesIO()
    segno.make(menu_url, error="m").save(output, kind="svg", scale=10, border=2)
    return FastAPIResponse(
        content=output.getvalue(),
        media_type="image/svg+xml",
        headers={
            "Content-Disposition": f'inline; filename="qr-mesa-{table.number}.svg"',
            "X-Menu-URL": menu_url,
        },
    )

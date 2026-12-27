from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from .auth import hash_password
from .models import CashSession, FinancialEntry, Ingredient, MenuItem, Order, OrderItem, RecipeItem, Reservation, RestaurantTable, StockMovement, Unit, UnitMenuPrice, UserAccount

MENU = [
    ("Burrata com tomates confit", "Burrata cremosa, pesto de manjericão e torrada artesanal", "54.00", "Entradas"),
    ("Carpaccio de filé", "Lâminas de filé, alcaparras, parmesão e rúcula", "62.00", "Entradas"),
    ("Risoto de cogumelos", "Arroz arbóreo, cogumelos frescos, parmesão e azeite trufado", "86.00", "Pratos principais"),
    ("Salmão grelhado", "Salmão, legumes da estação e manteiga de ervas", "98.00", "Pratos principais"),
    ("Filé ao molho de vinho", "Filé mignon, purê rústico e molho de vinho tinto", "112.00", "Pratos principais"),
    ("Massa fresca da casa", "Tagliatelle artesanal com molho de tomate e burrata", "74.00", "Pratos principais"),
    ("Petit gâteau", "Bolo quente de chocolate com sorvete de baunilha", "38.00", "Sobremesas"),
    ("Cheesecake de frutas vermelhas", "Base crocante, creme leve e calda artesanal", "36.00", "Sobremesas"),
    ("Suco natural", "Laranja, maracujá ou abacaxi com hortelã", "18.00", "Bebidas"),
    ("Água mineral", "Com ou sem gás, 500 ml", "9.00", "Bebidas"),
    ("Refrigerante lata", "350 ml, servido gelado", "10.00", "Bebidas"),
    ("Café espresso", "Blend especial da casa", "12.00", "Bebidas"),
]


MENU_EN = {
    "Burrata com tomates confit": ("Burrata with confit tomatoes", "Creamy burrata, basil pesto and artisan toast"),
    "Carpaccio de filé": ("Beef carpaccio", "Thin slices of beef, capers, Parmesan and arugula"),
    "Risoto de cogumelos": ("Mushroom risotto", "Arborio rice, fresh mushrooms, Parmesan and truffle oil"),
    "Salmão grelhado": ("Grilled salmon", "Salmon, seasonal vegetables and herb butter"),
    "Filé ao molho de vinho": ("Beef fillet with wine sauce", "Beef tenderloin, rustic mashed potatoes and red wine sauce"),
    "Massa fresca da casa": ("House fresh pasta", "Handmade tagliatelle with tomato sauce and burrata"),
    "Petit gâteau": ("Petit gâteau", "Warm chocolate cake with vanilla ice cream"),
    "Cheesecake de frutas vermelhas": ("Red berry cheesecake", "Crisp base, light cream and house-made berry sauce"),
    "Suco natural": ("Fresh juice", "Orange, passion fruit or pineapple with mint"),
    "Água mineral": ("Mineral water", "Still or sparkling, 500 ml"),
    "Refrigerante lata": ("Canned soft drink", "350 ml, served chilled"),
    "Café espresso": ("Espresso", "Special house blend"),
}


INGREDIENTS = [
    ("Burrata", "un", "18", "6", "16.00"),
    ("Tomate cereja", "kg", "4.500", "2", "22.00"),
    ("Filé mignon", "kg", "8.200", "3", "89.00"),
    ("Arroz arbóreo", "kg", "6.000", "2", "18.00"),
    ("Cogumelos frescos", "kg", "1.200", "1.500", "64.00"),
    ("Parmesão", "kg", "2.400", "0.800", "95.00"),
    ("Salmão", "kg", "5.600", "2", "78.00"),
    ("Massa fresca", "kg", "4.000", "1.500", "28.00"),
    ("Chocolate meio amargo", "kg", "3.000", "1", "52.00"),
    ("Sorvete de baunilha", "L", "4.000", "1.500", "24.00"),
    ("Laranja", "kg", "12.000", "5", "7.00"),
    ("Água mineral 500 ml", "un", "48", "24", "2.20"),
    ("Refrigerante lata", "un", "36", "24", "3.10"),
    ("Café em grãos", "kg", "0.700", "1", "68.00"),
]

RECIPES = {
    "Burrata com tomates confit": [("Burrata", "1"), ("Tomate cereja", "0.120")],
    "Carpaccio de filé": [("Filé mignon", "0.120"), ("Parmesão", "0.030")],
    "Risoto de cogumelos": [("Arroz arbóreo", "0.090"), ("Cogumelos frescos", "0.120"), ("Parmesão", "0.040")],
    "Salmão grelhado": [("Salmão", "0.220")],
    "Filé ao molho de vinho": [("Filé mignon", "0.250")],
    "Massa fresca da casa": [("Massa fresca", "0.160"), ("Tomate cereja", "0.100"), ("Burrata", "0.500")],
    "Petit gâteau": [("Chocolate meio amargo", "0.080"), ("Sorvete de baunilha", "0.120")],
    "Suco natural": [("Laranja", "0.350")],
    "Água mineral": [("Água mineral 500 ml", "1")],
    "Refrigerante lata": [("Refrigerante lata", "1")],
    "Café espresso": [("Café em grãos", "0.018")],
}


def seed_inventory(db: Session) -> None:
    if db.query(Ingredient).first():
        return
    ingredients = {}
    for name, unit, stock, minimum, cost in INGREDIENTS:
        ingredient = Ingredient(
            name=name, unit=unit, current_stock=Decimal(stock),
            min_stock=Decimal(minimum), cost_per_unit=Decimal(cost),
        )
        ingredients[name] = ingredient
        db.add(ingredient)
    db.flush()
    menu_by_name = {item.name: item for item in db.query(MenuItem).all()}
    for dish, recipe in RECIPES.items():
        menu_item = menu_by_name.get(dish)
        if not menu_item:
            continue
        for ingredient_name, quantity in recipe:
            db.add(RecipeItem(
                menu_item_id=menu_item.id,
                ingredient_id=ingredients[ingredient_name].id,
                quantity=Decimal(quantity),
            ))
    for ingredient in ingredients.values():
        db.add(StockMovement(
            ingredient_id=ingredient.id, movement_type="entrada",
            quantity=ingredient.current_stock, reason="Estoque inicial de demonstração",
        ))
    db.commit()


def seed_finance(db: Session) -> None:
    if db.query(FinancialEntry).filter(FinancialEntry.order_id.is_(None)).first():
        return
    now = datetime.now(timezone.utc)
    entries = [
        FinancialEntry(entry_type="despesa", category="Aluguel", description="Aluguel da unidade Centro",
                       amount=Decimal("6500"), due_date=now + timedelta(days=5)),
        FinancialEntry(entry_type="despesa", category="Fornecedores", description="Compra de cogumelos e hortifruti",
                       amount=Decimal("840.50"), due_date=now + timedelta(days=2)),
        FinancialEntry(entry_type="despesa", category="Utilidades", description="Conta de energia",
                       amount=Decimal("1120.75"), due_date=now - timedelta(days=3),
                       paid_at=now - timedelta(days=3), status="pago", payment_method="Boleto"),
        FinancialEntry(entry_type="despesa", category="Equipe", description="Folha de pagamento",
                       amount=Decimal("12800"), due_date=now + timedelta(days=7)),
        FinancialEntry(entry_type="receita", category="Eventos", description="Reserva de evento corporativo",
                       amount=Decimal("3500"), due_date=now + timedelta(days=4)),
        FinancialEntry(entry_type="receita", category="Delivery", description="Repasse de aplicativo de delivery",
                       amount=Decimal("1890.40"), due_date=now - timedelta(days=1),
                       paid_at=now - timedelta(days=1), status="pago", payment_method="Transferência"),
    ]
    db.add_all(entries)
    if not db.query(CashSession).first():
        db.add(CashSession(opened_by="Equipe do caixa", opening_amount=Decimal("300")))
    db.commit()


def seed_sales_history(db: Session) -> None:
    today_start = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
    if db.query(Order).filter(Order.status == "fechada", Order.closed_at < today_start).first():
        return
    tables = db.query(RestaurantTable).order_by(RestaurantTable.number).all()
    menu = db.query(MenuItem).order_by(MenuItem.id).all()
    if not tables or not menu:
        return
    waiters = ["Ana", "Bruno", "Carla"]
    payments = ["Pix", "Cartão de crédito", "Cartão de débito", "Dinheiro"]
    for index in range(21):
        days_ago = 7 - (index // 3)
        closed_at = today_start - timedelta(days=days_ago) + timedelta(hours=12 + (index % 3) * 3, minutes=15)
        table = tables[(index * 5) % len(tables)]
        first = menu[(index * 3) % len(menu)]
        second = menu[(index * 5 + 2) % len(menu)]
        items_data = [(first, 1 + index % 3), (second, 1 + (index + 1) % 2)]
        subtotal = sum((item.price * qty for item, qty in items_data), Decimal("0"))
        service_fee = (subtotal * Decimal("0.10")).quantize(Decimal("0.01"))
        order = Order(
            table_id=table.id, waiter=waiters[index % len(waiters)], status="fechada",
            opened_at=closed_at - timedelta(hours=1), closed_at=closed_at,
            payment_method=payments[index % len(payments)], subtotal=subtotal,
            service_fee=service_fee, total=subtotal + service_fee,
        )
        db.add(order)
        db.flush()
        for item, qty in items_data:
            db.add(OrderItem(
                order_id=order.id, menu_item_id=item.id, quantity=qty,
                unit_price=item.price, kitchen_status="entregue",
                created_at=closed_at - timedelta(minutes=45),
                sent_at=closed_at - timedelta(minutes=40), stock_deducted=True,
            ))
        db.add(FinancialEntry(
            entry_type="receita", category="Vendas",
            description=f"Comanda {order.id} · Mesa {table.number}",
            amount=order.total, due_date=closed_at, paid_at=closed_at,
            status="pago", payment_method=order.payment_method, order_id=order.id,
        ))
    db.commit()


def seed_units(db: Session) -> None:
    centro = db.query(Unit).filter_by(name="Unidade Centro").first()
    if not centro:
        centro = Unit(name="Unidade Centro", city="São Paulo", address="Av. Paulista, 1000", phone="(11) 3000-1000")
        db.add(centro); db.flush()
    jardins = db.query(Unit).filter_by(name="Unidade Jardins").first()
    if not jardins:
        jardins = Unit(name="Unidade Jardins", city="São Paulo", address="Rua Oscar Freire, 500", phone="(11) 3000-2000")
        db.add(jardins); db.flush()
    db.commit()

    if not db.query(RestaurantTable).filter_by(unit_id=jardins.id).first():
        seats = [2, 4, 4, 6, 4, 8]
        db.add_all([
            RestaurantTable(unit_id=jardins.id, number=101+i, seats=seats[i])
            for i in range(6)
        ])
        db.commit()

    users = [
        (None, "Administração da rede", "admin@sabor-e-gestao.local", "admin", "admin123"),
        (centro.id, "Ana Atendimento", "ana.centro@sabor-e-gestao.local", "atendente", "ana12345"),
        (centro.id, "Bruno Atendimento", "bruno.centro@sabor-e-gestao.local", "atendente", "bruno123"),
        (jardins.id, "Carla Gerente", "carla.jardins@sabor-e-gestao.local", "gerente", "carla123"),
        (jardins.id, "Diego Cozinha", "diego.jardins@sabor-e-gestao.local", "cozinha", "diego123"),
    ]
    for unit_id, name, email, role, password in users:
        user = db.query(UserAccount).filter_by(email=email).first()
        if not user:
            db.add(UserAccount(
                unit_id=unit_id, name=name, email=email, role=role,
                password_hash=hash_password(password),
            ))
        elif not user.password_hash:
            user.password_hash = hash_password(password)
    db.commit()

    if not db.query(UnitMenuPrice).filter_by(unit_id=jardins.id).first():
        for item in db.query(MenuItem).all():
            factor = Decimal("1.10") if item.category == "Pratos principais" else Decimal("1.05")
            price = (item.price * factor).quantize(Decimal("1"))
            db.add(UnitMenuPrice(unit_id=jardins.id, menu_item_id=item.id, price=price))
        db.commit()

    if not db.query(Ingredient).filter_by(unit_id=jardins.id).first():
        for ingredient in db.query(Ingredient).filter_by(unit_id=centro.id).all():
            clone = Ingredient(
                unit_id=jardins.id, name=ingredient.name, unit=ingredient.unit,
                current_stock=(ingredient.current_stock * Decimal("0.6")).quantize(Decimal("0.001")),
                min_stock=ingredient.min_stock, cost_per_unit=ingredient.cost_per_unit,
            )
            db.add(clone); db.flush()
            db.add(StockMovement(
                ingredient_id=clone.id, movement_type="entrada",
                quantity=clone.current_stock, reason="Estoque inicial da Unidade Jardins",
            ))
        db.commit()

    if not db.query(Order).filter_by(unit_id=jardins.id, status="fechada").first():
        tables = db.query(RestaurantTable).filter_by(unit_id=jardins.id).order_by(RestaurantTable.number).all()
        menu = db.query(MenuItem).order_by(MenuItem.id).all()
        prices = {p.menu_item_id: p.price for p in db.query(UnitMenuPrice).filter_by(unit_id=jardins.id).all()}
        today_start = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
        for index in range(6):
            closed_at = today_start - timedelta(days=3-(index//2)) + timedelta(hours=13+(index%2)*6)
            table = tables[index % len(tables)]
            item = menu[(index*2+2) % len(menu)]
            qty = 2
            unit_price = prices.get(item.id, item.price)
            subtotal = unit_price * qty
            fee = (subtotal * Decimal("0.10")).quantize(Decimal("0.01"))
            order = Order(
                unit_id=jardins.id, table_id=table.id, waiter="Carla", status="fechada",
                opened_at=closed_at-timedelta(hours=1), closed_at=closed_at,
                payment_method="Pix" if index % 2 == 0 else "Cartão de crédito",
                subtotal=subtotal, service_fee=fee, total=subtotal+fee,
            )
            db.add(order); db.flush()
            db.add(OrderItem(
                order_id=order.id, menu_item_id=item.id, quantity=qty, unit_price=unit_price,
                kitchen_status="entregue", created_at=closed_at-timedelta(minutes=45),
                sent_at=closed_at-timedelta(minutes=40), stock_deducted=True,
            ))
            db.add(FinancialEntry(
                unit_id=jardins.id, entry_type="receita", category="Vendas",
                description=f"Comanda {order.id} · Mesa {table.number}",
                amount=order.total, due_date=closed_at, paid_at=closed_at,
                status="pago", payment_method=order.payment_method, order_id=order.id,
            ))
        db.commit()


def seed_database(db: Session) -> None:
    for item in db.query(MenuItem).all():
        translated = MENU_EN.get(item.name)
        if translated:
            if not item.name_en:
                item.name_en = translated[0]
            if not item.description_en:
                item.description_en = translated[1]
    db.commit()
    if db.query(RestaurantTable).first():
        seed_inventory(db)
        seed_finance(db)
        seed_sales_history(db)
        seed_units(db)
        return

    seats = [2, 2, 4, 4, 4, 6, 2, 4, 6, 8, 4, 2]
    tables = [RestaurantTable(number=i + 1, seats=seats[i]) for i in range(12)]
    menu = [
        MenuItem(
            name=name, name_en=MENU_EN.get(name, (name, desc))[0],
            description=desc, description_en=MENU_EN.get(name, (name, desc))[1],
            price=Decimal(price), category=category,
        )
        for name, desc, price, category in MENU
    ]
    db.add_all(tables + menu)
    db.flush()

    today = datetime.now(timezone.utc).date()
    reservations = [
        Reservation(
            customer_name="Mariana Costa",
            table_id=tables[6].id,
            people=2,
            reserved_at=datetime.combine(today, time(19, 30), tzinfo=timezone.utc),
            notes="Mesa perto da janela",
        ),
        Reservation(
            customer_name="Família Almeida",
            table_id=tables[9].id,
            people=7,
            reserved_at=datetime.combine(today, time(20, 0), tzinfo=timezone.utc),
            notes="Aniversário",
        ),
    ]
    tables[6].status = "reservada"
    tables[9].status = "reservada"

    order_4 = Order(table_id=tables[3].id, waiter="Ana", status="aberta")
    order_6 = Order(table_id=tables[5].id, waiter="Bruno", status="conta")
    tables[3].status = "ocupada"
    tables[5].status = "conta"
    db.add_all(reservations + [order_4, order_6])
    db.flush()

    now = datetime.now(timezone.utc)
    db.add_all(
        [
            OrderItem(
                order_id=order_4.id,
                menu_item_id=menu[2].id,
                quantity=1,
                note="Sem parmesão",
                unit_price=menu[2].price,
                kitchen_status="preparando",
                sent_at=now - timedelta(minutes=8),
            ),
            OrderItem(
                order_id=order_4.id,
                menu_item_id=menu[8].id,
                quantity=2,
                unit_price=menu[8].price,
                kitchen_status="entregue",
                sent_at=now - timedelta(minutes=8),
            ),
            OrderItem(
                order_id=order_6.id,
                menu_item_id=menu[4].id,
                quantity=2,
                note="Ao ponto",
                unit_price=menu[4].price,
                kitchen_status="entregue",
                sent_at=now - timedelta(minutes=45),
            ),
            OrderItem(
                order_id=order_6.id,
                menu_item_id=menu[6].id,
                quantity=1,
                unit_price=menu[6].price,
                kitchen_status="entregue",
                sent_at=now - timedelta(minutes=15),
            ),
        ]
    )
    db.commit()
    seed_inventory(db)
    seed_finance(db)
    seed_sales_history(db)
    seed_units(db)

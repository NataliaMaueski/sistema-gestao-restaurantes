from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from .models import MenuItem, Order, OrderItem, Reservation, RestaurantTable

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


def seed_database(db: Session) -> None:
    if db.query(RestaurantTable).first():
        return

    seats = [2, 2, 4, 4, 4, 6, 2, 4, 6, 8, 4, 2]
    tables = [RestaurantTable(number=i + 1, seats=seats[i]) for i in range(12)]
    menu = [
        MenuItem(name=name, description=desc, price=Decimal(price), category=category)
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

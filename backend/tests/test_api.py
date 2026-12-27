import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient

from app.main import app


def login(client, email="admin@sabor-e-gestao.local", password="admin123"):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    client.headers.update({"Authorization": f"Bearer {response.json()['access_token']}"})
    return response.json()


def test_health_and_seed_data():
    with TestClient(app) as client:
        login(client)
        assert client.get("/health").json() == {"status": "ok"}
        tables = client.get("/api/tables").json()
        menu = client.get("/api/menu").json()
        assert len([t for t in tables if t["unit_id"] == 1]) == 12
        assert len(menu) == 12
        assert client.get("/api/dashboard").json()["mesas_ocupadas"] == 2
        home = client.get("/")
        assert home.status_code == 200
        assert "Conectado à API" in home.text
        assert "/api/orders" in home.text


def test_full_table_flow():
    with TestClient(app) as client:
        login(client)
        table = next(t for t in client.get("/api/tables").json() if t["number"] == 1)
        menu_item = client.get("/api/menu", params={"category": "Pratos principais"}).json()[0]

        order = client.post("/api/orders", json={"table_id": table["id"], "waiter": "Ana"})
        assert order.status_code == 201
        order_id = order.json()["id"]

        added = client.post(
            f"/api/orders/{order_id}/items",
            json={"menu_item_id": menu_item["id"], "quantity": 2, "note": "Sem cebola"},
        )
        assert added.status_code == 201
        assert added.json()["items"][0]["quantity"] == 2

        sent = client.post(f"/api/orders/{order_id}/send-to-kitchen")
        assert sent.status_code == 200
        item_id = sent.json()["items"][0]["id"]
        assert sent.json()["items"][0]["kitchen_status"] == "novo"

        for status in ["preparando", "pronto", "entregue"]:
            response = client.patch(
                f"/api/kitchen/items/{item_id}/status", json={"status": status}
            )
            assert response.status_code == 200

        assert client.post(f"/api/orders/{order_id}/request-bill").status_code == 200
        closed = client.post(
            f"/api/orders/{order_id}/close",
            json={"payment_method": "Pix", "service_fee_rate": "0.10"},
        )
        assert closed.status_code == 200
        assert closed.json()["status"] == "fechada"
        assert float(closed.json()["total"]) > float(closed.json()["subtotal"])

        refreshed_table = next(
            t for t in client.get("/api/tables").json() if t["id"] == table["id"]
        )
        assert refreshed_table["status"] == "livre"


def test_reservation_flow():
    with TestClient(app) as client:
        login(client)
        reservations = client.get("/api/reservations").json()
        assert len(reservations) >= 1
        check_in = client.post(f"/api/reservations/{reservations[0]['id']}/check-in")
        assert check_in.status_code == 200
        assert check_in.json()["status"] == "aberta"


def test_inventory_and_automatic_deduction():
    with TestClient(app) as client:
        login(client)
        ingredients = client.get("/api/ingredients").json()
        assert len(ingredients) >= 14
        mushrooms = next(i for i in ingredients if i["name"] == "Cogumelos frescos")
        assert mushrooms["low_stock"] is True
        assert client.get("/api/stock/dashboard").json()["abaixo_do_minimo"] >= 1

        entry = client.post(
            f"/api/ingredients/{mushrooms['id']}/movements",
            json={"movement_type": "entrada", "quantity": "2", "reason": "Compra teste"},
        )
        assert entry.status_code == 200
        stock_before_sale = float(entry.json()["current_stock"])

        table = next(t for t in client.get("/api/tables").json() if t["number"] == 2)
        risotto = next(
            i for i in client.get("/api/menu").json() if i["name"] == "Risoto de cogumelos"
        )
        recipe = client.get(f"/api/menu/{risotto['id']}/recipe").json()
        assert any(item["ingredient_id"] == mushrooms["id"] for item in recipe)

        order = client.post("/api/orders", json={"table_id": table["id"]}).json()
        client.post(
            f"/api/orders/{order['id']}/items",
            json={"menu_item_id": risotto["id"], "quantity": 2},
        )
        assert client.post(f"/api/orders/{order['id']}/send-to-kitchen").status_code == 200

        updated = next(
            i for i in client.get("/api/ingredients").json() if i["id"] == mushrooms["id"]
        )
        assert float(updated["current_stock"]) == stock_before_sale - 0.24
        movements = client.get("/api/stock/movements").json()
        assert any(m["movement_type"] == "venda" for m in movements)


def test_finance_entries_and_cash_session():
    with TestClient(app) as client:
        login(client)
        dashboard = client.get("/api/finance/dashboard").json()
        assert float(dashboard["a_pagar"]) > 0
        assert float(dashboard["a_receber"]) > 0

        entries = client.get("/api/finance/entries", params={"status": "pendente"}).json()
        assert entries
        expense = next(e for e in entries if e["entry_type"] == "despesa")
        settled = client.post(
            f"/api/finance/entries/{expense['id']}/settle",
            json={"payment_method": "Pix"},
        )
        assert settled.status_code == 200
        assert settled.json()["status"] == "pago"

        created = client.post("/api/finance/entries", json={
            "entry_type": "receita", "category": "Eventos",
            "description": "Sinal de evento teste", "amount": "500.00",
            "due_date": "2027-01-10T12:00:00Z",
        })
        assert created.status_code == 201
        assert client.get("/api/finance/cash-flow", params={"days": 365}).status_code == 200

        current = client.get("/api/finance/cash-session/current")
        assert current.status_code == 200
        if current.json() is None:
            opened = client.post("/api/finance/cash-session/open", json={
                "opened_by": "Ana", "opening_amount": "300.00"
            })
            assert opened.status_code == 201
        closed = client.post("/api/finance/cash-session/close", json={
            "closed_by": "Ana", "counted_amount": "300.00"
        })
        assert closed.status_code == 200
        assert closed.json()["status"] == "fechada"
        assert closed.json()["difference"] is not None


def test_closed_order_creates_financial_entry():
    with TestClient(app) as client:
        login(client)
        sales_before = [
            e for e in client.get("/api/finance/entries").json() if e["category"] == "Vendas"
        ]
        table = next(t for t in client.get("/api/tables").json() if t["number"] == 3)
        item = client.get("/api/menu").json()[0]
        order = client.post("/api/orders", json={"table_id": table["id"]}).json()
        client.post(f"/api/orders/{order['id']}/items", json={"menu_item_id": item["id"]})
        closed = client.post(
            f"/api/orders/{order['id']}/close",
            json={"payment_method": "Pix", "service_fee_rate": "0"},
        )
        assert closed.status_code == 200
        sales_after = [
            e for e in client.get("/api/finance/entries").json() if e["category"] == "Vendas"
        ]
        assert len(sales_after) == len(sales_before) + 1
        assert sales_after[-1]["order_id"] == order["id"]


def test_sales_reports_and_csv_export():
    with TestClient(app) as client:
        login(client)
        report = client.get("/api/reports/sales").json()
        assert report["orders"] >= 21
        assert float(report["total_sales"]) > 0
        assert float(report["average_ticket"]) > 0
        assert report["by_day"]
        assert report["by_payment"]

        products = client.get("/api/reports/products").json()
        assert products
        assert products[0]["quantity"] >= products[-1]["quantity"]

        tables = client.get("/api/reports/tables").json()
        waiters = client.get("/api/reports/waiters").json()
        assert tables and waiters
        assert sum(t["orders"] for t in tables) == report["orders"]
        assert sum(w["orders"] for w in waiters) == report["orders"]

        export = client.get("/api/reports/export.csv")
        assert export.status_code == 200
        assert "comanda;data_fechamento;mesa" in export.text
        assert "attachment" in export.headers["content-disposition"]


def test_multiunit_network():
    with TestClient(app) as client:
        login(client)
        units = client.get("/api/units").json()
        assert len(units) >= 2
        centro, jardins = units[0], units[1]

        centro_tables = client.get("/api/tables", params={"unit_id": centro["id"]}).json()
        jardins_tables = client.get("/api/tables", params={"unit_id": jardins["id"]}).json()
        assert centro_tables and jardins_tables
        assert all(t["unit_id"] == jardins["id"] for t in jardins_tables)

        centro_menu = client.get("/api/menu", params={"unit_id": centro["id"]}).json()
        jardins_menu = client.get("/api/menu", params={"unit_id": jardins["id"]}).json()
        centro_risotto = next(i for i in centro_menu if i["name"] == "Risoto de cogumelos")
        jardins_risotto = next(i for i in jardins_menu if i["name"] == "Risoto de cogumelos")
        assert float(jardins_risotto["price"]) > float(centro_risotto["price"])

        users = client.get("/api/users", params={"unit_id": jardins["id"]}).json()
        assert any(u["role"] == "admin" for u in users)
        assert any(u["unit_id"] == jardins["id"] for u in users)

        network = client.get("/api/units/dashboard").json()
        assert len(network["units"]) >= 2
        assert network["units"][1]["tables"] == len(jardins_tables)

        report = client.get("/api/reports/sales", params={"unit_id": jardins["id"]}).json()
        assert report["orders"] >= 6

        updated = client.put(
            f"/api/units/{jardins['id']}/menu/{jardins_risotto['id']}",
            json={"price": "99.00", "active": True},
        )
        assert updated.status_code == 200
        refreshed = next(
            i for i in client.get("/api/menu", params={"unit_id": jardins["id"]}).json()
            if i["id"] == jardins_risotto["id"]
        )
        assert float(refreshed["price"]) == 99.0


def test_login_permissions_and_unit_isolation():
    with TestClient(app) as client:
        assert client.get("/api/tables").status_code == 401
        wrong = client.post("/api/auth/login", json={
            "email": "admin@sabor-e-gestao.local", "password": "errada123"
        })
        assert wrong.status_code == 401

        session = login(
            client, "ana.centro@sabor-e-gestao.local", "ana12345"
        )
        assert session["user"]["role"] == "atendente"
        assert client.get("/api/auth/me").json()["email"] == "ana.centro@sabor-e-gestao.local"
        assert client.get("/api/tables", params={"unit_id": 1}).status_code == 200
        assert client.get("/api/tables", params={"unit_id": 2}).status_code == 403
        assert client.get("/api/finance/dashboard", params={"unit_id": 1}).status_code == 403
        assert client.get("/api/ingredients", params={"unit_id": 1}).status_code == 403
        assert client.get("/api/units/dashboard").status_code == 403

        assert client.post("/api/auth/logout").status_code == 200
        assert client.get("/api/auth/me").status_code == 401


def test_audit_deactivation_and_password_reset():
    with TestClient(app) as client:
        login(client)
        users = client.get("/api/users", params={"include_inactive": True}).json()
        ana = next(u for u in users if u["email"] == "ana.centro@sabor-e-gestao.local")

        deactivated = client.patch(f"/api/users/{ana['id']}", json={"active": False})
        assert deactivated.status_code == 200
        assert deactivated.json()["active"] is False

        blocked = client.post("/api/auth/login", json={
            "email": ana["email"], "password": "ana12345"
        })
        assert blocked.status_code == 401

        reset = client.post(
            f"/api/users/{ana['id']}/reset-password",
            json={"new_password": "nova-senha-123"},
        )
        assert reset.status_code == 200
        reactivated = client.patch(f"/api/users/{ana['id']}", json={"active": True})
        assert reactivated.status_code == 200

        audit = client.get("/api/audit", params={"limit": 100}).json()
        actions = {entry["action"] for entry in audit}
        assert "login_sucesso" in actions
        assert "login_negado" in actions
        assert "gestao_usuario" in actions

    with TestClient(app) as client:
        session = login(client, ana["email"], "nova-senha-123")
        assert session["user"]["active"] is True
        assert client.get("/api/audit").status_code == 403
        assert client.patch(f"/api/users/{ana['id']}", json={"active": False}).status_code == 403

    # Restaura a senha de demonstração para os demais testes e para a usuária.
    with TestClient(app) as client:
        login(client)
        client.post(
            f"/api/users/{ana['id']}/reset-password",
            json={"new_password": "ana12345"},
        )


def test_public_bilingual_menu_without_login():
    with TestClient(app) as client:
        units = client.get("/api/public/units")
        assert units.status_code == 200
        assert len(units.json()) >= 2

        menu = client.get("/api/public/menu", params={"unit_id": units.json()[0]["id"]})
        assert menu.status_code == 200
        items = menu.json()["items"]
        risotto = next(item for item in items if item["name"] == "Risoto de cogumelos")
        assert risotto["name_en"] == "Mushroom risotto"
        assert risotto["category_en"] == "Main courses"
        assert "password" not in str(menu.json()).lower()

        # O cardápio é público, mas a operação interna continua protegida.
        assert client.get("/api/dashboard").status_code == 401


def test_table_qr_code_points_to_accessible_menu():
    with TestClient(app) as client:
        login(client)
        table = client.get("/api/tables", params={"unit_id": 1}).json()[0]
    with TestClient(app) as client:
        qr = client.get(f"/api/public/tables/{table['id']}/qr.svg")
        assert qr.status_code == 200
        assert qr.headers["content-type"].startswith("image/svg+xml")
        assert f"/cardapio?unit=1&table={table['number']}" in qr.headers["x-menu-url"]
        assert b"<svg" in qr.content

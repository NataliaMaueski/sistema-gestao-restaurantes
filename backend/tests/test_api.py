import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_seed_data():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        tables = client.get("/api/tables").json()
        menu = client.get("/api/menu").json()
        assert len(tables) == 12
        assert len(menu) == 12
        assert client.get("/api/dashboard").json()["mesas_ocupadas"] == 2
        home = client.get("/")
        assert home.status_code == 200
        assert "Conectado à API" in home.text
        assert "/api/orders" in home.text


def test_full_table_flow():
    with TestClient(app) as client:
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
        reservations = client.get("/api/reservations").json()
        assert len(reservations) >= 1
        check_in = client.post(f"/api/reservations/{reservations[0]['id']}/check-in")
        assert check_in.status_code == 200
        assert check_in.json()["status"] == "aberta"


def test_inventory_and_automatic_deduction():
    with TestClient(app) as client:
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

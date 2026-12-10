"""API tests. They run against a real MySQL/MariaDB server and RESET the
online_bookstore database from sql/schema_and_seed.sql before every test, so never
point them at data you care about.

    cd backend
    DB_PASSWORD=yourpassword pytest -v
"""

import os
from pathlib import Path

import pymysql
import pytest
from fastapi.testclient import TestClient

import db
from main import app

SEED_FILE = Path(__file__).resolve().parent.parent / "sql" / "schema_and_seed.sql"


@pytest.fixture(autouse=True)
def fresh_database():
    conn = pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(SEED_FILE.read_text())
            while cur.nextset():
                pass
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_headers(client):
    res = client.post("/api/admin/login", json={"username": "aarce", "password": "Passw0rd!1"})
    assert res.status_code == 200
    return {"X-Admin-Token": res.json()["token"]}


def stock(isbn):
    return db.query_one("SELECT StockQty FROM book WHERE ISBN = %s", (isbn,))["StockQty"]


# --- catalog -----------------------------------------------------------------

def test_book_list_has_authors_categories_and_ratings(client):
    books = client.get("/api/books").json()
    assert len(books) == 6
    naruto = next(b for b in books if b["Title"].startswith("Naruto"))
    assert naruto["Authors"] == "Masashi Kishimoto"
    assert "Shonen" in naruto["Categories"]
    assert naruto["ReviewCount"] == 2 and float(naruto["AvgRating"]) == 4.5


def test_search_by_title_and_author_and_category(client):
    assert [b["Title"] for b in client.get("/api/books", params={"q": "one piece"}).json()] == [
        "One Piece, Vol. 1"
    ]
    assert len(client.get("/api/books", params={"q": "Toriyama"}).json()) == 1
    box_sets = client.get("/api/books", params={"category_id": 5}).json()
    assert len(box_sets) == 2


# --- customers ----------------------------------------------------------------

def register(client, **overrides):
    body = {
        "email": "New.Person@example.com", "first_name": "New", "last_name": "Person",
        "ship_street": "1 Main St", "ship_city": "Macon", "ship_state": "GA", "ship_zip": "31201",
    }
    body.update(overrides)
    return client.post("/api/customers", json=body)


def test_register_adds_new_zip_code_and_links_customer(client):
    res = register(client)
    assert res.status_code == 201
    customer = res.json()
    assert customer["ShipCity"] == "Macon" and customer["BillZip"] == "31201"
    assert db.query_one("SELECT City FROM zip_code WHERE ZipCode = '31201'")["City"] == "Macon"


def test_register_with_known_zip_keeps_existing_city(client):
    res = register(client, ship_zip="30303", ship_city="Typo City")
    assert res.status_code == 201
    assert res.json()["ShipCity"] == "Atlanta"


def test_duplicate_email_is_rejected(client):
    assert register(client).status_code == 201
    res = register(client, email="new.person@example.com")
    assert res.status_code == 409


def test_login_by_email(client):
    assert client.post("/api/customers/login", json={"email": "jacosta.87@mailnest.net"}).status_code == 200
    assert client.post("/api/customers/login", json={"email": "nobody@example.com"}).status_code == 404


# --- orders -------------------------------------------------------------------

def test_place_order_saves_everything_and_reduces_stock(client):
    before = stock("9780061120084")
    res = client.post("/api/orders", json={
        "customer_id": 6, "method": "PayPal",
        "items": [{"isbn": "9780061120084", "quantity": 2}, {"isbn": "9780743273565", "quantity": 1}],
    })
    assert res.status_code == 201
    order_id = res.json()["OrderID"]
    assert float(res.json()["TotalAmount"]) == pytest.approx(2 * 9.99 + 10.99)

    orders = client.get("/api/customers/6/orders").json()
    assert orders[0]["OrderID"] == order_id and orders[0]["ShippingStatus"] == "Pending"
    assert float(orders[0]["PaidAmount"]) == pytest.approx(float(orders[0]["TotalAmount"]))
    assert stock("9780061120084") == before - 2


def test_order_larger_than_stock_is_rejected_and_nothing_changes(client):
    orders_before = db.query_one("SELECT COUNT(*) n FROM orders")["n"]
    stock_before = stock("9780262033848")
    res = client.post("/api/orders", json={
        "customer_id": 1, "method": "Credit Card",
        "items": [{"isbn": "9780061120084", "quantity": 1}, {"isbn": "9780262033848", "quantity": 999}],
    })
    assert res.status_code == 409 and "in stock" in res.json()["detail"]
    assert db.query_one("SELECT COUNT(*) n FROM orders")["n"] == orders_before
    assert stock("9780262033848") == stock_before
    assert stock("9780061120084") == 40  # the valid line was not applied either


def test_bad_payment_method_rolls_the_whole_order_back(client):
    orders_before = db.query_one("SELECT COUNT(*) n FROM orders")["n"]
    res = client.post("/api/orders", json={
        "customer_id": 1, "method": "Bitcoin", "items": [{"isbn": "9780061120084", "quantity": 1}],
    })
    assert res.status_code == 400
    assert db.query_one("SELECT COUNT(*) n FROM orders")["n"] == orders_before
    assert stock("9780061120084") == 40


def test_empty_cart_and_zero_quantity_are_rejected(client):
    assert client.post("/api/orders", json={"customer_id": 1, "method": "Wallet", "items": []}).status_code == 400
    res = client.post("/api/orders", json={
        "customer_id": 1, "method": "Wallet", "items": [{"isbn": "9780061120084", "quantity": 0}]})
    assert res.status_code == 400


# --- reviews ------------------------------------------------------------------

def test_only_purchasers_can_review(client):
    # customer 5's only order was cancelled; customer 6 never ordered
    for customer_id in (5, 6):
        res = client.post("/api/reviews", json={
            "customer_id": customer_id, "isbn": "9780547928227", "rating": 4, "comment": "x"})
        assert res.status_code == 403


def test_purchaser_can_review_once_with_rating_1_to_5(client):
    ok = {"customer_id": 3, "isbn": "9780547928227", "rating": 4, "comment": "Great"}
    assert client.post("/api/reviews", json=ok).status_code == 201
    assert client.post("/api/reviews", json=ok).status_code == 409  # same book twice
    bad = {"customer_id": 4, "isbn": "9780132350884", "rating": 9, "comment": "?"}
    res = client.post("/api/reviews", json=bad)
    assert res.status_code == 400 and "CHECK" in res.json()["detail"]


# --- admin --------------------------------------------------------------------

def test_admin_routes_need_login(client):
    assert client.get("/api/admin/orders").status_code == 401
    assert client.get("/api/admin/report").status_code == 401
    assert client.post("/api/admin/login", json={"username": "aarce", "password": "wrong"}).status_code == 401


def test_add_book_needs_author_and_category(client, admin_headers):
    base = {"isbn": "9781234567897", "title": "Test Vol. 1", "price": "12.50", "stock_qty": 5}
    res = client.post("/api/admin/books", headers=admin_headers,
                      json={**base, "author_ids": [], "category_ids": [1]})
    assert res.status_code == 400
    res = client.post("/api/admin/books", headers=admin_headers,
                      json={**base, "author_ids": [1], "category_ids": [1]})
    assert res.status_code == 201
    assert client.get("/api/books/9781234567897").json()["Authors"] == "Kentaro Miura"


def test_negative_price_is_rejected(client, admin_headers):
    res = client.put("/api/admin/books/9780061120084", headers=admin_headers, json={"price": "-1"})
    assert res.status_code == 400 and "CHECK" in res.json()["detail"]
    res = client.post("/api/admin/books", headers=admin_headers, json={
        "isbn": "9781234567800", "title": "Bad", "price": "-5", "stock_qty": 1,
        "author_ids": [1], "category_ids": [1]})
    assert res.status_code == 400
    assert client.get("/api/books/9781234567800").status_code == 404  # nothing was left behind


def test_update_book_price_and_stock(client, admin_headers):
    res = client.put("/api/admin/books/9780061120084", headers=admin_headers,
                     json={"price": "11.25", "stock_qty": 33})
    assert res.status_code == 200
    assert float(res.json()["Price"]) == 11.25 and res.json()["StockQty"] == 33


def test_order_status_workflow_and_invalid_status(client, admin_headers):
    res = client.patch("/api/admin/orders/4/status", headers=admin_headers, json={"status": "Shipped"})
    assert res.status_code == 200
    row = db.query_one("SELECT ShippingStatus, FulfilledBy FROM orders WHERE OrderID = 4")
    assert row == {"ShippingStatus": "Shipped", "FulfilledBy": 1}
    res = client.patch("/api/admin/orders/4/status", headers=admin_headers, json={"status": "Teleported"})
    assert res.status_code == 400
    assert db.query_one("SELECT ShippingStatus FROM orders WHERE OrderID = 4")["ShippingStatus"] == "Shipped"


def test_cancelling_restocks_and_cancelled_orders_are_final(client, admin_headers):
    before = stock("9780547928227")  # order 4 holds 2 copies
    res = client.patch("/api/admin/orders/4/status", headers=admin_headers, json={"status": "Cancelled"})
    assert res.status_code == 200
    assert stock("9780547928227") == before + 2
    res = client.patch("/api/admin/orders/4/status", headers=admin_headers, json={"status": "Shipped"})
    assert res.status_code == 409


def test_report_matches_seed_data(client, admin_headers):
    report = client.get("/api/admin/report", headers=admin_headers).json()
    sellers = {row["Title"]: int(row["CopiesSold"]) for row in report["best_sellers"]}
    assert sellers["Naruto, Vol. 1"] == 3 and "Death Note, Vol. 1" not in sellers
    assert [r["Customer"] for r in report["repeat_customers"]] == ["John Acosta"]
    assert {r["Category"]: r["Books"] for r in report["books_per_category"]}["Slice of Life"] == 0

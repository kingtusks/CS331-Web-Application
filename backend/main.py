"""Online Bookstore API (CS331 term project, Group 15).

FastAPI + raw SQL through PyMySQL. Rules the tables cannot express on their own
(only purchasers can review, every book needs an author and a category, the order
total is computed on the server) are enforced here.
"""

import secrets
from decimal import Decimal
from typing import Optional

import pymysql
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import db

app = FastAPI(title="Online Bookstore API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Database errors -> readable HTTP responses
# ---------------------------------------------------------------------------

@app.exception_handler(pymysql.MySQLError)
async def database_error(request, exc: pymysql.MySQLError):
    code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else 0
    message = exc.args[1] if len(exc.args) > 1 else str(exc)
    if code == 1062:
        status, kind = 409, "Duplicate value rejected by a UNIQUE or PRIMARY KEY constraint"
    elif code in (3819, 4025):
        status, kind = 400, "Rejected by a CHECK constraint"
    elif code in (1451, 1452):
        status, kind = 400, "Rejected by a FOREIGN KEY constraint"
    elif code == 1048:
        status, kind = 400, "A required value was missing (NOT NULL constraint)"
    else:
        status, kind = 500, "Database error"
    return JSONResponse(status_code=status, content={"detail": f"{kind}: {message}"})


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class RegisterIn(BaseModel):
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    ship_street: str
    ship_city: str
    ship_state: str
    ship_zip: str
    same_billing: bool = True
    bill_street: Optional[str] = None
    bill_city: Optional[str] = None
    bill_state: Optional[str] = None
    bill_zip: Optional[str] = None


class LoginIn(BaseModel):
    email: str


class OrderItemIn(BaseModel):
    isbn: str
    quantity: int


class OrderIn(BaseModel):
    customer_id: int
    method: str
    items: list[OrderItemIn]


class ReviewIn(BaseModel):
    customer_id: int
    isbn: str
    rating: int
    comment: Optional[str] = None


class AdminLoginIn(BaseModel):
    username: str
    password: str


class BookIn(BaseModel):
    isbn: str
    title: str
    edition: Optional[int] = 1
    price: Decimal
    publication_year: Optional[int] = None
    stock_qty: int
    author_ids: list[int]
    category_ids: list[int]


class BookUpdateIn(BaseModel):
    title: Optional[str] = None
    edition: Optional[int] = None
    price: Optional[Decimal] = None
    publication_year: Optional[int] = None
    stock_qty: Optional[int] = None


class AuthorIn(BaseModel):
    name: str
    nationality: Optional[str] = None
    biography: Optional[str] = None


class StatusIn(BaseModel):
    status: str


# ---------------------------------------------------------------------------
# Catalog (public)
# ---------------------------------------------------------------------------

BOOK_SELECT = """
SELECT b.ISBN, b.Title, b.Edition, b.Price, b.PublicationYear, b.StockQty,
       (SELECT GROUP_CONCAT(a.Name ORDER BY a.Name SEPARATOR ', ')
          FROM book_author ba JOIN author a ON a.AuthorID = ba.AuthorID
         WHERE ba.ISBN = b.ISBN) AS Authors,
       (SELECT GROUP_CONCAT(c.Name ORDER BY c.Name SEPARATOR ', ')
          FROM book_category bc JOIN category c ON c.CategoryID = bc.CategoryID
         WHERE bc.ISBN = b.ISBN) AS Categories,
       (SELECT ROUND(AVG(r.Rating), 1) FROM review r WHERE r.ISBN = b.ISBN) AS AvgRating,
       (SELECT COUNT(*) FROM review r WHERE r.ISBN = b.ISBN) AS ReviewCount
  FROM book b
"""


@app.get("/api/health")
def health():
    return {"status": "ok", "books": db.query_one("SELECT COUNT(*) AS n FROM book")["n"]}


@app.get("/api/books")
def list_books(q: Optional[str] = None, category_id: Optional[int] = None):
    conditions, params = [], []
    if q:
        conditions.append(
            "(b.Title LIKE %s OR EXISTS (SELECT 1 FROM book_author ba "
            "JOIN author a ON a.AuthorID = ba.AuthorID "
            "WHERE ba.ISBN = b.ISBN AND a.Name LIKE %s))"
        )
        params += [f"%{q}%", f"%{q}%"]
    if category_id:
        conditions.append(
            "EXISTS (SELECT 1 FROM book_category bc "
            "WHERE bc.ISBN = b.ISBN AND bc.CategoryID = %s)"
        )
        params.append(category_id)
    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    return db.query_all(BOOK_SELECT + where + " ORDER BY b.Title", params)


@app.get("/api/books/{isbn}")
def get_book(isbn: str):
    book = db.query_one(BOOK_SELECT + " WHERE b.ISBN = %s", (isbn,))
    if not book:
        raise HTTPException(404, "Book not found")
    return book


@app.get("/api/books/{isbn}/reviews")
def book_reviews(isbn: str):
    return db.query_all(
        """SELECT r.Rating, r.Comment, r.ReviewDate,
                  CONCAT(c.FirstName, ' ', LEFT(c.LastName, 1), '.') AS Reviewer
             FROM review r JOIN customer c ON c.CustomerID = r.CustomerID
            WHERE r.ISBN = %s
            ORDER BY r.ReviewDate DESC""",
        (isbn,),
    )


@app.get("/api/categories")
def categories():
    return db.query_all("SELECT CategoryID, Name FROM category ORDER BY Name")


@app.get("/api/authors")
def authors():
    return db.query_all("SELECT AuthorID, Name, Nationality FROM author ORDER BY Name")


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

CUSTOMER_SELECT = """
SELECT c.CustomerID, c.Email, c.FirstName, c.LastName, c.Phone, c.RegistrationDate,
       c.ShipStreet, c.ShipZip, sz.City AS ShipCity, sz.State AS ShipState,
       c.BillStreet, c.BillZip, bz.City AS BillCity, bz.State AS BillState
  FROM customer c
  LEFT JOIN zip_code sz ON sz.ZipCode = c.ShipZip
  LEFT JOIN zip_code bz ON bz.ZipCode = c.BillZip
"""


@app.post("/api/customers", status_code=201)
def register_customer(body: RegisterIn):
    if body.same_billing:
        bill = (body.ship_street, body.ship_city, body.ship_state, body.ship_zip)
    else:
        bill = (body.bill_street, body.bill_city, body.bill_state, body.bill_zip)
        if not all(bill):
            raise HTTPException(400, "Enter the full billing address or use the shipping address")

    with db.connection() as conn, conn.cursor() as cur:
        # A ZIP code determines its city and state, so those live in zip_code (3NF).
        # INSERT IGNORE keeps the existing row when the ZIP code is already known.
        for city, state, zip_code in (
            (body.ship_city, body.ship_state, body.ship_zip),
            (bill[1], bill[2], bill[3]),
        ):
            cur.execute(
                "INSERT IGNORE INTO zip_code (ZipCode, City, State) VALUES (%s, %s, %s)",
                (zip_code, city, state),
            )
        cur.execute(
            """INSERT INTO customer (Email, FirstName, LastName, Phone, RegistrationDate,
                                     ShipStreet, ShipZip, BillStreet, BillZip)
               VALUES (%s, %s, %s, %s, CURDATE(), %s, %s, %s, %s)""",
            (body.email.strip().lower(), body.first_name, body.last_name, body.phone,
             body.ship_street, body.ship_zip, bill[0], bill[3]),
        )
        customer_id = cur.lastrowid
        cur.execute(CUSTOMER_SELECT + " WHERE c.CustomerID = %s", (customer_id,))
        return cur.fetchone()


@app.post("/api/customers/login")
def customer_login(body: LoginIn):
    customer = db.query_one(CUSTOMER_SELECT + " WHERE c.Email = %s", (body.email.strip().lower(),))
    if not customer:
        raise HTTPException(404, "No customer found with that email")
    return customer


@app.get("/api/customers/{customer_id}/orders")
def customer_orders(customer_id: int):
    orders = db.query_all(
        """SELECT o.OrderID, o.OrderDate, o.ShippingStatus, o.TotalAmount,
                  p.Method, p.Amount AS PaidAmount
             FROM orders o LEFT JOIN payment p ON p.OrderID = o.OrderID
            WHERE o.CustomerID = %s
            ORDER BY o.OrderDate DESC, o.OrderID DESC""",
        (customer_id,),
    )
    for order in orders:
        order["Items"] = db.query_all(
            """SELECT oi.ISBN, b.Title, oi.Quantity, oi.UnitPrice
                 FROM order_item oi JOIN book b ON b.ISBN = oi.ISBN
                WHERE oi.OrderID = %s ORDER BY b.Title""",
            (order["OrderID"],),
        )
    return orders


@app.get("/api/customers/{customer_id}/reviews")
def customer_reviews(customer_id: int):
    return db.query_all(
        "SELECT ISBN, Rating, Comment, ReviewDate FROM review WHERE CustomerID = %s",
        (customer_id,),
    )


# ---------------------------------------------------------------------------
# Orders: order + items + payment + stock change in ONE transaction
# ---------------------------------------------------------------------------

@app.post("/api/orders", status_code=201)
def place_order(body: OrderIn):
    if not body.items:
        raise HTTPException(400, "The cart is empty")

    wanted: dict[str, int] = {}
    for item in body.items:
        if item.quantity < 1:
            raise HTTPException(400, "Quantity must be at least 1")
        wanted[item.isbn] = wanted.get(item.isbn, 0) + item.quantity

    with db.connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT CustomerID FROM customer WHERE CustomerID = %s", (body.customer_id,))
        if not cur.fetchone():
            raise HTTPException(404, "Customer not found")

        # Lock the books in a fixed order so two orders cannot deadlock each other.
        lines, total = [], Decimal("0.00")
        for isbn in sorted(wanted):
            cur.execute(
                "SELECT Title, Price, StockQty FROM book WHERE ISBN = %s FOR UPDATE", (isbn,)
            )
            book = cur.fetchone()
            if not book:
                raise HTTPException(404, f"Book {isbn} not found")
            if book["StockQty"] < wanted[isbn]:
                raise HTTPException(
                    409,
                    f"Only {book['StockQty']} copies of {book['Title']} are in stock "
                    f"(you asked for {wanted[isbn]}). Nothing was ordered.",
                )
            # The total is computed here from the current prices, never taken from the client.
            lines.append((isbn, wanted[isbn], book["Price"]))
            total += book["Price"] * wanted[isbn]

        cur.execute(
            """INSERT INTO orders (OrderDate, ShippingStatus, TotalAmount, CustomerID, FulfilledBy)
               VALUES (CURDATE(), 'Pending', %s, %s, NULL)""",
            (total, body.customer_id),
        )
        order_id = cur.lastrowid

        for isbn, qty, price in lines:
            # UnitPrice is a snapshot of the price at purchase time.
            cur.execute(
                "INSERT INTO order_item (OrderID, ISBN, Quantity, UnitPrice) VALUES (%s, %s, %s, %s)",
                (order_id, isbn, qty, price),
            )
            cur.execute(
                "UPDATE book SET StockQty = StockQty - %s WHERE ISBN = %s", (qty, isbn)
            )

        cur.execute(
            "INSERT INTO payment (Amount, Method, PaymentDate, OrderID) VALUES (%s, %s, CURDATE(), %s)",
            (total, body.method, order_id),
        )

    return {"OrderID": order_id, "TotalAmount": total, "ShippingStatus": "Pending"}


# ---------------------------------------------------------------------------
# Reviews: only customers who bought the book may review it (Assumption 11)
# ---------------------------------------------------------------------------

@app.post("/api/reviews", status_code=201)
def add_review(body: ReviewIn):
    purchased = db.query_one(
        """SELECT 1 AS ok
             FROM order_item oi JOIN orders o ON o.OrderID = oi.OrderID
            WHERE o.CustomerID = %s AND oi.ISBN = %s AND o.ShippingStatus <> 'Cancelled'
            LIMIT 1""",
        (body.customer_id, body.isbn),
    )
    if not purchased:
        raise HTTPException(403, "Only customers who bought this book can review it")
    # The primary key (CustomerID, ISBN) rejects a second review of the same book,
    # and the CHECK constraint rejects ratings outside 1-5.
    db.execute(
        "INSERT INTO review (CustomerID, ISBN, Rating, Comment, ReviewDate) "
        "VALUES (%s, %s, %s, %s, CURDATE())",
        (body.customer_id, body.isbn, body.rating, body.comment),
    )
    return {"ok": True}


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------

ADMIN_SESSIONS: dict[str, dict] = {}


def require_admin(x_admin_token: Optional[str] = Header(default=None)):
    admin = ADMIN_SESSIONS.get(x_admin_token or "")
    if not admin:
        raise HTTPException(401, "Admin login required")
    return admin


@app.post("/api/admin/login")
def admin_login(body: AdminLoginIn):
    # The seed data stores SHA2(password, 256), so the comparison happens in SQL.
    admin = db.query_one(
        "SELECT AdminID, Name, Username FROM admin "
        "WHERE Username = %s AND PasswordHash = SHA2(%s, 256)",
        (body.username, body.password),
    )
    if not admin:
        raise HTTPException(401, "Wrong username or password")
    token = secrets.token_hex(16)
    ADMIN_SESSIONS[token] = admin
    return {"token": token, "admin": admin}


@app.post("/api/admin/logout")
def admin_logout(x_admin_token: Optional[str] = Header(default=None)):
    ADMIN_SESSIONS.pop(x_admin_token or "", None)
    return {"ok": True}


@app.post("/api/admin/authors", status_code=201)
def add_author(body: AuthorIn, admin=Depends(require_admin)):
    author_id = db.execute(
        "INSERT INTO author (Name, Nationality, Biography) VALUES (%s, %s, %s)",
        (body.name, body.nationality, body.biography),
    )
    return {"AuthorID": author_id}


@app.post("/api/admin/books", status_code=201)
def add_book(body: BookIn, admin=Depends(require_admin)):
    # Assumption 1: every book has at least one author and one category.
    if not body.author_ids or not body.category_ids:
        raise HTTPException(400, "Every book needs at least one author and one category")
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO book (ISBN, Title, Edition, Price, PublicationYear, StockQty, ManagedBy)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (body.isbn, body.title, body.edition, body.price, body.publication_year,
             body.stock_qty, admin["AdminID"]),
        )
        for author_id in set(body.author_ids):
            cur.execute(
                "INSERT INTO book_author (ISBN, AuthorID) VALUES (%s, %s)", (body.isbn, author_id)
            )
        for category_id in set(body.category_ids):
            cur.execute(
                "INSERT INTO book_category (ISBN, CategoryID) VALUES (%s, %s)",
                (body.isbn, category_id),
            )
    return {"ISBN": body.isbn}


@app.put("/api/admin/books/{isbn}")
def update_book(isbn: str, body: BookUpdateIn, admin=Depends(require_admin)):
    columns = {
        "Title": body.title,
        "Edition": body.edition,
        "Price": body.price,
        "PublicationYear": body.publication_year,
        "StockQty": body.stock_qty,
    }
    changes = {col: val for col, val in columns.items() if val is not None}
    if not changes:
        raise HTTPException(400, "Nothing to update")
    assignments = ", ".join(f"{col} = %s" for col in changes)  # column names come from the dict above
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE book SET {assignments}, ManagedBy = %s WHERE ISBN = %s",
            (*changes.values(), admin["AdminID"], isbn),
        )
        if cur.rowcount == 0:
            cur.execute("SELECT 1 FROM book WHERE ISBN = %s", (isbn,))
            if not cur.fetchone():
                raise HTTPException(404, "Book not found")
    return get_book(isbn)


@app.get("/api/admin/orders")
def admin_orders(admin=Depends(require_admin)):
    orders = db.query_all(
        """SELECT o.OrderID, o.OrderDate, o.ShippingStatus, o.TotalAmount, o.FulfilledBy,
                  CONCAT(c.FirstName, ' ', c.LastName) AS Customer, p.Method
             FROM orders o
             JOIN customer c ON c.CustomerID = o.CustomerID
             LEFT JOIN payment p ON p.OrderID = o.OrderID
            ORDER BY o.OrderDate DESC, o.OrderID DESC"""
    )
    for order in orders:
        order["Items"] = db.query_all(
            """SELECT b.Title, oi.Quantity, oi.UnitPrice
                 FROM order_item oi JOIN book b ON b.ISBN = oi.ISBN
                WHERE oi.OrderID = %s""",
            (order["OrderID"],),
        )
    return orders


@app.patch("/api/admin/orders/{order_id}/status")
def update_order_status(order_id: int, body: StatusIn, admin=Depends(require_admin)):
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT ShippingStatus FROM orders WHERE OrderID = %s FOR UPDATE", (order_id,)
        )
        order = cur.fetchone()
        if not order:
            raise HTTPException(404, "Order not found")
        if order["ShippingStatus"] == "Cancelled":
            raise HTTPException(409, "A cancelled order cannot be changed")

        if body.status == "Cancelled":
            # Cancelling puts the copies back in stock, in the same transaction.
            cur.execute(
                "UPDATE book b JOIN order_item oi ON oi.ISBN = b.ISBN "
                "SET b.StockQty = b.StockQty + oi.Quantity WHERE oi.OrderID = %s",
                (order_id,),
            )

        fulfilled_by = None if body.status == "Pending" else admin["AdminID"]
        # An invalid status is rejected by the CHECK constraint on orders.ShippingStatus.
        cur.execute(
            "UPDATE orders SET ShippingStatus = %s, FulfilledBy = %s WHERE OrderID = %s",
            (body.status, fulfilled_by, order_id),
        )
    return {"OrderID": order_id, "ShippingStatus": body.status}


@app.get("/api/admin/report")
def sales_report(admin=Depends(require_admin)):
    return {
        # Phase II Query 1, with a LEFT JOIN so empty categories still show up
        "books_per_category": db.query_all(
            """SELECT c.Name AS Category, COUNT(bc.ISBN) AS Books
                 FROM category c LEFT JOIN book_category bc ON bc.CategoryID = c.CategoryID
                GROUP BY c.CategoryID, c.Name ORDER BY Books DESC, c.Name"""
        ),
        # Phase II Query 10
        "best_sellers": db.query_all(
            """SELECT b.Title, SUM(oi.Quantity) AS CopiesSold
                 FROM book b
                 JOIN order_item oi ON oi.ISBN = b.ISBN
                 JOIN orders o ON o.OrderID = oi.OrderID
                WHERE o.ShippingStatus <> 'Cancelled'
                GROUP BY b.ISBN, b.Title ORDER BY CopiesSold DESC, b.Title"""
        ),
        # Phase II Query 2
        "repeat_customers": db.query_all(
            """SELECT CONCAT(cu.FirstName, ' ', cu.LastName) AS Customer,
                      COUNT(o.OrderID) AS Orders, SUM(o.TotalAmount) AS TotalSpent
                 FROM customer cu JOIN orders o ON o.CustomerID = cu.CustomerID
                GROUP BY cu.CustomerID, cu.FirstName, cu.LastName
               HAVING COUNT(o.OrderID) > 1"""
        ),
        "revenue_by_status": db.query_all(
            """SELECT ShippingStatus AS Status, COUNT(*) AS Orders, SUM(TotalAmount) AS Total
                 FROM orders GROUP BY ShippingStatus ORDER BY Status"""
        ),
    }

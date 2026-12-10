# Tankobon Books: CS331 Term Project (Group 15, Section 004)

Online bookstore on the `online_bookstore` database.
Stack: MySQL, FastAPI (raw SQL through PyMySQL, no ORM), React (Vite).

```
sql/schema_and_seed.sql   final normalized schema (includes zip_code) + sample data; also the reset script
backend/main.py           API routes (all SQL is written by hand, with %s placeholders)
backend/db.py             connection and transaction helpers
backend/test_api.py       19 tests that check the business rules against the real database
frontend/                 React app (shop, cart, account, staff area)
```

## 1. Start MySQL and load the database

Needs MySQL 8.0.16 or newer (older versions silently ignore CHECK constraints).

With Docker:

```
docker run --name bookstore-db -e MYSQL_ROOT_PASSWORD=yourpassword -p 3306:3306 -d mysql:8
mysql -h 127.0.0.1 -u root -p < sql/schema_and_seed.sql
```

No `mysql` command on your machine? Run it inside the container instead:

```
docker exec -i bookstore-db mysql -uroot -pyourpassword < sql/schema_and_seed.sql
```

Running that file again at any time resets the database to the sample data. Do it before the demo.

## 2. Start the API

```
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DB_PASSWORD=yourpassword    # Windows PowerShell: $env:DB_PASSWORD="yourpassword"
uvicorn main:app --reload --port 8000
```

Optional settings (defaults in brackets): `DB_HOST` [127.0.0.1], `DB_PORT` [3306], `DB_USER` [root], `DB_NAME` [online_bookstore].
Interactive API docs are at http://127.0.0.1:8000/docs.

## 3. Start the frontend

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dev server forwards `/api` to the API on port 8000.

## Logins for the demo

- Customers sign in with their email only (the schema has no customer password). Example: `jacosta.87@mailnest.net` (John Acosta, has two orders). Or create a new account.
- Staff: username `aarce`, password `Passw0rd!1` (the other admins use `Passw0rd!2` through `Passw0rd!6` with usernames in the `admin` table).

## Tests

```
cd backend
DB_PASSWORD=yourpassword pytest -v
```

The tests reset `online_bookstore` from `sql/schema_and_seed.sql` before every test, so do not run them against data you care about.

## How the app maps to the report's test table (Section 3.3)

| # | Test | Where to do it | What you should see |
|---|------|----------------|---------------------|
| 1 | Valid order | Shop, Cart, Place order | Order, items and payment saved; stock drops; staff Orders tab shows it |
| 2 | More copies than in stock | Add a Vagabond box set (12 in stock) and raise the quantity to 13 in the cart | Error "Only 12 copies ... Nothing was ordered."; stock unchanged |
| 3 | Rating 9 | My account, Write a review, rating 9 | Error from the CHECK constraint on review.Rating |
| 4 | Review a book not bought | Sign in as customer 6 (jess.brantley@inboxly.com) and call POST /api/reviews for a book with no order (use /docs) | 403 "Only customers who bought this book can review it" |
| 5 | Review the same book twice | Review the same item again (use /docs; the UI hides the button) | 409 duplicate rejected by the primary key |
| 6 | Duplicate email | My account, Create an account with an existing email | 409 duplicate rejected by the UNIQUE constraint |
| 7 | Wrong admin password | Staff, wrong password | "Wrong username or password" |
| 8 | Invalid order status | PATCH /api/admin/orders/4/status with a made-up status (use /docs) | 400 CHECK constraint on orders.ShippingStatus |
| 9 | Negative book price | Staff, Books tab, set a price to -1, Save | 400 CHECK constraint on book.Price |
| 10 | New ZIP code | Create an account with a ZIP code not in the sample data | A new row in `zip_code` (SELECT * FROM zip_code) and the account page shows the city and state |

## Rules enforced by the app (the tables cannot enforce them alone)

- Order total is computed on the server from current book prices, and UnitPrice is copied from the book at purchase time.
- Order, order items, payment and the stock decrease are saved in one transaction; any failure rolls everything back.
- Cancelling an order puts its copies back in stock, and a cancelled order cannot be changed again.
- Only customers who bought a book (in a non-cancelled order) can review it.
- A new book must have at least one author and one category.
- A new ZIP code is added to `zip_code` when a customer registers with it; a known ZIP code keeps its stored city and state.

## Known limitations (put these in the report's conclusion)

- Customers have no password (the schema has no column for one); sign-in is by email only.
- Admin passwords are plain unsalted SHA-256, matching the seed data, and admin sessions are kept in server memory, so they reset when the API restarts.
- The "Wallet" payment method has no balance; no real payment is processed.
- Book covers are generated from the ISBN because the database stores no images.

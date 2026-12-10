# Chapter & Verse — Online Bookstore
CS331-004 | Group 15 | Awoodwisen Norelus, Tirth Mehta, Savan Patel

A local academic web application for the existing 11-table `online_bookstore` database. No hosting, Flask, Node.js, or payment service is required. Python's built-in HTTP server delivers HTML/CSS; the MySQL Connector/Python driver executes parameterized SQL against MySQL. The browser never connects directly to the database.

## 1. Quick preview (optional — SQLite demo only)

1. Extract the ZIP into a normal folder, e.g. `Downloads\Bookstore_Web_App`.
2. Install Python 3.10 or newer if you do not already have it. On Windows, the Python launcher command is `py`. If that is unavailable, use `python` in the commands below.
3. Open the extracted folder in VS Code (File > Open Folder), then Terminal > New Terminal. Alternatively, open the folder in File Explorer and type `cmd` into the address bar.
4. Run:

   ```powershell
   py app.py --demo
   ```

5. Open http://localhost:5000 in your browser. Keep the terminal running. Stop it with Ctrl+C.

You can also double-click `Start_Demo.bat`. The demo creates a local `demo.sqlite3` database using the supplied final Phase III data, including the sample updates and deletes. Changes persist between runs. To reset only the demo, stop the server and delete `demo.sqlite3`; it will be recreated next time. Demo mode has a clearly visible SQLite label and is NOT evidence of actual MySQL execution.

## 2. Connect to MySQL for the class project (recommended)

1. Start your MySQL Server and connect using MySQL Workbench. Workbench is a client; MySQL Server must be installed and running. This application expects MySQL 8.0.16 or later (the supplied CHECK constraints need enforcement).
2. If the `online_bookstore` database is already populated with your final Phase III data, skip the next step. Otherwise, open `bookstore_phase3_full.sql` using File > Open SQL Script in Workbench. Execute it in sections to capture the CREATE, INSERT, SELECT, UPDATE, DELETE and retrieval results for your report. **WARNING: the first statement deletes the entire existing online_bookstore database. Back it up before running.** Do not rerun this script after adding application records unless you intend to reset your project data.
3. In the app folder, open a terminal and run:

   ```powershell
   py -m pip install -r requirements.txt
   py app.py --mysql
   ```

4. Enter your MySQL server password when prompted. It is normal for no characters to appear as you type. This is your own MySQL server password, NOT one of the sample admin passwords in the SQL file. The default connection is `127.0.0.1:3306`, username `root`, database `online_bookstore`. If your Workbench connection uses a different user/port, run for example:

   ```powershell
   py app.py --mysql --user your_mysql_username --db-port 3306
   ```

   Optional `--host` changes the database host. Prefer a dedicated database account with access to only `online_bookstore` if one is available. The app requires SELECT, INSERT, UPDATE and DELETE on the project tables.
5. Open http://localhost:5000. Verify the header says **MySQL · online_bookstore**. Changes now affect your real database. `Ctrl+C` stops the server. You may use `Start_MySQL.bat` after installing the connector, if your account is root on the default port.

If port 5000 is busy, use `py app.py --mysql --port 5001` and open http://localhost:5001 instead. For connection errors, verify the host, port, username, password, server state and database name in Workbench. If `py` is not recognized, install Python from python.org or use `python` if installed.

## 3. Application pages and database operations

| Page | Features | Main SQL operations |
|---|---|---|
| Catalog | List books and search title, ISBN, author or category | SELECT, EXISTS, JOIN |
| Book details | View authors, categories and reviews; place single-title orders; add eligible reviews | SELECT, INSERT, UPDATE, JOIN |
| Inventory | Add books with an existing author/category, edit price and stock, delete unreferenced books | INSERT, UPDATE, DELETE |
| Orders | View customer order history and line items, update shipping status | JOIN, UPDATE |
| Reports | Execute the ten Phase III retrieval queries and display their SQL and output | GROUP BY, HAVING, ALL, IN, JOIN, etc. |

New orders insert into `orders`, `order_item`, and `payment` and update stock in one transaction. A purchase-time unit price is saved. Payments are simulated database records only; no card information is requested. A new book must have an author and a category. Deleting a book referenced by an order or review is rejected; otherwise author/category links and the book are removed together. Reviews are limited to customers with a non-cancelled order and recorded payment for the same book. The original sample data may contain pre-existing reviews that do not meet this rule; new reviews are checked. Cancelled orders are read-only; this application does not implement cancellation/refunds. Order status changes are a simple classroom demonstration, not a shipping workflow.

## 4. Suggested screenshot and test sequence for your final report

Take screenshots in MySQL mode. To preserve your original Phase II results, finish and capture those SQL results before altering the database through the application.

| Test | Action | Expected result |
|---|---|---|
| A01 | Open catalog | Existing books appear; header shows MySQL |
| A02 | Search Naruto | Matching title appears |
| A03 | Inventory > Add a book: ISBN `9990000000001`, title `Phase III Test Book`, edition 1, year 2026, price 12.50, stock 8, any existing author/category | Book appears and both junction records exist |
| A04 | Edit the test book price to 14.50 and stock to 9 | Updated values displayed |
| A05 | Delete the test book before creating any order or review for it | Test book removed |
| A06 | Try deleting an existing ordered book, e.g. Berserk | Operation rejected; original book retained |
| A07 | Open One Piece details, choose an existing customer, order 1 copy using Wallet | Order, item, payment created; stock decreases by 1 |
| A08 | Open the new order and update status to Shipped | Updated status appears |
| A09 | Submit a review for a book the chosen customer has not purchased | Review rejected |
| A10 | Submit a review for a purchased book from a customer who has not already reviewed it, then repeat | First succeeds; second rejected |
| A11 | Open Reports, select each of the ten queries | SQL and result table appear for every report |

Record your actual result and Pass/Fail for each. Add screenshots that show the page, operation/result and MySQL label. Workbench can independently confirm changed rows. The app modifies the database, so any report output after application changes may differ from the Phase II baseline; label screenshots accordingly.

## 5. Implementation notes and limitations

This application is a local classroom demonstration, not a public store. It runs only on 127.0.0.1, has no user login or authorization, and allows selecting existing sample customers. It does not implement registration, admin authentication, shipping address edits, multi-item carts, real payments, order cancellation/refunds, or complete CRUD for every table. Do not expose it to the internet or use real customer data. Sample book identifiers and customer records are taken from the project database, not independently verified real-world records. No schema changes are necessary. All modifying requests use parameterized SQL, transactions and a form token; dynamic HTML is escaped.

`test_app.py` runs a temporary SQLite compatibility database through the actual HTTP routes. Run `py test_app.py` to repeat the checks. `test_results.txt` records the local run, which passed all 14 checks. The local environment did not have MySQL Server or its Python driver, so live MySQL mode has not yet been verified. SQLite substitutes equivalent SQL for MySQL's ALL query and adapts AUTO_INCREMENT; the MySQL mode executes the original report SQL. Browser screenshots and live MySQL testing are still required before claiming full implementation in the report.

## 6. Files

- `app.py`: web server, HTML rendering, routes, database connection, SQL operations and validation.
- `style.css`: responsive frontend styling.
- `bookstore_phase3_full.sql`: complete supplied database script (destructive reset).
- `bookstore_phase3_queries.sql`: ten read-only retrieval queries.
- `requirements.txt`: MySQL connector dependency.
- `Start_Demo.bat`, `Start_MySQL.bat`: optional Windows launchers.
- `test_app.py`, `test_results.txt`: integration test code and compatibility-run results.

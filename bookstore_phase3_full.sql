-- CS331 Term Project Phase III : Online Bookstore Database
-- WARNING: This setup script DROPS and recreates the database. Back up first.
-- Section CS331-004, Group 15
-- Awoodwisen Norelus, Tirth Mehta, Savan Patel



DROP DATABASE IF EXISTS online_bookstore;
CREATE DATABASE online_bookstore;
USE online_bookstore;

-- TABLES SECTION


CREATE TABLE admin (
    AdminID       INT AUTO_INCREMENT PRIMARY KEY,
    Name          VARCHAR(100) NOT NULL,
    Username      VARCHAR(50)  NOT NULL UNIQUE,
    PasswordHash  VARCHAR(255) NOT NULL
);

CREATE TABLE customer (
    CustomerID        INT AUTO_INCREMENT PRIMARY KEY,
    Email             VARCHAR(100) NOT NULL UNIQUE,
    FirstName         VARCHAR(50)  NOT NULL,
    LastName          VARCHAR(50)  NOT NULL,
    Phone             VARCHAR(20),
    RegistrationDate  DATE NOT NULL,
    ShipStreet        VARCHAR(100),
    ShipCity          VARCHAR(50),
    ShipState         VARCHAR(50),
    ShipZip           VARCHAR(10),
    BillStreet        VARCHAR(100),
    BillCity          VARCHAR(50),
    BillState         VARCHAR(50),
    BillZip           VARCHAR(10)
);

CREATE TABLE author (
    AuthorID     INT AUTO_INCREMENT PRIMARY KEY,
    Name         VARCHAR(100) NOT NULL,
    Nationality  VARCHAR(50),
    Biography    TEXT
);

CREATE TABLE category (
    CategoryID  INT AUTO_INCREMENT PRIMARY KEY,
    Name        VARCHAR(100) NOT NULL UNIQUE,
    ManagedBy   INT,
    CONSTRAINT fk_category_admin FOREIGN KEY (ManagedBy) REFERENCES admin(AdminID)
);

CREATE TABLE book (
    ISBN             VARCHAR(13) PRIMARY KEY,
    Title            VARCHAR(200) NOT NULL,
    Edition          INT,
    Price            DECIMAL(8,2) NOT NULL,
    PublicationYear  INT,
    StockQty         INT NOT NULL,
    ManagedBy        INT,
    CONSTRAINT chk_book_price CHECK (Price >= 0),
    CONSTRAINT chk_book_stock CHECK (StockQty >= 0),
    CONSTRAINT fk_book_admin FOREIGN KEY (ManagedBy) REFERENCES admin(AdminID)
);

CREATE TABLE book_category (
    ISBN        VARCHAR(13) NOT NULL,
    CategoryID  INT NOT NULL,
    PRIMARY KEY (ISBN, CategoryID),
    CONSTRAINT fk_bc_book     FOREIGN KEY (ISBN)       REFERENCES book(ISBN),
    CONSTRAINT fk_bc_category FOREIGN KEY (CategoryID) REFERENCES category(CategoryID)
);

CREATE TABLE book_author (
    ISBN      VARCHAR(13) NOT NULL,
    AuthorID  INT NOT NULL,
    PRIMARY KEY (ISBN, AuthorID),
    CONSTRAINT fk_ba_book   FOREIGN KEY (ISBN)     REFERENCES book(ISBN),
    CONSTRAINT fk_ba_author FOREIGN KEY (AuthorID) REFERENCES author(AuthorID)
);

CREATE TABLE orders (
    OrderID         INT AUTO_INCREMENT PRIMARY KEY,
    OrderDate       DATE NOT NULL,
    ShippingStatus  VARCHAR(20) NOT NULL,
    TotalAmount     DECIMAL(10,2) NOT NULL,
    CustomerID      INT NOT NULL,
    FulfilledBy     INT,
    CONSTRAINT chk_orders_status CHECK (ShippingStatus IN ('Pending','Shipped','Delivered','Cancelled')),
    CONSTRAINT fk_orders_customer FOREIGN KEY (CustomerID) REFERENCES customer(CustomerID),
    CONSTRAINT fk_orders_admin    FOREIGN KEY (FulfilledBy) REFERENCES admin(AdminID)
);

CREATE TABLE order_item (
    OrderID    INT NOT NULL,
    ISBN       VARCHAR(13) NOT NULL,
    Quantity   INT NOT NULL,
    UnitPrice  DECIMAL(8,2) NOT NULL,
    PRIMARY KEY (OrderID, ISBN),
    CONSTRAINT chk_oi_quantity CHECK (Quantity > 0),
    CONSTRAINT fk_oi_order FOREIGN KEY (OrderID) REFERENCES orders(OrderID),
    CONSTRAINT fk_oi_book  FOREIGN KEY (ISBN)    REFERENCES book(ISBN)
);

CREATE TABLE payment (
    PaymentID    INT AUTO_INCREMENT PRIMARY KEY,
    Amount       DECIMAL(10,2) NOT NULL,
    Method       VARCHAR(20) NOT NULL,
    PaymentDate  DATE NOT NULL,
    OrderID      INT NOT NULL UNIQUE,
    CONSTRAINT chk_payment_method CHECK (Method IN ('Credit Card','PayPal','Wallet')),
    CONSTRAINT fk_payment_order FOREIGN KEY (OrderID) REFERENCES orders(OrderID)
);

CREATE TABLE review (
    CustomerID  INT NOT NULL,
    ISBN        VARCHAR(13) NOT NULL,
    Rating      INT NOT NULL,
    Comment     TEXT,
    ReviewDate  DATE,
    PRIMARY KEY (CustomerID, ISBN),
    CONSTRAINT chk_review_rating CHECK (Rating BETWEEN 1 AND 5),
    CONSTRAINT fk_review_customer FOREIGN KEY (CustomerID) REFERENCES customer(CustomerID),
    CONSTRAINT fk_review_book     FOREIGN KEY (ISBN)       REFERENCES book(ISBN)
);

-- =====================================================================
--  INSERT DATA
-- Used random classmates's names and made up emails
-- Used mangas volumes instead of "normal" books

INSERT INTO admin (AdminID, Name, Username, PasswordHash) VALUES
(1, 'Ava Arce',       'aarce',     SHA2('Passw0rd!1', 256)),
(2, 'Mason Berry',    'mberry',    SHA2('Passw0rd!2', 256)),
(3, 'Danny Carvajal', 'dcarvajal', SHA2('Passw0rd!3', 256)),
(4, 'Deeya Dave',     'ddave',     SHA2('Passw0rd!4', 256)),
(5, 'Ryan Dempsey',   'rdempsey',  SHA2('Passw0rd!5', 256)),
(6, 'Jinal Fadia',    'jfadia',    SHA2('Passw0rd!6', 256));

INSERT INTO customer (CustomerID, Email, FirstName, LastName, Phone, RegistrationDate,
    ShipStreet, ShipCity, ShipState, ShipZip, BillStreet, BillCity, BillState, BillZip) VALUES
(1, 'jacosta.87@mailnest.net',     'John',         'Acosta',    '404-555-0101', '2026-01-15', '120 Peachtree St',  'Atlanta',    'GA', '30303', '120 Peachtree St',  'Atlanta',    'GA', '30303'),
(2, 'mina.akh23@inboxly.com',      'Mina',         'Akhnoukh',  '770-555-0102', '2026-02-03', '45 Oak Ave',        'Marietta',   'GA', '30060', '45 Oak Ave',        'Marietta',   'GA', '30060'),
(3, 'alza.alfonso@mailnest.net',   'Alfonso',      'Alza',      '678-555-0103', '2026-03-21', '900 Main St',       'Decatur',    'GA', '30030', '77 Elm St',         'Decatur',    'GA', '30030'),
(4, 'camaya_91@inboxly.com',       'Christian',    'Amaya',     '404-555-0104', '2026-04-10', '15 Lake Rd',        'Roswell',    'GA', '30075', '15 Lake Rd',        'Roswell',    'GA', '30075'),
(5, 'abascietto04@mailnest.net',   'Alec',         'Bascietto', '470-555-0105', '2026-05-02', '300 River Dr',      'Sandy Springs','GA','30328','300 River Dr',      'Sandy Springs','GA','30328'),
(6, 'jess.brantley@inboxly.com',   'Jessica Mari', 'Brantley',  '678-555-0106', '2026-06-18', '88 Pine Ln',        'Alpharetta', 'GA', '30009', '88 Pine Ln',        'Alpharetta', 'GA', '30009');

INSERT INTO author (AuthorID, Name, Nationality, Biography) VALUES
(1, 'Kentaro Miura',       'Japanese', 'Manga artist known for the dark fantasy series Berserk.'),
(2, 'Takehiko Inoue',      'Japanese', 'Manga artist known for sports and historical series.'),
(3, 'Masashi Kishimoto',   'Japanese', 'Manga artist who created the ninja series Naruto.'),
(4, 'Akira Toriyama',      'Japanese', 'Manga artist who created the adventure series Dragon Ball.'),
(5, 'Eiichiro Oda',        'Japanese', 'Manga artist who created the pirate adventure series One Piece.'),
(6, 'Tsugumi Ohba',        'Japanese', 'Manga writer known for the supernatural thriller Death Note.');

INSERT INTO category (CategoryID, Name, ManagedBy) VALUES
(1, 'Shonen',           1),
(2, 'Seinen',           1),
(3, 'Classic Manga',    2),
(4, 'Fantasy',          3),
(5, 'Box Sets',         1),
(6, 'Slice of Life',    3);

INSERT INTO book (ISBN, Title, Edition, Price, PublicationYear, StockQty, ManagedBy) VALUES
('9780132350884', 'Berserk Deluxe Edition, Vol. 1',   1, 37.99, 2019, 25, 1),
('9780262033848', 'Vagabond Complete Box Set',        1, 89.50, 2015, 12, 1),
('9780061120084', 'Naruto, Vol. 1',                   1,  9.99, 2003, 40, 2),
('9780743273565', 'Dragon Ball, Vol. 1',              1, 10.99, 2003, 30, 2),
('9780547928227', 'One Piece, Vol. 1',                1, 14.99, 2003, 18, 3),
('9780451524935', 'Death Note, Vol. 1',               1,  9.49, 2005, 22, 3);


INSERT INTO book_category (ISBN, CategoryID) VALUES
('9780132350884', 5),
('9780262033848', 2),
('9780262033848', 5),
('9780061120084', 1),
('9780061120084', 3),
('9780743273565', 1),
('9780743273565', 3),
('9780547928227', 1),
('9780547928227', 4),
('9780451524935', 1);

-- Dragon Ball is entered with the wrong author so i could update after
INSERT INTO book_author (ISBN, AuthorID) VALUES
('9780132350884', 1),
('9780262033848', 2),
('9780061120084', 3),
('9780743273565', 3),
('9780547928227', 5),
('9780451524935', 6);

INSERT INTO orders (OrderID, OrderDate, ShippingStatus, TotalAmount, CustomerID, FulfilledBy) VALUES
(1, '2026-09-05', 'Delivered', 57.97, 1, 1),
(2, '2026-09-12', 'Delivered', 89.50, 2, 2),
(3, '2026-09-20', 'Shipped',   25.98, 3, 1),
(4, '2026-10-02', 'Pending',   29.98, 1, NULL),
(5, '2026-10-10', 'Delivered', 58.97, 4, 3),
(6, '2026-10-25', 'Cancelled', 14.99, 5, 2);

INSERT INTO order_item (OrderID, ISBN, Quantity, UnitPrice) VALUES
(1, '9780132350884', 1, 37.99),
(1, '9780061120084', 2,  9.99),
(2, '9780262033848', 1, 89.50),
(3, '9780743273565', 1, 10.99),
(3, '9780547928227', 1, 14.99),
(4, '9780547928227', 2, 14.99),
(5, '9780061120084', 1,  9.99),
(5, '9780743273565', 1, 10.99),
(5, '9780132350884', 1, 37.99),
(6, '9780547928227', 1, 14.99);

INSERT INTO payment (PaymentID, Amount, Method, PaymentDate, OrderID) VALUES
(1, 57.97, 'Credit Card', '2026-09-05', 1),
(2, 89.50, 'PayPal',      '2026-09-12', 2),
(3, 25.98, 'Wallet',      '2026-09-20', 3),
(4, 29.98, 'Credit Card', '2026-10-02', 4),
(5, 58.97, 'PayPal',      '2026-10-10', 5),
(6, 14.99, 'Wallet',      '2026-10-25', 6);


INSERT INTO review (CustomerID, ISBN, Rating, Comment, ReviewDate) VALUES
(1, '9780132350884', 5, 'Stunning artwork and a gripping story.', '2026-09-15'),
(1, '9780061120084', 4, 'A great start to the series.',           '2026-09-16'),
(2, '9780262033848', 4, 'Beautiful art, worth the price.',        '2026-09-25'),
(3, '9780743273565', 3, 'Fun, but not my favorite.',              '2026-10-01'),
(4, '9780061120084', 5, 'Could not put it down.',                 '2026-10-20'),
(4, '9780743273565', 4, 'A classic adventure.',                   '2026-10-21');

-- Show every table (take a SNIP of each result)
SELECT * FROM admin;
SELECT * FROM customer;
SELECT * FROM author;
SELECT * FROM category;
SELECT * FROM book;
SELECT * FROM book_category;
SELECT * FROM book_author;
SELECT * FROM orders;
SELECT * FROM order_item;
SELECT * FROM payment;
SELECT * FROM review;

--  UPDATE and DELETE


UPDATE admin         SET Name = 'Ryan J. Dempsey'                    WHERE AdminID = 5;
UPDATE customer      SET Phone = '770-555-0199'                      WHERE CustomerID = 2;
UPDATE author        SET Biography = 'Manga artist who created the dark fantasy series Berserk and worked on it for decades.' WHERE AuthorID = 1;
UPDATE category      SET Name = 'Collector Box Sets'                 WHERE CategoryID = 5;
UPDATE book          SET Price = 15.99                               WHERE ISBN = '9780547928227';  -- old orders keep their old UnitPrice
UPDATE book_category SET CategoryID = 2  WHERE ISBN = '9780132350884' AND CategoryID = 5;           -- Berserk: Box Sets -> Seinen
UPDATE book_author   SET AuthorID = 4    WHERE ISBN = '9780743273565' AND AuthorID = 3;             -- fix Dragon Ball's author
UPDATE order_item    SET Quantity = 3    WHERE OrderID = 4 AND ISBN = '9780547928227';              -- pending order: 2 -> 3 copies
UPDATE orders        SET TotalAmount = 44.97                         WHERE OrderID = 4;             -- 3 x 14.99
UPDATE payment       SET Amount = 44.97                              WHERE PaymentID = 4;           -- matches new order total
UPDATE review        SET Rating = 5                                  WHERE CustomerID = 3 AND ISBN = '9780743273565';


DELETE FROM review         WHERE CustomerID = 4 AND ISBN = '9780743273565';
DELETE FROM payment        WHERE PaymentID = 6;
DELETE FROM order_item     WHERE OrderID = 6 AND ISBN = '9780547928227';
DELETE FROM orders         WHERE OrderID = 6;
DELETE FROM book_author    WHERE ISBN = '9780451524935' AND AuthorID = 6;
DELETE FROM book_category  WHERE ISBN = '9780451524935' AND CategoryID = 1;
DELETE FROM book           WHERE ISBN = '9780451524935';
DELETE FROM author         WHERE AuthorID = 6;
DELETE FROM category       WHERE CategoryID = 6;
DELETE FROM customer       WHERE CustomerID = 6;
DELETE FROM admin          WHERE AdminID = 6;


SELECT * FROM admin;
SELECT * FROM customer;
SELECT * FROM author;
SELECT * FROM category;
SELECT * FROM book;
SELECT * FROM book_category;
SELECT * FROM book_author;
SELECT * FROM orders;
SELECT * FROM order_item;
SELECT * FROM payment;
SELECT * FROM review;


-- TEN RETRIEVAL QUERIES

-- Query 1 (GROUP BY)
-- English: For each category, show how many books belong to it.
SELECT c.Name AS CategoryName, COUNT(bc.ISBN) AS NumberOfBooks
FROM category c
LEFT JOIN book_category bc ON c.CategoryID = bc.CategoryID
GROUP BY c.CategoryID, c.Name;

-- Query 2 (GROUP BY and HAVING)
-- English: List each customer who has placed more than one order, with the
-- number of orders and the total dollar amount of those orders.
SELECT cu.CustomerID,
       CONCAT(cu.FirstName, ' ', cu.LastName) AS CustomerName,
       COUNT(o.OrderID)  AS NumberOfOrders,
       SUM(o.TotalAmount) AS TotalOrderAmount
FROM customer cu
JOIN orders o ON cu.CustomerID = o.CustomerID
GROUP BY cu.CustomerID, cu.FirstName, cu.LastName
HAVING COUNT(o.OrderID) > 1;

-- Query 3 (nested query with ALL)
-- English: Find the books that cost more than every book in the Shonen category.
SELECT Title, Price
FROM book
WHERE Price > ALL (
    SELECT b2.Price
    FROM book b2
    JOIN book_category bc ON b2.ISBN = bc.ISBN
    JOIN category c ON bc.CategoryID = c.CategoryID
    WHERE c.Name = 'Shonen'
);

-- Query 4 (nested query with IN)
-- English: Find the titles of books that appear in at least one Delivered order.
SELECT Title, Price
FROM book
WHERE ISBN IN (
    SELECT oi.ISBN
    FROM order_item oi
    JOIN orders o ON oi.OrderID = o.OrderID
    WHERE o.ShippingStatus = 'Delivered'
);


-- Query 5 (JOIN)
-- English: Display each book with its author or authors.
SELECT b.Title, a.Name AS AuthorName
FROM book b
JOIN book_author ba ON b.ISBN = ba.ISBN
JOIN author a ON ba.AuthorID = a.AuthorID
ORDER BY b.Title, a.Name;

-- Query 6 (WHERE)
-- English: Find books with fewer than 20 copies in stock.
SELECT ISBN, Title, StockQty
FROM book
WHERE StockQty < 20
ORDER BY StockQty, Title;

-- Query 7 (LEFT JOIN, GROUP BY, AVG)
-- English: Show the average rating and number of reviews for every book.
SELECT b.Title, ROUND(AVG(r.Rating), 2) AS AverageRating,
       COUNT(r.CustomerID) AS ReviewCount
FROM book b
LEFT JOIN review r ON b.ISBN = r.ISBN
GROUP BY b.ISBN, b.Title
ORDER BY b.Title;

-- Query 8 (SUM)
-- English: Calculate total order revenue from delivered orders only.
SELECT COALESCE(SUM(TotalAmount), 0) AS DeliveredOrderRevenue
FROM orders
WHERE ShippingStatus = 'Delivered';

-- Query 9 (JOIN)
-- English: Display each customer's order history, including order date,
-- shipping status and total amount. Include customers without orders.
SELECT c.CustomerID, CONCAT(c.FirstName, ' ', c.LastName) AS CustomerName,
       o.OrderID, o.OrderDate, o.ShippingStatus, o.TotalAmount
FROM customer c
LEFT JOIN orders o ON c.CustomerID = o.CustomerID
ORDER BY c.CustomerID, o.OrderDate, o.OrderID;

-- Query 10 (NOT EXISTS)
-- English: Find books that have not received any customer reviews.
SELECT b.ISBN, b.Title
FROM book b
WHERE NOT EXISTS (
    SELECT 1 FROM review r WHERE r.ISBN = b.ISBN
)
ORDER BY b.Title;

-- CS331 Term Project: Online Bookstore Database (final normalized schema + seed data)
-- Section CS331-004, Group 15
-- Awoodwisen Norelus, Tirth Mehta, Savan Patel
--
-- Running this file rebuilds the database from scratch, so it is also the "reset" script
-- to run before a demo. It contains the Phase III schema (with the zip_code table from the
-- CUSTOMER decomposition) and the sample data. The Phase II UPDATE/DELETE/query evidence
-- statements are not in this file.
--
-- Requires MySQL 8.0.16+ (or MariaDB 10.2+) so the CHECK constraints are enforced.

DROP DATABASE IF EXISTS online_bookstore;
CREATE DATABASE online_bookstore;
USE online_bookstore;

-- ---------------------------------------------------------------------
-- TABLES
-- ---------------------------------------------------------------------

CREATE TABLE admin (
    AdminID       INT AUTO_INCREMENT PRIMARY KEY,
    Name          VARCHAR(100) NOT NULL,
    Username      VARCHAR(50)  NOT NULL UNIQUE,
    PasswordHash  VARCHAR(255) NOT NULL
);

CREATE TABLE zip_code (
    ZipCode  VARCHAR(10) PRIMARY KEY,
    City     VARCHAR(50) NOT NULL,
    State    VARCHAR(50) NOT NULL
);

CREATE TABLE customer (
    CustomerID        INT AUTO_INCREMENT PRIMARY KEY,
    Email             VARCHAR(100) NOT NULL UNIQUE,
    FirstName         VARCHAR(50)  NOT NULL,
    LastName          VARCHAR(50)  NOT NULL,
    Phone             VARCHAR(20),
    RegistrationDate  DATE NOT NULL,
    ShipStreet        VARCHAR(100),
    ShipZip           VARCHAR(10),
    BillStreet        VARCHAR(100),
    BillZip           VARCHAR(10),
    CONSTRAINT fk_customer_shipzip FOREIGN KEY (ShipZip) REFERENCES zip_code(ZipCode),
    CONSTRAINT fk_customer_billzip FOREIGN KEY (BillZip) REFERENCES zip_code(ZipCode)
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

-- ---------------------------------------------------------------------
-- SAMPLE DATA (manga volumes instead of traditional books; classmates' names
-- for admins; made-up emails for customers; ISBNs are sample values)
-- ---------------------------------------------------------------------

INSERT INTO admin (AdminID, Name, Username, PasswordHash) VALUES
(1, 'Ava Arce',       'aarce',     SHA2('Passw0rd!1', 256)),
(2, 'Mason Berry',    'mberry',    SHA2('Passw0rd!2', 256)),
(3, 'Danny Carvajal', 'dcarvajal', SHA2('Passw0rd!3', 256)),
(4, 'Deeya Dave',     'ddave',     SHA2('Passw0rd!4', 256)),
(5, 'Ryan Dempsey',   'rdempsey',  SHA2('Passw0rd!5', 256)),
(6, 'Jinal Fadia',    'jfadia',    SHA2('Passw0rd!6', 256));

INSERT INTO zip_code (ZipCode, City, State) VALUES
('30303', 'Atlanta',       'GA'),
('30060', 'Marietta',      'GA'),
('30030', 'Decatur',       'GA'),
('30075', 'Roswell',       'GA'),
('30328', 'Sandy Springs', 'GA'),
('30009', 'Alpharetta',    'GA');

INSERT INTO customer (CustomerID, Email, FirstName, LastName, Phone, RegistrationDate,
    ShipStreet, ShipZip, BillStreet, BillZip) VALUES
(1, 'jacosta.87@mailnest.net',   'John',         'Acosta',    '404-555-0101', '2026-01-15', '120 Peachtree St', '30303', '120 Peachtree St', '30303'),
(2, 'mina.akh23@inboxly.com',    'Mina',         'Akhnoukh',  '770-555-0102', '2026-02-03', '45 Oak Ave',       '30060', '45 Oak Ave',       '30060'),
(3, 'alza.alfonso@mailnest.net', 'Alfonso',      'Alza',      '678-555-0103', '2026-03-21', '900 Main St',      '30030', '77 Elm St',        '30030'),
(4, 'camaya_91@inboxly.com',     'Christian',    'Amaya',     '404-555-0104', '2026-04-10', '15 Lake Rd',       '30075', '15 Lake Rd',       '30075'),
(5, 'abascietto04@mailnest.net', 'Alec',         'Bascietto', '470-555-0105', '2026-05-02', '300 River Dr',     '30328', '300 River Dr',     '30328'),
(6, 'jess.brantley@inboxly.com', 'Jessica Mari', 'Brantley',  '678-555-0106', '2026-06-18', '88 Pine Ln',       '30009', '88 Pine Ln',       '30009');

INSERT INTO author (AuthorID, Name, Nationality, Biography) VALUES
(1, 'Kentaro Miura',     'Japanese', 'Manga artist known for the dark fantasy series Berserk.'),
(2, 'Takehiko Inoue',    'Japanese', 'Manga artist known for sports and historical series.'),
(3, 'Masashi Kishimoto', 'Japanese', 'Manga artist who created the ninja series Naruto.'),
(4, 'Akira Toriyama',    'Japanese', 'Manga artist who created the adventure series Dragon Ball.'),
(5, 'Eiichiro Oda',      'Japanese', 'Manga artist who created the pirate adventure series One Piece.'),
(6, 'Tsugumi Ohba',      'Japanese', 'Manga writer known for the supernatural thriller Death Note.');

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
('9780132350884', 2),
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

INSERT INTO book_author (ISBN, AuthorID) VALUES
('9780132350884', 1),
('9780262033848', 2),
('9780061120084', 3),
('9780743273565', 4),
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

-- CS331-004 | Group 15 | Online Bookstore
-- Read-only retrieval queries. Run after Phase II database setup.
USE online_bookstore;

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

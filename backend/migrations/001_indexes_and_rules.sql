-- For a database created before this change. New databases get all of this from schema.sql.
-- Run once:  mysql -u <user> -p bookstore < migrations/001_indexes_and_rules.sql
-- The measurements behind it are in docs/query-performance.md.

-- 1. Covers "copies sold per ISBN" without reading the table. Must exist before the old one is
--    dropped, because the foreign key on ISBN needs an index.
CREATE INDEX idx_orderdetails_isbn_quantity ON orderdetails(ISBN, Quantity);
DROP INDEX idx_orderdetails_isbn ON orderdetails;

-- 2. Copies of the primary key or of another index.
DROP INDEX idx_orderdetails_orderid ON orderdetails;
DROP INDEX idx_orders_saledate ON orders;
DROP INDEX idx_edition_isbn ON edition;
DROP INDEX idx_info_bookid ON info;
DROP INDEX idx_checkouts_bookid ON checkouts;

-- 3. Slower than no index, and matched the wrong orders.
DROP INDEX idx_orders_orderid_fulltext ON orders;

-- 4. Used by no query: LIKE '%text%' cannot use a B-tree index.
DROP INDEX idx_author_firstname_ci ON author;
DROP INDEX idx_author_lastname_ci ON author;
DROP INDEX idx_book_title_ci ON book;
DROP INDEX idx_book_title_authid ON book;
DROP INDEX idx_ratings_reviewerid ON ratings;
DROP INDEX idx_users_role ON users;

-- 5. Rules that schema.sql has had since the security change. These fail if bad rows exist.
ALTER TABLE orders MODIFY SaleDate DATE NOT NULL;
ALTER TABLE orderdetails ADD CONSTRAINT chk_quantity_positive CHECK (Quantity > 0);

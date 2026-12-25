-- Single source of truth for the schema. Applied by init_db.py; never drops anything.
-- Table names are lowercase because MySQL on Linux treats them as case-sensitive.

CREATE TABLE IF NOT EXISTS author (
    AuthID VARCHAR(10) PRIMARY KEY,
    FirstName VARCHAR(50),
    LastName VARCHAR(50),
    Birthday DATE,
    CountryOfResidence VARCHAR(50),
    HrsWritingPerDay INT,
    INDEX idx_author_firstname_ci ((LOWER(FirstName))),
    INDEX idx_author_lastname_ci ((LOWER(LastName)))
);

CREATE TABLE IF NOT EXISTS publisher (
    PubID VARCHAR(10) PRIMARY KEY,
    PublishingHouse VARCHAR(100),
    City VARCHAR(50),
    State VARCHAR(50),
    Country VARCHAR(50),
    YearEstablished INT,
    MarketingSpend INT
);

CREATE TABLE IF NOT EXISTS series (
    SeriesID VARCHAR(20) PRIMARY KEY,
    SeriesName VARCHAR(100),
    PlannedVolumes INT,
    BookTourEvents INT
);

CREATE TABLE IF NOT EXISTS book (
    BookID VARCHAR(10) PRIMARY KEY,
    Title VARCHAR(255),
    AuthID VARCHAR(10),
    FOREIGN KEY (AuthID) REFERENCES author(AuthID),
    INDEX idx_book_authid (AuthID),
    INDEX idx_book_title_ci ((LOWER(Title))),
    INDEX idx_book_title_authid (Title, AuthID)
);

CREATE TABLE IF NOT EXISTS edition (
    ISBN VARCHAR(20) PRIMARY KEY,
    BookID VARCHAR(10),
    Formatt VARCHAR(50),
    PubID VARCHAR(10),
    PublicationDate DATE,
    Pages INT,
    PrintRunSizeK INT,
    Price DECIMAL(6,2),
    FOREIGN KEY (BookID) REFERENCES book(BookID),
    FOREIGN KEY (PubID) REFERENCES publisher(PubID),
    INDEX idx_edition_isbn (ISBN),
    INDEX idx_edition_bookid (BookID)
);

CREATE TABLE IF NOT EXISTS info (
    BookID VARCHAR(10) PRIMARY KEY,
    Genre VARCHAR(50),
    SeriesID VARCHAR(20),
    VolumeNumber INT,
    StaffComment TEXT,
    FOREIGN KEY (BookID) REFERENCES book(BookID),
    FOREIGN KEY (SeriesID) REFERENCES series(SeriesID),
    INDEX idx_info_bookid (BookID),
    INDEX idx_info_seriesid (SeriesID)
);

CREATE TABLE IF NOT EXISTS checkouts (
    BookID VARCHAR(10),
    CheckoutMonth INT,
    NumberOfCheckouts INT,
    PRIMARY KEY (BookID, CheckoutMonth),
    FOREIGN KEY (BookID) REFERENCES book(BookID),
    INDEX idx_checkouts_bookid (BookID)
);

CREATE TABLE IF NOT EXISTS ratings (
    ReviewID INT PRIMARY KEY,
    BookID VARCHAR(10),
    Rating INT,
    ReviewerID INT,
    FOREIGN KEY (BookID) REFERENCES book(BookID),
    INDEX idx_ratings_bookid (BookID),
    INDEX idx_ratings_reviewerid (ReviewerID)
);

CREATE TABLE IF NOT EXISTS award (
    AwardID INT AUTO_INCREMENT PRIMARY KEY,
    BookID VARCHAR(10),
    AwardName VARCHAR(255),
    YearWon INT,
    FOREIGN KEY (BookID) REFERENCES book(BookID)
);

CREATE TABLE IF NOT EXISTS orders (
    OrderID VARCHAR(30) PRIMARY KEY,
    SaleDate DATE NOT NULL,
    INDEX idx_orders_saledate (SaleDate),
    INDEX idx_orders_date_id (SaleDate, OrderID),
    FULLTEXT INDEX idx_orders_orderid_fulltext (OrderID) WITH PARSER ngram
);

CREATE TABLE IF NOT EXISTS orderdetails (
    OrderID VARCHAR(30),
    ItemID VARCHAR(30),
    ISBN VARCHAR(20),
    Quantity INT NOT NULL DEFAULT 1,
    PRIMARY KEY (OrderID, ItemID),
    FOREIGN KEY (OrderID) REFERENCES orders(OrderID) ON DELETE CASCADE,
    FOREIGN KEY (ISBN) REFERENCES edition(ISBN),
    CONSTRAINT chk_quantity_positive CHECK (Quantity > 0),
    INDEX idx_orderdetails_orderid (OrderID),
    INDEX idx_orderdetails_isbn (ISBN)
);

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role VARCHAR(20) DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_users_role (role)
);

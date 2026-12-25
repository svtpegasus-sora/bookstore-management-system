# Bookstore Management System

A full-stack web application for managing a bookstore's customer orders — built with data engineering principles in mind, focusing on optimized search, filtering, and pagination over large datasets through database indexing.

> Course project for **CO3127 — Programming Integration Project: Data Engineering**, Faculty of Computer Science and Engineering, Ho Chi Minh City University of Technology (HCMUT).

## Overview

The system provides a centralized platform for bookstore staff and admins to manage customer orders — covering book/author/edition storage, order tracking, and role-based access control, with an emphasis on fast, indexed search across large order datasets.

### User Roles

- **Admin** — full system access; search/view orders; modify order details (update quantities, remove items)
- **Staff** — search and view orders (read-only)

### Permissions

`backend/tests/test_permissions.py` runs this table against every route, and fails when a new route is not in it.

| Endpoint (`/api/v1`) | Not logged in | Staff | Admin |
|---|---|---|---|
| `GET /test`, `POST /auth/login`, `POST /auth/logout` | yes | yes | yes |
| `GET /auth/me` | no (401) | yes | yes |
| `GET /auth/users` | no (401) | no (403) | yes |
| `GET /orders`, `/orders/search`, `/orders/summary`, `/orders/<id>`, `/orders/by-isbn/<isbn>`, `/orders/books-sold/<id>` | no (401) | yes | yes |
| `POST /orders`, `PUT` and `DELETE /orders/<id>` | no (401) | no (403) | yes |
| `GET /books`, `/books/<id>`, `/books/search`, `/books/bestsellers`, `/books/series/<id>`, `/editions`, `/editions/<isbn>` | no (401) | yes | yes |
| `GET /authors`, `/authors/<id>`, `/authors/search`, `/authors/prolific`, `/publishers`, `/publishers/<id>` | no (401) | yes | yes |
| `POST`, `PUT`, `DELETE` on `/books`, `/authors`, `/publishers` | no (401) | no (403) | yes |

### Core Features

- **Authentication** — login with a JWT kept in an HttpOnly cookie; the session ends after 1 hour
- **Order Management** — paginated order list, detailed order view, and order modification (admin only)
- **Search & Filtering** — search orders by Order ID, Book title, or Author name; filter by single date or date range
- **Optimized Querying** — server-side filtering, searching, and pagination backed by database indexes for fast response times on large datasets

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python (Flask), SQLAlchemy |
| Frontend | React, Axios, Tailwind CSS |
| Database | MySQL |
| Auth | JWT (Flask-JWT-Extended), bcrypt |

## Database Design

The schema is built around five core entities: **Account** (Admin/Staff), **Order**, **Order Detail**, **Book**, **Edition**, and **Author** — connected through relationships such as an order containing multiple book editions, and a book being written by one or more authors.

### Indexing Strategy

To keep search and filtering fast at scale, the database uses targeted indexes:

- **Full-text index** on `OrderID` for efficient text-based order search
- **Date indexes** — single-column on `SaleDate`, plus a composite `(SaleDate, OrderID)` index for combined date + ordering queries
- **Case-insensitive indexes** on `Book.Title` and `Author.LastName` for title/author search regardless of capitalization
- **Foreign key indexes** on `OrderDetails(OrderID, ISBN)` for fast joins between orders and book editions

All filtering, searching, and pagination are handled server-side — only the requested page of data is transferred to the client, and queries are ordered using the composite index before pagination is applied, keeping memory usage and response times consistent regardless of dataset size.

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 22.15+
- MySQL 8.0.16+

### Backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env      # then fill in the required values

python init_db.py         # creates the database and tables, keeps existing data
python import_data.py     # REPLACES the catalogue and all orders with data/Bookshop.xlsx
python seed_users.py      # creates "admin" and "user" (staff), or resets their passwords
python app.py             # http://127.0.0.1:5000
```

### Frontend

```bash
cd frontend
npm ci
npm start                 # http://localhost:3000, forwards /api to the backend
```

In production, serve `frontend/dist` and `/api` from the same HTTPS origin. There is no CORS setup because none is needed.

### Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest   # rebuilds the database bookstore_test
cd frontend && npx playwright install chromium && npx playwright test   # needs ADMIN_PASSWORD and STAFF_PASSWORD
```

## Project Structure

```
backend/
├── app.py            Flask application: login check, error handling
├── config.py         Settings, read from .env
├── schema.sql        Tables and indexes
├── init_db.py        Applies schema.sql
├── import_data.py    Loads data/Bookshop.xlsx
├── seed_users.py     Creates accounts and resets passwords
├── models/  routes/  utils/  tests/
frontend/
├── src/              React application
└── e2e/              Browser tests
```

## System Evaluation

**Pros**
- Role-based access for multiple user types
- Encrypted passwords for security
- Indexed search and pagination for fast response times on large datasets
- Graceful error handling for invalid inputs and failed requests
- Persistent login sessions

**Cons**
- Basic, minimally-styled UI

## Author

**Lê Dũng** — 2252131
Instructor: Dr. Lê Thị Bảo Thu

## References

- [ReactJS Tutorial](https://www.tutorialspoint.com/reactjs/index.htm)
- [React Context for Beginners](https://www.freecodecamp.org/news/react-context-for-beginners/)
- [Getting Started with npm Workspaces](https://www.geeksforgeeks.org/getting-started-with-npm-workspaces/)
- [JSON Web Tokens](https://jwt.io/)
- [MySQL CREATE INDEX Statement](https://dev.mysql.com/doc/refman/8.4/en/create-index.html)

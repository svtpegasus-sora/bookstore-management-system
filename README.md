# Bookstore Management System

[![CI](https://github.com/svtpegasus-sora/bookstore-management-system/actions/workflows/ci.yml/badge.svg)](https://github.com/svtpegasus-sora/bookstore-management-system/actions/workflows/ci.yml)

A web application for bookstore staff to search, view and edit customer orders. The focus is on the database side:
search, filtering and paging stay fast with 1,000,000 orders, and every index is backed by a measurement.

![Order list, filtered by author and month](docs/images/after-filter-desktop.png)

## Features

- Search orders by order ID, book title or author, combined with a date range
- View an order; admins can also change quantities, remove items and delete the order
- Two roles: **Admin** (full access) and **Staff** (read-only)
- REST API for orders, sales reports, books, authors and publishers

| Layer | Technology |
|---|---|
| Backend | Python, Flask, SQLAlchemy |
| Database | MySQL 8 |
| Frontend | React, Tailwind CSS, Axios |
| Login | JWT in an HttpOnly cookie (Flask-JWT-Extended), bcrypt |
| Tests | pytest, Playwright, axe, GitHub Actions |

## Query performance

Median time of an API request on 1,000,000 orders and 1,500,000 order lines, before and after the tuning:

| Request | Before | After | SQL statements |
|---|---:|---:|---|
| First page of all orders | 457 ms | 27 ms | 87 → 5 |
| Search one order ID | 1,459 ms | 6 ms | 82 → 5 |
| Search one book title | 444 ms | 13 ms | 32 → 4 |
| Search a title that does not exist | 4,276 ms | 16 ms | 2 → 3 |
| Sales report of a book | 401 ms | 172 ms | 3 → 3 |
| Search a common word (66,468 orders) | 197 ms | 195 ms | 87 → 4 |

What made the difference:

- The full-text index on the order ID was slower than a full table scan and matched the wrong orders. Search now
  uses the primary key.
- Title and author search use `EXISTS`, because MySQL chose a plan for `JOIN` + `LIMIT` that walked all orders when
  nothing matched.
- Related rows load in a fixed number of statements instead of several per order.
- 13 redundant or unused indexes were dropped and one covering index was added.

All 13 measured requests, query plans, the verdict on each index and how to repeat the test:
[docs/query-performance.md](docs/query-performance.md)

## Security & testing

- **Login required by default.** A new endpoint is private unless it is listed as public in `app.py`.
- **Session.** The token is in an HttpOnly, SameSite=Strict cookie that scripts cannot read, with CSRF protection.
  It expires after 1 hour. Deleting a user or changing a role takes effect at once.
- **Password guessing.** 5 failed logins per account and address, and 50 per address, in 15 minutes.
- **Secrets** come from the environment. The app does not start when one is missing or too short.
- **Input.** Type, length and range are checked on every write, and the database has its own rules.
- **Errors** keep their status code and never show SQL or stack traces.

CI runs on every pull request:

- 151 API tests on a real MySQL server, including the permission table below against every route, and a limit on the
  number of SQL statements per request
- 17 browser tests on the real API, including keyboard use and the axe accessibility checks on desktop and phone

Known limit: logging out clears the cookie, but the server keeps no list of ended sessions. A stolen token would work
until it expires.

### Permissions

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

## Getting started

You need Python 3.12+, Node.js 22.15+ and MySQL 8.0.16+.

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env      # then fill in the required values

python init_db.py         # creates the database and tables, keeps existing data
python import_data.py     # REPLACES the catalogue and all orders with data/Bookshop.xlsx
python seed_users.py      # creates "admin" and "user" (staff), or resets their passwords
python app.py             # http://127.0.0.1:5000
```

In a second terminal:

```bash
cd frontend
npm ci
npm start                 # http://localhost:3000, forwards /api to the backend
```

`python app.py` is a development server. In production, use a WSGI server and serve `frontend/dist` and `/api` from the
same HTTPS origin.

### Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest                    # rebuilds a separate database, bookstore_test
```

```bash
cd frontend
npx playwright install chromium
npx playwright test       # needs the imported data, and ADMIN_PASSWORD and STAFF_PASSWORD in the environment
```

## Data model

```mermaid
erDiagram
    author ||--o{ book : writes
    book ||--o{ edition : "is published as"
    publisher ||--o{ edition : publishes
    book ||--o| info : has
    series ||--o{ info : groups
    book ||--o{ award : wins
    book ||--o{ ratings : receives
    book ||--o{ checkouts : "is borrowed in"
    orders ||--|{ orderdetails : contains
    edition ||--o{ orderdetails : "is sold in"
```

`users` stands alone. The tables and indexes are in [backend/schema.sql](backend/schema.sql).

## Project structure

```
backend/
├── app.py            Flask application: login check, error handling
├── config.py         Settings, read from .env
├── schema.sql        Tables and indexes; init_db.py applies it
├── import_data.py    Loads data/Bookshop.xlsx
├── seed_users.py     Creates accounts and resets passwords
├── migrations/       SQL for databases created by an older version
├── benchmarks/       Generates 1,000,000 orders and measures the API
├── models/  routes/  utils/  tests/
frontend/
├── src/              pages, components, hooks
└── e2e/              Browser tests
docs/                 Measurements and screenshots
```

## Before and after

The original style sheet used Tailwind 3 syntax with Tailwind 4, so most styles were missing.

| | Before | After |
|---|---|---|
| Orders | ![orders page, before](docs/images/before-orders-desktop.png) | ![orders page, after](docs/images/after-orders-desktop.png) |
| Order | ![detail page, before](docs/images/before-detail-desktop.png) | ![detail page, after](docs/images/after-detail-desktop.png) |
| Phone | <img src="docs/images/before-orders-mobile.png" width="250" alt="Orders on a phone, before"> | <img src="docs/images/after-orders-mobile.png" width="250" alt="Orders on a phone, after"> |

## About

By **Lê Dũng**. Started as a course project for CO3127, Programming Integration Project: Data Engineering, at Ho Chi Minh
City University of Technology (HCMUT). Instructor: Dr. Lê Thị Bảo Thu.

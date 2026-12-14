# SupportDesk

A role-based **support ticket management system** built with Python + FastAPI,
with a React (Vite) single-page frontend.

Customers raise tickets, support agents resolve tickets assigned to them, and
administrators monitor the whole support operation through database-driven
dashboards.

> This project was built as a campus-placement portfolio project to demonstrate
> practical Python, FastAPI, REST API design, SQLAlchemy, JWT authentication,
> automated testing and React skills. It prioritises **working functionality,
> clean architecture, security and testing** over feature count.

> **New here?** Read [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) first — a one-page
> walkthrough of the project, all its features and the key design decisions,
> written to be explained in an interview.

---

## Table of contents

1. [Project introduction](#1-project-introduction)
2. [Problem statement](#2-problem-statement)
3. [Features](#3-features)
4. [Technology stack](#4-technology-stack)
5. [Architecture](#5-architecture)
6. [Folder structure](#6-folder-structure)
7. [Database schema and relationships](#7-database-schema-and-relationships)
8. [API endpoints](#8-api-endpoints)
9. [Installation](#9-installation)
10. [Environment variables](#10-environment-variables)
11. [Database migrations](#11-database-migrations)
12. [Running the application](#12-running-the-application)
13. [Running the frontend (React + Vite)](#13-running-the-frontend-react--vite)
14. [Running the tests](#14-running-the-tests)
15. [Demo credentials (from the seed script)](#15-demo-credentials-from-the-seed-script)
16. [API documentation](#16-api-documentation)
17. [Screenshots](#17-screenshots)
18. [Future improvements](#18-future-improvements)

---

## 1. Project introduction

SupportDesk is a centralised platform for handling customer support requests.
Every request ("ticket") moves through a controlled lifecycle, is worked on by a
specific agent and is visible to the customer who created it.

The system implements three roles with strict, **server-side** access control:

| Role | Responsibilities |
|------|------------------|
| **CUSTOMER** | Register, log in, raise tickets, reply, track progress. |
| **AGENT** | View and work on tickets assigned to them, change status, comment. |
| **ADMIN** | Manage users/roles, assign tickets to agents, monitor statistics. |

---

## 2. Problem statement

Support requests handled over email or chat are easily lost, duplicated or
forgotten. There is no single place to see **who is working on what**, no clear
status, and no accountability. Managers cannot answer basic questions such as
"how many urgent tickets are still open?" or "which agent is overloaded?".

SupportDesk solves this by giving every request a persistent record with a clear
owner, a defined status workflow, a threaded conversation and statistics derived
from the actual data.

---

## 3. Features

### Authentication and authorisation
- User registration (always creates a `CUSTOMER`).
- Login with email + password, returning a **JWT access token**.
- Passwords hashed with **bcrypt**; plain-text passwords are never stored.
- Password hashes are never returned by any endpoint.
- Token expiration (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- Role-based access control enforced by FastAPI dependencies.
- Stateless logout (client discards the token; the endpoint is explicit).
- Consistent `401` / `403` authentication and authorisation errors.

### User management (admin)
- List and filter users (role, active status, name/email search).
- View a user (admin, or the user themselves).
- Change a user's role.
- Activate / deactivate an account.
- Guards: an admin cannot demote or deactivate themselves.

### Ticket management
- Create a ticket (customers only).
- List tickets with **role-scoped visibility**, filtering, sorting and pagination.
- View ticket details (with customer, assignee and comment count).
- Update ticket fields subject to per-role field permissions.
- Change ticket status following a **workflow state machine**.
- Assign / reassign a ticket to an agent (admin only).
- Delete a ticket (admin, or the owning customer while `OPEN`/`CLOSED`).
- Search by title/description; filter by status, priority, category, agent, customer.

### Ticket assignment
- Admin lists available agents (with current workload).
- Admin assigns and reassigns tickets.
- Agents can only see tickets assigned to them.

### Ticket comments
- Threaded conversation per ticket.
- Author is always the authenticated user (no user-id spoofing).
- Access to a ticket's conversation follows ticket access rules.

### Dashboards (all values are real database queries)
- **Admin**: total users/agents/tickets, tickets by status and priority, agent workload.
- **Agent**: assigned totals, open / in-progress / resolved counts, recently updated.
- **Customer**: total / open / resolved tickets, recently created tickets.

### Web frontend (React + Vite)
- Single-page app that authenticates against the API and stores the JWT.
- Role-aware navigation and dashboards for customers, agents and admins.
- Ticket list with search, filters, sorting and pagination.
- Ticket detail view with the comment thread, status workflow and (for admins) assignment.
- Admin user management: change roles and activate/deactivate accounts.
- The UI mirrors the backend's rules, so it only ever offers actions the API allows.

### Engineering
- Layered architecture (API → Service → Repository → Model).
- Pydantic v2 validation for every request and response.
- Alembic migrations (no ad-hoc `create_all` in the application).
- Configurable via environment variables; no hardcoded secrets.
- Comprehensive Pytest suite with an isolated test database.

---

## 4. Technology stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.12+ |
| Framework | FastAPI |
| ASGI server | Uvicorn |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.x |
| Validation | Pydantic v2 + pydantic-settings |
| Auth | JWT (PyJWT) + bcrypt |
| Migrations | Alembic |
| Testing | Pytest + FastAPI TestClient (httpx) |
| API docs | Swagger / OpenAPI (built in) |
| Frontend | React 18 + Vite (react-router-dom, Axios) |
| Config | python-dotenv / environment variables |

---

## 5. Architecture

SupportDesk uses a **layered, modular** design. Each layer has one job, which
keeps business logic testable and out of the route handlers.

```
HTTP request
     │
     ▼
API layer            app/api/v1/endpoints/*        (routing, status codes, response models)
     │
     ▼
Schema layer         app/schemas/*                 (input/output validation, serialisation)
     │
     ▼
Service layer        app/services/*                (business rules, transactions, authorisation)
     │
     ▼
Repository layer     app/repositories/*            (SQLAlchemy queries only)
     │
     ▼
Model layer          app/models/*                  (ORM entities, relationships, constraints)
```

- **Core layer** (`app/core`): configuration (`config.py`), hashing/JWT
  (`security.py`) and reusable dependencies such as `get_current_user` and
  `require_roles` (`dependencies.py`).
- **Database layer** (`app/database`): the declarative `Base` and naming
  convention (`base.py`), plus the engine, session factory and `get_db`
  dependency (`session.py`).
- **Utilities** (`app/utils`): pagination helpers and the exception hierarchy
  and handlers.

**Design decisions worth noting for an interview**

- The project uses **synchronous** SQLAlchemy. FastAPI runs `def` endpoints in a
  threadpool, so a sync `Session` is safe; the async endpoints were deliberately
  *not* mixed with the blocking psycopg2 driver, which is a common source of bugs.
- The **repository layer contains only queries**; the **service layer owns the
  transaction boundary** (`commit` / `rollback`), so one request can chain several
  repository calls atomically.
- `require_roles(*roles)` is a dependency *factory*, so authorisation is declared
  next to the route and enforced before the handler runs.
- Enums are stored as `VARCHAR` with `native_enum=False`. This keeps migrations
  portable and avoids PostgreSQL `ALTER TYPE` migrations when the set changes.

---

## 6. Folder structure

```
supportdesk/
│
├── app/
│   ├── main.py                  # FastAPI app factory, CORS, routers, health check
│   │
│   ├── core/
│   │   ├── config.py            # Pydantic Settings (env-driven configuration)
│   │   ├── security.py          # bcrypt hashing + JWT create/decode
│   │   └── dependencies.py      # oauth2 scheme, current-user, require_roles
│   │
│   ├── database/
│   │   ├── session.py           # engine, SessionLocal, get_db dependency
│   │   └── base.py              # DeclarativeBase, naming convention, TimestampMixin
│   │
│   ├── models/
│   │   ├── user.py              # User + UserRole
│   │   ├── ticket.py            # Ticket + Priority/Status/Category enums
│   │   └── comment.py           # Comment
│   │
│   ├── schemas/
│   │   ├── auth.py              # RegisterRequest, LoginRequest, TokenResponse
│   │   ├── user.py              # UserRead, UserRoleUpdate, UserStatusUpdate, AgentSummary
│   │   ├── ticket.py            # TicketCreate/Update/Read/Detail, query & assignment
│   │   ├── comment.py           # CommentCreate, CommentDetail
│   │   ├── dashboard.py         # Admin/Agent/Customer dashboard models
│   │   └── common.py            # Page[T] envelope and Message
│   │
│   ├── repositories/
│   │   ├── user_repository.py
│   │   ├── ticket_repository.py
│   │   └── comment_repository.py
│   │
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── ticket_service.py
│   │   ├── comment_service.py
│   │   └── dashboard_service.py
│   │
│   ├── api/
│   │   └── v1/
│   │       ├── router.py        # aggregates endpoint routers
│   │       └── endpoints/
│   │           ├── auth.py
│   │           ├── users.py
│   │           ├── tickets.py
│   │           ├── comments.py
│   │           └── dashboard.py
│   │
│   └── utils/
│       ├── exceptions.py        # exception hierarchy + handlers
│       └── pagination.py        # page/size resolution and total-pages
│
├── alembic/                     # migration environment + versions
├── scripts/
│   └── seed_data.py             # idempotent demo data seeding
├── tests/
│   ├── conftest.py              # fixtures, isolated test DB, fast bcrypt
│   ├── test_auth.py
│   ├── test_tickets.py
│   ├── test_comments.py
│   ├── test_authorization.py
│   └── test_dashboard.py
│
├── frontend/                    # React + Vite single-page app
│   ├── src/
│   │   ├── api/                 # Axios client + endpoint wrappers
│   │   ├── components/          # layout, route guard, shared UI
│   │   ├── context/             # AuthContext (token + current user)
│   │   ├── pages/               # auth, dashboards, tickets, users
│   │   ├── utils/               # date / formatting helpers
│   │   ├── App.jsx              # routes
│   │   ├── constants.js         # enum vocabulary + UI labels
│   │   ├── index.css            # hand-written stylesheet
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js           # dev proxy → backend
│
├── .env.example
├── .gitignore
├── alembic.ini
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## 7. Database schema and relationships

Three tables with strict referential integrity (created exclusively through
Alembic migrations).

### `users`
| Column | Type | Notes |
|--------|------|-------|
| `id` | integer | PK, auto-increment |
| `full_name` | varchar(120) | not null |
| `email` | varchar(255) | **unique**, indexed, not null |
| `hashed_password` | varchar(255) | bcrypt hash, never serialised |
| `role` | varchar(20) | `CUSTOMER` / `AGENT` / `ADMIN` |
| `is_active` | boolean | not null, default true |
| `created_at` / `updated_at` | timestamptz | set by the database |

### `tickets`
| Column | Type | Notes |
|--------|------|-------|
| `id` | integer | PK |
| `title` | varchar(200) | not null |
| `description` | text | not null |
| `category` | varchar(30) | `GENERAL`/`TECHNICAL`/`BILLING`/`ACCOUNT`/`FEATURE_REQUEST`/`OTHER` |
| `priority` | varchar(20) | `LOW` / `MEDIUM` / `HIGH` / `URGENT` |
| `status` | varchar(30) | `OPEN`/`IN_PROGRESS`/`WAITING_FOR_CUSTOMER`/`RESOLVED`/`CLOSED` |
| `customer_id` | integer | FK → `users.id`, `ON DELETE CASCADE`, indexed |
| `assigned_agent_id` | integer, null | FK → `users.id`, `ON DELETE SET NULL`, indexed |
| `resolved_at` | timestamptz, null | set automatically when a ticket becomes `RESOLVED` |
| `created_at` / `updated_at` | timestamptz | set by the database |

Indexes: `ix_tickets_status_created_at`, `ix_tickets_priority_status` (match the
common "status X newest first" and "priority+status" filter queries).

### `comments`
| Column | Type | Notes |
|--------|------|-------|
| `id` | integer | PK |
| `ticket_id` | integer | FK → `tickets.id`, `ON DELETE CASCADE` |
| `author_id` | integer | FK → `users.id`, `ON DELETE CASCADE` |
| `content` | text | not null |
| `created_at` / `updated_at` | timestamptz | set by the database |

Index: `ix_comments_ticket_created_at`.

### Relationships
```
users (1) ──< tickets           (customer_id)         one customer → many tickets
users (1) ──< tickets           (assigned_agent_id)   one agent    → many assigned tickets
users (1) ──< comments          (author_id)           one author   → many comments
tickets (1) ──< comments        (ticket_id)           one ticket   → many comments
```

> `Ticket` has **two** foreign keys to `users`, so both relationships specify
> `foreign_keys=` explicitly - a classic SQLAlchemy pitfall.

---

## 8. API endpoints

All endpoints are versioned under `/api/v1`. `🔒` = authentication required;
`👤` / `🧑‍💼` / 🛡️ indicate the role.

### Authentication — `/api/v1/auth`
| Method | Path | Access | Description |
|--------|------|--------|-------------|
| POST | `/auth/register` | public | Register a new customer (201) |
| POST | `/auth/login` | public | Log in with email + password → JWT |
| POST | `/auth/token` | public | OAuth2 form login (used by Swagger **Authorize**) |
| GET | `/auth/me` | 🔒 | Current user's profile |
| POST | `/auth/logout` | 🔒 | Stateless logout acknowledgement |

### Users — `/api/v1/users`
| Method | Path | Access | Description |
|--------|------|--------|-------------|
| GET | `/users` | 🛡️ admin | List/filter users (paginated) |
| GET | `/users/agents` | 🛡️ admin | List available agents for assignment |
| GET | `/users/{user_id}` | 🔒 admin or self | Get a user |
| PATCH | `/users/{user_id}/role` | 🛡️ admin | Change a user's role |
| PATCH | `/users/{user_id}/status` | 🛡️ admin | Activate / deactivate an account |

### Tickets — `/api/v1/tickets`
| Method | Path | Access | Description |
|--------|------|--------|-------------|
| POST | `/tickets` | 👤 customer | Create a ticket (201) |
| GET | `/tickets` | 🔒 all (role-scoped) | List with filtering/sorting/pagination |
| GET | `/tickets/{ticket_id}` | 🔒 if permitted | Ticket detail |
| PATCH | `/tickets/{ticket_id}` | 🔒 if permitted | Update permitted fields |
| PATCH | `/tickets/{ticket_id}/status` | 🔒 if permitted | Change status (workflow rules) |
| PATCH | `/tickets/{ticket_id}/assign` | 🛡️ admin | Assign / reassign to an agent |
| DELETE | `/tickets/{ticket_id}` | 🔒 if permitted | Delete (204) |

**List query parameters:** `status`, `priority`, `category`, `assigned_agent_id`,
`customer_id`, `search`, `sort_by` (`created_at`/`updated_at`/`priority`/`status`/`id`),
`sort_dir` (`asc`/`desc`), `page`, `size`.

### Comments — `/api/v1/tickets/{ticket_id}/comments`
| Method | Path | Access | Description |
|--------|------|--------|-------------|
| POST | `/tickets/{ticket_id}/comments` | 🔒 if ticket accessible | Add a comment (201) |
| GET | `/tickets/{ticket_id}/comments` | 🔒 if ticket accessible | List comments (paginated) |

### Dashboard — `/api/v1/dashboard`
| Method | Path | Access | Description |
|--------|------|--------|-------------|
| GET | `/dashboard/admin` | 🛡️ admin | System-wide statistics |
| GET | `/dashboard/agent` | 🧑‍💼 agent | Current agent's statistics |
| GET | `/dashboard/customer` | 👤 customer | Current customer's statistics |

### Health
| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness probe |
| GET | `/` | API banner (redirects to docs info) |

### HTTP status codes
`200` success · `201` created · `204` deleted (no body) · `400` bad request ·
`401` unauthenticated · `403` unauthorised · `404` not found · `409` conflict ·
`422` validation error.

---

## 9. Installation

Commands below are for **Windows PowerShell**. Run them from the project root.

### 9.1 Prerequisites
- Python 3.12+
- PostgreSQL 16 (local install **or** the Docker option below)
- Git

### 9.2 Get the code and create a virtual environment

```powershell
# From the project root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> If PowerShell blocks the activation script, run once:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 9.3 Start PostgreSQL with Docker (recommended for a quick demo)

If you do not already have a PostgreSQL server, start one in Docker:

```powershell
docker run --name supportdesk-postgres `
  -e POSTGRES_USER=supportdesk `
  -e POSTGRES_PASSWORD=supportdesk `
  -e POSTGRES_DB=supportdesk `
  -p 5433:5432 `
  -d postgres:16
```

Create the isolated test database as well:

```powershell
docker exec -it supportdesk-postgres psql -U supportdesk -d postgres -c "CREATE DATABASE supportdesk_test;"
```

Using a local PostgreSQL instead? Create the `supportdesk` database and point
`DATABASE_URL` at it (see section 10).

---

## 10. Environment variables

Copy the template and edit it:

```powershell
Copy-Item .env.example .env
```

| Variable | Purpose | Example |
|----------|---------|---------|
| `PROJECT_NAME` | Display name | `SupportDesk` |
| `DEBUG` | Toggle debug behaviour | `true` |
| `DATABASE_URL` | SQLAlchemy connection string | `postgresql+psycopg2://supportdesk:supportdesk@localhost:5433/supportdesk` |
| `JWT_SECRET_KEY` | Signing key for JWTs (**change this**) | `replace-me` |
| `JWT_ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `60` |
| `BACKEND_CORS_ORIGINS` | Allowed origins (comma separated) | `http://localhost:5173` |

Generate a strong secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

> `.env` is git-ignored. Only `.env.example` (with placeholders) is committed.
> No real secret is ever hardcoded in the source.

---

## 11. Database migrations

Alembic reads the database URL from the application settings, so the connection
string stays in one place (`app/core/config.py` / `.env`).

Apply the schema:

```powershell
.\.venv\Scripts\Activate.ps1
alembic upgrade head
```

Useful commands:

```powershell
alembic current                 # show the applied revision
alembic history --verbose       # list all revisions
alembic downgrade -1            # roll back one revision
```

After changing a model, create a new migration:

```powershell
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

> The schema is created **only** through migrations - the app never calls
> `create_all` at runtime.

---

## 12. Running the application

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Then open:
- Swagger UI → <http://127.0.0.1:8000/docs>
- ReDoc → <http://127.0.0.1:8000/redoc>
- Health → <http://127.0.0.1:8000/health>

### Load demo data

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_data
```

The script is idempotent - run it as many times as you like. It creates the
demo accounts listed in section 14 and eight sample tickets with a short
comment thread.

You can override the demo password (used for all seeded accounts):

```powershell
$env:SEED_DEFAULT_PASSWORD = "MyDemoPass123"
.\.venv\Scripts\python.exe -m scripts.seed_data
```

---

## 13. Running the frontend (React + Vite)

The frontend is a small single-page app that consumes the API. It lives in
`frontend/` and requires **Node.js 18+**. Start the backend first (section 12).

```powershell
cd frontend
npm install
npm run dev
```

Then open <http://localhost:5173>.

The Vite dev server proxies every `/api` request to the backend at
`http://127.0.0.1:8000` (see `frontend/vite.config.js`), so the browser only
talks to one origin and **no CORS setup is needed in development**. To target a
different API, set `VITE_API_BASE` before starting the dev server:

```powershell
$env:VITE_API_BASE = "http://127.0.0.1:8000/api/v1"
npm run dev
```

Sign in with any account from section 15 - the login screen has one-click
buttons that fill in the demo credentials. Production build:

```powershell
npm run build      # emits static assets to frontend/dist
npm run preview    # serve the production build locally
```

> The backend's `BACKEND_CORS_ORIGINS` already allows `http://localhost:5173`,
> so you can also call the API directly (without the proxy) if you prefer.

---

## 14. Running the tests

The suite runs against an **isolated** database so it never touches development
data. By default it uses:

```
postgresql+psycopg2://supportdesk:supportdesk@localhost:5433/supportdesk_test
```

Override it with `TEST_DATABASE_URL` if needed:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg2://user:pass@localhost:5432/supportdesk_test"
```

Run the tests:

```powershell
.\.venv\Scripts\Activate.ps1
pytest -q
```

The fixtures drop and recreate the schema once per session and wipe tables
between tests, so the suite is fully isolated and repeatable.

### What is covered
- Registration (success, duplicate email, weak password, invalid email).
- Login (success, wrong password, unknown email).
- JWT authentication and `401` on missing/invalid tokens.
- Role-based access control and IDOR protection (a customer cannot read another
  customer's ticket; an agent cannot read unassigned tickets).
- Ticket creation, per-role field permissions, and the status workflow
  (valid transitions plus rejected invalid ones).
- Assignment rules (admin-only, target must be an active agent).
- Comment creation and access permissions; blank comments rejected.
- Filtering, sorting and pagination.
- Dashboard statistics derived from real data.

### What is intentionally *not* tested (and why)
- The React UI, which is verified manually end-to-end (the backend API it
  depends on is fully covered above).
- PostgreSQL-specific edge cases, since the ORM is used throughout.

---

## 15. Demo credentials (from the seed script)

All seeded accounts share one password (rotation-friendly, from env):

**Password (default): `Passw0rd123`**

| Role | Email |
|------|-------|
| ADMIN | `admin@supportdesk.example.com` |
| AGENT | `agent1@supportdesk.example.com` |
| AGENT | `agent2@supportdesk.example.com` |
| CUSTOMER | `customer1@supportdesk.example.com` |
| CUSTOMER | `customer2@supportdesk.example.com` |

> These are development demo accounts, not production credentials. Registration
> always creates a `CUSTOMER`; admin and agent accounts are created by the seed
> script (there is no public endpoint to self-promote to a privileged role).

---

## 16. API documentation

FastAPI generates live, interactive documentation automatically.

**Swagger UI** — <http://127.0.0.1:8000/docs>

1. `POST /api/v1/auth/login` with a demo email + password and copy `access_token`.
2. Click **Authorize**, paste the token into the `Bearer` field, then
   **Authorize** → **Close**.
3. Every protected endpoint now sends `Authorization: Bearer <token>`.

**ReDoc** — <http://127.0.0.1:8000/redoc>

**Raw OpenAPI JSON** — <http://127.0.0.1:8000/api/v1/openapi.json>

The same specification can be imported into **Postman** (Import → Link → the
OpenAPI URL above) to exercise the API independently of the frontend.

### Quick smoke test (PowerShell)

```powershell
$body = @{ email = "admin@supportdesk.example.com"; password = "Passw0rd123" } | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/auth/login" `
  -ContentType "application/json" -Body $body).access_token

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/auth/me" `
  -Headers @{ Authorization = "Bearer $token" }

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/dashboard/admin" `
  -Headers @{ Authorization = "Bearer $token" }
```

---

## 17. Screenshots

All screenshots below are **real captures of the running application**. They
live in [`docs/screenshots/`](docs/screenshots).

### Web frontend (React single-page app)

Captured from the UI at <http://localhost:5173>, signed in with the seeded demo
accounts.

#### Login
The sign-in screen, including one-click buttons that fill the demo credentials.

![Frontend login](docs/screenshots/08-frontend-login.png)

#### Admin dashboard
System-wide statistics (tickets by status, priority and category) and the agent
workload table — every number is a real database query.

![Admin dashboard](docs/screenshots/09-frontend-admin-dashboard.png)

#### Ticket list
Search, filter, sort and paginate; visibility is scoped to the signed-in user's
role, so a customer only ever sees their own tickets.

![Ticket list](docs/screenshots/10-frontend-tickets.png)

#### Ticket detail
The full ticket with its comment thread, the status-workflow actions and (for
admins) the assignment control.

![Ticket detail](docs/screenshots/11-frontend-ticket-detail.png)

#### User administration (admin)
Change a user's role and activate/deactivate accounts.

![User administration](docs/screenshots/12-frontend-users.png)

#### New ticket (customer)
Customers raise tickets; field lengths are validated on both the client and the
server.

![New ticket](docs/screenshots/13-frontend-new-ticket.png)

### Backend API documentation

Captured from the live Swagger UI at <http://127.0.0.1:8000>.

#### Swagger UI — complete API surface
The landing page of `/docs` listing every endpoint group: Authentication, Users,
Tickets, Comments, Dashboard and Health, plus the full data-model schemas.

![Swagger UI overview](docs/screenshots/01-swagger-overview.png)

#### Authentication & authorisation
Registration, login, the OAuth2 token endpoint, current-user retrieval and
logout — the JWT-based auth workflow.

![Authentication endpoints](docs/screenshots/02-auth-endpoints.png)

#### User management (admin) & agents
Admin-only user administration (role and status changes) and the agent listing
used for ticket assignment.

![Users endpoints](docs/screenshots/03-users-endpoints.png)

#### Ticket management (core workflow)
Create, list, view, update, change status, assign and delete — the heart of the
system, with per-role permissions shown in the summaries.

![Tickets endpoints](docs/screenshots/04-tickets-endpoints.png)

#### Ticket comments
The conversation thread attached to each ticket.

![Comments endpoints](docs/screenshots/05-comments-endpoints.png)

#### Dashboards (analytics)
Role-specific, database-driven statistics for admin, agent and customer.

![Dashboard endpoints](docs/screenshots/06-dashboard-endpoints.png)

#### JWT authentication in the docs
Clicking **Authorize** in Swagger opens the OAuth2 password-flow dialog used to
send `Authorization: Bearer <token>` with protected requests.

![Authorize dialog](docs/screenshots/07-authorize-jwt.png)

---

## 18. Future improvements

Practical next steps that would extend the project without over-engineering it:

- **Refresh tokens** and server-side token revocation for true logout.
- **Email notifications** when a ticket is assigned or updated.
- **File attachments** on tickets/comments (object storage).
- **SLA tracking** (first response / resolution time) and breach alerts.
- **Audit log** of status changes and assignments.
- **Full-text search** (PostgreSQL `tsvector`) instead of `ILIKE` matching.
- **Frontend tests** (Vitest + React Testing Library) to complement the backend suite.
- **Pagination and rich filtering** on the admin user list.

Items deliberately left out of scope for this version: Redis, Kafka, Celery,
WebSockets, Docker Compose orchestration, Kubernetes and any cloud
infrastructure. The goal was a focused, understandable, working application.

---

### License

Released for educational and portfolio use.

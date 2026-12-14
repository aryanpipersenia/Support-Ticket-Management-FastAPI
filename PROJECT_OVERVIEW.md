# SupportDesk — Project Overview

> A one-page walkthrough of **what SupportDesk is, what it does, and why it is
> built the way it is**. Use this file to explain the project in an interview.

---

## 1. What it is

**SupportDesk** is a role-based **support ticket management system** — a
**Python + FastAPI** REST API with **PostgreSQL** and **SQLAlchemy 2.x**, plus a
**React (Vite)** single-page frontend.

It gives a company one central place to receive customer issues ("tickets"),
route them to support agents, track their progress through a defined lifecycle,
hold the conversation between the customer and the agent, and report on the
overall support operation.

The backend is fully usable on its own through **Swagger UI** and **Postman**,
and the included **React frontend** consumes the same API for a complete
end-user experience.

---

## 2. The problem it solves

Support requests handled over email or chat get lost, duplicated or forgotten.
Nobody can see **who is working on what**, there is no status, and managers
cannot answer basic questions such as *"how many urgent tickets are still open?"*
or *"which agent is overloaded?"*.

SupportDesk fixes this by giving every request a permanent record with a clear
owner, a defined status workflow, a threaded conversation, and statistics that
come straight from the database.

---

## 3. Roles

| Role | What they can do |
|------|------------------|
| **CUSTOMER** | Register, log in, raise tickets, reply in the conversation, track progress. |
| **AGENT** | See tickets assigned to them, update their status, comment, view their workload. |
| **ADMIN** | Manage users and roles, assign/reassign tickets, monitor system-wide statistics. |

Authorisation is enforced **on the server** through FastAPI dependencies — never
by trusting the client.

---

## 4. Core workflow (end to end)

```
1. Customer registers and logs in           →  POST /auth/register, /auth/login
2. Customer raises a ticket                 →  POST /tickets
3. Admin assigns the ticket to an agent     →  PATCH /tickets/{id}/assign
4. Agent views assigned tickets             →  GET  /tickets  (scoped to them)
5. Agent updates the ticket status          →  PATCH /tickets/{id}/status
6. Agent and customer converse              →  POST/GET /tickets/{id}/comments
7. Customer tracks progress (resolved)      →  GET  /tickets/{id}
8. Admin monitors everything                →  GET  /dashboard/admin
```

Ticket status follows a controlled lifecycle:
`OPEN → IN_PROGRESS → WAITING_FOR_CUSTOMER → RESOLVED → CLOSED`, with explicit
rules about **who** may make **which** transition.

---

## 5. Features

### Authentication & accounts
- Registration (always creates a `CUSTOMER`).
- Login with email + password → **JWT access token**.
- Passwords hashed with **bcrypt**; plain text is never stored.
- Password hashes are never returned by any endpoint.
- Token expiry, protected endpoints, and clear `401` / `403` responses.
- Current-user endpoint (`GET /auth/me`) and stateless logout.

### User management (admin)
- List / search / filter users by role and active status (paginated).
- Change a user's role; activate or deactivate an account.
- View and list available **agents** for assignment (with workload).
- Guardrails: an admin cannot demote or deactivate themselves.

### Ticket management
- Create, view, edit, and delete tickets.
- **Per-role field permissions** (e.g. agents may change priority/category; only
  admins may assign).
- Change status through a **workflow state machine** (invalid transitions are
  rejected with a clear error).
- Search by title/description; filter by **status, priority, category, agent,
  customer**; sort; paginate.
- `resolved_at` is set automatically when a ticket becomes `RESOLVED`.

### Assignment
- Admins assign / reassign tickets to agents.
- Agents only ever see tickets assigned to them.
- Admin can view per-agent workload.

### Comments
- A conversation thread attached to each ticket.
- The comment author is always the **authenticated** user (no ID spoofing).

### Dashboards (real database queries, not hardcoded)
- **Admin:** total users / agents / tickets, open / in-progress / resolved,
  tickets by priority, tickets by status, agent workload.
- **Agent:** assigned tickets, open / in-progress / resolved, recently updated.
- **Customer:** total / open / resolved, recently created tickets.

### Web frontend (React + Vite)
- A single-page app that signs in against the API and stores the JWT.
- Role-aware navigation, dashboards and actions for customers, agents and admins.
- Ticket list with search, filtering, sorting and pagination.
- Ticket detail with the comment thread, status-workflow actions and admin assignment.
- Admin user management (roles and account activation).
- The UI enforces the same rules as the API, so it only offers actions the
  backend will actually allow.

### Engineering
- Layered architecture (API → Service → Repository → Model).
- Pydantic v2 validation on every request and response.
- Alembic migrations (the schema is never created by ad-hoc code).
- Centralised, environment-driven configuration (no hardcoded secrets).
- A meaningful Pytest suite (65 tests) against an isolated test database.

---

## 6. Technology stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.12+ |
| Framework | FastAPI |
| Server | Uvicorn |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.x |
| Validation | Pydantic v2 + pydantic-settings |
| Auth | JWT (PyJWT) + bcrypt |
| Migrations | Alembic |
| Tests | Pytest + FastAPI TestClient (httpx) |
| Docs | Swagger / OpenAPI (built in) |
| Frontend | React 18 + Vite (react-router-dom, Axios) |

---

## 7. Architecture at a glance

```
Request ──► API layer        (routing, status codes, response models)
            │
            ▼
         Service layer       (business rules, authorisation, transactions)
            │
            ▼
         Repository layer    (SQLAlchemy queries only)
            │
            ▼
         Model layer         (ORM entities, relationships, constraints)
```

- **Core** holds config, hashing/JWT, and reusable dependencies
  (`get_current_user`, `require_roles`).
- The **service** layer owns the transaction boundary (`commit` / `rollback`);
  repositories only build queries. This keeps one request atomic across several
  repository calls.

---

## 8. Database at a glance

Three tables with full referential integrity:

- **users** — id, full name, unique email, hashed password, role, is_active, timestamps.
- **tickets** — title, description, category, priority, status,
  `customer_id` (FK, cascade), `assigned_agent_id` (FK, nullable, set-null),
  `resolved_at`, timestamps.
- **comments** — `ticket_id` (FK), `author_id` (FK), content, timestamps.

Relationships: a user has many created tickets and many assigned tickets; a
ticket has many comments; a comment has one author.

---

## 9. Security highlights

- Passwords are **bcrypt**-hashed and can never be read back.
- **JWT** tokens with expiry; protected routes require a valid token.
- **Role-based access control** via `require_roles(...)` dependencies.
- **IDOR protection**: a customer can only read their own tickets; an agent only
  their assigned tickets — enforced server-side for every read and write.
- **Field-level permissions**: customers cannot assign or change administrative
  fields; agents cannot edit tickets that are not theirs.
- **Workflow enforcement**: e.g. a customer can only reopen via the allowed
  path, and closed tickets are not arbitrarily reopened.
- Secrets live only in environment variables; `.env` is git-ignored.

---

## 10. Testing

**65 automated tests, all passing.** The suite runs against an isolated
`supportdesk_test` database (never touching development data) and covers:

- Registration (success, duplicate email, weak password, invalid email).
- Login (success, wrong password, unknown email).
- JWT authentication and `401` handling.
- Role-based access control and **IDOR** (customer isolation, agent scoping).
- Ticket CRUD, per-role field permissions, and the full status workflow
  (valid transitions plus rejected invalid ones).
- Assignment rules; comment creation and access permissions.
- Filtering, sorting, and pagination.
- Dashboard statistics derived from real data.

---

## 11. Run it (Windows PowerShell)

Backend:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_data
uvicorn app.main:app --reload
```

Open Swagger UI at <http://127.0.0.1:8000/docs>.

Frontend (in a second terminal, with the backend still running):

```powershell
cd frontend
npm install
npm run dev
```

Open the app at <http://localhost:5173> and sign in with any demo account below.

---

## 12. Demo accounts (from the seeder)

Password for every account: **`Passw0rd123`**

| Role | Email |
|------|-------|
| ADMIN | `admin@supportdesk.example.com` |
| AGENT | `agent1@supportdesk.example.com` |
| AGENT | `agent2@supportdesk.example.com` |
| CUSTOMER | `customer1@supportdesk.example.com` |
| CUSTOMER | `customer2@supportdesk.example.com` |

---

## 13. 60-second interview pitch

> "SupportDesk is a support ticket management REST API I built with FastAPI,
> PostgreSQL and SQLAlchemy 2. It has three roles — customer, agent and admin —
> and a full workflow: a customer raises a ticket, an admin assigns it to an
> agent, the agent works it through a defined status lifecycle and answers in a
> comment thread, and the admin sees everything on a dashboard.
>
> It's structured in layers — API, service, repository and model — so business
> rules live in services and database access stays in repositories. Security is
> server-side: bcrypt password hashing, JWT auth, and role-based access control.
> I also protected against IDOR, so a customer can't read another customer's
> tickets and an agent only sees what's assigned to them.
>
> The schema is managed with Alembic migrations, and there are 65 Pytest tests
> running against a separate test database that all pass. On top of the API
> there's a React frontend that consumes it with role-aware dashboards."

---

## 14. Likely interview questions & concise answers

**Q: Why FastAPI?**
Async-capable ASGI framework with automatic OpenAPI/Swagger docs and Pydantic
validation built in, which keeps request/response validation declarative.

**Q: Why is the code split into services and repositories?**
The service layer holds business rules and the transaction boundary; the
repository layer only talks to the database. This keeps route handlers thin,
makes rules unit-testable, and avoids duplicating queries.

**Q: Why synchronous SQLAlchemy and not async?**
FastAPI runs `def` endpoints in a threadpool, so a sync `Session` is safe. I
deliberately avoided mixing async endpoints with the blocking psycopg2 driver,
which is a common source of subtle bugs.

**Q: How do you prevent a customer from reading someone else's ticket?**
Every ticket read/write goes through an access check (`can_access`) that scopes
by role: admins see all, agents only their assigned tickets, customers only
their own. It's enforced on the server for every endpoint, not just the UI.

**Q: How is authorisation implemented?**
A `require_roles(...)` dependency factory declares the required roles right on
the route; it runs before the handler and returns `403` when the role is wrong.

**Q: How is the password stored?**
As a bcrypt hash. The plain password is never stored, and the hash field is
excluded from every response schema.

**Q: What handles the ticket status rules?**
A state machine in the ticket service maps each status to its allowed next
statuses, with a separate rule set for customers (they can only close a resolved
ticket). Invalid transitions return a `400`.

**Q: How is the schema created?**
Only through Alembic migrations, so the database is versioned and reproducible —
the app never calls `create_all` at runtime.

**Q: How do you keep tests isolated?**
They run against a dedicated `supportdesk_test` database that is created once per
session and wiped between tests, so tests never touch development data and never
interfere with each other.

**Q: You also built a frontend — how does it fit in?**
It's a React (Vite) single-page app that talks to the same REST API using the
JWT. It mirrors the backend's rules in the UI, but those rules are still
enforced on the server — the frontend decides what to *show*, never what is
*allowed*.

---

Copyright-free. Built for educational and portfolio use.

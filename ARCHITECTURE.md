# freelance-invoice-api — Architecture

## Overview

A REST API for freelancers to manage clients, track invoices, and collect payments via Stripe. Built with FastAPI, SQLAlchemy (sync), PostgreSQL, and JWT authentication.

---

## Folder Structure

```
freelance-invoice-api/
├── app/
│   ├── __init__.py               # Makes app/ a Python package
│   ├── config.py                 # Pydantic Settings (reads .env)
│   ├── database.py               # SQLAlchemy engine, session, Base, get_db()
│   ├── models.py                 # ORM models: User, Client, Invoice, InvoiceItem, Payment
│   ├── schemas.py                # Pydantic v2 request/response schemas
│   ├── main.py                   # FastAPI app, CORS, router mounting, startup hook
│   ├── middleware/
│   │   └── auth.py               # JWT decode, get_current_user dependency
│   ├── routers/
│   │   ├── auth.py               # POST /auth/register, POST /auth/login, GET /auth/me
│   │   ├── clients.py            # CRUD /clients
│   │   ├── invoices.py           # CRUD /invoices + POST /invoices/{id}/send
│   │   └── payments.py           # GET /payments, GET /payments/{id}, POST /payments/webhook
│   └── services/
│       ├── auth_service.py       # Password hashing, JWT creation, user lookup
│       ├── client_service.py     # Client DB operations with ownership checks
│       ├── invoice_service.py    # Invoice + line item logic, Stripe Checkout
│       └── payment_service.py    # Stripe webhook verification, payment recording
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── ARCHITECTURE.md
```

---

## Layer Responsibilities

| Layer | File(s) | Responsibility |
|---|---|---|
| Config | `app/config.py` | Load env vars via `pydantic-settings`. Single `settings` instance imported everywhere. |
| Database | `app/database.py` | Create `engine`, `SessionLocal`, `Base`. Expose `get_db()` FastAPI dependency. |
| Models | `app/models.py` | SQLAlchemy ORM table definitions (Column style). All IDs are `String` UUID. Relationships declared on both sides. |
| Schemas | `app/schemas.py` | Pydantic v2 request/response models. All `*Response` schemas use `ConfigDict(from_attributes=True)`. `UserCreate` has `password`, never `password_hash`. |
| Middleware | `app/middleware/auth.py` | `get_current_user` dependency: extracts Bearer token, decodes JWT, returns `User` model. |
| Routers | `app/routers/*.py` | Thin HTTP layer. Parse request, call service, return response schema. One router per resource. |
| Services | `app/services/*.py` | All business logic and DB queries. Receive `db: Session` argument. Return ORM objects or raise `HTTPException`. |
| Entry Point | `app/main.py` | Create `FastAPI()`, add `CORSMiddleware`, include all routers, call `Base.metadata.create_all(bind=engine)` in startup event. |

---

## JWT Auth Flow

1. **Register**: `POST /auth/register` — `auth_service.create_user()` hashes password with `passlib[bcrypt]`, saves `User` to DB.
2. **Login**: `POST /auth/login` — `auth_service.authenticate_user()` verifies password hash. On success, `create_access_token()` returns a signed JWT with `sub=user_id`.
3. **Protected routes**: Include `current_user: User = Depends(get_current_user)` in route signature. `get_current_user` in `app/middleware/auth.py` uses `OAuth2PasswordBearer` to extract the `Authorization: Bearer <token>` header, decodes it with `python-jose`, queries DB for the user.
4. **Token payload**: `{"sub": user_id, "exp": utcnow + ACCESS_TOKEN_EXPIRE_MINUTES}`.

---

## Stripe Integration

- **Send invoice** (`POST /invoices/{id}/send`): calls `invoice_service.create_stripe_checkout_session()`, which creates a Stripe Checkout Session and returns the `payment_url`. Invoice status set to `"sent"`.
- **Webhook** (`POST /payments/webhook`): `payment_service.handle_stripe_webhook()` verifies the `Stripe-Signature` header using `STRIPE_WEBHOOK_SECRET`. On `checkout.session.completed` event, creates a `Payment` record and marks the invoice `"paid"`.

---

## Running the Project

### With Docker Compose (recommended)

```bash
cp .env.example .env
# Edit .env with your SECRET_KEY and Stripe keys
docker compose up --build
```

API available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

### Locally

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env — set DATABASE_URL to a local Postgres instance
uvicorn app.main:app --reload
```

---

## Important Notes for app/main.py

`app/main.py` **must** include a startup event that creates all tables:

```python
from app.database import engine, Base

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
```

It must also mount all four routers with their prefixes and configure `CORSMiddleware`.

---

FACTORY_CONFIG
type: api
install_cmd: pip install -r requirements.txt
build_check: python3 -m compileall -q app && DATABASE_URL=sqlite:///./test.db SECRET_KEY=dummy python3 -c "import sys; sys.path.insert(0,'.'); from app.main import app"
core_dirs: app/models,app/schemas,app/database,app/config
interface_dirs: app/routers,app/services,app/middleware
deployable: false
deploy_target: manual
END_FACTORY_CONFIG

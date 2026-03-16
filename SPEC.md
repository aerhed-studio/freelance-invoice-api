# freelance-invoice-api

A REST API for freelancers to manage clients, track invoices, and collect payments via Stripe.

**Stack:** fastapi, sqlalchemy, psycopg2-binary, python-jose, passlib, stripe
**Features:** jwt_auth, cors, stripe_webhooks

## Entities
- **User**: id, email, password_hash, created_at
- **Client**: id, user_id, name, email, company, created_at
- **Invoice**: id, user_id, client_id, status, due_date, created_at
- **InvoiceItem**: id, invoice_id, description, quantity, unit_price
- **Payment**: id, invoice_id, user_id, stripe_session_id, amount, paid_at

## Endpoints
- `POST /auth/register` — Register a new freelancer account
- `POST /auth/login` — Authenticate and return a JWT access token
- `GET /auth/me` 🔒 — Return the currently authenticated user's profile
- `GET /clients` 🔒 — List all clients belonging to the authenticated user
- `POST /clients` 🔒 — Create a new client for the authenticated user
- `GET /clients/{id}` 🔒 — Get a single client by ID owned by the authenticated user
- `PUT /clients/{id}` 🔒 — Update a client's details
- `DELETE /clients/{id}` 🔒 — Delete a client by ID
- `GET /invoices` 🔒 — List all invoices for the authenticated user with optional status filter
- `POST /invoices` 🔒 — Create a new invoice with line items for a client
- `GET /invoices/{id}` 🔒 — Get a single invoice with its line items and payment status
- `PUT /invoices/{id}` 🔒 — Update invoice details or line items
- `DELETE /invoices/{id}` 🔒 — Delete a draft invoice by ID
- `POST /invoices/{id}/send` 🔒 — Mark invoice as sent and generate a Stripe payment link
- `GET /payments` 🔒 — List all payments received by the authenticated user
- `GET /payments/{id}` 🔒 — Get details of a single payment record
- `POST /payments/webhook` — Stripe webhook handler to record successful payments and update invoice status

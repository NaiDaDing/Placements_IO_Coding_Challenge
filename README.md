# Placements.io Coding Challenge

A full-stack billing management application for campaigns, line items, invoices, and
invoice adjustments. The React frontend is backed by a Django REST API and PostgreSQL.

## Hosted demo

- Application: <https://placements-io-billing-demo.vercel.app>
- API: <https://placements-io-billing-api.vercel.app/api/>

The demo uses Vercel for the React application and Django API, with a Neon PostgreSQL
database in the Singapore region. It contains the complete sample data set. Adjustment
changes are persisted and appear in the invoice line's change history, so the hosted
environment is intentionally shared demo state.

## Implemented features

- Campaign, line item, and invoice list/detail views with search, filters, ordering,
  pagination, and clear financial totals
- Inline invoice-line adjustment editing with API validation and immediate total refresh
- Campaign and invoice-line delivery variance indicators
- Idempotent import of the complete 10,000-row sample data set
- Responsive, keyboard-accessible UI with reduced-motion support
- Docker Compose setup for the React frontend, Django API, and PostgreSQL
- Transactional field-level change history, selected from Bucket 2 of the challenge

### Frontend design approach

The frontend uses a restrained, Apple-inspired visual system: platform-native
typography, clear monetary hierarchy, lightly translucent structural surfaces,
immediate press feedback, and minimal motion. The implementation was developed with
reference to Emil Kowalski's
[apple-design skill](https://github.com/emilkowalski/skills/blob/main/skills/apple-design/SKILL.md),
which translates principles from Apple's interface-design talks to the web. It is an
independent design reference, not an Apple framework or endorsement.

The product intentionally avoids decorative gesture effects because this is a dense
finance workflow. It retains the principles that improve clarity and control, including
nearby controls, predictable spatial relationships, system typography, and explicit
feedback. It also supports `prefers-reduced-motion`, `prefers-reduced-transparency`,
and `prefers-contrast` so the material treatment degrades safely for accessibility.

Change history was selected because billing adjustments are financial decisions: a
reviewer should be able to see what changed and when without leaving the invoice. The
backend implementation is generic enough to track selected fields on every current
billing model, while the UI loads an invoice line's history only when requested.

### Change-history design decisions

`ChangeLog` records the Django content type, object ID, timestamp, and a JSON change
set. A single model save produces one event even when several fields change:

```json
{
  "adjustment": {
    "old": "-25.50",
    "new": "75.25"
  }
}
```

The `(object_id, content_type, created_at)` index supports the primary access pattern:
fetching one object's newest history first. `object_id` is the higher-cardinality
leading column, while `content_type` disambiguates IDs shared by different models.
Results use `-created_at, -id` so ordering remains deterministic when events share a
timestamp. Decimal values are stored as strings to preserve their exact financial
representation.

Business changes and their audit records are written in the same database transaction.
This intentionally prioritizes audit completeness over availability: if the audit
insert fails, the financial change is rolled back as well. Updates perform one extra
read and row lock to obtain a reliable previous value. That small cost is acceptable
because the only interactive write path is an individual adjustment.

New objects and no-op saves do not create history. As a result, the initial seed does
not generate 10,000 audit records, while a later seed synchronization that changes an
existing tracked value is recorded. Tracking is implemented in `save()`, so
`QuerySet.update()` and `bulk_update()` intentionally bypass it and must not be used
for audited write paths.

Authentication is outside this challenge's scope, so history does not yet include an
actor. With authentication, the natural extension is a nullable user foreign key (and
possibly a service actor for imports) populated by the application service layer.

## Quick start with Docker

### Requirements

- Docker Desktop with Docker Compose
- Ports `3000`, `8000`, and `5432` available locally

### 1. Build and start the application

Run this from the repository root, where `compose.yaml` is located:

```bash
docker compose up -d --build
```

This command builds and starts the complete application. It starts PostgreSQL, waits
for it to become healthy, applies Django migrations, imports all 10,000 sample rows,
starts the API, and serves the production frontend through Nginx. The first build and
seed import may take a little longer.

Follow the startup progress with:

```bash
docker compose logs -f backend frontend
```

Check container readiness with:

```bash
docker compose ps
```

When all three services are running and healthy, open the billing UI:

- Application: <http://localhost:3000>
- API: <http://localhost:8000/api/>

The frontend proxies `/api` requests to Django inside the Compose network, so no
frontend environment setup or CORS configuration is required.

Stop everything with `docker compose down`. PostgreSQL data is preserved in a named
volume, so adjustments remain available the next time the application starts.

No `.env` file is needed — `compose.yaml` ships working defaults. If a port is taken
or you want to change seed behavior, `cp .env.example .env` and edit it.

### 2. Explore the application

The UI provides searchable and paginated list/detail views for campaigns, line items,
and invoices. Open an invoice to edit its line adjustments inline and review booked,
actual, adjustment, final, and variance amounts.

To inspect the API directly, open these URLs in a browser:

- Campaigns: <http://localhost:8000/api/campaigns/>
- Line items: <http://localhost:8000/api/line-items/>
- Invoices: <http://localhost:8000/api/invoices/>

List endpoints are paginated. They also support search and ordering, for example:

```text
http://localhost:8000/api/campaigns/?search=media&ordering=name
http://localhost:8000/api/line-items/?campaign=1&ordering=-booked_amount
http://localhost:8000/api/invoices/?campaign=1
```

Detail endpoints use the object ID:

```text
http://localhost:8000/api/campaigns/1/
http://localhost:8000/api/line-items/1/
http://localhost:8000/api/invoices/1/
```

Only an invoice line's adjustment is editable. Example request:

```bash
curl --request PATCH \
  --url http://localhost:8000/api/invoice-lines/1/adjustment/ \
  --header 'Content-Type: application/json' \
  --data '{"adjustment":"125.50"}'
```

Replace `1` with an invoice-line ID returned inside an invoice detail response.

Retrieve that invoice line's paginated change history with:

```text
http://localhost:8000/api/invoice-lines/1/change-history/
```

The same history is available from the `History` action beside each invoice line in
the UI and is fetched only when the section is opened.

## Run checks and tests

Run the complete Django test suite inside the backend container:

```bash
docker compose exec backend python manage.py test
```

Run Django's system check and Ruff:

```bash
docker compose exec backend python manage.py check
docker compose exec backend python -m ruff check .
```

Run frontend linting, unit tests, and a production build in Docker:

```bash
docker compose run --rm --build frontend-test
```

The production build is created while the test image is built; linting and Vitest run
immediately afterward.

To run the frontend checks directly on the host instead:

```bash
cd frontend
npm ci
npm run lint
npm test
npm run build
```

## Run Django directly on the host

Docker can be used for PostgreSQL only if preferred:

```bash
docker compose up -d db
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

When Django runs on the host, `POSTGRES_HOST` should remain `localhost`. Inside
Compose, the backend service automatically uses `db` as the database host.

For frontend development with Vite and hot reload, keep PostgreSQL and Django running,
then use a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` requests to the backend at
<http://localhost:8000>.

## Production deployment

The monorepo is deployed as two Vercel projects so each service keeps its own build
root and deployment lifecycle:

- `backend/`: Vercel Django project using Python 3.12 and `requirements.txt`, with
  the Function region set to Singapore (`sin1`) to colocate compute with Neon
- `frontend/`: Vercel Vite project using `frontend/vercel.json` for SPA deep-link
  fallback
- Neon: managed PostgreSQL 16; migrations and the initial seed are run once rather
  than on every serverless cold start

The backend production environment uses `DATABASE_URL`, `DJANGO_SECRET_KEY`,
`DJANGO_DEBUG=false`, and `CORS_ALLOWED_ORIGINS`. The frontend uses
`VITE_API_BASE_URL` to point at the public API. Database and secret-key values are
stored as sensitive Vercel environment variables and are never committed to the
repository. Local Docker Compose continues to use the component-based PostgreSQL
variables and does not require any cloud credentials.

For Git-based deployment, import this repository twice in Vercel and select `backend`
and `frontend` as the respective Root Directory values. After schema changes, run
migrations against Neon before promoting the corresponding API deployment. Seed data
should be imported only when initializing an empty hosted database.

## Seeding

The backend container imports `data/placements_teaser_data.json` (all 10,000 rows)
automatically on startup; set `AUTO_SEED_DATA=false` in `.env` to skip it. The
import is idempotent: rerunning it creates no duplicates, source values are
synchronized, and existing invoice adjustments are preserved so a re-seed never
erases a finance user's edits.

Money values are parsed as decimals and rounded to two decimal places using
`ROUND_HALF_UP` before they are saved.

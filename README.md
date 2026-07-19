# Placements.io Coding Challenge

A full-stack billing management application for campaigns, line items, invoices, and
invoice adjustments. The React frontend is backed by a Django REST API and PostgreSQL.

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

### 2. Explore the application

The UI provides searchable and paginated list/detail views for campaigns, line items,
and invoices. Open an invoice to edit its line adjustments inline and review booked,
actual, adjustment, final, and variance amounts.

To inspect the API directly, open these URLs:

Open these URLs in a browser:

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

### Optional configuration

No `.env` file is required for local development. `compose.yaml` includes working
defaults so the application can be started immediately after cloning the repository.

To change settings such as the published ports or automatic seed behavior, copy the
example file and edit the resulting `.env` file:

```bash
cp .env.example .env
```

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

## Seeding

The backend container imports `data/placements_teaser_data.json` (all 10,000 rows)
automatically on startup; set `AUTO_SEED_DATA=false` in `.env` to skip it. The
import is idempotent: rerunning it creates no duplicates, source values are
synchronized, and existing invoice adjustments are preserved so a re-seed never
erases a finance user's edits.

Money values are parsed as decimals and rounded to two decimal places using
`ROUND_HALF_UP` before they are saved.

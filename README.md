# Placements.io Coding Challenge

A Django REST API backed by PostgreSQL for managing campaigns, line items, invoices,
and invoice adjustments.

## Quick start with Docker

### Requirements

- Docker Desktop with Docker Compose
- Ports `5432` and `8000` available locally

### 1. Build and start the application

Run this from the repository root, where `compose.yaml` is located:

```bash
docker compose up -d --build
```

This command starts PostgreSQL, waits for it to become healthy, applies Django
migrations, imports all 10,000 sample rows, and starts the Django development server.
The first build and seed import may take a little longer.

Follow the backend startup progress with:

```bash
docker compose logs -f backend
```

The application is ready when the log contains:

```text
Imported 10,000 rows.
Starting development server at http://0.0.0.0:8000/
```

Stop everything with `docker compose down` (PostgreSQL data is preserved).

### 2. Try the API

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

## Seeding

The backend container imports `data/placements_teaser_data.json` (all 10,000 rows)
automatically on startup; set `AUTO_SEED_DATA=false` in `.env` to skip it. The
import is idempotent: rerunning it creates no duplicates, source values are
synchronized, and existing invoice adjustments are preserved so a re-seed never
erases a finance user's edits.

Money values are parsed as decimals and rounded to two decimal places using
`ROUND_HALF_UP` before they are saved.

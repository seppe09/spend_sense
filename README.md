# Spend Sense

An AI-powered personal finance and expense tracking web app built with **Django 5**, **Celery**, **Redis**, **PostgreSQL**, **HTMX**, and **Pydantic**.

Spend Sense extracts line items from uploaded receipt images using a multimodal vision LLM, deduplicates and auto-categorizes imported bank CSV statements, and lets users ask natural-language budget questions through a safe, read-only tool-calling assistant — with strict per-user data isolation throughout.

## Architecture

```mermaid
flowchart LR
    User["Browser (HTMX 2.0)"] --> Django["Django 5 Web App"]
    Django --> PG["PostgreSQL 17"]
    Django --> Media["Local Media Storage (FileSystemStorage)"]
    Django -- "transaction.on_commit()" --> Redis["Redis 7 Broker"]
    Redis --> Celery["Celery Worker"]
    Celery --> Media
    Celery --> LLM["OpenAI-Compatible LLM API"]
    Celery -- "atomic writes" --> PG
    Django -- "read-only ORM tools" --> LLM
```

## Key Features

- **Multimodal Receipt OCR Pipeline**: Upload a receipt image (`PENDING`), extract structured merchant metadata and line items via Pydantic-validated strict JSON outputs (`ReceiptExtractionSchema`), and save atomically in Celery without leaving partial transactions on failure. Re-processing preserves manually verified items.
- **Human-in-the-Loop Verification UI**: Side-by-side receipt review with live HTMX status polling (including out-of-band header updates), inline edit/delete with 4xx validation swapping, and one-click **Verify All**.
- **Bank CSV Importer & Batch Categorization**: Parses `date, description, amount` CSVs across currencies (`$`, `€`, `£`, `₹`) and accounting-style negatives (`($45.00)`), with an optional expense-normalization toggle that skips positive deposit/income rows. Uses deterministic SHA-256 `import_hash` (unique per user) to skip duplicates on re-upload, then queues uncategorized rows in batches for LLM categorization strictly against the user's existing categories.
- **Safe Tool-Calling Budget Assistant**: Instead of raw Text-to-SQL, the LLM calls allowlisted read-only Django ORM aggregation tools (`get_spending_by_category`, `get_monthly_trend`, `get_largest_expenses`, `get_budget_status`) powered by `Sum`, `TruncMonth`, and `annotate`. `user` is injected server-side and never exposed in tool schemas.
- **Complete Self-Service Flows**: Account sign-up (`/accounts/signup/`), paginated receipts (`/`), filterable & searchable transactions (`/transactions/`), inline HTMX categories & monthly budgets CRUD (`/categories/`), CSV import (`/imports/csv/`), and budget assistant (`/assistant/`).

## Tech Stack

- **Backend**: Django 5.2, Python 3.13+, Pydantic v2, `django-environ`
- **Async & Data**: Celery 5, Redis 7, PostgreSQL 17 (`psycopg[binary]`)
- **Frontend**: Django Templates + HTMX 2.0
- **LLM Integration**: Zero-extra-dependency OpenAI-compatible HTTP client (`apps/finance/llm.py`) supporting structured JSON outputs, multimodal vision, and tool calling

## Run Everything with Docker

Build and start PostgreSQL, Redis, the Django web app (auto-migrating on startup), and the Celery worker together:

```bash
cp .env.example .env
# Update LLM_API_KEY (and LLM_MODEL / LLM_BASE_URL if needed)
docker compose up --build -d
```

Open `http://127.0.0.1:8000/accounts/signup/` once the containers are healthy.

Useful commands:

```bash
docker compose logs -f web worker   # Follow app and Celery logs
docker compose down                 # Stop containers (keeps volumes)
docker compose down -v              # Stop containers and remove volumes
```

## Local Setup

1. **Copy environment variables**
   ```bash
   cp .env.example .env
   ```
   Update `LLM_API_KEY` (and `LLM_MODEL` / `LLM_BASE_URL` if using a different OpenAI-compatible provider).

2. **Start PostgreSQL and Redis**
   ```bash
   docker compose up -d
   ```

3. **Install dependencies** (using [`uv`](https://docs.astral.sh/uv/))
   ```bash
   uv sync
   ```
   *(Or with pip: `pip install -r requirements.txt`)*

4. **Apply database migrations**
   ```bash
   uv run python manage.py migrate
   ```

5. **Run Django and the Celery worker** (in separate terminals)
   ```bash
   # Terminal 1: Django dev server
   uv run python manage.py runserver

   # Terminal 2: Celery worker
   uv run celery -A config worker -l info
   ```

6. Open `http://127.0.0.1:8000/accounts/signup/` to create an account and start tracking expenses.

## Running Tests

Run Django system checks and the test suite (using an isolated SQLite in-memory database if PostgreSQL isn't running):

```bash
DATABASE_URL=sqlite:///:memory: DJANGO_DEBUG=True uv run python manage.py check
DATABASE_URL=sqlite:///:memory: DJANGO_DEBUG=True uv run python manage.py test apps.finance --verbosity=2
```

If PostgreSQL is running via `docker compose up -d`:

```bash
uv run python manage.py test
```

## CI Pipeline

GitHub Actions (`.github/workflows/ci.yml`) runs on pushes and pull requests to `production` and `main` (and via `workflow_dispatch`):

- **`test` job**: Spins up health-checked `postgres:17-alpine` and `redis:7-alpine` services, installs locked dependencies with `uv`, verifies bytecode compilation (`python -m compileall`), checks for missing migrations (`makemigrations --check --dry-run`), runs `manage.py check`, runs deployment security checks (`manage.py check --deploy --fail-level WARNING`), and executes the full test suite (`manage.py test --verbosity=2 --buffer`).
- **`docker` job**: Validates `compose.yml` (`docker compose config --quiet`), builds the container image (`docker build -t spend-sense:ci .`), verifies the container runs as a non-root user, and runs `manage.py check --deploy --fail-level WARNING` inside the container.

## Security Notes

- In production (`DJANGO_DEBUG=False`), Django raises `ImproperlyConfigured` on startup if `DJANGO_SECRET_KEY` is still set to the insecure default.
- Every view, form queryset, CSV import hash, and agent tool strictly scopes data to the authenticated `user`.
- LLM tool schemas never include `user` or `user_id`; any spoofed user parameters are stripped server-side before invoking ORM functions.

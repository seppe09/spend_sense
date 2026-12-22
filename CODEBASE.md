# Spend Sense — Full Codebase Export

Total files included: **63** (excluded: `.env`, `.venv/`, `.git/`, `uv.lock`, `CODEBASE.md`).

## File Tree

```text
.dockerignore
.env.example
.github/workflows/ci.yml
.gitignore
Dockerfile
PROMPTS.md
README.md
apps/__init__.py
apps/finance/__init__.py
apps/finance/admin.py
apps/finance/agent_tools.py
apps/finance/apps.py
apps/finance/assistant.py
apps/finance/csv_import.py
apps/finance/forms.py
apps/finance/llm.py
apps/finance/migrations/0001_initial.py
apps/finance/migrations/0002_transaction_import_hash_and_more.py
apps/finance/migrations/0003_category_unique_user_category_name_ci.py
apps/finance/migrations/__init__.py
apps/finance/models.py
apps/finance/schemas.py
apps/finance/tasks.py
apps/finance/templates/finance/budget_assistant.html
apps/finance/templates/finance/category_list.html
apps/finance/templates/finance/csv_import.html
apps/finance/templates/finance/partials/category_edit_row.html
apps/finance/templates/finance/partials/category_row.html
apps/finance/templates/finance/partials/category_table.html
apps/finance/templates/finance/partials/chat_exchange.html
apps/finance/templates/finance/partials/receipt_review_panel.html
apps/finance/templates/finance/partials/transaction_edit_row.html
apps/finance/templates/finance/partials/transaction_row.html
apps/finance/templates/finance/partials/transaction_table.html
apps/finance/templates/finance/receipt_detail.html
apps/finance/templates/finance/receipt_list.html
apps/finance/templates/finance/receipt_upload.html
apps/finance/templates/finance/transaction_list.html
apps/finance/test_security.py
apps/finance/tests.py
apps/finance/urls.py
apps/finance/views.py
apps/users/__init__.py
apps/users/admin.py
apps/users/apps.py
apps/users/forms.py
apps/users/migrations/0001_initial.py
apps/users/migrations/__init__.py
apps/users/models.py
apps/users/views.py
compose.yml
config/__init__.py
config/asgi.py
config/celery.py
config/settings.py
config/urls.py
config/wsgi.py
manage.py
pyproject.toml
requirements.txt
templates/base.html
templates/registration/login.html
templates/registration/signup.html
```

## `.dockerignore`

```gitignore
.git
.gitignore
.venv
venv
__pycache__
*.py[cod]
.pytest_cache
.ruff_cache
.mypy_cache
.env
.env.*
media
staticfiles
*.sqlite3
CODEBASE*.md
```

## `.env.example`

```dotenv
# Django
# Generate a strong key for production: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
DJANGO_SECRET_KEY=django-insecure-dev-only-change-me-in-production
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL (Docker Compose + Django)
POSTGRES_DB=spend_sense
POSTGRES_USER=spend_sense
POSTGRES_PASSWORD=spend_sense
POSTGRES_PORT=5432
DATABASE_URL=postgres://spend_sense:spend_sense@localhost:5432/spend_sense

# Redis & Celery
REDIS_PORT=6379
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# Media uploads
MEDIA_ROOT=media
MEDIA_URL=/media/

# LLM configuration (OpenAI-compatible Chat Completions endpoint)
LLM_API_KEY=your-api-key-here
LLM_MODEL=gpt-4o-mini
LLM_BASE_URL=https://api.openai.com/v1
LLM_TIMEOUT_SECONDS=60
```

## `.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    name: Test
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:17-alpine
        env:
          POSTGRES_DB: spend_sense
          POSTGRES_USER: spend_sense
          POSTGRES_PASSWORD: spend_sense
        ports:
          - 5432:5432
        options: >-
          --health-cmd "pg_isready -U spend_sense -d spend_sense"
          --health-interval 5s
          --health-timeout 5s
          --health-retries 5

      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 5s
          --health-timeout 5s
          --health-retries 5

    env:
      DJANGO_DEBUG: "True"
      DJANGO_ALLOWED_HOSTS: "localhost,127.0.0.1,testserver"
      DATABASE_URL: postgres://spend_sense:spend_sense@127.0.0.1:5432/spend_sense
      REDIS_URL: redis://127.0.0.1:6379/0
      CELERY_BROKER_URL: redis://127.0.0.1:6379/0
      CELERY_RESULT_BACKEND: redis://127.0.0.1:6379/1

    steps:
      - name: Check out repository
        uses: actions/checkout@v7

      - name: Set up uv and Python 3.13
        uses: astral-sh/setup-uv@v10
        with:
          python-version: "3.13"
          enable-cache: true

      - name: Install dependencies
        run: uv sync --locked

      - name: Check for missing migrations
        run: uv run python manage.py makemigrations --check --dry-run

      - name: Run Django system checks
        run: uv run python manage.py check

      - name: Run test suite
        run: uv run python manage.py test --buffer

  docker:
    name: Docker Build
    runs-on: ubuntu-latest

    steps:
      - name: Check out repository
        uses: actions/checkout@v7

      - name: Validate Docker Compose config
        run: docker compose config --quiet

      - name: Build Docker image
        run: docker build -t spend-sense:ci .
```

## `.gitignore`

```gitignore
# Environment & secrets
.env
.env.*
!.env.example
*.pem
*.key

# Python & virtual environments
__pycache__/
*.py[cod]
*$py.class
*.so
.venv/
venv/
env/
.python-version
build/
dist/
*.egg-info/
.eggs/

# Django
db.sqlite3
db.sqlite3-journal
db.sqlite3-wal
db.sqlite3-shm
media/
staticfiles/
local_settings.py
*.log
*.pot

# Celery & Redis
celerybeat-schedule
celerybeat-schedule.*
celerybeat.pid
dump.rdb

# Docker local overrides
compose.override.yml
compose.override.yaml
docker-compose.override.yml
docker-compose.override.yaml

# Testing, coverage & linters
.pytest_cache/
.ruff_cache/
.mypy_cache/
.tox/
.coverage
.coverage.*
htmlcov/
coverage.xml

# IDEs & editors
.vscode/
.idea/
*.swp
*.swo
*~

# OS artifacts
.DS_Store
Thumbs.db
desktop.ini
```

## `Dockerfile`

```dockerfile
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# 1. Install dependencies first for layer caching
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

# 2. Copy the rest of the application
COPY . .

EXPOSE 8000
```

## `PROMPTS.md`

```markdown
# Spend Sense — Prompt Log & Status Tracker

> This file tracks all prompts executed for `spend_sense`, keeping original requirements intact alongside completion status so future sessions know what is already implemented.

| #   | Title                                                            | Milestone / Scope    | Status     |
| --- | ---------------------------------------------------------------- | -------------------- | ---------- |
| 1   | Project Scaffolding, Docker & Custom User                        | Milestone 1A         | `[x] Done` |
| 2   | Finance Database Models & Admin                                  | Milestone 1B         | `[x] Done` |
| 3   | Celery & Multimodal Receipt Extraction Pipeline                  | Milestone 2          | `[x] Done` |
| 4   | Upload & Human-in-the-Loop Verification UI                       | Milestone 3          | `[x] Done` |
| 5   | Bank CSV Importer & Batch Categorization                         | Milestone 4          | `[x] Done` |
| 6   | Safe Tool-Calling Budget Chat Assistant                          | Milestone 5          | `[x] Done` |
| 7   | Backend Reliability, Storage & CSV Fixes                         | Hardening            | `[x] Done` |
| 8   | HTMX 2.0 Validation Swaps, Live Header Sync & Pagination         | UI Fixes             | `[x] Done` |
| 9   | Complete Missing User Flows (Transactions, Categories & Sign-Up) | Feature Completeness | `[x] Done` |
| 10  | Security Guard, `.env.example` & Portfolio `README.md`           | Release Readiness    | `[x] Done` |
| 11  | Final Edge-Case Fixes (Strict Schema, Date Filters & Category Uniqueness) | Bug Fixes | `[x] Done` |
| 12  | Handle Missing or Placeholder Receipt Dates Gracefully           | Bug Fixes            | `[x] Done` |
| 13  | Containerize Full Stack with Docker & Docker Compose             | Deployment / DevOps  | `[x] Done` |
| 14  | Capture Taxes, Tips & Discounts in Receipt Extraction            | Extraction Accuracy  | `[x] Done` |
| 15  | Add GitHub Actions CI Pipeline                                   | CI / DevOps          | `[x] Done` |

---

## Core Build (Prompts 1–6)

### [x] Prompt 1: Project Scaffolding, Docker & Custom User (Milestone 1A)

Set up a Django 5 project named spend_sense using a clean modular folder structure (config/ for settings/urls and apps/users, apps/finance for domain apps). Include:

- `docker-compose.yml` (repo uses `compose.yml`) running `postgres:17-alpine` and `redis:7-alpine` with persistent volumes.
- `requirements.txt` with `Django`, `psycopg[binary]`, `celery`, `redis`, `Pillow`, `pydantic`, and `django-environ`.
- `.env.example` and `config/settings.py` configured with `django-environ` for PostgreSQL, Redis/Celery broker URLs, and `MEDIA_ROOT` / `MEDIA_URL` for receipt image uploads.
- A custom `User` model in `apps/users/models.py` extending `AbstractUser` with a unique `email` field and `default_currency` (default `"USD"`), registered as `AUTH_USER_MODEL = "users.User"`, plus Django Admin registration.

### [x] Prompt 2: Finance Database Models & Admin (Milestone 1B)

Inside `apps/finance/models.py` for my Django project `spend_sense`, create three models with strict user ownership (`ForeignKey` to `settings.AUTH_USER_MODEL` with `on_delete=models.CASCADE`):

- `Category`: `user`, `name`, `monthly_budget` (nullable `DecimalField`), with `unique_together = ("user", "name")`.
- `Receipt`: UUID primary key, `user`, `image` (`ImageField` uploading to `receipts/%Y/%m/`), `merchant_name`, `transaction_date`, `total_amount`, `currency`, `status` choices (`PENDING`, `PROCESSED`, `FAILED`), `raw_ai_payload` (`JSONField`), and `created_at`.
- `Transaction`: `user`, nullable `receipt` (`ForeignKey`), nullable `category` (`ForeignKey` with `SET_NULL`), `description`, `amount` (`DecimalField`), `transaction_date`, `is_verified` (`BooleanField`, default `False`), `created_at`, plus composite database indexes on `(user, transaction_date)` and `(user, category)`.
- Also register all three models in `apps/finance/admin.py` with useful `list_display`, `list_filter`, and `search_fields`.

### [x] Prompt 3: Celery & Multimodal Receipt Extraction Pipeline (Milestone 2)

Configure Celery with Redis in `config/celery.py` and `config/__init__.py` for `spend_sense`. Then build the asynchronous receipt extraction pipeline:

- Define Pydantic schemas (`ReceiptExtractionSchema` and `ExtractedItem`) in `apps/finance/schemas.py` for merchant name, ISO date, total amount, currency, and line items with suggested categories.
- Write a Celery task `process_receipt_image(receipt_id)` in `apps/finance/tasks.py` that loads the `Receipt`, sends the image to a multimodal vision LLM using structured outputs matching `ReceiptExtractionSchema`, and uses `django.db.transaction.atomic()` to save the extracted merchant/total, match or create user `Category` records, and bulk-create `Transaction` line items (`is_verified=False`).
- Handle exceptions cleanly by setting `Receipt.status = "FAILED"` and logging errors without leaving partial transactions.

### [x] Prompt 4: Upload & Human-in-the-Loop Verification UI (Milestone 3)

Build the core Django views, URLs, and clean templates (using HTMX for inline updates) in `apps/finance/` so authenticated users can:

- Upload a receipt image, which saves the `Receipt` with `PENDING` status and triggers `process_receipt_image.delay(receipt.id)`.
- View a receipt detail/review page showing the uploaded receipt image side-by-side with the AI-extracted `Transaction` line items.
- Edit an item's description, amount, or category, delete false-positive items, and click "Verify All" to mark transactions `is_verified = True`.
- Ensure every queryset strictly filters by `request.user` so users can never view or edit another user's receipts or transactions.

### [x] Prompt 5: Bank CSV Importer & Batch Categorization (Milestone 4)

Add a bank statement CSV upload feature to `apps/finance/` for `spend_sense`:

- Parse uploaded CSV files (`date`, `description`, `amount`) and generate a deterministic SHA-256 hash (`user_id + date + amount + description`) stored on `Transaction` (`import_hash`, unique per user) to skip duplicate rows on re-upload.
- Pass uncategorized imported rows in batches to a Celery task that uses an LLM with structured outputs to assign each transaction to the user's existing `Category` names (or `"Uncategorized"`).
- Show an import summary (rows imported, duplicates skipped, rows queued for categorization).

### [x] Prompt 6: Safe Tool-Calling Budget Chat Assistant (Milestone 5)

Build a natural-language budget assistant in `apps/finance/` for `spend_sense` using a tool-calling LLM agent instead of raw Text-to-SQL:

- Create `apps/finance/agent_tools.py` with read-only Django ORM aggregation functions (`get_spending_by_category`, `get_monthly_trend`, `get_largest_expenses`, `get_budget_status`) using `Sum`, `TruncMonth`, and `annotate`. Every function must take `user` as a server-injected argument (never exposed in the LLM tool schema) so data isolation is guaranteed.
- Build a chat endpoint and HTMX UI where a user asks questions like "How much did I spend on dining last month compared to my budget?", the LLM invokes the ORM tools, and returns an accurate answer grounded in the aggregated database results.

---

## Fixes, Hardening & Structural Prompts (Prompts 7–10)

### [x] Prompt 7: Backend Reliability, Storage & CSV Fixes

Fix the following backend edge cases in `spend_sense` and update `apps/finance/tests.py` to cover them:

- **Storage-agnostic image reading** (`apps/finance/llm.py`, `apps/finance/tasks.py`): Update `encode_image_as_data_uri` to accept raw bytes + filename (or a Django `FieldFile`) and read via `receipt.image.open("rb")` instead of `Path(receipt.image.path)` so it works with S3/MinIO as well as local storage.
- **Celery commit safety** (`apps/finance/views.py`): Wrap `process_receipt_image.delay(...)` in `receipt_upload` and `categorize_transactions_batch.delay(...)` in `csv_import` with `django.db.transaction.on_commit(...)` so workers never query uncommitted rows.
- **Strict structured outputs** (`apps/finance/llm.py`): Add `"strict": True` inside `payload["response_format"]["json_schema"]` in `call_chat_completions`.
- **Preserve verified items on retry** (`apps/finance/tasks.py`): In `process_receipt_image`, change the cleanup query to `Transaction.objects.filter(receipt=receipt, user=receipt.user, is_verified=False).delete()` so manually verified items aren't wiped if a receipt is re-processed.
- **Bank CSV currency & sign handling** (`apps/finance/csv_import.py`): Update `_parse_amount` to strip `$`, `€`, `£`, `₹`, and commas, and handle accounting-style negatives like `($45.00)` → `-45.00`. Add a checkbox on `CSVUploadForm` ("Expenses are negative in this CSV") that normalizes expense rows to positive spending amounts and skips positive income/deposit rows when checked, so `Sum("amount")` in `agent_tools.py` stays accurate.

### [x] Prompt 8: HTMX 2.0 Validation Swaps, Live Header Sync & Pagination

Fix the HTMX UI bugs and add pagination in `spend_sense`:

- **HTMX 2.0 4xx swapping** (`templates/base.html`): Add a `<script>` listener for `htmx:beforeSwap` that sets `evt.detail.shouldSwap = true` and `evt.detail.isError = false` when `evt.detail.xhr.status` is `400` or `422`, so inline form errors in `transaction_edit` and empty-question errors in `budget_assistant_ask` actually render in the DOM.
- **Live header sync on receipt polling** (`apps/finance/templates/finance/receipt_detail.html` & `partials/receipt_review_panel.html`): Give the top `<h1>` merchant title and status badge in `receipt_detail.html` explicit IDs, and include matching `hx-swap-oob="true"` elements inside `receipt_review_panel.html` so the page header updates automatically when polling finishes.
- **Pagination** (`apps/finance/views.py`, `receipt_list.html`): Paginate `receipt_list` using Django's `Paginator` (20 receipts per page) with Previous/Next controls.

### [x] Prompt 9: Complete Missing User Flows (Transactions, Categories & Sign-Up)

Add the three missing user-facing pages to `spend_sense` so users never need Django Admin, keeping strict `user=request.user` isolation and matching the existing CSS in `templates/base.html`:

- **All Transactions page (`/transactions/`)**: A paginated list of all `Transaction` records (both receipt-extracted and CSV-imported) with GET filters for search query, category, date range, and verification status, reusing the inline HTMX edit/delete partials.
- **Categories & Budgets page (`/categories/`)**: A clean CRUD page (with HTMX inline add/edit/delete) where users can create, rename, delete categories, and set or update `monthly_budget` values used by `get_budget_status` and batch CSV categorization.
- **Sign-Up page (`/accounts/signup/`)**: A registration view and template using the custom `apps.users.User` model (`username`, `email`, `default_currency`, password), logging the user in on success, and linked from `templates/registration/login.html` and `templates/base.html`.
- Update the navbar in `templates/base.html` to include links to Transactions and Categories, and add tests in `apps/finance/tests.py` verifying user isolation for all new endpoints.

### [x] Prompt 10: Security Guard, `.env.example` & Portfolio `README.md`

Prepare `spend_sense` for GitHub:

- **Production `SECRET_KEY` guard** (`config/settings.py`): Raise `django.core.exceptions.ImproperlyConfigured` if `not DEBUG` and `SECRET_KEY` is still the insecure default value.
- **Create `.env.example`**: Include every environment variable read by `config/settings.py` and `compose.yml` (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`) with safe local defaults and comments.
- **Create `README.md`**: Write a clear, concise portfolio README covering the project overview, architecture diagram, key features (multimodal OCR, CSV deduplication, safe tool-calling assistant), local setup steps (`docker compose up -d`, `uv sync`, `migrate`, running Django + Celery worker), and how to run the test suite (`python manage.py test`).

### [x] Prompt 11: Final Edge-Case Fixes (Strict Schema, Date Filters & Category Uniqueness)

Apply these three final bug fixes to `spend_sense` and add test coverage for each in `apps/finance/tests.py`:

- **OpenAI strict JSON schema compatibility** (`apps/finance/llm.py`): In `_make_strict_schema`, whenever `node.get("type") == "object"` and `"properties" in node`, set `node["required"] = list(node["properties"].keys())` alongside `additionalProperties: False` so OpenAI's `"strict": True` structured outputs accept Pydantic models with default values.
- **Safe date query params** (`apps/finance/views.py`): In `transaction_list`, parse `start_date` and `end_date` from `request.GET` with `date.fromisoformat(...)` inside a `try/except ValueError` block and ignore invalid values instead of letting Django raise a 500 `ValidationError`.
- **Case-insensitive category uniqueness** (`apps/finance/forms.py`): In `CategoryForm.clean_name`, change `Category.objects.filter(user=self.user, name=name)` to `name__iexact=name` so users cannot create duplicate categories like `"Dining"` and `"dining"`.
- **Tests** (`apps/finance/tests.py`): Verify `_make_strict_schema(ReceiptExtractionSchema)` marks all object properties as `required`, `/transactions/?start_date=not-a-date` returns HTTP 200 without crashing, and creating `"dining"` when `"Dining"` already exists returns a validation error.

### [x] Prompt 12: Handle Missing or Placeholder Receipt Dates Gracefully
Update spend_sense so receipts without a legible date (or with template placeholders like "MM/DD/YYYY") do not fail extraction:

Nullable & sanitized transaction_date (apps/finance/schemas.py):

Change ReceiptExtractionSchema.transaction_date to date | None = Field(default=None, description="Transaction date in ISO format (YYYY-MM-DD), or null if missing or illegible on the receipt").

Add a @field_validator("transaction_date", mode="before") on ReceiptExtractionSchema that returns None for empty strings or placeholder values ("mm/dd/yyyy", "dd/mm/yyyy", "yyyy-mm-dd", "n/a", "unknown", "null", "none"), attempts date.fromisoformat(...) plus %m/%d/%Y and %d/%m/%Y parsing for valid date strings, and returns None if parsing still fails.

Fallback date on Transaction creation (apps/finance/tasks.py):

Update the extract_receipt_data system prompt to instruct the model to return null for transaction_date if the date is missing, illegible, or a blank template placeholder.

In process_receipt_image, save receipt.transaction_date = parsed.transaction_date (which allows None), and compute tx_date = parsed.transaction_date or timezone.localdate() for Transaction.transaction_date so line items still save cleanly.

Test coverage (apps/finance/tests.py): Add a test verifying that when the LLM returns "transaction_date": "MM/DD/YYYY", process_receipt_image succeeds with PROCESSED, stores receipt.transaction_date = None, and creates the Transaction rows with timezone.localdate()

### [x] Prompt 13: Containerize Full Stack with Docker & Docker Compose
Containerize the entire spend_sense stack using Docker and Docker Compose:

Create .dockerignore excluding .git, .venv, __pycache__, .env, media, staticfiles, *.sqlite3, and CODEBASE*.md.

Create Dockerfile based on ghcr.io/astral-sh/uv:python3.13-bookworm-slim that copies pyproject.toml and uv.lock, runs uv sync --locked --no-install-project, puts /app/.venv/bin on PATH, and copies the project source into /app.

Update compose.yml to add web (running python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000 on port 8000) and worker (running celery -A config worker -l info), both waiting on db and redis healthchecks, sharing a named media_data:/app/media volume, and overriding DATABASE_URL, REDIS_URL, CELERY_BROKER_URL, and CELERY_RESULT_BACKEND to use the db and redis container hostnames.

Update README.md with a "Run Everything with Docker" section (docker compose up --build -d) and log Prompt 13 in PROMPTS.md.


### [x] Prompt 14: Capture Taxes, Tips & Discounts in Receipt Extraction
Use this prompt to update schemas.py, tasks.py, the review panel, and tests.py:

Update spend_sense so receipt extraction captures the true grand total paid (including taxes, tips, and discounts) and creates line-item Transaction records for non-item charges so expense sums match the receipt total:

Extend ReceiptExtractionSchema (apps/finance/schemas.py):

Clarify total_amount description as "Final grand total paid on the receipt (including taxes, tips, and fees, minus discounts — NOT the pre-tax subtotal)".

Add tax_amount: Decimal = Field(default=Decimal("0.00"), description="Total tax amount on the receipt, or 0.00 if none") and tip_amount: Decimal = Field(default=Decimal("0.00"), description="Tip or gratuity amount, or 0.00 if none"), validated with _validate_finite_decimal.

Update extraction prompt & atomic persistence (apps/finance/tasks.py):

In extract_receipt_data, instruct the vision LLM:

Put only purchased products/services in items (do not duplicate tax or tip inside items).

Extract tax_amount and tip_amount into their dedicated fields, and set total_amount to the final grand total after tax and tip (not the pre-tax subtotal).

In process_receipt_image, after building Transaction rows for parsed.items, check if parsed.tax_amount > 0 (and no item already contains "tax" case-insensitively): if so, append a Transaction with description="Tax" and amount=parsed.tax_amount (assigned to a "Taxes & Fees" category or the receipt's primary category). Do the same for parsed.tip_amount > 0 (description="Tip").

Show line-item sum reconciliation on review (apps/finance/views.py, apps/finance/templates/finance/partials/transaction_table.html):

In _receipt_detail_context, compute items_total (sum of tx.amount for the receipt) and total_mismatch (receipt.total_amount is not None and items_total != receipt.total_amount), and display Items Total next to Verified count (highlighting a warning if total_mismatch is true).

Test coverage (apps/finance/tests.py):

Add a test with line items summing to 14.40, tax_amount="1.25", and total_amount="15.65", verifying that 4 Transaction rows are created (2.15, 8.75, 3.50, and 1.25 for "Tax") summing to 15.65 and receipt.total_amount == Decimal("15.65").

Log Prompt 13 as [x] Done in PROMPTS.md.

### [x] Prompt 15: Add GitHub Actions CI Pipeline
Use this prompt to add the workflow, update your README.md with a CI badge, and log the step in PROMPTS.md:

Add GitHub Actions CI to spend_sense:

Create .github/workflows/ci.yml triggered on push and pull_request to main with permissions: contents: read.

Configure a test job on ubuntu-latest with postgres:17-alpine and redis:7-alpine health-checked service containers, using actions/checkout@v7 and astral-sh/setup-uv@v10 (python-version: "3.13", enable-cache: true).

Run uv sync --locked, uv run python manage.py makemigrations --check --dry-run, uv run python manage.py check, and uv run python manage.py test --buffer.

Add a docker job that runs docker compose config --quiet and docker build -t spend-sense:ci ..

Update README.md to mention the CI pipeline and log Prompt 14 as [x] Done in PROMPTS.md.
```

## `README.md`

````markdown
# Spend Sense

An AI-powered personal finance and expense tracking web app built with **Django 5**, **Celery**, **Redis**, **PostgreSQL**, **HTMX**, and **Pydantic**.

Spend Sense extracts line items from uploaded receipt images using a multimodal vision LLM, deduplicates and auto-categorizes imported bank CSV statements, and lets users ask natural-language budget questions through a safe, read-only tool-calling assistant — with strict per-user data isolation throughout.

## Architecture

```mermaid
flowchart LR
    User["Browser (HTMX 2.0)"] --> Django["Django 5 Web App"]
    Django --> PG["PostgreSQL 17"]
    Django --> Media["Storage (Local / S3-compatible)"]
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

GitHub Actions (`.github/workflows/ci.yml`) runs on every push and pull request to `main`:

- **`test` job**: Spins up health-checked `postgres:17-alpine` and `redis:7-alpine` services, installs locked dependencies with `uv`, checks for missing migrations (`makemigrations --check --dry-run`), runs `manage.py check`, and executes the full test suite (`manage.py test --buffer`).
- **`docker` job**: Validates `compose.yml` (`docker compose config --quiet`) and verifies the container image builds (`docker build -t spend-sense:ci .`).

## Security Notes

- In production (`DJANGO_DEBUG=False`), Django raises `ImproperlyConfigured` on startup if `DJANGO_SECRET_KEY` is still set to the insecure default.
- Every view, form queryset, CSV import hash, and agent tool strictly scopes data to the authenticated `user`.
- LLM tool schemas never include `user` or `user_id`; any spoofed user parameters are stripped server-side before invoking ORM functions.
````

## `apps/__init__.py`

```python

```

## `apps/finance/__init__.py`

```python

```

## `apps/finance/admin.py`

```python
from django.contrib import admin

from .models import Category, Receipt, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "monthly_budget")
    list_filter = ("user",)
    search_fields = ("name", "user__email", "user__username")


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "merchant_name",
        "user",
        "transaction_date",
        "total_amount",
        "currency",
        "status",
        "created_at",
    )
    list_filter = ("status", "currency", "transaction_date", "created_at")
    search_fields = ("merchant_name", "user__email", "user__username", "id")
    readonly_fields = ("id", "created_at")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "description",
        "amount",
        "transaction_date",
        "category",
        "receipt",
        "user",
        "is_verified",
        "created_at",
    )
    list_filter = ("is_verified", "category", "transaction_date", "created_at")
    search_fields = (
        "description",
        "import_hash",
        "user__email",
        "user__username",
        "category__name",
        "receipt__merchant_name",
    )
    readonly_fields = ("import_hash", "created_at")
```

## `apps/finance/agent_tools.py`

```python
"""Read-only, user-isolated Django ORM aggregation tools for the budget assistant.

Every tool function takes `user` as a server-injected argument that is NEVER
exposed in `TOOL_SCHEMAS`. All queries strictly filter by `user`.
"""

import calendar
import json
import logging
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import Category, Transaction

logger = logging.getLogger(__name__)
MAX_TOOL_ARGS_LENGTH = 16 * 1024  # 16 KB


def _coerce_int(value: Any, *, default: int, name: str) -> int:
    if value is None:
        return default
    if isinstance(value, bool):
        raise ValueError(f"Invalid integer for '{name}': boolean is not allowed.")
    return int(value)


def _parse_optional_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value.strip())


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def get_spending_by_category(
    user,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict[str, Any]]:
    """Aggregate total spending grouped by category for the authenticated user."""
    qs = Transaction.objects.filter(user=user)
    start = _parse_optional_date(start_date)
    end = _parse_optional_date(end_date)
    if start is not None:
        qs = qs.filter(transaction_date__gte=start)
    if end is not None:
        qs = qs.filter(transaction_date__lte=end)

    rows = (
        qs.values("category__name")
        .annotate(total_spent=Sum("amount"), transaction_count=Count("id"))
        .order_by("-total_spent")
    )
    return [
        {
            "category": row["category__name"] or "Uncategorized",
            "total_spent": str(
                (row["total_spent"] or Decimal("0.00")).quantize(Decimal("0.01"))
            ),
            "transaction_count": row["transaction_count"],
        }
        for row in rows
    ]


def get_monthly_trend(
    user,
    months: int = 6,
    category_name: str | None = None,
) -> list[dict[str, Any]]:
    """Aggregate monthly spending trend using TruncMonth for the authenticated user."""
    months = max(1, min(_coerce_int(months, default=6, name="months"), 36))
    today = timezone.localdate()
    # Compute first day of the window N months ago (inclusive of current month)
    total_months = today.year * 12 + (today.month - 1) - (months - 1)
    start_year, start_month_idx = divmod(total_months, 12)
    window_start = date(start_year, start_month_idx + 1, 1)

    qs = Transaction.objects.filter(user=user, transaction_date__gte=window_start)
    if category_name:
        qs = qs.filter(category__name__iexact=category_name.strip())

    rows = (
        qs.annotate(month=TruncMonth("transaction_date"))
        .values("month")
        .annotate(total_spent=Sum("amount"), transaction_count=Count("id"))
        .order_by("month")
    )
    return [
        {
            "month": row["month"].strftime("%Y-%m"),
            "total_spent": str(
                (row["total_spent"] or Decimal("0.00")).quantize(Decimal("0.01"))
            ),
            "transaction_count": row["transaction_count"],
        }
        for row in rows
        if row["month"] is not None
    ]


def get_largest_expenses(
    user,
    limit: int = 5,
    start_date: str | None = None,
    end_date: str | None = None,
    category_name: str | None = None,
) -> list[dict[str, Any]]:
    """Return the user's largest individual transactions within optional filters."""
    limit = max(1, min(_coerce_int(limit, default=5, name="limit"), 25))
    qs = Transaction.objects.filter(user=user).select_related("category")
    start = _parse_optional_date(start_date)
    end = _parse_optional_date(end_date)
    if start is not None:
        qs = qs.filter(transaction_date__gte=start)
    if end is not None:
        qs = qs.filter(transaction_date__lte=end)
    if category_name:
        qs = qs.filter(category__name__iexact=category_name.strip())

    txs = qs.order_by("-amount", "-transaction_date")[:limit]
    return [
        {
            "id": tx.id,
            "date": tx.transaction_date.isoformat(),
            "description": tx.description,
            "amount": str(tx.amount.quantize(Decimal("0.01"))),
            "category": tx.category.name if tx.category else "Uncategorized",
        }
        for tx in txs
    ]


def get_budget_status(
    user,
    year: int | None = None,
    month: int | None = None,
) -> list[dict[str, Any]]:
    """Compare actual monthly spending against each category's monthly budget."""
    today = timezone.localdate()
    target_year = _coerce_int(year, default=today.year, name="year")
    target_month = _coerce_int(month, default=today.month, name="month")
    if not (1970 <= target_year <= 2100):
        raise ValueError(f"Invalid year: {target_year}. Must be between 1970 and 2100.")
    if not (1 <= target_month <= 12):
        raise ValueError(f"Invalid month: {target_month}. Must be between 1 and 12.")

    start, end = _month_bounds(target_year, target_month)

    spent_rows = (
        Transaction.objects.filter(
            user=user,
            transaction_date__gte=start,
            transaction_date__lte=end,
        )
        .values("category_id")
        .annotate(total_spent=Sum("amount"))
    )
    spent_by_cat_id = {
        row["category_id"]: (row["total_spent"] or Decimal("0.00"))
        for row in spent_rows
    }

    results: list[dict[str, Any]] = []
    for cat in Category.objects.filter(user=user).order_by("name"):
        spent = spent_by_cat_id.get(cat.id, Decimal("0.00")).quantize(Decimal("0.01"))
        budget = (
            cat.monthly_budget.quantize(Decimal("0.01"))
            if cat.monthly_budget is not None
            else None
        )
        remaining = (
            (budget - spent).quantize(Decimal("0.01")) if budget is not None else None
        )
        pct_used = (
            float(((spent / budget) * Decimal(100)).quantize(Decimal("0.1")))
            if budget is not None and budget > 0
            else None
        )
        results.append(
            {
                "category": cat.name,
                "month": f"{target_year:04d}-{target_month:02d}",
                "spent": str(spent),
                "monthly_budget": str(budget) if budget is not None else None,
                "remaining": str(remaining) if remaining is not None else None,
                "percent_used": pct_used,
                "over_budget": remaining is not None and remaining < 0,
            }
        )

    uncategorized_spent = spent_by_cat_id.get(None, Decimal("0.00")).quantize(
        Decimal("0.01")
    )
    if uncategorized_spent > 0:
        results.append(
            {
                "category": "Uncategorized",
                "month": f"{target_year:04d}-{target_month:02d}",
                "spent": str(uncategorized_spent),
                "monthly_budget": None,
                "remaining": None,
                "percent_used": None,
                "over_budget": False,
            }
        )

    return results


TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    "get_spending_by_category": get_spending_by_category,
    "get_monthly_trend": get_monthly_trend,
    "get_largest_expenses": get_largest_expenses,
    "get_budget_status": get_budget_status,
}

# NOTE: `user` is intentionally omitted from every schema and injected server-side.
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_spending_by_category",
            "description": "Get total spending grouped by category for an optional date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Optional start date in ISO format (YYYY-MM-DD).",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Optional end date in ISO format (YYYY-MM-DD).",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_trend",
            "description": "Get monthly spending totals over the past N months, optionally filtered by category name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "months": {
                        "type": "integer",
                        "description": "Number of recent months to include (1-36). Defaults to 6.",
                    },
                    "category_name": {
                        "type": "string",
                        "description": "Optional exact category name to filter by.",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_largest_expenses",
            "description": "Get the largest individual expenses with optional date range and category filters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of expenses to return (1-25). Defaults to 5.",
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Optional start date in ISO format (YYYY-MM-DD).",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Optional end date in ISO format (YYYY-MM-DD).",
                    },
                    "category_name": {
                        "type": "string",
                        "description": "Optional exact category name to filter by.",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_budget_status",
            "description": "Compare actual spending against each category's monthly budget for a given year and month.",
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {
                        "type": "integer",
                        "description": "Target 4-digit year (defaults to current year).",
                    },
                    "month": {
                        "type": "integer",
                        "description": "Target month number 1-12 (defaults to current month).",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
]

_ALLOWED_TOOL_PARAMS: dict[str, set[str]] = {
    schema["function"]["name"]: set(
        schema["function"]["parameters"].get("properties", {}).keys()
    )
    for schema in TOOL_SCHEMAS
}


def execute_tool_call(user, name: str, raw_arguments: str | dict[str, Any]) -> Any:
    """Safely invoke an allowlisted read-only ORM tool with server-injected `user`."""
    func = TOOL_REGISTRY.get(name)
    if func is None:
        return {"error": f"Unknown tool: {name}"}

    if isinstance(raw_arguments, str):
        if len(raw_arguments) > MAX_TOOL_ARGS_LENGTH:
            return {"error": "Tool arguments exceeded maximum allowed size."}
        try:
            args = json.loads(raw_arguments) if raw_arguments.strip() else {}
        except json.JSONDecodeError as exc:
            return {"error": f"Invalid JSON arguments: {exc}"}
    elif isinstance(raw_arguments, dict):
        args = raw_arguments
    else:
        return {"error": "Tool arguments must be a JSON object."}

    if not isinstance(args, dict):
        return {"error": "Tool arguments must be a JSON object."}

    allowed = _ALLOWED_TOOL_PARAMS[name]
    sanitized = {k: v for k, v in args.items() if k in allowed and v is not None}

    try:
        return func(user=user, **sanitized)
    except ValueError as exc:
        return {"error": str(exc)}
    except Exception:  # noqa: BLE001
        logger.exception("Unexpected error executing tool '%s' for user %s", name, user.id)
        return {"error": "Unable to complete that data query."}
```

## `apps/finance/apps.py`

```python
from django.apps import AppConfig


class FinanceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.finance"
    label = "finance"
```

## `apps/finance/assistant.py`

```python
"""Tool-calling budget chat assistant backed by read-only Django ORM tools."""

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from django.utils import timezone

from .agent_tools import TOOL_SCHEMAS, execute_tool_call
from .llm import LLMConfigurationError, LLMRequestError, call_chat_completions

logger = logging.getLogger(__name__)
MAX_QUESTION_LENGTH = 2000


@dataclass
class AssistantReply:
    answer: str
    tools_used: list[str] = field(default_factory=list)
    error: str | None = None


def run_budget_assistant(
    user,
    question: str,
    *,
    max_iterations: int = 5,
) -> AssistantReply:
    """Answer a user's budget question by letting the LLM invoke read-only ORM tools."""
    cleaned_question = question.strip()
    if len(cleaned_question) > MAX_QUESTION_LENGTH:
        return AssistantReply(
            answer="",
            error=f"Question is too long (maximum {MAX_QUESTION_LENGTH} characters).",
        )

    today = timezone.localdate()
    currency = getattr(user, "default_currency", "USD") or "USD"
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You are Spend Sense, a helpful personal finance assistant. "
                f"Today's date is {today.isoformat()}. The user's default currency is {currency}. "
                "Always use the provided read-only tools to retrieve real spending and budget "
                "numbers before answering. Never invent amounts, and clearly state the date "
                "range or month your answer covers."
            ),
        },
        {"role": "user", "content": cleaned_question},
    ]

    tools_used: list[str] = []

    try:
        for _ in range(max_iterations):
            response = call_chat_completions(
                messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=0.0,
            )
            assistant_msg = response["choices"][0]["message"]
            tool_calls = assistant_msg.get("tool_calls") or []

            if not tool_calls:
                answer = (assistant_msg.get("content") or "").strip()
                return AssistantReply(
                    answer=answer or "I couldn't generate an answer from the available data.",
                    tools_used=tools_used,
                )

            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_msg.get("content") or "",
                    "tool_calls": tool_calls,
                }
            )

            for tc in tool_calls:
                if not isinstance(tc, dict):
                    continue
                fn = tc.get("function") or {}
                if not isinstance(fn, dict):
                    continue
                fn_name = fn.get("name", "")
                if not isinstance(fn_name, str):
                    fn_name = ""
                fn_args = fn.get("arguments", "{}")
                result = execute_tool_call(user, fn_name, fn_args)
                tools_used.append(fn_name)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": str(tc.get("id", "")),
                        "name": fn_name,
                        "content": json.dumps(result),
                    }
                )

        return AssistantReply(
            answer="I reached the tool-calling step limit before finishing. Please try a more specific question.",
            tools_used=tools_used,
        )
    except LLMConfigurationError:
        return AssistantReply(
            answer="",
            tools_used=tools_used,
            error="The budget assistant is not configured yet. Please set LLM_API_KEY.",
        )
    except (LLMRequestError, KeyError, IndexError, TypeError):
        logger.exception("Budget assistant LLM error for user %s", user.id)
        return AssistantReply(
            answer="",
            tools_used=tools_used,
            error="Sorry, the assistant encountered an error. Please try again later.",
        )
```

## `apps/finance/csv_import.py`

```python
"""Bank statement CSV parsing, deduplication, and import helpers."""

import csv
import hashlib
import io
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction

from .models import Transaction

REQUIRED_COLUMNS = ("date", "description", "amount")
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d")
CATEGORIZATION_BATCH_SIZE = 25
MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CSV_ROWS = 5000
MAX_AMOUNT_ABS = Decimal("10000000000")


class CSVImportError(ValueError):
    """Raised when an uploaded CSV file cannot be parsed."""


@dataclass
class CSVImportResult:
    rows_imported: int
    duplicates_skipped: int
    rows_queued: int
    imported_ids: list[int]
    errors: list[str]
    income_skipped: int = 0


def compute_import_hash(
    user_id: int,
    tx_date: date,
    amount: Decimal,
    description: str,
) -> str:
    """Return deterministic SHA-256 hash for user_id + date + amount + description."""
    normalized_amount = f"{amount.quantize(Decimal('0.01'))}"
    normalized_desc = " ".join(description.strip().split()).lower()
    raw = f"{user_id}|{tx_date.isoformat()}|{normalized_amount}|{normalized_desc}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_date(value: str) -> date:
    text = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return date.fromisoformat(text)


def _parse_amount(value: str) -> Decimal:
    cleaned = value.strip()
    is_accounting_negative = cleaned.startswith("(") and cleaned.endswith(")")
    if is_accounting_negative:
        cleaned = cleaned[1:-1].strip()

    for token in (",", "$", "€", "£", "₹", " "):
        cleaned = cleaned.replace(token, "")
    if not cleaned:
        raise InvalidOperation("Empty amount")

    amount = Decimal(cleaned)
    if not amount.is_finite():
        raise InvalidOperation("Non-finite amount")
    if abs(amount) >= MAX_AMOUNT_ABS:
        raise InvalidOperation("Amount out of range")
    amount = amount.quantize(Decimal("0.01"))
    if is_accounting_negative and amount > 0:
        amount = -amount
    return amount


def parse_and_import_csv(
    user,
    uploaded_file,
    *,
    expenses_negative: bool = False,
) -> CSVImportResult:
    """Parse a bank CSV file, skip duplicates by SHA-256 import_hash, and insert new rows."""
    raw_bytes = uploaded_file.read(MAX_CSV_BYTES + 1)
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise CSVImportError("CSV file exceeds maximum allowed size of 5 MB.")
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise CSVImportError("The uploaded CSV file is empty or missing headers.")

    normalized_headers = {name.strip().lower(): name for name in reader.fieldnames if name}
    missing = [col for col in REQUIRED_COLUMNS if col not in normalized_headers]
    if missing:
        raise CSVImportError(
            f"Missing required CSV column(s): {', '.join(missing)}. "
            "Expected headers: date, description, amount."
        )

    date_col = normalized_headers["date"]
    desc_col = normalized_headers["description"]
    amount_col = normalized_headers["amount"]

    candidates: list[tuple[str, date, str, Decimal]] = []
    seen_in_file: set[str] = set()
    duplicates_skipped = 0
    income_skipped = 0
    errors: list[str] = []

    for row_num, row in enumerate(reader, start=2):
        if row_num - 1 > MAX_CSV_ROWS:
            raise CSVImportError(f"CSV file exceeds maximum allowed limit of {MAX_CSV_ROWS} rows.")
        raw_date = (row.get(date_col) or "").strip()
        raw_desc = (row.get(desc_col) or "").strip()
        raw_amount = (row.get(amount_col) or "").strip()

        if not raw_date and not raw_desc and not raw_amount:
            continue

        if not raw_desc:
            errors.append(f"Row {row_num}: missing description.")
            continue

        try:
            tx_date = _parse_date(raw_date)
        except ValueError:
            errors.append(f"Row {row_num}: invalid date '{raw_date}'.")
            continue

        try:
            amount = _parse_amount(raw_amount)
        except (InvalidOperation, ValueError):
            errors.append(f"Row {row_num}: invalid amount '{raw_amount}'.")
            continue

        if expenses_negative:
            if amount > 0:
                income_skipped += 1
                continue
            amount = abs(amount)

        desc = raw_desc[:255]
        row_hash = compute_import_hash(user.id, tx_date, amount, desc)
        if row_hash in seen_in_file:
            duplicates_skipped += 1
            continue
        seen_in_file.add(row_hash)
        candidates.append((row_hash, tx_date, desc, amount))

    if not candidates:
        return CSVImportResult(
            rows_imported=0,
            duplicates_skipped=duplicates_skipped,
            rows_queued=0,
            imported_ids=[],
            errors=errors,
            income_skipped=income_skipped,
        )

    candidate_hashes = [item[0] for item in candidates]
    existing_hashes = set(
        Transaction.objects.filter(
            user=user,
            import_hash__in=candidate_hashes,
        ).values_list("import_hash", flat=True)
    )

    to_create: list[Transaction] = []
    for row_hash, tx_date, desc, amount in candidates:
        if row_hash in existing_hashes:
            duplicates_skipped += 1
            continue
        to_create.append(
            Transaction(
                user=user,
                receipt=None,
                category=None,
                description=desc,
                amount=amount,
                transaction_date=tx_date,
                is_verified=False,
                import_hash=row_hash,
            )
        )

    imported_ids: list[int] = []
    if to_create:
        new_hashes = [obj.import_hash for obj in to_create]
        with transaction.atomic():
            Transaction.objects.bulk_create(to_create, ignore_conflicts=True)
            imported_ids = list(
                Transaction.objects.filter(
                    user=user,
                    import_hash__in=new_hashes,
                ).values_list("id", flat=True)
            )
        # Any hash dropped due to a concurrent upload counts as a duplicate skipped
        conflicts = len(to_create) - len(imported_ids)
        if conflicts > 0:
            duplicates_skipped += conflicts

    return CSVImportResult(
        rows_imported=len(imported_ids),
        duplicates_skipped=duplicates_skipped,
        rows_queued=len(imported_ids),
        imported_ids=imported_ids,
        errors=errors,
        income_skipped=income_skipped,
    )


def chunk_ids(ids: list[int], batch_size: int = CATEGORIZATION_BATCH_SIZE) -> list[list[int]]:
    """Split a list of transaction IDs into fixed-size batches."""
    return [ids[i : i + batch_size] for i in range(0, len(ids), batch_size)]
```

## `apps/finance/forms.py`

```python
from decimal import Decimal
from pathlib import Path

from django import forms

from .models import Category, Receipt, Transaction

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_RECEIPT_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_CSV_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class ReceiptUploadForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ("image",)
        widgets = {
            "image": forms.ClearableFileInput(
                attrs={"accept": "image/*", "class": "file-input"}
            )
        }

    def clean_image(self):
        uploaded = self.cleaned_data["image"]
        ext = Path(uploaded.name).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise forms.ValidationError(
                "Unsupported image format. Please upload a JPG, PNG, WebP, or GIF."
            )
        if uploaded.size > MAX_RECEIPT_UPLOAD_BYTES:
            raise forms.ValidationError("Image file must be 10 MB or smaller.")
        return uploaded


class TransactionEditForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ("description", "amount", "category")
        widgets = {
            "description": forms.TextInput(attrs={"class": "input", "required": True}),
            "amount": forms.NumberInput(
                attrs={"class": "input input-num", "step": "0.01", "required": True}
            ),
            "category": forms.Select(attrs={"class": "input"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].required = False
        self.fields["category"].empty_label = "Uncategorized"
        if user is not None:
            self.fields["category"].queryset = Category.objects.filter(user=user)
        else:
            self.fields["category"].queryset = Category.objects.none()

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if not description:
            raise forms.ValidationError("Description is required.")
        return description


class CSVUploadForm(forms.Form):
    file = forms.FileField(
        label="Bank statement CSV",
        help_text="Required columns: date, description, amount.",
        widget=forms.ClearableFileInput(
            attrs={"accept": ".csv,text/csv", "class": "file-input"}
        ),
    )
    expenses_negative = forms.BooleanField(
        required=False,
        initial=False,
        label="Expenses are negative in this CSV",
        help_text=(
            "Convert negative expense rows (e.g. -45.00 or ($45.00)) to positive "
            "spending amounts and skip positive income/deposit rows."
        ),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        if not uploaded.name.lower().endswith(".csv"):
            raise forms.ValidationError("Please upload a .csv file.")
        if uploaded.size > MAX_CSV_UPLOAD_BYTES:
            raise forms.ValidationError("CSV file must be 5 MB or smaller.")
        return uploaded


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "monthly_budget")
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "input", "placeholder": "e.g. Dining", "required": True}
            ),
            "monthly_budget": forms.NumberInput(
                attrs={
                    "class": "input input-num",
                    "step": "0.01",
                    "min": "0",
                    "placeholder": "Optional",
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["monthly_budget"].required = False

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Category name is required.")
        if self.user is not None:
            qs = Category.objects.filter(user=self.user, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("You already have a category with this name.")
        return name

    def clean_monthly_budget(self):
        budget = self.cleaned_data.get("monthly_budget")
        if budget is not None and budget < Decimal("0.00"):
            raise forms.ValidationError("Monthly budget cannot be negative.")
        return budget
```

## `apps/finance/llm.py`

```python
"""Lightweight OpenAI-compatible HTTP client with structured JSON outputs."""

import base64
import json
import mimetypes
from typing import Any
from urllib import error, parse, request

from django.conf import settings
from pydantic import BaseModel

MAX_LLM_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB


class LLMConfigurationError(RuntimeError):
    """Raised when required LLM settings are missing."""


class LLMRequestError(RuntimeError):
    """Raised when an LLM API call fails or returns an invalid payload."""


def _make_strict_schema(model_cls: type[BaseModel]) -> dict[str, Any]:
    """Generate a JSON schema from a Pydantic model suitable for structured outputs."""
    schema = model_cls.model_json_schema()

    def _disallow_extra(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object" and "properties" in node:
                node.setdefault("additionalProperties", False)
                node["required"] = list(node["properties"].keys())
            for value in node.values():
                _disallow_extra(value)
        elif isinstance(node, list):
            for item in node:
                _disallow_extra(item)

    _disallow_extra(schema)
    return schema


def call_chat_completions(
    messages: list[dict[str, Any]],
    *,
    response_schema: type[BaseModel] | None = None,
    tools: list[dict[str, Any]] | None = None,
    tool_choice: str | None = None,
    temperature: float = 0.0,
) -> dict[str, Any]:
    """Send a chat completion request to the configured OpenAI-compatible endpoint."""
    api_key = settings.LLM_API_KEY
    if not api_key:
        raise LLMConfigurationError("LLM_API_KEY is not configured.")

    payload: dict[str, Any] = {
        "model": settings.LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
    }

    if response_schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": response_schema.__name__,
                "strict": True,
                "schema": _make_strict_schema(response_schema),
            },
        }

    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice or "auto"

    url = f"{settings.LLM_BASE_URL}/chat/completions"
    parsed_url = parse.urlparse(url)
    if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
        raise LLMConfigurationError("LLM_BASE_URL must be a valid http:// or https:// URL.")

    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=settings.LLM_TIMEOUT_SECONDS) as resp:
            raw_chunk = resp.read(MAX_LLM_RESPONSE_BYTES + 1)
            if len(raw_chunk) > MAX_LLM_RESPONSE_BYTES:
                raise LLMRequestError("LLM API response exceeded maximum allowed size.")
            raw_body = raw_chunk.decode("utf-8")
    except error.HTTPError as exc:
        detail = exc.read(4096).decode("utf-8", errors="replace")
        raise LLMRequestError(f"LLM API returned HTTP {exc.code}: {detail}") from exc
    except error.URLError as exc:
        raise LLMRequestError(f"Failed to reach LLM API: {exc.reason}") from exc

    try:
        return json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise LLMRequestError("LLM API returned non-JSON response.") from exc


def extract_message_content(response_data: dict[str, Any]) -> str:
    """Return the assistant text content from a chat completion response."""
    try:
        content = response_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMRequestError(f"Unexpected LLM response shape: {response_data}") from exc
    if not isinstance(content, str):
        raise LLMRequestError("LLM response content is not a string.")
    return content


def encode_image_as_data_uri(
    image_source: Any,
    filename: str | None = None,
) -> str:
    """Read raw image bytes or a Django FieldFile and encode as a base64 data URI.

    Reading through ``image_source.open("rb")`` avoids touching ``.path``, so
    this works with remote object storage (S3/MinIO) as well as local disk.
    """
    if isinstance(image_source, (bytes, bytearray)):
        raw_bytes = bytes(image_source)
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Image exceeds maximum allowed size of 10 MB.")
        guess_name = filename or "image.jpg"
    elif hasattr(image_source, "open"):
        with image_source.open("rb") as fh:
            raw_bytes = fh.read(MAX_IMAGE_BYTES + 1)
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Image exceeds maximum allowed size of 10 MB.")
        guess_name = filename or getattr(image_source, "name", "") or "image.jpg"
    else:
        raise TypeError("image_source must be raw bytes or a Django FieldFile.")

    mime_type, _ = mimetypes.guess_type(guess_name)
    mime_type = mime_type or "image/jpeg"
    encoded = base64.b64encode(raw_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"
```

## `apps/finance/migrations/0001_initial.py`

```python
# Generated by Django 5.2.20 on 2026-12-21 18:45

import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('monthly_budget', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='categories', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name_plural': 'categories',
                'ordering': ('name',),
                'unique_together': {('user', 'name')},
            },
        ),
        migrations.CreateModel(
            name='Receipt',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('image', models.ImageField(upload_to='receipts/%Y/%m/')),
                ('merchant_name', models.CharField(blank=True, default='', max_length=255)),
                ('transaction_date', models.DateField(blank=True, null=True)),
                ('total_amount', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ('currency', models.CharField(default='USD', max_length=3)),
                ('status', models.CharField(choices=[('PENDING', 'Pending'), ('PROCESSED', 'Processed'), ('FAILED', 'Failed')], default='PENDING', max_length=16)),
                ('raw_ai_payload', models.JSONField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='receipts', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='Transaction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('description', models.CharField(max_length=255)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('transaction_date', models.DateField()),
                ('is_verified', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('category', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='transactions', to='finance.category')),
                ('receipt', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='transactions', to='finance.receipt')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='transactions', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ('-transaction_date', '-created_at'),
                'indexes': [models.Index(fields=['user', 'transaction_date'], name='finance_tra_user_id_bed389_idx'), models.Index(fields=['user', 'category'], name='finance_tra_user_id_be5f56_idx')],
            },
        ),
    ]
```

## `apps/finance/migrations/0002_transaction_import_hash_and_more.py`

```python
# Generated by Django 5.2.20 on 2026-12-21 18:46

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='transaction',
            name='import_hash',
            field=models.CharField(blank=True, db_index=True, max_length=64, null=True),
        ),
        migrations.AddConstraint(
            model_name='transaction',
            constraint=models.UniqueConstraint(condition=models.Q(('import_hash__isnull', False)), fields=('user', 'import_hash'), name='unique_user_import_hash'),
        ),
    ]
```

## `apps/finance/migrations/0003_category_unique_user_category_name_ci.py`

```python
# Generated by Django 5.2.20 on 2026-12-21 20:26

import django.db.models.functions.text
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0002_transaction_import_hash_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='category',
            constraint=models.UniqueConstraint(django.db.models.functions.text.Lower('name'), models.F('user'), name='unique_user_category_name_ci'),
        ),
    ]
```

## `apps/finance/migrations/__init__.py`

```python

```

## `apps/finance/models.py`

```python
import uuid

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Category(models.Model):
    """User-scoped spending category with an optional monthly budget."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=100)
    monthly_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name_plural = "categories"
        unique_together = ("user", "name")
        ordering = ("name",)
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "user",
                name="unique_user_category_name_ci",
            )
        ]

    def __str__(self) -> str:
        return self.name


class Receipt(models.Model):
    """Uploaded receipt image and AI extraction metadata."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSED = "PROCESSED", "Processed"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="receipts",
    )
    image = models.ImageField(upload_to="receipts/%Y/%m/")
    merchant_name = models.CharField(max_length=255, blank=True, default="")
    transaction_date = models.DateField(null=True, blank=True)
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    raw_ai_payload = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        label = self.merchant_name or "Untitled Receipt"
        return f"{label} ({self.status})"


class Transaction(models.Model):
    """Individual financial transaction linked to a user and optionally a receipt/category."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    receipt = models.ForeignKey(
        Receipt,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="transactions",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_date = models.DateField()
    is_verified = models.BooleanField(default=False)
    import_hash = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-transaction_date", "-created_at")
        indexes = [  # noqa: RUF012
            models.Index(fields=["user", "transaction_date"]),
            models.Index(fields=["user", "category"]),
        ]
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=["user", "import_hash"],
                condition=models.Q(import_hash__isnull=False),
                name="unique_user_import_hash",
            )
        ]

    def __str__(self) -> str:
        return f"{self.description} ({self.amount}) on {self.transaction_date}"
```

## `apps/finance/schemas.py`

```python
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

MAX_AMOUNT_ABS = Decimal("10000000000")  # fits DecimalField(max_digits=12, decimal_places=2)


def _validate_finite_decimal(value: Decimal) -> Decimal:
    if not value.is_finite():
        raise ValueError("Amount must be a finite number.")
    if abs(value) >= MAX_AMOUNT_ABS:
        raise ValueError("Amount exceeds supported maximum.")
    return value.quantize(Decimal("0.01"))


class ExtractedItem(BaseModel):
    """A single line item extracted from a receipt image."""

    description: str = Field(..., min_length=1, description="Line item description")
    amount: Decimal = Field(..., description="Line item monetary amount")
    suggested_category: str = Field(
        default="Uncategorized",
        min_length=1,
        description="Suggested spending category name",
    )

    @field_validator("amount")
    @classmethod
    def check_amount(cls, value: Decimal) -> Decimal:
        return _validate_finite_decimal(value)


_PLACEHOLDER_DATES = {
    "",
    "mm/dd/yyyy",
    "dd/mm/yyyy",
    "yyyy-mm-dd",
    "n/a",
    "unknown",
    "null",
    "none",
}


class ReceiptExtractionSchema(BaseModel):
    """Structured extraction output for a receipt image."""

    merchant_name: str = Field(..., min_length=1, description="Merchant or store name")
    transaction_date: date | None = Field(
        default=None,
        description="Transaction date in ISO format (YYYY-MM-DD), or null if missing or illegible on the receipt",
    )
    total_amount: Decimal = Field(
        ...,
        description=(
            "Final grand total paid on the receipt "
            "(including taxes, tips, and fees, minus discounts — NOT the pre-tax subtotal)"
        ),
    )
    tax_amount: Decimal = Field(
        default=Decimal("0.00"),
        description="Total tax amount on the receipt, or 0.00 if none",
    )
    tip_amount: Decimal = Field(
        default=Decimal("0.00"),
        description="Tip or gratuity amount, or 0.00 if none",
    )
    currency: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
        description="3-letter ISO 4217 currency code",
    )
    items: list[ExtractedItem] = Field(
        default_factory=list,
        description="Extracted receipt line items",
    )

    @field_validator("transaction_date", mode="before")
    @classmethod
    def sanitize_transaction_date(cls, value):
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if not isinstance(value, str):
            return None
        cleaned = value.strip()
        if cleaned.lower() in _PLACEHOLDER_DATES:
            return None
        try:
            return date.fromisoformat(cleaned)
        except ValueError:
            pass
        for fmt in ("%m/%d/%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(cleaned, fmt).date()
            except ValueError:
                continue
        return None

    @field_validator("total_amount", "tax_amount", "tip_amount")
    @classmethod
    def check_total_amount(cls, value: Decimal) -> Decimal:
        return _validate_finite_decimal(value)

    @field_validator("currency")
    @classmethod
    def check_currency(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("Currency must be a 3-letter ISO 4217 code.")
        return cleaned


class TransactionCategoryAssignment(BaseModel):
    """Category assignment for a single imported transaction."""

    transaction_id: int = Field(..., description="ID of the Transaction record")
    category_name: str = Field(
        ...,
        min_length=1,
        description="Exact name of an existing user category or 'Uncategorized'",
    )


class BatchCategorizationSchema(BaseModel):
    """Structured output for batch transaction categorization."""

    assignments: list[TransactionCategoryAssignment] = Field(
        default_factory=list,
        description="Category assignments for the submitted transactions",
    )
```

## `apps/finance/tasks.py`

```python
import json
import logging
from decimal import Decimal

from celery import shared_task
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .llm import (
    call_chat_completions,
    encode_image_as_data_uri,
    extract_message_content,
)
from .models import Category, Receipt, Transaction
from .schemas import BatchCategorizationSchema, ReceiptExtractionSchema

logger = logging.getLogger(__name__)


def extract_receipt_data(receipt: Receipt) -> tuple[ReceiptExtractionSchema, dict]:
    """Call a multimodal vision LLM to extract structured receipt data."""
    image_uri = encode_image_as_data_uri(receipt.image)
    existing_categories = list(
        Category.objects.filter(user=receipt.user).values_list("name", flat=True)
    )
    category_hint = (
        f"Prefer matching these existing categories when appropriate: {', '.join(existing_categories)}."
        if existing_categories
        else "Suggest clear, concise spending category names (e.g., Groceries, Dining, Utilities)."
    )

    messages = [
        {
            "role": "system",
            "content": (
                "You are an accurate receipt OCR and bookkeeping assistant. "
                "Extract merchant_name, transaction_date (YYYY-MM-DD, or null if the date is missing, "
                "illegible, or a blank template placeholder), total_amount, tax_amount, tip_amount, "
                "3-letter currency code, and all line items with suggested_category. "
                "Put only purchased products/services in items (do not duplicate tax or tip inside items). "
                "Extract tax_amount and tip_amount into their dedicated fields, and set total_amount to "
                "the final grand total after tax and tip (not the pre-tax subtotal). "
                f"{category_hint}"
            ),
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "Extract all structured data from this receipt image.",
                },
                {
                    "type": "image_url",
                    "image_url": {"url": image_uri},
                },
            ],
        },
    ]

    raw_response = call_chat_completions(
        messages,
        response_schema=ReceiptExtractionSchema,
        temperature=0.0,
    )
    content = extract_message_content(raw_response)
    parsed = ReceiptExtractionSchema.model_validate_json(content)
    return parsed, raw_response


@shared_task(bind=False)
def process_receipt_image(receipt_id: str) -> str:
    """Extract receipt metadata and line items via multimodal LLM and persist atomically."""
    try:
        receipt = Receipt.objects.select_related("user").get(pk=receipt_id)
    except (Receipt.DoesNotExist, ValidationError, ValueError):
        logger.warning("Receipt %s does not exist or is invalid; skipping extraction.", receipt_id)
        return "MISSING"

    try:
        parsed, raw_payload = extract_receipt_data(receipt)

        with transaction.atomic():
            receipt.merchant_name = parsed.merchant_name.strip()[:255]
            receipt.transaction_date = parsed.transaction_date
            receipt.total_amount = parsed.total_amount
            receipt.currency = parsed.currency.upper()[:3]
            receipt.raw_ai_payload = raw_payload
            receipt.status = Receipt.Status.PROCESSED
            receipt.save(
                update_fields=[
                    "merchant_name",
                    "transaction_date",
                    "total_amount",
                    "currency",
                    "raw_ai_payload",
                    "status",
                ]
            )

            # Build case-insensitive lookup of existing user categories
            existing_categories = {
                cat.name.strip().lower(): cat
                for cat in Category.objects.filter(user=receipt.user)
            }

            def _get_or_create_category(raw_name: str) -> Category:
                cat_name = (raw_name.strip() or "Uncategorized")[:100]
                cat_key = cat_name.lower()
                category = existing_categories.get(cat_key)
                if category is None:
                    try:
                        with transaction.atomic():
                            category = Category.objects.create(
                                user=receipt.user,
                                name=cat_name,
                            )
                    except IntegrityError:
                        category = Category.objects.get(
                            user=receipt.user,
                            name__iexact=cat_name,
                        )
                    existing_categories[cat_key] = category
                return category

            tx_date = parsed.transaction_date or timezone.localdate()
            new_transactions: list[Transaction] = []
            items = parsed.items
            if items:
                for item in items:
                    category = _get_or_create_category(item.suggested_category)
                    new_transactions.append(
                        Transaction(
                            user=receipt.user,
                            receipt=receipt,
                            category=category,
                            description=item.description.strip()[:255] or "Item",
                            amount=item.amount,
                            transaction_date=tx_date,
                            is_verified=False,
                        )
                    )

                has_tax_item = any("tax" in item.description.lower() for item in items)
                if parsed.tax_amount > Decimal("0.00") and not has_tax_item:
                    tax_category = _get_or_create_category("Taxes & Fees")
                    new_transactions.append(
                        Transaction(
                            user=receipt.user,
                            receipt=receipt,
                            category=tax_category,
                            description="Tax",
                            amount=parsed.tax_amount,
                            transaction_date=tx_date,
                            is_verified=False,
                        )
                    )

                has_tip_item = any(
                    "tip" in item.description.lower() or "gratuity" in item.description.lower()
                    for item in items
                )
                if parsed.tip_amount > Decimal("0.00") and not has_tip_item:
                    tip_category = _get_or_create_category("Taxes & Fees")
                    new_transactions.append(
                        Transaction(
                            user=receipt.user,
                            receipt=receipt,
                            category=tip_category,
                            description="Tip",
                            amount=parsed.tip_amount,
                            transaction_date=tx_date,
                            is_verified=False,
                        )
                    )
            else:
                # Fallback single transaction when no line items are returned
                new_transactions.append(
                    Transaction(
                        user=receipt.user,
                        receipt=receipt,
                        category=None,
                        description=receipt.merchant_name or "Receipt",
                        amount=parsed.total_amount,
                        transaction_date=tx_date,
                        is_verified=False,
                    )
                )

            # Clear any stale unverified items before inserting (safe if task retries)
            Transaction.objects.filter(
                receipt=receipt,
                user=receipt.user,
                is_verified=False,
            ).delete()
            Transaction.objects.bulk_create(new_transactions)

        return Receipt.Status.PROCESSED
    except Exception:
        logger.exception("Failed to process receipt %s", receipt_id)
        Receipt.objects.filter(pk=receipt.pk).update(status=Receipt.Status.FAILED)
        return Receipt.Status.FAILED


@shared_task(bind=False)
def categorize_transactions_batch(user_id: int, transaction_ids: list[int]) -> int:
    """Assign existing user categories (or Uncategorized) to a batch of transactions via LLM."""
    if not transaction_ids:
        return 0

    pending_txs = list(
        Transaction.objects.filter(
            user_id=user_id,
            id__in=transaction_ids,
            category__isnull=True,
        ).order_by("id")
    )
    if not pending_txs:
        return 0

    categories = list(Category.objects.filter(user_id=user_id))
    category_map = {cat.name.strip().lower(): cat for cat in categories}
    category_names = [cat.name for cat in categories]

    if not category_names:
        logger.info(
            "User %s has no categories yet; leaving %s imported transactions uncategorized.",
            user_id,
            len(pending_txs),
        )
        return 0

    tx_payload = [
        {
            "transaction_id": tx.id,
            "date": tx.transaction_date.isoformat(),
            "description": tx.description,
            "amount": str(tx.amount),
        }
        for tx in pending_txs
    ]

    messages = [
        {
            "role": "system",
            "content": (
                "You are a bookkeeping assistant. Assign each transaction to the single best "
                f"matching category from this exact list: {', '.join(category_names)}, "
                "or 'Uncategorized' if none fit."
            ),
        },
        {
            "role": "user",
            "content": json.dumps({"transactions": tx_payload}),
        },
    ]

    try:
        raw_response = call_chat_completions(
            messages,
            response_schema=BatchCategorizationSchema,
            temperature=0.0,
        )
        content = extract_message_content(raw_response)
        parsed = BatchCategorizationSchema.model_validate_json(content)

        tx_by_id = {tx.id: tx for tx in pending_txs}
        to_update: list[Transaction] = []
        for assignment in parsed.assignments:
            tx = tx_by_id.get(assignment.transaction_id)
            if tx is None:
                continue
            chosen = assignment.category_name.strip().lower()
            if chosen == "uncategorized":
                continue
            category = category_map.get(chosen)
            if category is not None:
                tx.category = category
                to_update.append(tx)

        if to_update:
            with transaction.atomic():
                Transaction.objects.bulk_update(to_update, ["category"])
        return len(to_update)
    except Exception:
        logger.exception(
            "Failed to categorize transaction batch for user %s (%s rows)",
            user_id,
            len(pending_txs),
        )
        return 0
```

## `apps/finance/templates/finance/budget_assistant.html`

```html
{% extends "base.html" %}
{% block title %}Budget Assistant - Spend Sense{% endblock %}
{% block content %}
<div class="card" style="max-width: 780px; margin: 1rem auto;">
  <h1 style="margin-top:0; font-size:1.45rem;">Budget Assistant</h1>
  <p class="muted" style="margin-top:0;">
    Ask natural-language questions about your spending and budgets. Answers are grounded in
    read-only aggregated queries strictly scoped to your account.
  </p>

  <div id="chat-history" style="display:flex; flex-direction:column; gap:0.85rem; margin:1rem 0;">
    {% if last_exchange %}
      {% include "finance/partials/chat_exchange.html" with question=last_exchange.question answer=last_exchange.answer tools_used=last_exchange.tools_used error=last_exchange.error %}
    {% else %}
      <div class="muted" id="chat-placeholder" style="font-size:0.92rem;">
        Try: <em>"How much did I spend on dining last month compared to my budget?"</em>
      </div>
    {% endif %}
  </div>

  <form
    method="post"
    action="{% url 'finance:budget_assistant_ask' %}"
    hx-post="{% url 'finance:budget_assistant_ask' %}"
    hx-target="#chat-history"
    hx-swap="beforeend"
    hx-indicator="#chat-spinner"
    hx-on::after-request="if(event.detail.successful){ this.reset(); const p=document.getElementById('chat-placeholder'); if(p) p.remove(); }"
    style="display:flex; gap:0.6rem; align-items:center;"
  >
    {% csrf_token %}
    <input
      type="text"
      name="question"
      class="input"
      placeholder="Ask about your spending, trends, largest expenses, or budgets..."
      required
      autocomplete="off"
    >
    <button type="submit" class="btn btn-primary">Ask</button>
    <span id="chat-spinner" class="htmx-indicator muted" style="font-size:0.85rem;">Thinking...</span>
  </form>
</div>
<style>
  .htmx-indicator { display: none; }
  .htmx-request .htmx-indicator, .htmx-request.htmx-indicator { display: inline; }
</style>
{% endblock %}
```

## `apps/finance/templates/finance/category_list.html`

```html
{% extends "base.html" %}
{% block title %}Categories & Budgets - Spend Sense{% endblock %}
{% block content %}
<div class="toolbar">
  <h1 style="margin:0; font-size:1.5rem;">Categories &amp; Budgets</h1>
</div>

<div class="card" style="margin-bottom:1rem;">
  <h2 style="margin-top:0; font-size:1.05rem;">Add Category</h2>
  <form
    method="post"
    action="{% url 'finance:category_create' %}"
    hx-post="{% url 'finance:category_create' %}"
    hx-target="#category-table"
    hx-swap="outerHTML"
    hx-on::after-request="if(event.detail.successful){ this.reset(); }"
    style="display:flex; gap:0.75rem; flex-wrap:wrap; align-items:end;"
  >
    {% csrf_token %}
    <div style="flex:1; min-width:180px;">
      <label class="muted" style="font-size:0.8rem;">Name</label>
      {{ form.name }}
    </div>
    <div style="width:160px;">
      <label class="muted" style="font-size:0.8rem;">Monthly Budget</label>
      {{ form.monthly_budget }}
    </div>
    <button type="submit" class="btn btn-primary">+ Add</button>
  </form>
  {% if form.errors %}
    <div style="color:var(--danger); font-size:0.85rem; margin-top:0.5rem;">
      {% for field, errs in form.errors.items %}{{ errs|join:", " }} {% endfor %}
    </div>
  {% endif %}
</div>

<div class="card">
  {% include "finance/partials/category_table.html" %}
</div>
{% endblock %}
```

## `apps/finance/templates/finance/csv_import.html`

```html
{% extends "base.html" %}
{% block title %}Import Bank CSV - Spend Sense{% endblock %}
{% block content %}
<div class="card" style="max-width: 640px; margin: 1rem auto;">
  <h1 style="margin-top:0; font-size:1.4rem;">Import Bank Statement CSV</h1>
  <p class="muted">
    Upload a CSV file with columns <code>date</code>, <code>description</code>, and <code>amount</code>.
    Duplicate rows are skipped automatically using a deterministic SHA-256 hash.
  </p>

  <form method="post" enctype="multipart/form-data">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit" class="btn btn-primary">Import &amp; Categorize</button>
  </form>

  {% if summary %}
    <div class="card" style="margin-top:1.25rem; background:#f9fafb;">
      <h2 style="margin-top:0; font-size:1.1rem;">Import Summary</h2>
      <ul style="margin:0; padding-left:1.2rem;">
        <li><strong>Rows imported:</strong> {{ summary.rows_imported }}</li>
        <li><strong>Duplicates skipped:</strong> {{ summary.duplicates_skipped }}</li>
        {% if summary.income_skipped %}
          <li><strong>Income/deposit rows skipped:</strong> {{ summary.income_skipped }}</li>
        {% endif %}
        <li><strong>Rows queued for categorization:</strong> {{ summary.rows_queued }} ({{ summary.batches_queued }} batch{{ summary.batches_queued|pluralize:"es" }})</li>
      </ul>
      {% if summary.errors %}
        <div style="margin-top:0.75rem; color:var(--danger); font-size:0.9rem;">
          <strong>Skipped invalid rows:</strong>
          <ul style="margin:0.25rem 0 0; padding-left:1.2rem;">
            {% for err in summary.errors %}
              <li>{{ err }}</li>
            {% endfor %}
          </ul>
        </div>
      {% endif %}
    </div>
  {% endif %}
</div>
{% endblock %}
```

## `apps/finance/templates/finance/partials/category_edit_row.html`

```html
<tr id="cat-row-{{ category.id }}">
  <td>
    {{ form.name }}
    {% if form.name.errors %}
      <div style="color:var(--danger); font-size:0.78rem;">{{ form.name.errors|join:", " }}</div>
    {% endif %}
  </td>
  <td class="num">
    {{ form.monthly_budget }}
    {% if form.monthly_budget.errors %}
      <div style="color:var(--danger); font-size:0.78rem;">{{ form.monthly_budget.errors|join:", " }}</div>
    {% endif %}
  </td>
  <td style="text-align:right; white-space:nowrap;">
    <button
      type="button"
      class="btn btn-sm btn-primary"
      hx-post="{% url 'finance:category_edit' category.id %}"
      hx-include="closest tr"
      hx-target="#cat-row-{{ category.id }}"
      hx-swap="outerHTML"
    >Save</button>
    <button
      type="button"
      class="btn btn-sm"
      hx-get="{% url 'finance:category_edit' category.id %}?cancel=1"
      hx-target="#cat-row-{{ category.id }}"
      hx-swap="outerHTML"
    >Cancel</button>
  </td>
</tr>
```

## `apps/finance/templates/finance/partials/category_row.html`

```html
<tr id="cat-row-{{ category.id }}">
  <td>{{ category.name }}</td>
  <td class="num">
    {% if category.monthly_budget is not None %}
      {{ category.monthly_budget }}
    {% else %}
      <span class="muted">—</span>
    {% endif %}
  </td>
  <td style="text-align:right; white-space:nowrap;">
    <button
      type="button"
      class="btn btn-sm"
      hx-get="{% url 'finance:category_edit' category.id %}"
      hx-target="#cat-row-{{ category.id }}"
      hx-swap="outerHTML"
    >Edit</button>
    <button
      type="button"
      class="btn btn-sm btn-danger"
      hx-delete="{% url 'finance:category_delete' category.id %}"
      hx-target="#category-table"
      hx-swap="outerHTML"
      hx-confirm="Delete category '{{ category.name }}'? Transactions in it will become Uncategorized."
    >Delete</button>
  </td>
</tr>
```

## `apps/finance/templates/finance/partials/category_table.html`

```html
<div id="category-table">
  {% if create_error %}
    <div style="color:var(--danger); font-size:0.85rem; margin-bottom:0.75rem;">
      {% for field, errs in create_error.items %}{{ errs|join:", " }} {% endfor %}
    </div>
  {% endif %}

  {% if categories %}
    <table>
      <thead>
        <tr>
          <th>Category</th>
          <th class="num">Monthly Budget</th>
          <th style="text-align:right;">Actions</th>
        </tr>
      </thead>
      <tbody>
        {% for category in categories %}
          {% include "finance/partials/category_row.html" with category=category %}
        {% endfor %}
      </tbody>
    </table>
  {% else %}
    <p class="muted" style="margin:0;">No categories yet. Add one above to track monthly budgets and improve CSV categorization.</p>
  {% endif %}
</div>
```

## `apps/finance/templates/finance/partials/chat_exchange.html`

```html
<div style="display:flex; flex-direction:column; gap:0.45rem;">
  {% if question %}
    <div style="align-self:flex-end; background:#eff6ff; border:1px solid #bfdbfe; border-radius:10px; padding:0.6rem 0.9rem; max-width:85%;">
      <strong>You:</strong> {{ question }}
    </div>
  {% endif %}

  {% if error %}
    <div style="align-self:flex-start; background:var(--danger-bg); color:var(--danger); border:1px solid #fecaca; border-radius:10px; padding:0.6rem 0.9rem; max-width:85%;">
      {{ error }}
    </div>
  {% else %}
    <div style="align-self:flex-start; background:#f9fafb; border:1px solid var(--border); border-radius:10px; padding:0.65rem 0.95rem; max-width:85%;">
      <div><strong>Assistant:</strong> {{ answer|linebreaksbr }}</div>
      {% if tools_used %}
        <div class="muted" style="font-size:0.78rem; margin-top:0.4rem;">
          Data sources: {{ tools_used|join:", " }}
        </div>
      {% endif %}
    </div>
  {% endif %}
</div>
```

## `apps/finance/templates/finance/partials/receipt_review_panel.html`

```html
<div
  id="receipt-review-panel"
  {% if receipt.status == "PENDING" %}
    hx-get="{% url 'finance:receipt_detail' receipt.id %}?partial=status"
    hx-trigger="every 3s"
    hx-swap="outerHTML"
  {% endif %}
>
  <div class="toolbar" style="margin-bottom:0.75rem;">
    <div>
      <strong>Merchant:</strong> {{ receipt.merchant_name|default:"—" }} &nbsp;|&nbsp;
      <strong>Date:</strong> {{ receipt.transaction_date|default:"—" }} &nbsp;|&nbsp;
      <strong>Total:</strong>
      {% if receipt.total_amount is not None %}
        {{ receipt.currency }} {{ receipt.total_amount }}
      {% else %}
        —
      {% endif %}
    </div>
    <span class="badge badge-{{ receipt.status }}">{{ receipt.get_status_display }}</span>
  </div>

  {% if receipt.status == "PENDING" %}
    <p class="muted">Extracting line items from your receipt. This view will update automatically...</p>
  {% elif receipt.status == "FAILED" %}
    <p style="color:var(--danger);">AI extraction failed for this receipt. Please re-upload a clearer image.</p>
  {% endif %}

  {% include "finance/partials/transaction_table.html" %}
</div>
{% if is_polling %}
  <h1 id="receipt-header-title" hx-swap-oob="true" style="margin:0.25rem 0 0; font-size:1.45rem;">
    {{ receipt.merchant_name|default:"Receipt Review" }}
  </h1>
  <span id="receipt-header-status" hx-swap-oob="true" class="badge badge-{{ receipt.status }}">{{ receipt.get_status_display }}</span>
{% endif %}
```

## `apps/finance/templates/finance/partials/transaction_edit_row.html`

```html
<tr id="tx-row-{{ tx.id }}">
  {% if show_meta %}
    <td style="white-space:nowrap;">{{ tx.transaction_date|date:"Y-m-d" }}</td>
  {% endif %}
  <td>
    {% if show_meta %}<input type="hidden" name="context" value="list">{% endif %}
    {{ form.description }}
    {% if form.description.errors %}
      <div style="color:var(--danger); font-size:0.78rem;">{{ form.description.errors|join:", " }}</div>
    {% endif %}
  </td>
  {% if show_meta %}
    <td class="muted" style="white-space:nowrap;">
      {% if tx.receipt_id %}
        <a href="{% url 'finance:receipt_detail' tx.receipt_id %}">{{ tx.receipt.merchant_name|default:"Receipt" }}</a>
      {% elif tx.import_hash %}
        CSV
      {% else %}
        Manual
      {% endif %}
    </td>
  {% endif %}
  <td>
    {{ form.category }}
    {% if form.category.errors %}
      <div style="color:var(--danger); font-size:0.78rem;">{{ form.category.errors|join:", " }}</div>
    {% endif %}
  </td>
  <td class="num">
    {{ form.amount }}
    {% if form.amount.errors %}
      <div style="color:var(--danger); font-size:0.78rem;">{{ form.amount.errors|join:", " }}</div>
    {% endif %}
  </td>
  <td>
    {% if tx.is_verified %}
      <span class="badge badge-verified">Verified</span>
    {% else %}
      <span class="badge badge-unverified">Needs review</span>
    {% endif %}
  </td>
  <td style="text-align:right; white-space:nowrap;">
    <button
      type="button"
      class="btn btn-sm btn-primary"
      hx-post="{% url 'finance:transaction_edit' tx.id %}{% if show_meta %}?context=list{% endif %}"
      hx-include="closest tr"
      hx-target="#tx-row-{{ tx.id }}"
      hx-swap="outerHTML"
    >Save</button>
    <button
      type="button"
      class="btn btn-sm"
      hx-get="{% url 'finance:transaction_edit' tx.id %}?cancel=1{% if show_meta %}&context=list{% endif %}"
      hx-target="#tx-row-{{ tx.id }}"
      hx-swap="outerHTML"
    >Cancel</button>
  </td>
</tr>
```

## `apps/finance/templates/finance/partials/transaction_row.html`

```html
<tr id="tx-row-{{ tx.id }}">
  {% if show_meta %}
    <td style="white-space:nowrap;">{{ tx.transaction_date|date:"Y-m-d" }}</td>
  {% endif %}
  <td>{{ tx.description }}</td>
  {% if show_meta %}
    <td class="muted" style="white-space:nowrap;">
      {% if tx.receipt_id %}
        <a href="{% url 'finance:receipt_detail' tx.receipt_id %}">{{ tx.receipt.merchant_name|default:"Receipt" }}</a>
      {% elif tx.import_hash %}
        CSV
      {% else %}
        Manual
      {% endif %}
    </td>
  {% endif %}
  <td>{{ tx.category.name|default:"Uncategorized" }}</td>
  <td class="num">{{ tx.amount }}</td>
  <td>
    {% if tx.is_verified %}
      <span class="badge badge-verified">Verified</span>
    {% else %}
      <span class="badge badge-unverified">Needs review</span>
    {% endif %}
  </td>
  <td style="text-align:right; white-space:nowrap;">
    <button
      type="button"
      class="btn btn-sm"
      hx-get="{% url 'finance:transaction_edit' tx.id %}{% if show_meta %}?context=list{% endif %}"
      hx-target="#tx-row-{{ tx.id }}"
      hx-swap="outerHTML"
    >Edit</button>
    <button
      type="button"
      class="btn btn-sm btn-danger"
      hx-delete="{% url 'finance:transaction_delete' tx.id %}{% if show_meta %}?context=list{% endif %}"
      hx-target="{% if show_meta %}#tx-row-{{ tx.id }}{% else %}#transaction-table{% endif %}"
      hx-swap="outerHTML"
      hx-confirm="Delete this transaction?"
    >Delete</button>
  </td>
</tr>
```

## `apps/finance/templates/finance/partials/transaction_table.html`

```html
<div id="transaction-table">
  <div class="toolbar" style="margin-top:0.5rem;">
    <span class="muted">
      Line items: {{ verified_count }} / {{ total_count }} verified
      {% if transactions %}
        &middot; Items total: <strong>{{ receipt.currency }} {{ items_total|floatformat:2 }}</strong>
        {% if total_mismatch %}
          <span style="color:#b45309; font-weight:600;" title="Does not match receipt total {{ receipt.currency }} {{ receipt.total_amount|floatformat:2 }}">
            (mismatch vs {{ receipt.currency }} {{ receipt.total_amount|floatformat:2 }})
          </span>
        {% endif %}
      {% endif %}
    </span>
    {% if transactions %}
      <form
        method="post"
        action="{% url 'finance:receipt_verify_all' receipt.id %}"
        hx-post="{% url 'finance:receipt_verify_all' receipt.id %}"
        hx-target="#transaction-table"
        hx-swap="outerHTML"
        style="margin:0;"
      >
        {% csrf_token %}
        <button type="submit" class="btn btn-success btn-sm" {% if all_verified %}disabled{% endif %}>
          {% if all_verified %}All Verified{% else %}Verify All{% endif %}
        </button>
      </form>
    {% endif %}
  </div>

  {% if transactions %}
    <table>
      <thead>
        <tr>
          <th>Description</th>
          <th>Category</th>
          <th class="num">Amount</th>
          <th>Status</th>
          <th style="text-align:right;">Actions</th>
        </tr>
      </thead>
      <tbody>
        {% for tx in transactions %}
          {% include "finance/partials/transaction_row.html" with tx=tx %}
        {% endfor %}
      </tbody>
    </table>
  {% else %}
    <p class="muted" style="margin-bottom:0;">No extracted line items yet.</p>
  {% endif %}
</div>
```

## `apps/finance/templates/finance/receipt_detail.html`

```html
{% extends "base.html" %}
{% block title %}Review Receipt - Spend Sense{% endblock %}
{% block content %}
<div class="toolbar">
  <div>
    <a href="{% url 'finance:receipt_list' %}" class="muted" style="text-decoration:none;">&larr; Back to Receipts</a>
    <h1 id="receipt-header-title" style="margin:0.25rem 0 0; font-size:1.45rem;">
      {{ receipt.merchant_name|default:"Receipt Review" }}
    </h1>
  </div>
  <span id="receipt-header-status" class="badge badge-{{ receipt.status }}">{{ receipt.get_status_display }}</span>
</div>

<div class="split">
  <div class="card">
    <h2 style="margin-top:0; font-size:1rem;">Uploaded Image</h2>
    {% if receipt.image %}
      <img src="{{ receipt.image.url }}" alt="Receipt image" class="receipt-image">
    {% else %}
      <p class="muted">No image attached.</p>
    {% endif %}
  </div>

  <div class="card">
    {% include "finance/partials/receipt_review_panel.html" %}
  </div>
</div>
{% endblock %}
```

## `apps/finance/templates/finance/receipt_list.html`

```html
{% extends "base.html" %}
{% block title %}Receipts - Spend Sense{% endblock %}
{% block content %}
<div class="toolbar">
  <h1 style="margin:0; font-size:1.5rem;">Your Receipts</h1>
  <a href="{% url 'finance:receipt_upload' %}" class="btn btn-primary">+ Upload Receipt</a>
</div>

<div class="card">
  {% if receipts %}
    <table>
      <thead>
        <tr>
          <th>Merchant</th>
          <th>Date</th>
          <th class="num">Total</th>
          <th>Status</th>
          <th>Uploaded</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        {% for receipt in receipts %}
          <tr>
            <td>{{ receipt.merchant_name|default:"Processing..." }}</td>
            <td>{{ receipt.transaction_date|default:"—" }}</td>
            <td class="num">
              {% if receipt.total_amount is not None %}
                {{ receipt.currency }} {{ receipt.total_amount }}
              {% else %}
                —
              {% endif %}
            </td>
            <td><span class="badge badge-{{ receipt.status }}">{{ receipt.get_status_display }}</span></td>
            <td class="muted">{{ receipt.created_at|date:"Y-m-d H:i" }}</td>
            <td style="text-align:right;">
              <a class="btn btn-sm" href="{% url 'finance:receipt_detail' receipt.id %}">Review</a>
            </td>
          </tr>
        {% endfor %}
      </tbody>
    </table>
    {% if page_obj.has_other_pages %}
      <div class="toolbar" style="margin:1rem 0 0;">
        <span class="muted">Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}</span>
        <div style="display:flex; gap:0.5rem;">
          {% if page_obj.has_previous %}
            <a class="btn btn-sm" href="?page={{ page_obj.previous_page_number }}">&larr; Previous</a>
          {% endif %}
          {% if page_obj.has_next %}
            <a class="btn btn-sm" href="?page={{ page_obj.next_page_number }}">Next &rarr;</a>
          {% endif %}
        </div>
      </div>
    {% endif %}
  {% else %}
    <p class="muted" style="margin:0;">No receipts uploaded yet. Upload your first receipt to get started.</p>
  {% endif %}
</div>
{% endblock %}
```

## `apps/finance/templates/finance/receipt_upload.html`

```html
{% extends "base.html" %}
{% block title %}Upload Receipt - Spend Sense{% endblock %}
{% block content %}
<div class="card" style="max-width: 560px; margin: 1rem auto;">
  <h1 style="margin-top:0; font-size:1.4rem;">Upload a Receipt</h1>
  <p class="muted">Upload a clear photo or scan. We'll extract merchant details and line items asynchronously.</p>
  <form method="post" enctype="multipart/form-data">
    {% csrf_token %}
    {{ form.as_p }}
    <div style="display:flex; gap:0.75rem; margin-top:1rem;">
      <button type="submit" class="btn btn-primary">Upload &amp; Process</button>
      <a href="{% url 'finance:receipt_list' %}" class="btn">Cancel</a>
    </div>
  </form>
</div>
{% endblock %}
```

## `apps/finance/templates/finance/transaction_list.html`

```html
{% extends "base.html" %}
{% block title %}Transactions - Spend Sense{% endblock %}
{% block content %}
<div class="toolbar">
  <h1 style="margin:0; font-size:1.5rem;">All Transactions</h1>
  <div style="display:flex; gap:0.5rem;">
    <a href="{% url 'finance:receipt_upload' %}" class="btn btn-sm">+ Upload Receipt</a>
    <a href="{% url 'finance:csv_import' %}" class="btn btn-sm">+ Import CSV</a>
  </div>
</div>

<div class="card" style="margin-bottom:1rem;">
  <form method="get" style="display:grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap:0.75rem; align-items:end;">
    <div>
      <label class="muted" style="font-size:0.8rem;">Search</label>
      <input type="text" name="q" value="{{ filters.q }}" class="input" placeholder="Description or merchant">
    </div>
    <div>
      <label class="muted" style="font-size:0.8rem;">Category</label>
      <select name="category" class="input">
        <option value="">All categories</option>
        <option value="uncategorized" {% if filters.category == "uncategorized" %}selected{% endif %}>Uncategorized</option>
        {% for cat in categories %}
          <option value="{{ cat.id }}" {% if filters.category == cat.id|stringformat:"s" %}selected{% endif %}>{{ cat.name }}</option>
        {% endfor %}
      </select>
    </div>
    <div>
      <label class="muted" style="font-size:0.8rem;">Start date</label>
      <input type="date" name="start_date" value="{{ filters.start_date }}" class="input">
    </div>
    <div>
      <label class="muted" style="font-size:0.8rem;">End date</label>
      <input type="date" name="end_date" value="{{ filters.end_date }}" class="input">
    </div>
    <div>
      <label class="muted" style="font-size:0.8rem;">Status</label>
      <select name="status" class="input">
        <option value="">All</option>
        <option value="verified" {% if filters.status == "verified" %}selected{% endif %}>Verified</option>
        <option value="unverified" {% if filters.status == "unverified" %}selected{% endif %}>Needs review</option>
      </select>
    </div>
    <div style="display:flex; gap:0.4rem;">
      <button type="submit" class="btn btn-primary">Filter</button>
      <a href="{% url 'finance:transaction_list' %}" class="btn">Reset</a>
    </div>
  </form>
</div>

<div class="card">
  {% if transactions %}
    <table>
      <thead>
        <tr>
          <th>Date</th>
          <th>Description</th>
          <th>Source</th>
          <th>Category</th>
          <th class="num">Amount</th>
          <th>Status</th>
          <th style="text-align:right;">Actions</th>
        </tr>
      </thead>
      <tbody>
        {% for tx in transactions %}
          {% include "finance/partials/transaction_row.html" with tx=tx show_meta=True %}
        {% endfor %}
      </tbody>
    </table>

    {% if page_obj.has_other_pages %}
      <div class="toolbar" style="margin:1rem 0 0;">
        <span class="muted">Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}</span>
        <div style="display:flex; gap:0.5rem;">
          {% if page_obj.has_previous %}
            <a class="btn btn-sm" href="?page={{ page_obj.previous_page_number }}{% if querystring %}&{{ querystring }}{% endif %}">&larr; Previous</a>
          {% endif %}
          {% if page_obj.has_next %}
            <a class="btn btn-sm" href="?page={{ page_obj.next_page_number }}{% if querystring %}&{{ querystring }}{% endif %}">Next &rarr;</a>
          {% endif %}
        </div>
      </div>
    {% endif %}
  {% else %}
    <p class="muted" style="margin:0;">No transactions match your current filters.</p>
  {% endif %}
</div>
{% endblock %}
```

## `apps/finance/test_security.py`

```python
import io
import json
import tempfile
from datetime import date
from decimal import Decimal, InvalidOperation
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image
from pydantic import ValidationError as PydanticValidationError

from apps.finance.agent_tools import (
    MAX_TOOL_ARGS_LENGTH,
    execute_tool_call,
    get_budget_status,
    get_largest_expenses,
    get_monthly_trend,
    get_spending_by_category,
)
from apps.finance.assistant import MAX_QUESTION_LENGTH, run_budget_assistant
from apps.finance.csv_import import (
    MAX_CSV_BYTES,
    MAX_CSV_ROWS,
    CSVImportError,
    _parse_amount,
    parse_and_import_csv,
)
from apps.finance.forms import (
    CategoryForm,
    CSVUploadForm,
    ReceiptUploadForm,
    TransactionEditForm,
)
from apps.finance.llm import (
    MAX_IMAGE_BYTES,
    MAX_LLM_RESPONSE_BYTES,
    LLMConfigurationError,
    LLMRequestError,
    call_chat_completions,
    encode_image_as_data_uri,
)
from apps.finance.models import Category, Receipt, Transaction
from apps.finance.schemas import ReceiptExtractionSchema
from apps.finance.tasks import categorize_transactions_batch, process_receipt_image
from apps.users.forms import SignUpForm

User = get_user_model()


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color="white").save(buf, format="PNG")
    return buf.getvalue()


@override_settings(ALLOWED_HOSTS=["testserver", "localhost"])
class SecurityAndEdgeCaseTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            username="alice", email="alice@example.com", password="StrongPassword!1"
        )
        self.bob = User.objects.create_user(
            username="bob", email="bob@example.com", password="StrongPassword!2"
        )
        self.cat_alice = Category.objects.create(
            user=self.alice, name="Dining", monthly_budget=Decimal("200.00")
        )
        self.cat_bob = Category.objects.create(
            user=self.bob, name="Dining", monthly_budget=Decimal("500.00")
        )
        self.client = Client()

    def test_all_endpoints_require_authentication(self):
        receipt = Receipt.objects.create(
            user=self.alice,
            image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
        )
        tx = Transaction.objects.create(
            user=self.alice,
            receipt=receipt,
            category=self.cat_alice,
            description="Secret",
            amount=Decimal("10.00"),
            transaction_date=date(2026, 12, 1),
        )
        urls = [
            ("GET", reverse("finance:receipt_list")),
            ("GET", reverse("finance:receipt_upload")),
            ("GET", reverse("finance:receipt_detail", args=[receipt.id])),
            ("POST", reverse("finance:receipt_verify_all", args=[receipt.id])),
            ("GET", reverse("finance:transaction_list")),
            ("GET", reverse("finance:transaction_edit", args=[tx.id])),
            ("POST", reverse("finance:transaction_delete", args=[tx.id])),
            ("GET", reverse("finance:category_list")),
            ("POST", reverse("finance:category_create")),
            ("GET", reverse("finance:category_edit", args=[self.cat_alice.id])),
            ("POST", reverse("finance:category_delete", args=[self.cat_alice.id])),
            ("GET", reverse("finance:csv_import")),
            ("GET", reverse("finance:budget_assistant")),
            ("POST", reverse("finance:budget_assistant_ask")),
        ]
        for method, url in urls:
            resp = self.client.get(url) if method == "GET" else self.client.post(url)
            self.assertEqual(resp.status_code, 302, f"Expected redirect for {method} {url}")
            self.assertIn(reverse("login"), resp.headers["Location"])

    def test_csrf_protection_enforced_on_mutating_endpoints(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.alice)
        mutating_urls = [
            ("POST", reverse("finance:receipt_upload")),
            ("POST", reverse("finance:csv_import")),
            ("POST", reverse("finance:category_create")),
            ("POST", reverse("finance:budget_assistant_ask")),
            ("DELETE", reverse("finance:category_delete", args=[self.cat_alice.id])),
        ]
        for method, url in mutating_urls:
            resp = csrf_client.post(url) if method == "POST" else csrf_client.delete(url)
            self.assertEqual(resp.status_code, 403, f"Expected 403 CSRF failure for {method} {url}")

    def test_xss_payloads_are_escaped_in_templates(self):
        xss = "<script>alert('xss')</script>"
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                merchant_name=xss,
                status=Receipt.Status.PROCESSED,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            cat_xss = Category.objects.create(user=self.alice, name=xss)
            Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=cat_xss,
                description=xss,
                amount=Decimal("12.34"),
                transaction_date=date(2026, 12, 1),
            )
            self.client.force_login(self.alice)

            for url in (
                reverse("finance:receipt_detail", args=[receipt.id]),
                reverse("finance:transaction_list"),
                reverse("finance:category_list"),
            ):
                resp = self.client.get(url)
                self.assertEqual(resp.status_code, 200)
                self.assertNotContains(resp, xss)
                self.assertContains(resp, "&lt;script&gt;")

            with patch(
                "apps.finance.assistant.call_chat_completions",
                return_value={"choices": [{"message": {"content": f"Result:\n{xss}"}}]},
            ):
                chat_resp = self.client.post(
                    reverse("finance:budget_assistant_ask"),
                    {"question": xss},
                    HTTP_HX_REQUEST="true",
                )
            self.assertEqual(chat_resp.status_code, 200)
            self.assertNotContains(chat_resp, xss)
            self.assertContains(chat_resp, "&lt;script&gt;")

    def test_http_security_headers(self):
        self.client.force_login(self.alice)
        resp = self.client.get(reverse("finance:receipt_list"))
        self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(resp.headers.get("Referrer-Policy"), "same-origin")

    def test_file_upload_validation_and_size_limits(self):
        # Reject SVG disguised as image
        svg = SimpleUploadedFile("evil.svg", b"<svg onload=alert(1)></svg>", content_type="image/svg+xml")
        form_svg = ReceiptUploadForm(files={"image": svg})
        self.assertFalse(form_svg.is_valid())

        # Reject oversized receipt image
        big_png = SimpleUploadedFile(
            "big.png", _make_png_bytes(), content_type="image/png"
        )
        big_png.size = MAX_IMAGE_BYTES + 1
        form_big = ReceiptUploadForm(files={"image": big_png})
        self.assertFalse(form_big.is_valid())

        # Reject oversized image in encode_image_as_data_uri
        with self.assertRaises(ValueError):
            encode_image_as_data_uri(b"x" * (MAX_IMAGE_BYTES + 1), filename="a.png")

        # Reject oversized CSV in form and parser
        big_csv = SimpleUploadedFile("big.csv", b"date,description,amount\n", content_type="text/csv")
        big_csv.size = MAX_CSV_BYTES + 1
        self.assertFalse(CSVUploadForm(files={"file": big_csv}).is_valid())

        with self.assertRaises(CSVImportError):
            parse_and_import_csv(
                self.alice,
                io.BytesIO(b"a" * (MAX_CSV_BYTES + 1)),
            )

        # Reject CSV exceeding max row count
        many_rows = "date,description,amount\n" + (
            "2026-11-01,Item,1.00\n" * (MAX_CSV_ROWS + 2)
        )
        with self.assertRaises(CSVImportError):
            parse_and_import_csv(self.alice, io.BytesIO(many_rows.encode("utf-8")))

    def test_decimal_validation_forms_and_schemas(self):
        for bad in ("NaN", "Infinity", "-Infinity", "999999999999.99", ""):
            with self.assertRaises(InvalidOperation):
                _parse_amount(bad)

        with self.assertRaises(PydanticValidationError):
            ReceiptExtractionSchema(
                merchant_name="Shop",
                transaction_date="2026-12-01",
                total_amount=Decimal("NaN"),
                currency="USD",
            )
        with self.assertRaises(PydanticValidationError):
            ReceiptExtractionSchema(
                merchant_name="Shop",
                transaction_date="2026-12-01",
                total_amount=Decimal("999999999999.00"),
                currency="USD",
            )
        with self.assertRaises(PydanticValidationError):
            ReceiptExtractionSchema(
                merchant_name="Shop",
                transaction_date="2026-12-01",
                total_amount=Decimal("10.00"),
                currency="12$",
            )

        # Negative monthly budget rejected
        cat_form = CategoryForm(
            {"name": "Pets", "monthly_budget": "-10.00"},
            user=self.alice,
        )
        self.assertFalse(cat_form.is_valid())

        # Whitespace-only transaction description rejected
        tx = Transaction.objects.create(
            user=self.alice,
            category=self.cat_alice,
            description="Ok",
            amount=Decimal("5.00"),
            transaction_date=date(2026, 12, 1),
        )
        tx_form = TransactionEditForm(
            {"description": "   ", "amount": "5.00", "category": self.cat_alice.id},
            instance=tx,
            user=self.alice,
        )
        self.assertFalse(tx_form.is_valid())

        # Case-insensitive email uniqueness in SignUpForm
        signup_form = SignUpForm(
            {
                "username": "alice2",
                "email": "ALICE@EXAMPLE.COM",
                "default_currency": "USD",
                "password1": "Str0ngPass!999",
                "password2": "Str0ngPass!999",
            }
        )
        self.assertFalse(signup_form.is_valid())
        self.assertIn("email", signup_form.errors)

    def test_llm_ssrf_guard_and_response_size_cap(self):
        with override_settings(LLM_API_KEY="secret", LLM_BASE_URL="file:///etc/passwd"):
            with self.assertRaises(LLMConfigurationError):
                call_chat_completions([{"role": "user", "content": "hi"}])

        with override_settings(LLM_API_KEY="secret", LLM_BASE_URL="ftp://example.com/v1"):
            with self.assertRaises(LLMConfigurationError):
                call_chat_completions([{"role": "user", "content": "hi"}])

        class HugeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                return b"{" + b"a" * (MAX_LLM_RESPONSE_BYTES + 10)

        with (
            override_settings(LLM_API_KEY="secret", LLM_BASE_URL="https://api.example.com/v1"),
            patch("apps.finance.llm.request.urlopen", return_value=HugeResp()),
        ):
            with self.assertRaises(LLMRequestError):
                call_chat_completions([{"role": "user", "content": "hi"}])

    def test_assistant_hides_upstream_errors_and_enforces_limits(self):
        with patch(
            "apps.finance.assistant.call_chat_completions",
            side_effect=LLMRequestError("HTTP 401: leaked-internal-token-xyz"),
        ):
            reply = run_budget_assistant(self.alice, "What did I spend?")
        self.assertIsNotNone(reply.error)
        self.assertNotIn("leaked-internal-token-xyz", reply.error)
        self.assertNotIn("401", reply.error)

        # Oversized question rejected by both function and view
        long_q = "a" * (MAX_QUESTION_LENGTH + 1)
        self.assertIsNotNone(run_budget_assistant(self.alice, long_q).error)
        self.client.force_login(self.alice)
        resp = self.client.post(
            reverse("finance:budget_assistant_ask"),
            {"question": long_q},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp.status_code, 400)

        # Malformed non-dict tool_calls entries don't crash the loop
        with patch(
            "apps.finance.assistant.call_chat_completions",
            side_effect=[
                {"choices": [{"message": {"content": "", "tool_calls": ["bad", None]}}]},
                {"choices": [{"message": {"content": "Recovered cleanly."}}]},
            ],
        ):
            reply2 = run_budget_assistant(self.alice, "Hi")
        self.assertEqual(reply2.answer, "Recovered cleanly.")

    def test_agent_tools_reject_malformed_and_spoofed_arguments(self):
        self.assertIn("error", execute_tool_call(self.alice, "drop_tables", "{}"))
        self.assertIn("error", execute_tool_call(self.alice, "get_largest_expenses", "[1, 2]"))
        self.assertIn("error", execute_tool_call(self.alice, "get_largest_expenses", "42"))
        self.assertIn("error", execute_tool_call(self.alice, "get_largest_expenses", "{bad"))
        self.assertIn("error", execute_tool_call(self.alice, "get_largest_expenses", ["x"]))
        self.assertIn(
            "error",
            execute_tool_call(self.alice, "get_largest_expenses", "x" * (MAX_TOOL_ARGS_LENGTH + 1)),
        )

        # Boolean integers and out-of-range dates rejected
        self.assertIn("error", execute_tool_call(self.alice, "get_monthly_trend", {"months": True}))
        self.assertIn("error", execute_tool_call(self.alice, "get_largest_expenses", {"limit": False}))
        self.assertIn("error", execute_tool_call(self.alice, "get_budget_status", {"year": 0}))
        self.assertIn("error", execute_tool_call(self.alice, "get_budget_status", {"year": 9999}))
        self.assertIn("error", execute_tool_call(self.alice, "get_budget_status", {"month": 13}))
        self.assertIn("error", execute_tool_call(self.alice, "get_budget_status", {"month": True}))

        with self.assertRaises(ValueError):
            get_monthly_trend(self.alice, months=True)
        with self.assertRaises(ValueError):
            get_largest_expenses(self.alice, limit=True)
        with self.assertRaises(ValueError):
            get_budget_status(self.alice, year=1800, month=1)

        # Reversed date range returns empty safely
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_alice,
            description="Meal",
            amount=Decimal("25.00"),
            transaction_date=date(2026, 11, 10),
        )
        self.assertEqual(
            get_spending_by_category(self.alice, "2026-12-31", "2026-01-01"),
            [],
        )

        # Spoofed kwargs cannot override server-injected user
        Transaction.objects.create(
            user=self.bob,
            category=self.cat_bob,
            description="Bob Secret Jet",
            amount=Decimal("8888.00"),
            transaction_date=date(2026, 11, 10),
        )
        res = execute_tool_call(
            self.alice,
            "get_largest_expenses",
            {"user": self.bob.id, "user_id": self.bob.id, "limit": 10},
        )
        self.assertTrue(all("Bob" not in row["description"] for row in res))

    def test_db_level_case_insensitive_category_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Category.objects.create(user=self.alice, name="dining")
        # Another user can still have the same name (already created in setUp)
        self.assertTrue(Category.objects.filter(user=self.bob, name="Dining").exists())

    def test_process_receipt_invalid_uuid_and_overlong_fields(self):
        self.assertEqual(process_receipt_image("not-a-valid-uuid"), "MISSING")

        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "M" * 400,
                    "transaction_date": "2026-11-15",
                    "total_amount": "50.00",
                    "currency": "usd",
                    "items": [
                        {
                            "description": "D" * 400,
                            "amount": "50.00",
                            "suggested_category": "C" * 150,
                        }
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                status = process_receipt_image(str(receipt.id))

            receipt.refresh_from_db()
            self.assertEqual(status, Receipt.Status.PROCESSED)
            self.assertEqual(len(receipt.merchant_name), 255)
            self.assertEqual(receipt.currency, "USD")
            tx = Transaction.objects.get(receipt=receipt)
            self.assertEqual(len(tx.description), 255)
            self.assertEqual(len(tx.category.name), 100)

    def test_csv_long_description_dedup_and_cross_user_batch_isolation(self):
        long_desc = "X" * 320
        csv_text = (
            "date,description,amount\n"
            f"2026-11-01,{long_desc},15.00\n"
            f"2026-11-01,{long_desc},15.00\n"
            "2026-11-02,Good Row,NaN\n"
            "not-a-date,Bad Date Row,5.00\n"
        )
        res = parse_and_import_csv(
            self.alice,
            io.BytesIO(csv_text.encode("utf-8-sig")),
        )
        self.assertEqual(res.rows_imported, 1)
        self.assertEqual(res.duplicates_skipped, 1)
        self.assertEqual(len(res.errors), 2)

        # Re-upload detects duplicate even though description was truncated to 255 chars
        res2 = parse_and_import_csv(self.alice, io.BytesIO(csv_text.encode("utf-8")))
        self.assertEqual(res2.rows_imported, 0)
        self.assertEqual(res2.duplicates_skipped, 2)

        # Cross-user batch categorization cannot touch Bob's transaction
        bob_tx = Transaction.objects.create(
            user=self.bob,
            category=None,
            description="Bob Uncategorized",
            amount=Decimal("20.00"),
            transaction_date=date(2026, 11, 5),
        )
        updated = categorize_transactions_batch(self.alice.id, [bob_tx.id])
        self.assertEqual(updated, 0)
        bob_tx.refresh_from_db()
        self.assertIsNone(bob_tx.category)

    def test_transaction_list_query_param_hardening(self):
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_alice,
            description="Normal Lunch",
            amount=Decimal("18.00"),
            transaction_date=date(2026, 12, 1),
        )
        Transaction.objects.create(
            user=self.bob,
            category=self.cat_bob,
            description="Bob Secret Lunch",
            amount=Decimal("99.00"),
            transaction_date=date(2026, 12, 1),
        )
        self.client.force_login(self.alice)

        # Huge bigint-overflow category ID must not 500
        resp1 = self.client.get(reverse("finance:transaction_list"), {"category": "9" * 50})
        self.assertEqual(resp1.status_code, 200)
        self.assertNotContains(resp1, "Bob Secret Lunch")

        # SQLi-like search query stays parameterized and isolated
        resp2 = self.client.get(reverse("finance:transaction_list"), {"q": "' OR 1=1 --"})
        self.assertEqual(resp2.status_code, 200)
        self.assertNotContains(resp2, "Bob Secret Lunch")
        self.assertNotContains(resp2, "Normal Lunch")

        # Cross-user category ID yields empty result without leaking
        resp3 = self.client.get(
            reverse("finance:transaction_list"), {"category": str(self.cat_bob.id)}
        )
        self.assertEqual(resp3.status_code, 200)
        self.assertNotContains(resp3, "Bob Secret Lunch")
        self.assertNotContains(resp3, "Normal Lunch")
```

## `apps/finance/tests.py`

```python
import io
import json
import tempfile
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.finance.agent_tools import (
    TOOL_SCHEMAS,
    execute_tool_call,
    get_budget_status,
    get_largest_expenses,
    get_monthly_trend,
    get_spending_by_category,
)
from apps.finance.csv_import import _parse_amount
from apps.finance.llm import (
    _make_strict_schema,
    call_chat_completions,
    encode_image_as_data_uri,
)
from apps.finance.models import Category, Receipt, Transaction
from apps.finance.schemas import ReceiptExtractionSchema
from apps.finance.tasks import categorize_transactions_batch, process_receipt_image

User = get_user_model()


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color="white").save(buf, format="PNG")
    return buf.getvalue()


@override_settings(ALLOWED_HOSTS=["testserver", "localhost"])
class SpendSenseEndToEndTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            username="alice", email="alice@example.com", password="pw"
        )
        self.bob = User.objects.create_user(
            username="bob", email="bob@example.com", password="pw"
        )
        self.cat_dining = Category.objects.create(
            user=self.alice, name="Dining", monthly_budget=Decimal("200.00")
        )
        self.cat_groceries = Category.objects.create(
            user=self.alice, name="Groceries", monthly_budget=Decimal("400.00")
        )
        self.cat_bob = Category.objects.create(
            user=self.bob, name="Dining", monthly_budget=Decimal("500.00")
        )
        self.client = Client()

    def test_custom_user_defaults(self):
        self.assertEqual(self.alice.default_currency, "USD")
        self.assertEqual(self.alice.email, "alice@example.com")

    def test_receipt_extraction_atomic_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Fresh Market",
                    "transaction_date": "2026-11-15",
                    "total_amount": "35.50",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Apples",
                            "amount": "5.50",
                            "suggested_category": "groceries",
                        },
                        {
                            "description": "Steak",
                            "amount": "30.00",
                            "suggested_category": "Butcher",
                        },
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                result = process_receipt_image(str(receipt.id))

            receipt.refresh_from_db()
            self.assertEqual(result, Receipt.Status.PROCESSED)
            self.assertEqual(receipt.status, Receipt.Status.PROCESSED)
            self.assertEqual(receipt.merchant_name, "Fresh Market")
            self.assertEqual(Transaction.objects.filter(receipt=receipt).count(), 2)
            self.assertTrue(
                all(not t.is_verified for t in Transaction.objects.filter(receipt=receipt))
            )
            self.assertTrue(Category.objects.filter(user=self.alice, name="Butcher").exists())

            # Failure inside atomic block rolls back cleanly and sets FAILED
            receipt_fail = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r2.png", _make_png_bytes(), content_type="image/png"),
            )
            with (
                patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp),
                patch(
                    "apps.finance.tasks.Transaction.objects.bulk_create",
                    side_effect=RuntimeError("DB error"),
                ),
            ):
                result_fail = process_receipt_image(str(receipt_fail.id))

            receipt_fail.refresh_from_db()
            self.assertEqual(result_fail, Receipt.Status.FAILED)
            self.assertEqual(receipt_fail.status, Receipt.Status.FAILED)
            self.assertEqual(Transaction.objects.filter(receipt=receipt_fail).count(), 0)

    def test_upload_review_htmx_and_user_isolation(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            self.client.force_login(self.alice)
            with (
                patch("apps.finance.views.process_receipt_image.delay") as mock_delay,
                self.captureOnCommitCallbacks(execute=True),
            ):
                resp = self.client.post(
                    reverse("finance:receipt_upload"),
                    {
                        "image": SimpleUploadedFile(
                            "r.png", _make_png_bytes(), content_type="image/png"
                        )
                    },
                )
            self.assertEqual(resp.status_code, 302)
            receipt = Receipt.objects.get(user=self.alice)
            mock_delay.assert_called_once_with(str(receipt.id))

            tx1 = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=self.cat_groceries,
                description="Milk",
                amount=Decimal("4.50"),
                transaction_date=date(2026, 12, 1),
            )
            tx2 = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=None,
                description="Fee",
                amount=Decimal("1.00"),
                transaction_date=date(2026, 12, 1),
            )

            # Inline edit
            resp = self.client.post(
                reverse("finance:transaction_edit", args=[tx1.id]),
                {"description": "Oat Milk", "amount": "5.00", "category": self.cat_dining.id},
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 200)
            tx1.refresh_from_db()
            self.assertEqual(tx1.description, "Oat Milk")
            self.assertEqual(tx1.category, self.cat_dining)

            # Cross-user category injection blocked
            resp = self.client.post(
                reverse("finance:transaction_edit", args=[tx1.id]),
                {"description": "Bad", "amount": "5.00", "category": self.cat_bob.id},
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 422)

            # Delete & verify all
            resp = self.client.delete(
                reverse("finance:transaction_delete", args=[tx2.id]),
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(Transaction.objects.filter(pk=tx2.id).exists())

            resp = self.client.post(
                reverse("finance:receipt_verify_all", args=[receipt.id]),
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 200)
            tx1.refresh_from_db()
            self.assertTrue(tx1.is_verified)

            # Bob cannot access Alice's receipt or transactions
            self.client.force_login(self.bob)
            self.assertEqual(
                self.client.get(reverse("finance:receipt_detail", args=[receipt.id])).status_code,
                404,
            )
            self.assertEqual(
                self.client.get(reverse("finance:transaction_edit", args=[tx1.id])).status_code,
                404,
            )
            self.assertEqual(
                self.client.delete(reverse("finance:transaction_delete", args=[tx1.id])).status_code,
                404,
            )

    def test_csv_import_deduplication_and_batch_categorization(self):
        csv_bytes = (
            "date,description,amount\n"
            "2026-11-05,Cafe Latte,7.50\n"
            "2026-11-06,Whole Foods,88.10\n"
            "2026-11-06,Whole Foods,88.10\n"
        ).encode("utf-8")

        self.client.force_login(self.alice)
        with (
            patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay,
            self.captureOnCommitCallbacks(execute=True),
        ):
            resp = self.client.post(
                reverse("finance:csv_import"),
                {"file": SimpleUploadedFile("stmt.csv", csv_bytes, content_type="text/csv")},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Rows imported:</strong> 2")
        self.assertContains(resp, "Duplicates skipped:</strong> 1")
        queued_ids = mock_delay.call_args.args[1]
        self.assertEqual(len(queued_ids), 2)

        # Re-upload skips everything
        with (
            patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay2,
            self.captureOnCommitCallbacks(execute=True),
        ):
            resp2 = self.client.post(
                reverse("finance:csv_import"),
                {"file": SimpleUploadedFile("stmt.csv", csv_bytes, content_type="text/csv")},
            )
        self.assertContains(resp2, "Rows imported:</strong> 0")
        self.assertContains(resp2, "Duplicates skipped:</strong> 3")
        mock_delay2.assert_not_called()

        txs = {t.description: t for t in Transaction.objects.filter(user=self.alice)}
        fake_json = json.dumps(
            {
                "assignments": [
                    {"transaction_id": txs["Cafe Latte"].id, "category_name": "Dining"},
                    {"transaction_id": txs["Whole Foods"].id, "category_name": "Uncategorized"},
                ]
            }
        )
        with patch(
            "apps.finance.tasks.call_chat_completions",
            return_value={"choices": [{"message": {"content": fake_json}}]},
        ):
            updated = categorize_transactions_batch(self.alice.id, queued_ids)
        self.assertEqual(updated, 1)
        txs["Cafe Latte"].refresh_from_db()
        txs["Whole Foods"].refresh_from_db()
        self.assertEqual(txs["Cafe Latte"].category, self.cat_dining)
        self.assertIsNone(txs["Whole Foods"].category)

    def test_agent_tools_schema_and_isolation(self):
        # Verify user/user_id is NEVER exposed in any LLM tool schema
        for schema in TOOL_SCHEMAS:
            props = schema["function"]["parameters"].get("properties", {})
            self.assertNotIn("user", props)
            self.assertNotIn("user_id", props)

        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Bistro",
            amount=Decimal("120.00"),
            transaction_date=date(2026, 11, 10),
        )
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_groceries,
            description="Market",
            amount=Decimal("90.00"),
            transaction_date=date(2026, 12, 5),
        )
        # Bob's huge dining charge must never leak to Alice
        Transaction.objects.create(
            user=self.bob,
            category=self.cat_bob,
            description="Bob Yacht Dinner",
            amount=Decimal("9999.00"),
            transaction_date=date(2026, 11, 10),
        )

        by_cat = get_spending_by_category(self.alice, "2026-11-01", "2026-11-30")
        self.assertEqual(len(by_cat), 1)
        self.assertEqual(by_cat[0]["category"], "Dining")
        self.assertEqual(by_cat[0]["total_spent"], "120.00")

        trend = get_monthly_trend(self.alice, months=6)
        self.assertEqual({r["month"]: r["total_spent"] for r in trend}, {
            "2026-11": "120.00",
            "2026-12": "90.00",
        })

        largest = get_largest_expenses(self.alice, limit=5)
        self.assertEqual(len(largest), 2)
        self.assertEqual(largest[0]["description"], "Bistro")

        budget = {
            r["category"]: r for r in get_budget_status(self.alice, year=2026, month=11)
        }
        self.assertEqual(budget["Dining"]["spent"], "120.00")
        self.assertEqual(budget["Dining"]["remaining"], "80.00")
        self.assertFalse(budget["Dining"]["over_budget"])

        # Attempting to pass user_id via tool arguments is ignored; server injects Alice
        spoofed = execute_tool_call(
            self.alice,
            "get_largest_expenses",
            json.dumps({"user_id": self.bob.id, "limit": 5}),
        )
        self.assertTrue(all("Bob" not in row["description"] for row in spoofed))

    def test_budget_assistant_htmx_tool_calling_loop(self):
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Pasta Place",
            amount=Decimal("150.00"),
            transaction_date=date(2026, 11, 12),
        )

        first_response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "type": "function",
                                "function": {
                                    "name": "get_budget_status",
                                    "arguments": json.dumps({"year": 2026, "month": 11}),
                                },
                            }
                        ],
                    }
                }
            ]
        }
        second_response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "You spent $150.00 on Dining in November 2026 out of your $200.00 budget ($50.00 remaining).",
                    }
                }
            ]
        }

        self.client.force_login(self.alice)
        with patch(
            "apps.finance.assistant.call_chat_completions",
            side_effect=[first_response, second_response],
        ) as mock_llm:
            resp = self.client.post(
                reverse("finance:budget_assistant_ask"),
                {"question": "How much did I spend on dining last month compared to my budget?"},
                HTTP_HX_REQUEST="true",
            )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "$150.00")
        self.assertContains(resp, "get_budget_status")
        self.assertEqual(mock_llm.call_count, 2)

    def test_storage_agnostic_encoding_and_strict_json_schema(self):
        # Raw bytes + filename
        uri = encode_image_as_data_uri(b"abc", filename="receipt.png")
        self.assertTrue(uri.startswith("data:image/png;base64,"))

        # Storage-agnostic FieldFile-like object with no .path attribute
        class FakeFieldFile:
            name = "receipts/2026/12/sample.jpg"

            def open(self, mode="rb"):
                return io.BytesIO(b"jpeg-bytes")

        uri2 = encode_image_as_data_uri(FakeFieldFile())
        self.assertTrue(uri2.startswith("data:image/jpeg;base64,"))

        # Verify payload includes strict: True in json_schema
        captured = {}

        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                return json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode("utf-8")

        def fake_urlopen(req, timeout=None):
            captured["payload"] = json.loads(req.data.decode("utf-8"))
            return FakeResp()

        with (
            override_settings(LLM_API_KEY="test-key"),
            patch("apps.finance.llm.request.urlopen", side_effect=fake_urlopen),
        ):
            call_chat_completions(
                [{"role": "user", "content": "hi"}],
                response_schema=ReceiptExtractionSchema,
            )
        self.assertTrue(captured["payload"]["response_format"]["json_schema"]["strict"])

    def test_receipt_retry_preserves_verified_transactions(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            verified_tx = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=self.cat_groceries,
                description="Verified Item",
                amount=Decimal("10.00"),
                transaction_date=date(2026, 11, 1),
                is_verified=True,
            )
            unverified_tx = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=self.cat_groceries,
                description="Stale Unverified",
                amount=Decimal("5.00"),
                transaction_date=date(2026, 11, 1),
                is_verified=False,
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Corner Shop",
                    "transaction_date": "2026-11-01",
                    "total_amount": "12.00",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Fresh Item",
                            "amount": "12.00",
                            "suggested_category": "Groceries",
                        }
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                status = process_receipt_image(str(receipt.id))

            self.assertEqual(status, Receipt.Status.PROCESSED)
            self.assertTrue(Transaction.objects.filter(pk=verified_tx.pk).exists())
            self.assertFalse(Transaction.objects.filter(pk=unverified_tx.pk).exists())
            self.assertTrue(
                Transaction.objects.filter(receipt=receipt, description="Fresh Item").exists()
            )

    def test_csv_currency_symbols_and_expenses_negative_normalization(self):
        self.assertEqual(_parse_amount("$1,234.50"), Decimal("1234.50"))
        self.assertEqual(_parse_amount("€45.20"), Decimal("45.20"))
        self.assertEqual(_parse_amount("£19.99"), Decimal("19.99"))
        self.assertEqual(_parse_amount("₹500.00"), Decimal("500.00"))
        self.assertEqual(_parse_amount("($45.00)"), Decimal("-45.00"))

        csv_bytes = (
            "date,description,amount\n"
            "2026-11-01,Payroll Deposit,2500.00\n"
            "2026-11-02,Grocery Store,($45.00)\n"
            "2026-11-03,Coffee,-€6.75\n"
        ).encode("utf-8")

        self.client.force_login(self.alice)
        with (
            patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay,
            self.captureOnCommitCallbacks(execute=True),
        ):
            resp = self.client.post(
                reverse("finance:csv_import"),
                {
                    "file": SimpleUploadedFile("bank.csv", csv_bytes, content_type="text/csv"),
                    "expenses_negative": "on",
                },
            )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Rows imported:</strong> 2")
        self.assertContains(resp, "Income/deposit rows skipped:</strong> 1")
        mock_delay.assert_called_once()
        amounts = dict(
            Transaction.objects.filter(user=self.alice).values_list("description", "amount")
        )
        self.assertEqual(amounts["Grocery Store"], Decimal("45.00"))
        self.assertEqual(amounts["Coffee"], Decimal("6.75"))
        self.assertNotIn("Payroll Deposit", amounts)

    def test_htmx_oob_header_sync_4xx_script_and_receipt_pagination(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            for idx in range(22):
                Receipt.objects.create(
                    user=self.alice,
                    merchant_name=f"Store {idx}",
                    image=SimpleUploadedFile(
                        f"r{idx}.png", _make_png_bytes(), content_type="image/png"
                    ),
                )
            self.client.force_login(self.alice)
            page1 = self.client.get(reverse("finance:receipt_list"))
            self.assertEqual(page1.status_code, 200)
            self.assertContains(page1, "Page 1 of 2")
            self.assertContains(page1, "htmx:beforeSwap")

            page2 = self.client.get(reverse("finance:receipt_list") + "?page=2")
            self.assertEqual(page2.status_code, 200)
            self.assertContains(page2, "Page 2 of 2")

            receipt = Receipt.objects.filter(user=self.alice).first()
            poll = self.client.get(
                reverse("finance:receipt_detail", args=[receipt.id]) + "?partial=status",
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(poll.status_code, 200)
            self.assertContains(poll, 'id="receipt-header-title" hx-swap-oob="true"')
            self.assertContains(poll, 'id="receipt-header-status" hx-swap-oob="true"')

    def test_transactions_categories_and_signup_flows_and_isolation(self):
        tx_alice = Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Sushi Bar",
            amount=Decimal("64.00"),
            transaction_date=date(2026, 12, 2),
            is_verified=True,
        )
        tx_alice_uncat = Transaction.objects.create(
            user=self.alice,
            category=None,
            description="Hardware Store",
            amount=Decimal("22.00"),
            transaction_date=date(2026, 11, 20),
            is_verified=False,
        )
        Transaction.objects.create(
            user=self.bob,
            category=self.cat_bob,
            description="Bob Private Expense",
            amount=Decimal("555.00"),
            transaction_date=date(2026, 12, 2),
        )

        # Transactions list & filters
        self.client.force_login(self.alice)
        resp = self.client.get(reverse("finance:transaction_list"))
        self.assertContains(resp, "Sushi Bar")
        self.assertContains(resp, "Hardware Store")
        self.assertNotContains(resp, "Bob Private Expense")

        filtered = self.client.get(
            reverse("finance:transaction_list"),
            {"q": "sushi", "status": "verified", "category": self.cat_dining.id},
        )
        self.assertContains(filtered, "Sushi Bar")
        self.assertNotContains(filtered, "Hardware Store")

        # Delete via list context returns empty body (removes row in place)
        del_resp = self.client.delete(
            reverse("finance:transaction_delete", args=[tx_alice_uncat.id]) + "?context=list",
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(del_resp.content, b"")
        self.assertFalse(Transaction.objects.filter(pk=tx_alice_uncat.pk).exists())

        # Categories CRUD (HTMX)
        cat_page = self.client.get(reverse("finance:category_list"))
        self.assertContains(cat_page, "Dining")
        create_resp = self.client.post(
            reverse("finance:category_create"),
            {"name": "Travel", "monthly_budget": "350.00"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(create_resp.status_code, 200)
        travel = Category.objects.get(user=self.alice, name="Travel")
        self.assertEqual(travel.monthly_budget, Decimal("350.00"))

        edit_resp = self.client.post(
            reverse("finance:category_edit", args=[travel.id]),
            {"name": "Flights", "monthly_budget": "500.00"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(edit_resp.status_code, 200)
        travel.refresh_from_db()
        self.assertEqual(travel.name, "Flights")

        # Cross-user isolation on categories & transactions
        self.client.force_login(self.bob)
        self.assertEqual(
            self.client.get(reverse("finance:category_edit", args=[travel.id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.delete(reverse("finance:category_delete", args=[travel.id])).status_code,
            404,
        )
        bob_txs = self.client.get(reverse("finance:transaction_list"))
        self.assertNotContains(bob_txs, "Sushi Bar")
        self.assertContains(bob_txs, "Bob Private Expense")

        # Delete own category back as Alice
        self.client.force_login(self.alice)
        self.assertEqual(
            self.client.delete(
                reverse("finance:category_delete", args=[travel.id]),
                HTTP_HX_REQUEST="true",
            ).status_code,
            200,
        )
        self.assertFalse(Category.objects.filter(pk=travel.pk).exists())
        self.assertTrue(Transaction.objects.filter(pk=tx_alice.pk).exists())

        # Sign-Up flow creates custom User, logs in, and redirects
        self.client.logout()
        signup_resp = self.client.post(
            reverse("signup"),
            {
                "username": "carol",
                "email": "carol@example.com",
                "default_currency": "EUR",
                "password1": "Str0ngPass!123",
                "password2": "Str0ngPass!123",
            },
        )
        self.assertRedirects(signup_resp, reverse("finance:receipt_list"))
        carol = User.objects.get(username="carol")
        self.assertEqual(carol.email, "carol@example.com")
        self.assertEqual(carol.default_currency, "EUR")
        self.assertEqual(int(self.client.session["_auth_user_id"]), carol.id)

    def test_final_edge_case_fixes(self):
        # 1. OpenAI strict JSON schema requires every property on all object nodes
        schema = _make_strict_schema(ReceiptExtractionSchema)

        def _assert_all_required(node):
            if isinstance(node, dict):
                if node.get("type") == "object" and "properties" in node:
                    self.assertEqual(
                        set(node.get("required", [])),
                        set(node["properties"].keys()),
                    )
                    self.assertFalse(node.get("additionalProperties", True))
                for val in node.values():
                    _assert_all_required(val)
            elif isinstance(node, list):
                for item in node:
                    _assert_all_required(item)

        _assert_all_required(schema)

        # 2. Invalid date query params on /transactions/ return HTTP 200 without crashing
        self.client.force_login(self.alice)
        resp = self.client.get(
            reverse("finance:transaction_list"),
            {"start_date": "not-a-date", "end_date": "2026-99-99"},
        )
        self.assertEqual(resp.status_code, 200)

        # 3. Case-insensitive category uniqueness prevents "dining" when "Dining" exists
        dup_resp = self.client.post(
            reverse("finance:category_create"),
            {"name": "dining", "monthly_budget": "100.00"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(dup_resp.status_code, 422)
        self.assertContains(
            dup_resp,
            "You already have a category with this name.",
            status_code=422,
        )
        self.assertEqual(
            Category.objects.filter(user=self.alice, name__iexact="dining").count(),
            1,
        )

    def test_placeholder_receipt_date_uses_fallback_date(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Template Cafe",
                    "transaction_date": "MM/DD/YYYY",
                    "total_amount": "14.25",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Espresso",
                            "amount": "4.25",
                            "suggested_category": "Dining",
                        },
                        {
                            "description": "Pastry",
                            "amount": "10.00",
                            "suggested_category": "Dining",
                        },
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                result = process_receipt_image(str(receipt.id))

            receipt.refresh_from_db()
            self.assertEqual(result, Receipt.Status.PROCESSED)
            self.assertEqual(receipt.status, Receipt.Status.PROCESSED)
            self.assertIsNone(receipt.transaction_date)

            txs = list(Transaction.objects.filter(receipt=receipt))
            self.assertEqual(len(txs), 2)
            today = timezone.localdate()
            for tx in txs:
                self.assertEqual(tx.transaction_date, today)

    def test_receipt_extraction_captures_tax_and_reconciles_total(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Corner Market",
                    "transaction_date": "2026-12-10",
                    "total_amount": "15.65",
                    "tax_amount": "1.25",
                    "tip_amount": "0.00",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Sparkling Water",
                            "amount": "2.15",
                            "suggested_category": "Groceries",
                        },
                        {
                            "description": "Sandwich",
                            "amount": "8.75",
                            "suggested_category": "Dining",
                        },
                        {
                            "description": "Cookies",
                            "amount": "3.50",
                            "suggested_category": "Groceries",
                        },
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                result = process_receipt_image(str(receipt.id))

            receipt.refresh_from_db()
            self.assertEqual(result, Receipt.Status.PROCESSED)
            self.assertEqual(receipt.total_amount, Decimal("15.65"))

            txs = list(Transaction.objects.filter(receipt=receipt).order_by("id"))
            self.assertEqual(len(txs), 4)
            self.assertEqual(
                [tx.amount for tx in txs],
                [Decimal("2.15"), Decimal("8.75"), Decimal("3.50"), Decimal("1.25")],
            )
            self.assertEqual(sum(tx.amount for tx in txs), Decimal("15.65"))
            self.assertEqual(txs[-1].description, "Tax")
```

## `apps/finance/urls.py`

```python
from django.urls import path

from . import views

app_name = "finance"

urlpatterns = [
    path("", views.receipt_list, name="receipt_list"),
    path("receipts/upload/", views.receipt_upload, name="receipt_upload"),
    path("receipts/<uuid:receipt_id>/", views.receipt_detail, name="receipt_detail"),
    path(
        "receipts/<uuid:receipt_id>/verify-all/",
        views.receipt_verify_all,
        name="receipt_verify_all",
    ),
    path("transactions/", views.transaction_list, name="transaction_list"),
    path("transactions/<int:tx_id>/edit/", views.transaction_edit, name="transaction_edit"),
    path(
        "transactions/<int:tx_id>/delete/",
        views.transaction_delete,
        name="transaction_delete",
    ),
    path("categories/", views.category_list, name="category_list"),
    path("categories/create/", views.category_create, name="category_create"),
    path(
        "categories/<int:category_id>/edit/",
        views.category_edit,
        name="category_edit",
    ),
    path(
        "categories/<int:category_id>/delete/",
        views.category_delete,
        name="category_delete",
    ),
    path("imports/csv/", views.csv_import, name="csv_import"),
    path("assistant/", views.budget_assistant, name="budget_assistant"),
    path("assistant/ask/", views.budget_assistant_ask, name="budget_assistant_ask"),
]
```

## `apps/finance/views.py`

```python
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .assistant import MAX_QUESTION_LENGTH, run_budget_assistant
from .csv_import import CSVImportError, chunk_ids, parse_and_import_csv
from .forms import CategoryForm, CSVUploadForm, ReceiptUploadForm, TransactionEditForm
from .models import Category, Receipt, Transaction
from .tasks import categorize_transactions_batch, process_receipt_image


def _is_htmx(request) -> bool:
    return request.headers.get("HX-Request") == "true"


def _receipt_detail_context(user, receipt: Receipt) -> dict:
    transactions = (
        Transaction.objects.filter(user=user, receipt=receipt)
        .select_related("category")
        .order_by("id")
    )
    verified_count = sum(1 for tx in transactions if tx.is_verified)
    total_count = len(transactions)
    items_total = sum((tx.amount for tx in transactions), Decimal("0.00"))
    total_mismatch = (
        receipt.total_amount is not None and items_total != receipt.total_amount
    )
    return {
        "receipt": receipt,
        "transactions": transactions,
        "categories": Category.objects.filter(user=user),
        "verified_count": verified_count,
        "total_count": total_count,
        "all_verified": total_count > 0 and verified_count == total_count,
        "items_total": items_total,
        "total_mismatch": total_mismatch,
    }


@login_required
def receipt_list(request):
    qs = Receipt.objects.filter(user=request.user).order_by("-created_at")
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "finance/receipt_list.html",
        {"receipts": page_obj, "page_obj": page_obj},
    )


@login_required
@require_http_methods(["GET", "POST"])
def receipt_upload(request):
    if request.method == "POST":
        form = ReceiptUploadForm(request.POST, request.FILES)
        if form.is_valid():
            receipt = form.save(commit=False)
            receipt.user = request.user
            receipt.currency = request.user.default_currency
            receipt.status = Receipt.Status.PENDING
            receipt.save()
            receipt_id = str(receipt.id)
            transaction.on_commit(lambda rid=receipt_id: process_receipt_image.delay(rid))
            messages.success(
                request,
                "Receipt uploaded and queued for AI extraction.",
            )
            return redirect("finance:receipt_detail", receipt_id=receipt.id)
    else:
        form = ReceiptUploadForm()
    return render(request, "finance/receipt_upload.html", {"form": form})


@login_required
def receipt_detail(request, receipt_id):
    receipt = get_object_or_404(
        Receipt.objects.filter(user=request.user),
        pk=receipt_id,
    )
    context = _receipt_detail_context(request.user, receipt)
    if _is_htmx(request) and request.GET.get("partial") == "status":
        context["is_polling"] = True
        return render(request, "finance/partials/receipt_review_panel.html", context)
    return render(request, "finance/receipt_detail.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def transaction_edit(request, tx_id):
    tx = get_object_or_404(
        Transaction.objects.filter(user=request.user).select_related("category", "receipt"),
        pk=tx_id,
    )
    list_context = (request.GET.get("context") or request.POST.get("context")) == "list"
    row_ctx = {"tx": tx, "show_meta": list_context}

    if request.method == "POST":
        form = TransactionEditForm(request.POST, instance=tx, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.user = request.user
            updated.save()
            if _is_htmx(request):
                return render(
                    request,
                    "finance/partials/transaction_row.html",
                    {"tx": updated, "show_meta": list_context},
                )
            if list_context:
                return redirect("finance:transaction_list")
            if tx.receipt_id:
                return redirect("finance:receipt_detail", receipt_id=tx.receipt_id)
            return redirect("finance:transaction_list")
        # Invalid POST: re-render inline edit form with errors
        return render(
            request,
            "finance/partials/transaction_edit_row.html",
            {"tx": tx, "form": form, "show_meta": list_context},
            status=422 if _is_htmx(request) else 200,
        )

    if request.GET.get("cancel") == "1" and _is_htmx(request):
        return render(request, "finance/partials/transaction_row.html", row_ctx)

    form = TransactionEditForm(instance=tx, user=request.user)
    return render(
        request,
        "finance/partials/transaction_edit_row.html",
        {"tx": tx, "form": form, "show_meta": list_context},
    )


@login_required
@require_http_methods(["DELETE", "POST"])
def transaction_delete(request, tx_id):
    tx = get_object_or_404(
        Transaction.objects.filter(user=request.user),
        pk=tx_id,
    )
    list_context = (request.GET.get("context") or request.POST.get("context")) == "list"
    receipt_id = tx.receipt_id
    tx.delete()
    if _is_htmx(request):
        if list_context or not receipt_id:
            return HttpResponse("")
        receipt = get_object_or_404(
            Receipt.objects.filter(user=request.user),
            pk=receipt_id,
        )
        context = _receipt_detail_context(request.user, receipt)
        return render(
            request,
            "finance/partials/transaction_table.html",
            context,
        )
    if list_context:
        return redirect("finance:transaction_list")
    if receipt_id:
        return redirect("finance:receipt_detail", receipt_id=receipt_id)
    return redirect("finance:transaction_list")


@login_required
def transaction_list(request):
    qs = (
        Transaction.objects.filter(user=request.user)
        .select_related("category", "receipt")
        .order_by("-transaction_date", "-created_at")
    )

    q = (request.GET.get("q") or "").strip()
    category_param = (request.GET.get("category") or "").strip()
    start_date = (request.GET.get("start_date") or "").strip()
    end_date = (request.GET.get("end_date") or "").strip()
    status_param = (request.GET.get("status") or "").strip()

    if q:
        qs = qs.filter(
            Q(description__icontains=q) | Q(receipt__merchant_name__icontains=q)
        )
    if category_param == "uncategorized":
        qs = qs.filter(category__isnull=True)
    elif category_param.isdigit() and len(category_param) <= 18:
        qs = qs.filter(category_id=int(category_param), category__user=request.user)
    elif category_param:
        qs = qs.none()
    if start_date:
        try:
            qs = qs.filter(transaction_date__gte=date.fromisoformat(start_date))
        except ValueError:
            pass
    if end_date:
        try:
            qs = qs.filter(transaction_date__lte=date.fromisoformat(end_date))
        except ValueError:
            pass
    if status_param == "verified":
        qs = qs.filter(is_verified=True)
    elif status_param == "unverified":
        qs = qs.filter(is_verified=False)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    query_params = request.GET.copy()
    query_params.pop("page", None)

    return render(
        request,
        "finance/transaction_list.html",
        {
            "transactions": page_obj,
            "page_obj": page_obj,
            "categories": Category.objects.filter(user=request.user),
            "filters": {
                "q": q,
                "category": category_param,
                "start_date": start_date,
                "end_date": end_date,
                "status": status_param,
            },
            "querystring": query_params.urlencode(),
        },
    )


def _category_table_context(user) -> dict:
    return {"categories": Category.objects.filter(user=user).order_by("name")}


@login_required
def category_list(request):
    return render(
        request,
        "finance/category_list.html",
        {
            **_category_table_context(request.user),
            "form": CategoryForm(user=request.user),
        },
    )


@login_required
@require_POST
def category_create(request):
    form = CategoryForm(request.POST, user=request.user)
    if form.is_valid():
        category = form.save(commit=False)
        category.user = request.user
        category.save()
        if _is_htmx(request):
            return render(
                request,
                "finance/partials/category_table.html",
                _category_table_context(request.user),
            )
        messages.success(request, f"Category '{category.name}' created.")
        return redirect("finance:category_list")

    if _is_htmx(request):
        return render(
            request,
            "finance/partials/category_table.html",
            {**_category_table_context(request.user), "create_error": form.errors},
            status=422,
        )
    return render(
        request,
        "finance/category_list.html",
        {**_category_table_context(request.user), "form": form},
    )


@login_required
@require_http_methods(["GET", "POST"])
def category_edit(request, category_id):
    category = get_object_or_404(
        Category.objects.filter(user=request.user),
        pk=category_id,
    )
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.user = request.user
            updated.save()
            if _is_htmx(request):
                return render(
                    request,
                    "finance/partials/category_row.html",
                    {"category": updated},
                )
            return redirect("finance:category_list")
        return render(
            request,
            "finance/partials/category_edit_row.html",
            {"category": category, "form": form},
            status=422 if _is_htmx(request) else 200,
        )

    if request.GET.get("cancel") == "1" and _is_htmx(request):
        return render(
            request,
            "finance/partials/category_row.html",
            {"category": category},
        )

    form = CategoryForm(instance=category, user=request.user)
    return render(
        request,
        "finance/partials/category_edit_row.html",
        {"category": category, "form": form},
    )


@login_required
@require_http_methods(["DELETE", "POST"])
def category_delete(request, category_id):
    category = get_object_or_404(
        Category.objects.filter(user=request.user),
        pk=category_id,
    )
    category.delete()
    if _is_htmx(request):
        return render(
            request,
            "finance/partials/category_table.html",
            _category_table_context(request.user),
        )
    messages.success(request, "Category deleted.")
    return redirect("finance:category_list")


@login_required
@require_POST
def receipt_verify_all(request, receipt_id):
    receipt = get_object_or_404(
        Receipt.objects.filter(user=request.user),
        pk=receipt_id,
    )
    Transaction.objects.filter(user=request.user, receipt=receipt).update(
        is_verified=True
    )
    context = _receipt_detail_context(request.user, receipt)
    if _is_htmx(request):
        return render(request, "finance/partials/transaction_table.html", context)
    messages.success(request, "All transactions on this receipt have been verified.")
    return redirect("finance:receipt_detail", receipt_id=receipt.id)


@login_required
@require_http_methods(["GET", "POST"])
def csv_import(request):
    summary = None
    if request.method == "POST":
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                result = parse_and_import_csv(
                    request.user,
                    form.cleaned_data["file"],
                    expenses_negative=form.cleaned_data["expenses_negative"],
                )
            except CSVImportError as exc:
                form.add_error("file", str(exc))
            else:
                batches = chunk_ids(result.imported_ids)
                user_id = request.user.id
                for batch in batches:
                    transaction.on_commit(
                        lambda uid=user_id, b=batch: categorize_transactions_batch.delay(uid, b)
                    )
                summary = {
                    "rows_imported": result.rows_imported,
                    "duplicates_skipped": result.duplicates_skipped,
                    "income_skipped": result.income_skipped,
                    "rows_queued": result.rows_queued,
                    "batches_queued": len(batches),
                    "errors": result.errors,
                }
                form = CSVUploadForm()
    else:
        form = CSVUploadForm()

    return render(
        request,
        "finance/csv_import.html",
        {"form": form, "summary": summary},
    )


@login_required
def budget_assistant(request):
    return render(request, "finance/budget_assistant.html")


@login_required
@require_POST
def budget_assistant_ask(request):
    question = (request.POST.get("question") or "").strip()
    if not question:
        return render(
            request,
            "finance/partials/chat_exchange.html",
            {"question": "", "error": "Please enter a question."},
            status=400 if _is_htmx(request) else 200,
        )
    if len(question) > MAX_QUESTION_LENGTH:
        return render(
            request,
            "finance/partials/chat_exchange.html",
            {
                "question": "",
                "error": f"Question is too long (maximum {MAX_QUESTION_LENGTH} characters).",
            },
            status=400 if _is_htmx(request) else 200,
        )

    reply = run_budget_assistant(request.user, question)
    context = {
        "question": question,
        "answer": reply.answer,
        "tools_used": reply.tools_used,
        "error": reply.error,
    }
    if _is_htmx(request):
        return render(request, "finance/partials/chat_exchange.html", context)
    return render(request, "finance/budget_assistant.html", {"last_exchange": context})
```

## `apps/users/__init__.py`

```python

```

## `apps/users/admin.py`

```python
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "default_currency", "is_staff", "is_active")
    list_filter = ("default_currency", "is_staff", "is_superuser", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Preferences", {"fields": ("default_currency",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Preferences", {"fields": ("email", "default_currency")}),
    )
```

## `apps/users/apps.py`

```python
from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.users"
    label = "users"
```

## `apps/users/forms.py`

```python
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User

CURRENCY_CHOICES = [
    ("USD", "USD - US Dollar"),
    ("EUR", "EUR - Euro"),
    ("GBP", "GBP - British Pound"),
    ("INR", "INR - Indian Rupee"),
    ("CAD", "CAD - Canadian Dollar"),
    ("AUD", "AUD - Australian Dollar"),
    ("JPY", "JPY - Japanese Yen"),
]


class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "input", "autocomplete": "email"}),
    )
    default_currency = forms.ChoiceField(
        choices=CURRENCY_CHOICES,
        initial="USD",
        widget=forms.Select(attrs={"class": "input"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "default_currency")
        widgets = {
            "username": forms.TextInput(
                attrs={"class": "input", "autocomplete": "username"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update({"class": "input"})
        self.fields["password2"].widget.attrs.update({"class": "input"})
        self.fields["email"].widget.attrs.update({"class": "input"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].strip().lower()
        if commit:
            user.save()
        return user
```

## `apps/users/migrations/0001_initial.py`

```python
# Generated by Django 5.2.20 on 2026-12-21 18:44

import django.contrib.auth.models
import django.contrib.auth.validators
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='User',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('username', models.CharField(error_messages={'unique': 'A user with that username already exists.'}, help_text='Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.', max_length=150, unique=True, validators=[django.contrib.auth.validators.UnicodeUsernameValidator()], verbose_name='username')),
                ('first_name', models.CharField(blank=True, max_length=150, verbose_name='first name')),
                ('last_name', models.CharField(blank=True, max_length=150, verbose_name='last name')),
                ('is_staff', models.BooleanField(default=False, help_text='Designates whether the user can log into this admin site.', verbose_name='staff status')),
                ('is_active', models.BooleanField(default=True, help_text='Designates whether this user should be treated as active. Unselect this instead of deleting accounts.', verbose_name='active')),
                ('date_joined', models.DateTimeField(default=django.utils.timezone.now, verbose_name='date joined')),
                ('email', models.EmailField(max_length=254, unique=True)),
                ('default_currency', models.CharField(default='USD', max_length=3)),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
            ],
            options={
                'verbose_name': 'user',
                'verbose_name_plural': 'users',
                'abstract': False,
            },
            managers=[
                ('objects', django.contrib.auth.models.UserManager()),
            ],
        ),
    ]
```

## `apps/users/migrations/__init__.py`

```python

```

## `apps/users/models.py`

```python
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with unique email and default currency preference."""

    email = models.EmailField(unique=True)
    default_currency = models.CharField(max_length=3, default="USD")

    def __str__(self) -> str:
        return self.email or self.username
```

## `apps/users/views.py`

```python
from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import SignUpForm


@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("finance:receipt_list")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to Spend Sense, {user.username}!")
            return redirect("finance:receipt_list")
    else:
        form = SignUpForm()

    return render(request, "registration/signup.html", {"form": form})
```

## `compose.yml`

```yaml
services:
  db:
    image: postgres:17-alpine
    container_name: spend_sense_db
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-spend_sense}
      POSTGRES_USER: ${POSTGRES_USER:-spend_sense}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-spend_sense}
    ports:
      - "${POSTGRES_PORT:-5432}:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-spend_sense} -d ${POSTGRES_DB:-spend_sense}"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: spend_sense_redis
    restart: unless-stopped
    command: redis-server --appendonly yes
    ports:
      - "${REDIS_PORT:-6379}:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5

  web:
    build: .
    container_name: spend_sense_web
    restart: unless-stopped
    command: sh -c "python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000"
    ports:
      - "8000:8000"
    env_file:
      - path: .env
        required: false
    environment:
      DJANGO_DEBUG: ${DJANGO_DEBUG:-True}
      DJANGO_ALLOWED_HOSTS: ${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1}
      DATABASE_URL: postgres://${POSTGRES_USER:-spend_sense}:${POSTGRES_PASSWORD:-spend_sense}@db:5432/${POSTGRES_DB:-spend_sense}
      REDIS_URL: redis://redis:6379/0
      CELERY_BROKER_URL: redis://redis:6379/0
      CELERY_RESULT_BACKEND: redis://redis:6379/1
    volumes:
      - media_data:/app/media
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  worker:
    build: .
    container_name: spend_sense_worker
    restart: unless-stopped
    command: celery -A config worker -l info
    env_file:
      - path: .env
        required: false
    environment:
      DJANGO_DEBUG: ${DJANGO_DEBUG:-True}
      DATABASE_URL: postgres://${POSTGRES_USER:-spend_sense}:${POSTGRES_PASSWORD:-spend_sense}@db:5432/${POSTGRES_DB:-spend_sense}
      REDIS_URL: redis://redis:6379/0
      CELERY_BROKER_URL: redis://redis:6379/0
      CELERY_RESULT_BACKEND: redis://redis:6379/1
    volumes:
      - media_data:/app/media
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

volumes:
  postgres_data:
  redis_data:
  media_data:
```

## `config/__init__.py`

```python
from .celery import app as celery_app

__all__ = ("celery_app",)
```

## `config/asgi.py`

```python
"""ASGI config for spend_sense project."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_asgi_application()
```

## `config/celery.py`

```python
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("spend_sense")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
```

## `config/settings.py`

```python
"""Django settings for spend_sense project."""

from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    MEDIA_URL=(str, "/media/"),
)

env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(env_file)

# Security
DEFAULT_INSECURE_SECRET_KEY = "django-insecure-dev-only-change-me-in-production"
SECRET_KEY = env(
    "DJANGO_SECRET_KEY",
    default=DEFAULT_INSECURE_SECRET_KEY,
)
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")

if not DEBUG and SECRET_KEY == DEFAULT_INSECURE_SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY must be set to a secure random value when DJANGO_DEBUG is False."
    )

# Baseline HTTP security headers and upload limits
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10 MB
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Local domain apps
    "apps.users",
    "apps.finance",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default="postgres://spend_sense:spend_sense@localhost:5432/spend_sense",
    )
}

# Custom User Model
AUTH_USER_MODEL = "users.User"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "finance:receipt_list"
LOGOUT_REDIRECT_URL = "login"

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Media files (Receipt uploads)
MEDIA_URL = env("MEDIA_URL")
MEDIA_ROOT = Path(env("MEDIA_ROOT", default=str(BASE_DIR / "media")))
if not MEDIA_ROOT.is_absolute():
    MEDIA_ROOT = BASE_DIR / MEDIA_ROOT

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Redis & Celery
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default=REDIS_URL)
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default="redis://localhost:6379/1")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True

# LLM configuration (OpenAI-compatible API endpoint)
LLM_API_KEY = env("LLM_API_KEY", default="")
LLM_MODEL = env("LLM_MODEL", default="gpt-4o-mini")
LLM_BASE_URL = env("LLM_BASE_URL", default="https://api.openai.com/v1").rstrip("/")
LLM_TIMEOUT_SECONDS = env.int("LLM_TIMEOUT_SECONDS", default=60)
```

## `config/urls.py`

```python
"""URL configuration for spend_sense project."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.users import views as user_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/signup/", user_views.signup, name="signup"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("apps.finance.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

## `config/wsgi.py`

```python
"""WSGI config for spend_sense project."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
```

## `manage.py`

```python
#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
```

## `pyproject.toml`

```toml
[project]
name = "spend-sense"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = [
    "celery>=5.4",
    "django>=5.1,<6.0",
    "django-environ>=0.11",
    "packaging>=26.4",
    "pillow>=11.0",
    "psycopg[binary]>=3.2",
    "pydantic>=2.10",
    "redis>=5.2",
]
```

## `requirements.txt`

```text
amqp==5.4.2
annotated-types==0.8.0
asgiref==3.14.0
billiard==4.3.2
celery==5.7.0
click==8.5.1
click-didyoumean==0.3.1
click-plugins==1.1.1.2
click-repl==0.4.1
django==5.2.20
django-environ==0.14.0
kombu==5.7.0
packaging==26.4
pillow==13.0.0
prompt-toolkit==3.0.53
psycopg==3.3.10
psycopg-binary==3.3.10
pydantic==2.14.4
pydantic-core==2.50.5
python-dateutil==2.9.0.post0
redis==8.2.1
six==1.17.0
sqlparse==0.6.1
typing-extensions==4.16.0
typing-inspection==0.4.5
tzdata==2026.6
tzlocal==5.4.5
vine==5.1.0
wcwidth==0.9.6
```

## `templates/base.html`

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Spend Sense{% endblock %}</title>
  <script src="https://unpkg.com/htmx.org@2.0.4" defer></script>
  <style>
    :root {
      --bg: #f6f7f9;
      --surface: #ffffff;
      --text: #111827;
      --muted: #6b7280;
      --border: #e5e7eb;
      --primary: #2563eb;
      --primary-hover: #1d4ed8;
      --success: #15803d;
      --success-bg: #dcfce7;
      --warn: #a16207;
      --warn-bg: #fef9c3;
      --danger: #b91c1c;
      --danger-bg: #fee2e2;
      --radius: 10px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    header {
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 0.75rem 1.5rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
    }
    header a.brand {
      font-weight: 700;
      font-size: 1.15rem;
      color: var(--text);
      text-decoration: none;
    }
    nav { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
    nav a {
      color: var(--muted);
      text-decoration: none;
      font-weight: 500;
      font-size: 0.95rem;
    }
    nav a:hover { color: var(--primary); }
    main { max-width: 1200px; margin: 1.5rem auto; padding: 0 1.25rem; }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.25rem;
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
    }
    .btn {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      padding: 0.45rem 0.9rem;
      border-radius: 7px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.9rem;
      font-weight: 500;
      cursor: pointer;
      text-decoration: none;
    }
    .btn:hover { background: #f3f4f6; }
    .btn-primary { background: var(--primary); color: #fff; border-color: var(--primary); }
    .btn-primary:hover { background: var(--primary-hover); }
    .btn-success { background: var(--success); color: #fff; border-color: var(--success); }
    .btn-danger { color: var(--danger); border-color: #fecaca; }
    .btn-danger:hover { background: var(--danger-bg); }
    .btn-sm { padding: 0.25rem 0.6rem; font-size: 0.82rem; }
    .badge {
      display: inline-block;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
    }
    .badge-PENDING { background: var(--warn-bg); color: var(--warn); }
    .badge-PROCESSED { background: var(--success-bg); color: var(--success); }
    .badge-FAILED { background: var(--danger-bg); color: var(--danger); }
    .badge-verified { background: var(--success-bg); color: var(--success); }
    .badge-unverified { background: #f3f4f6; color: var(--muted); }
    .messages { list-style: none; padding: 0; margin: 0 0 1rem; }
    .messages li {
      padding: 0.65rem 1rem;
      border-radius: 8px;
      background: #eff6ff;
      color: #1e40af;
      border: 1px solid #bfdbfe;
      margin-bottom: 0.5rem;
    }
    .input {
      width: 100%;
      padding: 0.4rem 0.55rem;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: 0.9rem;
    }
    .input-num { max-width: 110px; text-align: right; }
    .split {
      display: grid;
      grid-template-columns: minmax(280px, 1fr) minmax(360px, 1.3fr);
      gap: 1.25rem;
      align-items: start;
    }
    @media (max-width: 860px) {
      .split { grid-template-columns: 1fr; }
    }
    .receipt-image {
      width: 100%;
      max-height: 75vh;
      object-fit: contain;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #fafafa;
    }
    table { width: 100%; border-collapse: collapse; }
    th, td {
      padding: 0.6rem 0.5rem;
      border-bottom: 1px solid var(--border);
      text-align: left;
      font-size: 0.92rem;
      vertical-align: middle;
    }
    th { color: var(--muted); font-weight: 600; font-size: 0.8rem; text-transform: uppercase; }
    .num { text-align: right; font-variant-numeric: tabular-nums; }
    .muted { color: var(--muted); }
    .toolbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
      flex-wrap: wrap;
      margin-bottom: 1rem;
    }
  </style>
  {% block extra_head %}{% endblock %}
</head>
<body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>
  <header>
    <a class="brand" href="{% url 'finance:receipt_list' %}">Spend Sense</a>
    <nav>
      {% if user.is_authenticated %}
        <a href="{% url 'finance:receipt_list' %}">Receipts</a>
        <a href="{% url 'finance:transaction_list' %}">Transactions</a>
        <a href="{% url 'finance:category_list' %}">Categories</a>
        <a href="{% url 'finance:receipt_upload' %}">Upload Receipt</a>
        <a href="{% url 'finance:csv_import' %}">Import CSV</a>
        <a href="{% url 'finance:budget_assistant' %}">Budget Assistant</a>
        {% block extra_nav %}{% endblock %}
        <span class="muted">{{ user.email|default:user.username }}</span>
        <form method="post" action="{% url 'logout' %}" style="margin:0;">
          {% csrf_token %}
          <button type="submit" class="btn btn-sm">Log out</button>
        </form>
      {% else %}
        <a href="{% url 'login' %}">Log in</a>
        <a href="{% url 'signup' %}">Sign up</a>
      {% endif %}
    </nav>
  </header>
  <main>
    {% if messages %}
      <ul class="messages">
        {% for message in messages %}
          <li>{{ message }}</li>
        {% endfor %}
      </ul>
    {% endif %}
    {% block content %}{% endblock %}
  </main>
  <script>
    document.addEventListener("htmx:beforeSwap", function (evt) {
      if (evt.detail.xhr.status === 400 || evt.detail.xhr.status === 422) {
        evt.detail.shouldSwap = true;
        evt.detail.isError = false;
      }
    });
  </script>
</body>
</html>
```

## `templates/registration/login.html`

```html
{% extends "base.html" %}
{% block title %}Log in - Spend Sense{% endblock %}
{% block content %}
<div class="card" style="max-width: 400px; margin: 3rem auto;">
  <h2 style="margin-top:0;">Log in</h2>
  {% if form.errors %}
    <p style="color: var(--danger);">Invalid username or password. Please try again.</p>
  {% endif %}
  <form method="post">
    {% csrf_token %}
    <p>
      <label for="{{ form.username.id_for_label }}">Username</label><br>
      <input class="input" type="text" name="username" id="{{ form.username.id_for_label }}" required autofocus>
    </p>
    <p>
      <label for="{{ form.password.id_for_label }}">Password</label><br>
      <input class="input" type="password" name="password" id="{{ form.password.id_for_label }}" required>
    </p>
    <button type="submit" class="btn btn-primary" style="width:100%; justify-content:center;">Log in</button>
  </form>
  <p class="muted" style="text-align:center; margin-bottom:0; font-size:0.9rem;">
    Don't have an account? <a href="{% url 'signup' %}">Sign up</a>
  </p>
</div>
{% endblock %}
```

## `templates/registration/signup.html`

```html
{% extends "base.html" %}
{% block title %}Sign up - Spend Sense{% endblock %}
{% block content %}
<div class="card" style="max-width: 440px; margin: 2.5rem auto;">
  <h2 style="margin-top:0;">Create an account</h2>
  {% if form.non_field_errors %}
    <div style="color: var(--danger); margin-bottom:0.75rem;">
      {{ form.non_field_errors|join:", " }}
    </div>
  {% endif %}
  <form method="post">
    {% csrf_token %}
    {% for field in form %}
      <p>
        <label for="{{ field.id_for_label }}">{{ field.label }}</label><br>
        {{ field }}
        {% if field.help_text %}
          <br><small class="muted">{{ field.help_text }}</small>
        {% endif %}
        {% if field.errors %}
          <br><small style="color:var(--danger);">{{ field.errors|join:", " }}</small>
        {% endif %}
      </p>
    {% endfor %}
    <button type="submit" class="btn btn-primary" style="width:100%; justify-content:center;">Create account</button>
  </form>
  <p class="muted" style="text-align:center; margin-bottom:0; font-size:0.9rem;">
    Already have an account? <a href="{% url 'login' %}">Log in</a>
  </p>
</div>
{% endblock %}
```

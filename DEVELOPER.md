# Developer Guide

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Database (local dev)

Copy the example env file and start all services:

```bash
cp .env.example .env
docker compose -f docker-compose.dev.yml up --build
```

This starts Postgres on port `5432`, runs `alembic upgrade head` automatically,
then starts the API on port `8000`.

Check the database is running

```bash
pg_dump -h localhost -p 5432 --schema-only -U $POSTGRES_USER -d $POSTGRES_DB
```

### Running migrations manually

```bash
# Apply all pending migrations
DATABASE_URL="postgresql+asyncpg://wc3:wc3@localhost:5432/wc3soundboard" alembic upgrade head

# Generate a new migration after editing app/models.py
DATABASE_URL="postgresql+asyncpg://wc3:wc3@localhost:5432/wc3soundboard" alembic revision --autogenerate -m "describe_change"

# Roll back one step
DATABASE_URL="postgresql+asyncpg://wc3:wc3@localhost:5432/wc3soundboard" alembic downgrade -1
```

> **Tip:** Export `DATABASE_URL` in your shell to avoid repeating it.

### Seeding data

After migrations are applied you can populate the database from the `test-data/Work` directory:

```bash
DATABASE_URL="postgresql+asyncpg://wc3:wc3@localhost:5432/wc3soundboard" python scripts/seed_db.py
```

The script walks `test-data/Work/Units/<Race>/<UnitName>/*.wav`, creates units and sound file records, and is idempotent — running it multiple times will not create duplicate rows.

To point at a different data directory:

```bash
DATABASE_URL="postgresql+asyncpg://wc3:wc3@localhost:5432/wc3soundboard" python scripts/seed_db.py --data-dir /path/to/Work
```

> **Note:** The `.env` file uses `@db` as the Postgres hostname (the Docker service name).
> That hostname only resolves inside Docker, so scripts run on the host must override `DATABASE_URL` with `localhost` — the same pattern used for Alembic commands above.

## Running tests

Tests run against a real PostgreSQL instance (not SQLite), so you need Postgres available before running them.

**Quickest way — reuse the dev Postgres:**

```bash
# Start only the db service (no API needed)
docker compose -f docker-compose.dev.yml up db -d

# Run tests
TEST_DATABASE_URL="postgresql+asyncpg://wc3:wc3@localhost:5432/wc3soundboard" python -m pytest tests/ -v
```

> **Tip:** Export `TEST_DATABASE_URL` in your shell so you don't need to prefix every run:
> ```bash
> export TEST_DATABASE_URL="postgresql+asyncpg://wc3:wc3@localhost:5432/wc3soundboard"
> python -m pytest tests/ -v
> ```

Each test creates the schema from scratch and drops it on teardown, so tests are fully isolated and order-independent. No migration step is needed before running tests.

## Code quality tools

This project uses [ruff](https://docs.astral.sh/ruff/) for linting and formatting, and [mypy](https://mypy.readthedocs.io/) for static type checking.

### Run manually

```bash
# Lint (and auto-fix what can be fixed)
ruff check --fix .

# Format
ruff format .

# Type check
mypy
```

### Pre-commit hooks

Pre-commit runs ruff and mypy automatically on every `git commit`, so issues are caught before they reach CI.

Install the hooks once after cloning:

```bash
pre-commit install
```

The hooks run in this order on changed files:
1. `ruff check --fix` — fixes auto-fixable lint violations
2. `ruff format` — enforces consistent formatting
3. `mypy` — static type checking against the full `app/` package

> **Note:** mypy runs from your local `.venv`, so the venv must exist and have deps installed before the hook will work.

To run all hooks manually against the entire codebase:

```bash
pre-commit run --all-files
```

## CI

Three GitHub Actions workflows run on pull requests and pushes to `main`:

| Workflow | File | Trigger |
|---|---|---|
| `build` | `.github/workflows/build.yml` | Push to `main` (app files only) / PRs |
| `lint` | `.github/workflows/lint.yml` | Push to `main` / all PRs |
| `test` | `.github/workflows/test.yml` | Push to `main` / all PRs |

The `lint` workflow runs the same three checks as the pre-commit hooks, so a clean local commit should always pass CI.
The `test` workflow spins up a Postgres 16 service container and runs the full test suite.

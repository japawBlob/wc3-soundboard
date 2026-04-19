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

Two GitHub Actions workflows run on pull requests and pushes to `main`:

| Workflow | File | Trigger |
|---|---|---|
| `build` | `.github/workflows/build.yml` | Push to `main` (app files only) / PRs |
| `lint` | `.github/workflows/lint.yml` | Push to `main` / all PRs |

The `lint` workflow runs the same three checks as the pre-commit hooks, so a clean local commit should always pass CI.

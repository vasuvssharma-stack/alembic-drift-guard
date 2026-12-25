# Alembic Drift Guard

[![CI](https://github.com/vasuvssharma-stack/alembic-drift-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/vasuvssharma-stack/alembic-drift-guard/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Detect schema drift between SQLAlchemy ORM models, Alembic migrations, and live databases.

## Installation

```bash
pip install -e ".[dev]"
```

## Quickstart

Load SQLAlchemy `MetaData` from an import path and compare it with a live database:

```bash
alembic-drift-guard check \
  --database-url "postgresql+psycopg://user:password@localhost:5432/app" \
  --metadata "app.db:Base.metadata"
```

Use `--schema` to inspect a specific database schema:

```bash
alembic-drift-guard check \
  --database-url "$DATABASE_URL" \
  --metadata "app.db:Base.metadata" \
  --schema "public"
```

Use `--alembic-ini` to verify that live database revisions match Alembic script heads:

```bash
alembic-drift-guard check \
  --database-url "$DATABASE_URL" \
  --metadata "app.db:Base.metadata" \
  --alembic-ini "alembic.ini"
```

`--database-url` is also read from the `DATABASE_URL` environment variable.

## Features

- Loads SQLAlchemy `MetaData` from a `module.path:attribute` import path.
- Reflects live database tables, columns, primary keys, foreign keys, indexes, and unique constraints.
- Supports an optional database schema name.
- Compares ORM and live schemas for missing or extra tables and columns.
- Reports column type and nullability mismatches, primary key differences, and missing foreign keys, indexes, or unique constraints.
- Verifies Alembic migration state against `alembic.ini` with `--alembic-ini`, displaying script heads and database revisions in a Rich panel, warning on multiple script heads, and exiting with status `1` when database revisions do not match script heads or `2` if `alembic.ini` is missing.
- Prints a Rich terminal report and exits with status `1` when drift is detected.

## Development & Testing

```bash
ruff check .
mypy src/
pytest --cov
```

## Roadmap

### v0.2.0

- PostgreSQL-specific checks

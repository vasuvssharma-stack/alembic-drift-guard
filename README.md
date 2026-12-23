# Alembic Drift Guard

Detect schema drift between SQLAlchemy ORM models, Alembic migrations,
and live PostgreSQL databases.

## Overview

Alembic Drift Guard is a Python CLI tool designed to help backend
developers identify database schema inconsistencies before deployment.

## Planned Features

- SQLAlchemy ORM metadata inspection
- Alembic migration history inspection
- PostgreSQL schema reflection
- Schema drift detection
- Structured terminal reports
- CI/CD integration

## Requirements

- Python 3.11+
- PostgreSQL
- SQLAlchemy 2.x
- Alembic

## Development Setup

Clone the repository:

```bash
git clone https://github.com/vasuvssharma-stack/alembic-drift-guard.git
cd alembic-drift-guard

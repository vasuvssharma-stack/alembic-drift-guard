from __future__ import annotations

import importlib

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy import MetaData, create_engine

from alembic_drift_guard.comparators.schema_comparator import (
    DriftReport,
    compare_schemas,
)
from alembic_drift_guard.inspectors.database_inspector import inspect_database
from alembic_drift_guard.inspectors.orm_inspector import inspect_orm_metadata

app = typer.Typer(
    name="alembic-drift-guard",
    help="Detect schema drift between SQLAlchemy models and live databases.",
    no_args_is_help=True,
)
console = Console()


@app.callback()
def main() -> None:
    """CLI entry point for Alembic Drift Guard."""


def _load_metadata(metadata_path: str) -> MetaData:
    if ":" not in metadata_path:
        raise typer.BadParameter(
            "Use 'module.path:attribute' format, e.g. 'app.db:Base.metadata'."
        )
    module_name, attr_path = metadata_path.split(":", 1)
    obj: object = importlib.import_module(module_name)
    for attr in attr_path.split("."):
        obj = getattr(obj, attr)
    if not isinstance(obj, MetaData):
        raise typer.BadParameter(
            f"'{metadata_path}' resolved to {type(obj).__name__}, expected MetaData."
        )
    return obj


def _render_report(report: DriftReport) -> None:
    if not report.has_drift:
        console.print("[bold green]No schema drift detected.[/bold green]")
        return

    table = Table(title="Alembic Drift Guard Report", show_lines=True)
    table.add_column("Table", style="cyan", no_wrap=True)
    table.add_column("Issue Type", style="yellow")
    table.add_column("Details", style="white")

    for issue in report.issues:
        table.add_row(issue.table, issue.kind, issue.message)

    console.print(table)
    console.print(
        f"[bold red]{len(report.issues)} mismatch(es) detected.[/bold red]"
    )


@app.command()
def check(
    database_url: str = typer.Option(
        ...,
        "--database-url",
        envvar="DATABASE_URL",
        help="SQLAlchemy database URL to inspect.",
    ),
    metadata: str = typer.Option(
        ...,
        "--metadata",
        help="Import path to SQLAlchemy MetaData (e.g. 'app.db:Base.metadata').",
    ),
    schema: str | None = typer.Option(
        None,
        "--schema",
        help="Optional database schema name (e.g. 'public').",
    ),
) -> None:
    """Compare SQLAlchemy ORM metadata against a live database schema."""
    orm_metadata = _load_metadata(metadata)
    orm_schema = inspect_orm_metadata(orm_metadata)

    engine = create_engine(database_url)
    try:
        db_schema = inspect_database(engine, schema=schema)
    finally:
        engine.dispose()

    report = compare_schemas(orm_schema, db_schema)
    _render_report(report)

    if report.has_drift:
        raise typer.Exit(code=1)

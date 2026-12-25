from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine


@dataclass(frozen=True)
class MigrationState:
    script_heads: tuple[str, ...]
    database_revisions: tuple[str, ...]
    is_up_to_date: bool
    has_multiple_heads: bool


def inspect_alembic_state(
    alembic_ini_path: str | Path,
    database_url: str,
    schema: str | None = None,
) -> MigrationState:
    """Inspect Alembic script heads against revisions stored in a database."""
    ini_path = Path(alembic_ini_path)
    if not ini_path.is_file():
        raise FileNotFoundError(f"Alembic configuration file not found: {ini_path}")

    config = Config(str(ini_path))
    script_directory = ScriptDirectory.from_config(config)
    script_heads = tuple(sorted(script_directory.get_heads()))

    engine: Engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            opts: dict[str, object] = {}
            if schema is not None:
                opts["version_table_schema"] = schema
            migration_context = MigrationContext.configure(connection, opts=opts)
            database_revisions = tuple(sorted(migration_context.get_current_heads()))
    finally:
        engine.dispose()

    return MigrationState(
        script_heads=script_heads,
        database_revisions=database_revisions,
        is_up_to_date=set(script_heads) == set(database_revisions),
        has_multiple_heads=len(script_heads) > 1,
    )

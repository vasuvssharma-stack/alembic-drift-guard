from __future__ import annotations

from sqlalchemy import Engine, inspect

from alembic_drift_guard.models import (
    ColumnSchema,
    DatabaseSchema,
    ForeignKeySchema,
    IndexSchema,
    TableSchema,
    UniqueConstraintSchema,
)


def inspect_database(engine: Engine, schema: str | None = None) -> DatabaseSchema:
    """Reflect a live database into a normalized DatabaseSchema."""
    inspector = inspect(engine)
    table_names = sorted(inspector.get_table_names(schema=schema))
    tables: dict[str, TableSchema] = {}

    for table_name in table_names:
        pk_info = inspector.get_pk_constraint(table_name, schema=schema)
        pk_columns = tuple(pk_info.get("constrained_columns") or ())
        pk_set = set(pk_columns)

        raw_columns = inspector.get_columns(table_name, schema=schema)
        columns: dict[str, ColumnSchema] = {
            col["name"]: ColumnSchema(
                name=col["name"],
                type=str(col["type"]),
                nullable=bool(col.get("nullable", True)),
                default=(
                    str(col["default"]) if col.get("default") is not None else None
                ),
                primary_key=col["name"] in pk_set,
            )
            for col in raw_columns
        }

        raw_fks = inspector.get_foreign_keys(table_name, schema=schema)
        foreign_keys = tuple(
            ForeignKeySchema(
                name=fk.get("name"),
                constrained_columns=tuple(fk.get("constrained_columns") or ()),
                referred_table=fk["referred_table"],
                referred_columns=tuple(fk.get("referred_columns") or ()),
            )
            for fk in sorted(
                raw_fks,
                key=lambda f: (
                    f.get("name") or "",
                    tuple(f.get("constrained_columns") or ()),
                ),
            )
        )

        raw_indexes = inspector.get_indexes(table_name, schema=schema)
        indexes = tuple(
            IndexSchema(
                name=idx.get("name") or "",
                columns=tuple(c for c in (idx.get("column_names") or ()) if c),
                unique=bool(idx.get("unique", False)),
            )
            for idx in sorted(
                raw_indexes,
                key=lambda i: (
                    i.get("name") or "",
                    tuple(c for c in (i.get("column_names") or ()) if c),
                ),
            )
        )

        raw_uniques = inspector.get_unique_constraints(table_name, schema=schema)
        unique_constraints = tuple(
            UniqueConstraintSchema(
                name=uq.get("name"),
                columns=tuple(uq.get("column_names") or ()),
            )
            for uq in sorted(
                raw_uniques,
                key=lambda u: (
                    u.get("name") or "",
                    tuple(u.get("column_names") or ()),
                ),
            )
        )

        tables[table_name] = TableSchema(
            name=table_name,
            columns=columns,
            primary_key=pk_columns,
            foreign_keys=foreign_keys,
            indexes=indexes,
            unique_constraints=unique_constraints,
        )

    return DatabaseSchema(tables=tables)

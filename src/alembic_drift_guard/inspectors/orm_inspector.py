from __future__ import annotations

from sqlalchemy import MetaData, Table, UniqueConstraint

from alembic_drift_guard.models import (
    ColumnSchema,
    DatabaseSchema,
    ForeignKeySchema,
    IndexSchema,
    TableSchema,
    UniqueConstraintSchema,
)


def _format_default(column_server_default: object | None) -> str | None:
    if column_server_default is None:
        return None
    arg = getattr(column_server_default, "arg", None)
    return str(arg) if arg is not None else str(column_server_default)


def _str_name(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _inspect_table(table: Table) -> TableSchema:
    columns: dict[str, ColumnSchema] = {
        col.name: ColumnSchema(
            name=col.name,
            type=str(col.type),
            nullable=bool(col.nullable),
            default=_format_default(col.server_default),
            primary_key=bool(col.primary_key),
        )
        for col in table.columns
    }

    primary_key = tuple(col.name for col in table.primary_key.columns)

    foreign_keys = tuple(
        ForeignKeySchema(
            name=_str_name(fk.name),
            constrained_columns=tuple(fk.column_keys),
            referred_table=fk.referred_table.name,
            referred_columns=tuple(el.column.name for el in fk.elements),
        )
        for fk in sorted(
            table.foreign_key_constraints,
            key=lambda c: (_str_name(c.name) or "", tuple(c.column_keys)),
        )
    )

    indexes = tuple(
        IndexSchema(
            name=idx.name or "",
            columns=tuple(col.name for col in idx.columns),
            unique=bool(idx.unique),
        )
        for idx in sorted(
            table.indexes,
            key=lambda i: (i.name or "", tuple(c.name for c in i.columns)),
        )
    )

    unique_constraints = tuple(
        UniqueConstraintSchema(
            name=_str_name(constraint.name),
            columns=tuple(col.name for col in constraint.columns),
        )
        for constraint in sorted(
            (c for c in table.constraints if isinstance(c, UniqueConstraint)),
            key=lambda c: (
                _str_name(c.name) or "",
                tuple(col.name for col in c.columns),
            ),
        )
    )

    return TableSchema(
        name=table.name,
        columns=columns,
        primary_key=primary_key,
        foreign_keys=foreign_keys,
        indexes=indexes,
        unique_constraints=unique_constraints,
    )


def inspect_orm_metadata(metadata: MetaData) -> DatabaseSchema:
    """Extract a normalized DatabaseSchema from SQLAlchemy MetaData."""
    tables = {
        table_name: _inspect_table(table)
        for table_name, table in sorted(metadata.tables.items())
    }
    return DatabaseSchema(tables=tables)

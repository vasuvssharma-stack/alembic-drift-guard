from __future__ import annotations

from dataclasses import dataclass

from alembic_drift_guard.models import DatabaseSchema, TableSchema


@dataclass(frozen=True)
class DriftIssue:
    table: str
    kind: str
    message: str


@dataclass(frozen=True)
class DriftReport:
    issues: tuple[DriftIssue, ...] = ()

    @property
    def has_drift(self) -> bool:
        return bool(self.issues)


def _normalize_type(type_str: str) -> str:
    return " ".join(type_str.lower().split())


def _compare_table(orm: TableSchema, db: TableSchema) -> list[DriftIssue]:
    issues: list[DriftIssue] = []

    orm_cols = set(orm.columns)
    db_cols = set(db.columns)

    for col_name in sorted(orm_cols - db_cols):
        issues.append(
            DriftIssue(
                table=orm.name,
                kind="missing_column",
                message=f"Column '{col_name}' exists in ORM but not in database.",
            )
        )

    for col_name in sorted(db_cols - orm_cols):
        issues.append(
            DriftIssue(
                table=orm.name,
                kind="extra_column",
                message=f"Column '{col_name}' exists in database but not in ORM.",
            )
        )

    for col_name in sorted(orm_cols & db_cols):
        o_col = orm.columns[col_name]
        d_col = db.columns[col_name]

        if _normalize_type(o_col.type) != _normalize_type(d_col.type):
            issues.append(
                DriftIssue(
                    table=orm.name,
                    kind="column_type_mismatch",
                    message=(
                        f"Column '{col_name}' type mismatch: "
                        f"ORM='{o_col.type}' vs DB='{d_col.type}'."
                    ),
                )
            )

        if o_col.nullable != d_col.nullable:
            issues.append(
                DriftIssue(
                    table=orm.name,
                    kind="column_nullable_mismatch",
                    message=(
                        f"Column '{col_name}' nullable mismatch: "
                        f"ORM={o_col.nullable} vs DB={d_col.nullable}."
                    ),
                )
            )

    if orm.primary_key != db.primary_key:
        issues.append(
            DriftIssue(
                table=orm.name,
                kind="primary_key_mismatch",

				message=(
                    f"Primary key mismatch: ORM={orm.primary_key} "
                    f"vs DB={db.primary_key}."
                ),
            )
        )

    orm_fks = {
        (fk.constrained_columns, fk.referred_table, fk.referred_columns)
        for fk in orm.foreign_keys
    }
    db_fks = {
        (fk.constrained_columns, fk.referred_table, fk.referred_columns)
        for fk in db.foreign_keys
    }
    for fk in sorted(orm_fks - db_fks):
        issues.append(
            DriftIssue(
                table=orm.name,
                kind="missing_foreign_key",
                message=(
                    f"Foreign key {fk[0]} -> {fk[1]}{fk[2]} "
                    "exists in ORM but not in database."
                ),
            )
        )

    orm_idx = {(idx.name, idx.columns, idx.unique) for idx in orm.indexes}
    db_idx = {(idx.name, idx.columns, idx.unique) for idx in db.indexes}
    for idx in sorted(orm_idx - db_idx):
        issues.append(
            DriftIssue(
                table=orm.name,
                kind="missing_index",
                message=(
                    f"Index '{idx[0]}' on {idx[1]} (unique={idx[2]}) "
                    "exists in ORM but not in database."
                ),
            )
        )

    orm_uq = {uq.columns for uq in orm.unique_constraints}
    db_uq = {uq.columns for uq in db.unique_constraints}
    for uq in sorted(orm_uq - db_uq):
        issues.append(
            DriftIssue(
                table=orm.name,
                kind="missing_unique_constraint",
                message=(
                    f"Unique constraint on {uq} exists in ORM but not in database."
                ),
            )
        )

    return issues


def compare_schemas(
    orm_schema: DatabaseSchema, db_schema: DatabaseSchema
) -> DriftReport:
    """Compare ORM DatabaseSchema against a reflected live DatabaseSchema."""
    issues: list[DriftIssue] = []

    orm_tables = set(orm_schema.tables)
    db_tables = set(db_schema.tables)

    for table_name in sorted(orm_tables - db_tables):
        issues.append(
            DriftIssue(
                table=table_name,
                kind="missing_table",
                message=f"Table '{table_name}' exists in ORM but not in database.",
            )
        )

    for table_name in sorted(db_tables - orm_tables):
        issues.append(
            DriftIssue(
                table=table_name,
                kind="extra_table",
                message=f"Table '{table_name}' exists in database but not in ORM.",
            )
        )

    for table_name in sorted(orm_tables & db_tables):
        issues.extend(
            _compare_table(orm_schema.tables[table_name], db_schema.tables[table_name])
        )

    return DriftReport(issues=tuple(issues))

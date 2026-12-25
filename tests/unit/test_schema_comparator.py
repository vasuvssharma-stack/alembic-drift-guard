from alembic_drift_guard.comparators.schema_comparator import compare_schemas
from alembic_drift_guard.models import (
    ColumnSchema,
    DatabaseSchema,
    ForeignKeySchema,
    IndexSchema,
    TableSchema,
    UniqueConstraintSchema,
)


def test_matching_schemas_have_no_drift() -> None:
    table = TableSchema(
        name="users",
        columns={
            "id": ColumnSchema("id", "INTEGER", False, primary_key=True),
            "email": ColumnSchema("email", "VARCHAR(255)", False),
        },
        primary_key=("id",),
        indexes=(IndexSchema("ix_users_email", ("email",), unique=True),),
        unique_constraints=(UniqueConstraintSchema("uq_users_email", ("email",)),),
    )
    report = compare_schemas(
        DatabaseSchema(tables={"users": table}),
        DatabaseSchema(tables={"users": table}),
    )
    assert report.has_drift is False
    assert report.issues == ()


def test_detects_table_column_and_constraint_drift() -> None:
    orm = DatabaseSchema(
        tables={
            "department": TableSchema(
                name="department",
                columns={"id": ColumnSchema("id", "INTEGER", False, primary_key=True)},
                primary_key=("id",),
            ),
            "employee": TableSchema(
                name="employee",
                columns={
                    "id": ColumnSchema("id", "INTEGER", False, primary_key=True),
                    "email": ColumnSchema("email", "VARCHAR(255)", False),
                    "mobile": ColumnSchema("mobile", "VARCHAR(20)", True),
                },
                primary_key=("id",),
                foreign_keys=(
                    ForeignKeySchema(
                        "fk_emp_dept",
                        ("department_id",),
                        "department",
                        ("id",),
                    ),
                ),
                indexes=(IndexSchema("ix_emp_email", ("email",), unique=True),),
                unique_constraints=(
                    UniqueConstraintSchema("uq_emp_email", ("email",)),
                ),
            ),
        }
    )

    db = DatabaseSchema(
        tables={
            "employee": TableSchema(
                name="employee",
                columns={
                    "id": ColumnSchema("id", "INTEGER", False, primary_key=True),
                    "email": ColumnSchema("email", "VARCHAR(100)", True),
                    "legacy_code": ColumnSchema("legacy_code", "VARCHAR(10)", True),
                },
                primary_key=("id", "email"),
            ),
            "old_audit": TableSchema(name="old_audit"),
        }
    )

    report = compare_schemas(orm, db)
    assert report.has_drift is True

    kinds = {issue.kind for issue in report.issues}
    assert kinds == {
        "missing_table",
        "extra_table",
        "missing_column",
        "extra_column",
        "column_type_mismatch",
        "column_nullable_mismatch",
        "primary_key_mismatch",
        "missing_foreign_key",
        "missing_index",
        "missing_unique_constraint",
    }

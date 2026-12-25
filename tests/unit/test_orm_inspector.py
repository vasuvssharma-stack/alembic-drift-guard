from sqlalchemy import (
    Column,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    text,
)

from alembic_drift_guard.inspectors.orm_inspector import inspect_orm_metadata


def test_inspect_empty_metadata() -> None:
    metadata = MetaData()
    schema = inspect_orm_metadata(metadata)
    assert schema.tables == {}


def test_inspect_tables_columns_keys_indexes_and_constraints() -> None:
    metadata = MetaData()

    Table(
        "department",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("name", String(100), nullable=False),
        UniqueConstraint("name", name="uq_department_name"),
    )

    Table(
        "employee",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("email", String(255), nullable=False),
        Column("mobile", String(20), nullable=True),
        Column("status", String(30), nullable=False, server_default=text("'active'")),
        Column(
            "department_id",
            Integer,
            ForeignKey("department.id", name="fk_employee_dept"),
        ),
        Index("ix_employee_email", "email", unique=True),
    )

    schema = inspect_orm_metadata(metadata)
    assert list(schema.tables.keys()) == ["department", "employee"]

    dept = schema.tables["department"]
    assert dept.primary_key == ("id",)
    assert len(dept.unique_constraints) == 1
    assert dept.unique_constraints[0].name == "uq_department_name"
    assert dept.unique_constraints[0].columns == ("name",)

    emp = schema.tables["employee"]
    assert emp.columns["email"].nullable is False
    assert emp.columns["mobile"].nullable is True
    assert emp.columns["status"].default == "'active'"
    assert emp.columns["id"].primary_key is True

    assert len(emp.foreign_keys) == 1
    fk = emp.foreign_keys[0]
    assert fk.name == "fk_employee_dept"
    assert fk.constrained_columns == ("department_id",)
    assert fk.referred_table == "department"
    assert fk.referred_columns == ("id",)

    assert len(emp.indexes) == 1
    idx = emp.indexes[0]
    assert idx.name == "ix_employee_email"
    assert idx.columns == ("email",)
    assert idx.unique is True

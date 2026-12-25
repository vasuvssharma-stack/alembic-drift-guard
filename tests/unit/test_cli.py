from __future__ import annotations

import types
from pathlib import Path

from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine
from typer.testing import CliRunner

from alembic_drift_guard.cli import app

runner = CliRunner()


def test_check_no_drift(tmp_path: Path, monkeypatch: object) -> None:
    db_file = tmp_path / "match.db"
    db_url = f"sqlite:///{db_file}"

    metadata = MetaData()
    Table(
        "users",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("email", String(255), nullable=False),
    )

    engine = create_engine(db_url)
    metadata.create_all(engine)
    engine.dispose()

    fake_mod = types.ModuleType("fake_models_match")
    fake_mod.metadata = metadata  # type: ignore[attr-defined]
    monkeypatch.setitem(  # type: ignore[attr-defined]
        __import__("sys").modules, "fake_models_match", fake_mod
    )

    result = runner.invoke(
        app,
        ["check", "--database-url", db_url, "--metadata", "fake_models_match:metadata"],
    )
    assert result.exit_code == 0
    assert "No schema drift detected." in result.output


def test_check_detects_drift(tmp_path: Path, monkeypatch: object) -> None:
    db_file = tmp_path / "drift.db"
    db_url = f"sqlite:///{db_file}"

    db_meta = MetaData()
    Table("users", db_meta, Column("id", Integer, primary_key=True))
    engine = create_engine(db_url)
    db_meta.create_all(engine)
    engine.dispose()

    orm_meta = MetaData()
    Table(
        "users",
        orm_meta,
        Column("id", Integer, primary_key=True),
        Column("mobile", String(20), nullable=True),
    )

    fake_mod = types.ModuleType("fake_models_drift")
    fake_mod.metadata = orm_meta  # type: ignore[attr-defined]
    monkeypatch.setitem(  # type: ignore[attr-defined]
        __import__("sys").modules, "fake_models_drift", fake_mod
    )

    result = runner.invoke(
        app,
        ["check", "--database-url", db_url, "--metadata", "fake_models_drift:metadata"],
    )
    assert result.exit_code == 1
    assert "missing_column" in result.output
    assert "1 mismatch(es) detected." in result.output


def test_check_invalid_metadata_path() -> None:
    result = runner.invoke(
        app,
        ["check", "--database-url", "sqlite:///:memory:", "--metadata", "invalid_path"],
    )
    assert result.exit_code != 0

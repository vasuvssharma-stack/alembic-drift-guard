from __future__ import annotations

import types
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine
from typer.testing import CliRunner

from alembic_drift_guard.alembic_inspector import MigrationState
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


def test_check_alembic_at_head_and_clean_schema(
    tmp_path: Path,
    monkeypatch: object,
) -> None:
    db_file = tmp_path / "head.db"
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

    fake_mod = types.ModuleType("fake_models_alembic_head")
    fake_mod.metadata = metadata  # type: ignore[attr-defined]
    monkeypatch.setitem(  # type: ignore[attr-defined]
        __import__("sys").modules, "fake_models_alembic_head", fake_mod
    )

    ini_path = tmp_path / "alembic.ini"
    ini_path.write_text("[alembic]\n", encoding="utf-8")
    migration_state = MigrationState(
        script_heads=("abc123",),
        database_revisions=("abc123",),
        is_up_to_date=True,
        has_multiple_heads=False,
    )

    with patch(
        "alembic_drift_guard.cli.inspect_alembic_state",
        return_value=migration_state,
    ):
        result = runner.invoke(
            app,
            [
                "check",
                "--database-url",
                db_url,
                "--metadata",
                "fake_models_alembic_head:metadata",
                "--alembic-ini",
                str(ini_path),
            ],
        )

    assert result.exit_code == 0
    assert "No schema drift detected." in result.output
    assert "script_heads" in result.output
    assert "database_revisions" in result.output
    assert "up_to_date" in result.output


def test_check_alembic_database_behind_head(
    tmp_path: Path,
    monkeypatch: object,
) -> None:
    db_file = tmp_path / "behind.db"
    db_url = f"sqlite:///{db_file}"

    metadata = MetaData()
    Table("users", metadata, Column("id", Integer, primary_key=True))

    engine = create_engine(db_url)
    metadata.create_all(engine)
    engine.dispose()

    fake_mod = types.ModuleType("fake_models_alembic_behind")
    fake_mod.metadata = metadata  # type: ignore[attr-defined]
    monkeypatch.setitem(  # type: ignore[attr-defined]
        __import__("sys").modules, "fake_models_alembic_behind", fake_mod
    )

    ini_path = tmp_path / "alembic.ini"
    ini_path.write_text("[alembic]\n", encoding="utf-8")
    migration_state = MigrationState(
        script_heads=("def456",),
        database_revisions=("abc123",),
        is_up_to_date=False,
        has_multiple_heads=False,
    )

    with patch(
        "alembic_drift_guard.cli.inspect_alembic_state",
        return_value=migration_state,
    ):
        result = runner.invoke(
            app,
            [
                "check",
                "--database-url",
                db_url,
                "--metadata",
                "fake_models_alembic_behind:metadata",
                "--alembic-ini",
                str(ini_path),
            ],
        )

    assert result.exit_code == 1


def test_check_missing_alembic_ini(tmp_path: Path, monkeypatch: object) -> None:
    db_file = tmp_path / "missing_ini.db"
    db_url = f"sqlite:///{db_file}"

    metadata = MetaData()
    Table("users", metadata, Column("id", Integer, primary_key=True))

    engine = create_engine(db_url)
    metadata.create_all(engine)
    engine.dispose()

    fake_mod = types.ModuleType("fake_models_missing_alembic")
    fake_mod.metadata = metadata  # type: ignore[attr-defined]
    monkeypatch.setitem(  # type: ignore[attr-defined]
        __import__("sys").modules, "fake_models_missing_alembic", fake_mod
    )

    result = runner.invoke(
        app,
        [
            "check",
            "--database-url",
            db_url,
            "--metadata",
            "fake_models_missing_alembic:metadata",
            "--alembic-ini",
            str(tmp_path / "missing.ini"),
        ],
    )

    assert result.exit_code == 2
    assert "Error:" in result.output

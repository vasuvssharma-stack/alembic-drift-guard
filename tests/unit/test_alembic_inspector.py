from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from alembic_drift_guard.alembic_inspector import inspect_alembic_state


def test_database_at_latest_migration_head(tmp_path: Path) -> None:
    ini_path = tmp_path / "alembic.ini"
    ini_path.write_text("[alembic]\n", encoding="utf-8")

    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = MagicMock()
    script_directory = MagicMock()
    script_directory.get_heads.return_value = ["abc123"]
    migration_context = MagicMock()
    migration_context.get_current_heads.return_value = ["abc123"]

    with (
        patch(
            "alembic_drift_guard.alembic_inspector.ScriptDirectory.from_config",
            return_value=script_directory,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.create_engine",
            return_value=engine,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.MigrationContext.configure",
            return_value=migration_context,
        ),
    ):
        state = inspect_alembic_state(
            ini_path,
            "sqlite:///:memory:",
        )

    assert state.script_heads == ("abc123",)
    assert state.database_revisions == ("abc123",)
    assert state.is_up_to_date is True
    assert state.has_multiple_heads is False
    engine.dispose.assert_called_once_with()


def test_database_behind_script_head(tmp_path: Path) -> None:
    ini_path = tmp_path / "alembic.ini"
    ini_path.write_text("[alembic]\n", encoding="utf-8")

    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = MagicMock()
    script_directory = MagicMock()
    script_directory.get_heads.return_value = ["def456"]
    migration_context = MagicMock()
    migration_context.get_current_heads.return_value = ["abc123"]

    with (
        patch(
            "alembic_drift_guard.alembic_inspector.ScriptDirectory.from_config",
            return_value=script_directory,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.create_engine",
            return_value=engine,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.MigrationContext.configure",
            return_value=migration_context,
        ),
    ):
        state = inspect_alembic_state(
            ini_path,
            "sqlite:///:memory:",
        )

    assert state.is_up_to_date is False
    assert state.database_revisions == ("abc123",)


def test_multiple_script_heads(tmp_path: Path) -> None:
    ini_path = tmp_path / "alembic.ini"
    ini_path.write_text("[alembic]\n", encoding="utf-8")

    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = MagicMock()
    script_directory = MagicMock()
    script_directory.get_heads.return_value = ["def456", "abc123"]
    migration_context = MagicMock()
    migration_context.get_current_heads.return_value = []

    with (
        patch(
            "alembic_drift_guard.alembic_inspector.ScriptDirectory.from_config",
            return_value=script_directory,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.create_engine",
            return_value=engine,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.MigrationContext.configure",
            return_value=migration_context,
        ),
    ):
        state = inspect_alembic_state(
            ini_path,
            "sqlite:///:memory:",
        )

    assert state.script_heads == ("abc123", "def456")
    assert state.has_multiple_heads is True
    assert state.is_up_to_date is False


def test_missing_alembic_ini_raises_file_not_found(tmp_path: Path) -> None:
    missing_path = tmp_path / "missing.ini"

    with pytest.raises(FileNotFoundError, match="Alembic configuration file not found"):
        inspect_alembic_state(missing_path, "sqlite:///:memory:")


def test_schema_is_passed_to_migration_context(tmp_path: Path) -> None:
    ini_path = tmp_path / "alembic.ini"
    ini_path.write_text("[alembic]\n", encoding="utf-8")

    engine = MagicMock()
    connection = MagicMock()
    engine.connect.return_value.__enter__.return_value = connection
    script_directory = MagicMock()
    script_directory.get_heads.return_value = ["abc123"]
    migration_context = MagicMock()
    migration_context.get_current_heads.return_value = ["abc123"]

    with (
        patch(
            "alembic_drift_guard.alembic_inspector.ScriptDirectory.from_config",
            return_value=script_directory,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.create_engine",
            return_value=engine,
        ),
        patch(
            "alembic_drift_guard.alembic_inspector.MigrationContext.configure",
            return_value=migration_context,
        ) as configure,
    ):
        inspect_alembic_state(
            ini_path,
            "sqlite:///:memory:",
            schema="tenant",
        )

    configure.assert_called_once_with(
        connection,
        opts={"version_table_schema": "tenant"},
    )

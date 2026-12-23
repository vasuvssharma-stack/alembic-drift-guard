from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ColumnSchema:
    name: str
    type: str
    nullable: bool
    default: str | None = None
    primary_key: bool = False


@dataclass(frozen=True)
class ForeignKeySchema:
    name: str | None
    constrained_columns: tuple[str, ...]
    referred_table: str
    referred_columns: tuple[str, ...]


@dataclass(frozen=True)
class IndexSchema:
    name: str
    columns: tuple[str, ...]
    unique: bool = False


@dataclass(frozen=True)
class UniqueConstraintSchema:
    name: str | None
    columns: tuple[str, ...]


@dataclass(frozen=True)
class TableSchema:
    name: str
    columns: dict[str, ColumnSchema] = field(default_factory=dict)
    primary_key: tuple[str, ...] = ()
    foreign_keys: tuple[ForeignKeySchema, ...] = ()
    indexes: tuple[IndexSchema, ...] = ()
    unique_constraints: tuple[UniqueConstraintSchema, ...] = ()


@dataclass(frozen=True)
class DatabaseSchema:
    tables: dict[str, TableSchema] = field(default_factory=dict)

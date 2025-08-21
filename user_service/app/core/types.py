"""Type definitions for SQLAlchemy models."""
from typing import Any, TypeVar, cast

from sqlalchemy.orm import Mapped
from sqlalchemy.sql.schema import Column

T = TypeVar('T')


def get_column_value(column: Column[T]) -> T:
    """Extract the value from a SQLAlchemy Column."""
    return cast(T, column)

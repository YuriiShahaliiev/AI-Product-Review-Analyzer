from typing import Literal

from sqlalchemy import Select
from sqlalchemy.sql.elements import ColumnElement


def apply_filters(
    stmt: Select,
    conditions: list[ColumnElement[bool]],
) -> Select:
    return stmt.where(*conditions)


def apply_sorting(
    stmt: Select,
    sort_column,
    sort_order: Literal["asc", "desc"] = "asc",
) -> Select:
    if sort_order == "desc":
        return stmt.order_by(sort_column.desc())

    return stmt.order_by(sort_column.asc())


def apply_pagination(
    stmt: Select,
    limit: int,
    offset: int,
) -> Select:
    return stmt.limit(limit).offset(offset)

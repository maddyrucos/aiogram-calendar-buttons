"""Namespaced and compact aiogram 3 callback format."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from aiogram.filters.callback_data import CallbackData
from pydantic import Field

PREFIX = "mrcal"
MAX_CALLBACK_BYTES = 64
SCOPE_PATTERN = r"^[A-Za-z0-9_-]{1,24}$"


class CalendarAction(StrEnum):
    NOOP = "n"
    NAVIGATE = "m"
    SELECT = "d"


class CalendarCallback(CallbackData, prefix=PREFIX):
    """Scope is a caller-owned context key, not an authorization credential."""

    scope: str = Field(pattern=SCOPE_PATTERN)
    action: CalendarAction
    year: int = Field(ge=0, le=9999)
    month: int = Field(ge=0, le=12)
    day: int = Field(ge=0, le=31)


class CalendarOutcome(StrEnum):
    NOOP = "noop"
    NAVIGATE = "navigate"
    SELECT = "select"
    INVALID = "invalid"
    UNAUTHORIZED = "unauthorized"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class CalendarResult:
    """Only SELECT carries a date; only NAVIGATE carries year and month."""

    outcome: CalendarOutcome
    selected: date | None = None
    year: int | None = None
    month: int | None = None

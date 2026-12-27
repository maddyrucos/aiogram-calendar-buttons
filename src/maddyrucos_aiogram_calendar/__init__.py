"""Typed inline calendar for aiogram 3."""

from .calendar import InlineCalendar, Selectable, SelectionHandler, generate_calendar
from .callbacks import CalendarAction, CalendarCallback, CalendarOutcome, CalendarResult
from .locales import EN, RU, CalendarLocale, Locale, get_month

__version__ = "0.1.0"
__all__ = [
    "EN",
    "RU",
    "CalendarAction",
    "CalendarCallback",
    "CalendarLocale",
    "CalendarOutcome",
    "CalendarResult",
    "InlineCalendar",
    "Locale",
    "Selectable",
    "SelectionHandler",
    "generate_calendar",
    "get_month",
]

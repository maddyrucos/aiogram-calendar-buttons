"""Immutable calendar labels; no process-global locale changes."""

from dataclasses import dataclass
from typing import Literal, TypeAlias


@dataclass(frozen=True, slots=True)
class CalendarLocale:
    months: tuple[str, ...]
    weekdays: tuple[str, ...]  # Monday first, independent of rendering week start.
    previous: str = "‹"
    next: str = "›"
    empty: str = "·"
    disabled: str = "×"

    def __post_init__(self) -> None:
        if isinstance(self.months, (str, bytes)) or isinstance(self.weekdays, (str, bytes)):
            raise ValueError("Months and weekdays must be label sequences")
        object.__setattr__(self, "months", tuple(self.months))
        object.__setattr__(self, "weekdays", tuple(self.weekdays))
        if len(self.months) != 12 or len(self.weekdays) != 7:
            raise ValueError("A locale needs 12 months and 7 Monday-first weekdays")
        for label in (
            *self.months,
            *self.weekdays,
            self.previous,
            self.next,
            self.empty,
            self.disabled,
        ):
            if (
                not isinstance(label, str)
                or not label.strip()
                or len(label) > 40
                or any(ord(char) < 32 or ord(char) == 127 for char in label)
            ):
                raise ValueError(
                    "Calendar labels must be nonempty single-line text up to 40 characters"
                )


RU = CalendarLocale(
    months=(
        "Январь",
        "Февраль",
        "Март",
        "Апрель",
        "Май",
        "Июнь",
        "Июль",
        "Август",
        "Сентябрь",
        "Октябрь",
        "Ноябрь",
        "Декабрь",
    ),
    weekdays=("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"),
)
EN = CalendarLocale(
    months=(
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ),
    weekdays=("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
)
Locale: TypeAlias = Literal["ru", "en"] | CalendarLocale


def resolve_locale(value: Locale) -> CalendarLocale:
    if isinstance(value, CalendarLocale):
        return value
    if value == "ru":
        return RU
    if value == "en":
        return EN
    raise ValueError("Unsupported locale; use 'ru', 'en' or CalendarLocale")


def get_month(month: int, lang: Locale = "ru") -> str:
    """Localized month name (one-based), retained from the aiogram 2 API."""
    if type(month) is not int or not 1 <= month <= 12:
        raise ValueError("Month must be an integer from 1 to 12")
    return resolve_locale(lang).months[month - 1]

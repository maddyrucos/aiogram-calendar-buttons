"""Pure calendar rendering, callback validation, and opt-in Telegram handlers."""

from __future__ import annotations

import calendar
import inspect
import re
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from datetime import date
from typing import TypeAlias

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .callbacks import (
    MAX_CALLBACK_BYTES,
    PREFIX,
    SCOPE_PATTERN,
    CalendarAction,
    CalendarCallback,
    CalendarOutcome,
    CalendarResult,
)
from .locales import CalendarLocale, Locale, resolve_locale

Selectable: TypeAlias = Callable[[date], bool]
SelectionHandler: TypeAlias = Callable[[CallbackQuery, date], Awaitable[None]]


def validate_month(year: int, month: int) -> None:
    if (
        type(year) is not int
        or type(month) is not int
        or not 1 <= year <= 9999
        or not 1 <= month <= 12
    ):
        raise ValueError("Year must be 1..9999 and month 1..12 (integers)")


def adjacent_month(year: int, month: int, delta: int) -> tuple[int, int] | None:
    offset = (year - 1) * 12 + month - 1 + delta
    if not 0 <= offset < 9999 * 12:
        return None
    y, m = divmod(offset, 12)
    return y + 1, m + 1


@dataclass(frozen=True, slots=True)
class InlineCalendar:
    """Reusable date picker. The caller owns session/state and business rules.

    `scope` should uniquely identify a calendar context within a router. Set an
    owner_id from trusted server-side state when a calendar is user-bound.
    The owner ID is intentionally not put into callback data.
    """

    locale: Locale = "ru"
    week_start: int = 0
    min_date: date = date.min
    max_date: date = date.max
    disabled_dates: frozenset[date] = field(default_factory=frozenset)
    is_selectable: Selectable | None = None
    scope: str = "calendar"
    owner_id: int | None = None
    _labels: CalendarLocale = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if type(self.week_start) is not int or not 0 <= self.week_start <= 6:
            raise ValueError("week_start must be 0 (Monday) through 6 (Sunday)")
        if (
            type(self.min_date) is not date
            or type(self.max_date) is not date
            or self.min_date > self.max_date
        ):
            raise ValueError("Date bounds must be inclusive date values in ascending order")
        if not isinstance(self.scope, str) or re.fullmatch(SCOPE_PATTERN, self.scope) is None:
            raise ValueError(
                "scope must contain 1..24 ASCII letters, digits, underscores or hyphens"
            )
        if self.owner_id is not None and (
            type(self.owner_id) is not int or not 1 <= self.owner_id <= 2**63 - 1
        ):
            raise ValueError("owner_id must be a positive numeric Telegram user ID")
        try:
            disabled = frozenset(self.disabled_dates)
        except TypeError as exc:
            raise ValueError("disabled_dates must contain date values") from exc
        if any(type(value) is not date for value in disabled):
            raise ValueError("disabled_dates must contain date values (not datetimes)")
        if self.is_selectable is not None and (
            not callable(self.is_selectable)
            or inspect.iscoroutinefunction(self.is_selectable)
            or inspect.iscoroutinefunction(getattr(self.is_selectable, "__call__", None))
        ):
            raise ValueError("is_selectable must be a synchronous date predicate")
        object.__setattr__(self, "disabled_dates", disabled)
        object.__setattr__(self, "_labels", resolve_locale(self.locale))

    def _month_in_bounds(self, year: int, month: int) -> bool:
        validate_month(year, month)
        first = date(year, month, 1)
        last = date(year, month, calendar.monthrange(year, month)[1])
        return first <= self.max_date and last >= self.min_date

    def selectable(self, value: date) -> bool:
        """Check inclusive bounds, explicit disabled dates and live predicate."""
        if type(value) is not date:
            raise TypeError("Expected datetime.date")
        if not self.min_date <= value <= self.max_date or value in self.disabled_dates:
            return False
        if self.is_selectable is not None:
            allowed = self.is_selectable(value)
            if type(allowed) is not bool:
                if inspect.iscoroutine(allowed):
                    allowed.close()
                raise TypeError("is_selectable must return bool synchronously")
            return allowed
        return True

    def _payload(self, action: CalendarAction, year: int = 0, month: int = 0, day: int = 0) -> str:
        value = CalendarCallback(
            scope=self.scope, action=action, year=year, month=month, day=day
        ).pack()
        if not 1 <= len(value.encode("utf-8")) <= MAX_CALLBACK_BYTES:
            raise ValueError("Calendar callback exceeds Telegram's byte limit")
        return value

    def _button(
        self,
        text: str,
        action: CalendarAction = CalendarAction.NOOP,
        year: int = 0,
        month: int = 0,
        day: int = 0,
    ) -> InlineKeyboardButton:
        return InlineKeyboardButton(
            text=text, callback_data=self._payload(action, year, month, day)
        )

    def _nav_button(self, label: str, target: tuple[int, int] | None) -> InlineKeyboardButton:
        if target is None or not self._month_in_bounds(*target):
            return self._button(self._labels.empty)
        return self._button(label, CalendarAction.NAVIGATE, *target)

    def render(self, year: int, month: int) -> InlineKeyboardMarkup:
        """Build a month markup without network calls or mutation of the locale."""
        if not self._month_in_bounds(year, month):
            raise ValueError("Requested month does not intersect the selectable date range")
        labels = self._labels
        header = [self._button(f"{labels.months[month - 1]} {year:04}")]
        weekdays = [self._button(labels.weekdays[(self.week_start + day) % 7]) for day in range(7)]
        rows: list[list[InlineKeyboardButton]] = [header, weekdays]
        for week in calendar.Calendar(self.week_start).monthdayscalendar(year, month):
            buttons = []
            for day in week:
                if day == 0:
                    buttons.append(self._button(labels.empty))
                elif self.selectable(date(year, month, day)):
                    buttons.append(self._button(str(day), CalendarAction.SELECT, year, month, day))
                else:
                    buttons.append(self._button(f"{labels.disabled} {day}"))
            rows.append(buttons)
        rows.append(
            [
                self._nav_button(labels.previous, adjacent_month(year, month, -1)),
                self._nav_button(labels.next, adjacent_month(year, month, 1)),
            ]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    def resolve(self, raw: str | None, *, actor_id: int | None = None) -> CalendarResult:
        """Validate untrusted callback data and re-check selectable dates.

        This does not answer Telegram, edit a message or invoke a business
        action. A user-bound calendar requires its owner from trusted state.
        Passing an owner derived from raw callback data would not be safe.
        """
        invalid = CalendarResult(CalendarOutcome.INVALID)
        if not isinstance(raw, str):
            return invalid
        try:
            if not 1 <= len(raw.encode("utf-8")) <= MAX_CALLBACK_BYTES:
                return invalid
            payload = CalendarCallback.unpack(raw)
            if payload.scope != self.scope or payload.pack() != raw:
                return invalid  # Reject noncanonical forms and foreign scopes.
        except (ValueError, TypeError, UnicodeError):
            return invalid
        if self.owner_id is not None and (type(actor_id) is not int or actor_id != self.owner_id):
            return CalendarResult(CalendarOutcome.UNAUTHORIZED)
        action = payload.action
        if action is CalendarAction.NOOP:
            return (
                CalendarResult(CalendarOutcome.NOOP)
                if (payload.year, payload.month, payload.day) == (0, 0, 0)
                else invalid
            )
        if action is CalendarAction.NAVIGATE:
            if payload.day != 0:
                return invalid
            try:
                if not self._month_in_bounds(payload.year, payload.month):
                    return invalid
            except ValueError:
                return invalid
            return CalendarResult(CalendarOutcome.NAVIGATE, year=payload.year, month=payload.month)
        if action is CalendarAction.SELECT:
            try:
                selected = date(payload.year, payload.month, payload.day)
            except ValueError:
                return invalid
            if not self.selectable(selected):
                return CalendarResult(CalendarOutcome.UNAVAILABLE)
            return CalendarResult(CalendarOutcome.SELECT, selected=selected)
        return invalid

    async def handle_callback(self, query: CallbackQuery) -> CalendarResult:
        """Answer callback once; update markup only for valid navigation.

        The caller still owns message/session binding, authorization, rechecking
        transactional business rules, selection responses and closing markup.
        """
        try:
            result = self.resolve(query.data, actor_id=query.from_user.id)
        finally:
            await query.answer()
        if result.outcome is not CalendarOutcome.NAVIGATE:
            return result
        assert result.year is not None and result.month is not None
        markup = self.render(result.year, result.month)
        bot = query.bot
        if bot is None:
            return CalendarResult(CalendarOutcome.UNAVAILABLE)
        try:
            if isinstance(query.message, Message):
                await bot.edit_message_reply_markup(
                    chat_id=query.message.chat.id,
                    message_id=query.message.message_id,
                    business_connection_id=query.message.business_connection_id,
                    reply_markup=markup,
                )
            elif query.inline_message_id is not None:
                await bot.edit_message_reply_markup(
                    inline_message_id=query.inline_message_id, reply_markup=markup
                )
            else:
                return CalendarResult(CalendarOutcome.UNAVAILABLE)
        except TelegramBadRequest as exc:
            if "message is not modified" not in exc.message.lower():
                raise
        return result

    def create_router(self, on_select: SelectionHandler) -> Router:
        """Build an isolated router for this trusted, fixed calendar context.

        Handles malformed payloads within this scope as acknowledged invalid
        no-ops; unrelated bot callbacks are not consumed. For dynamic per-user
        settings, create each instance from server-side state in your own
        callback handler instead (see README).
        """
        if not callable(on_select):
            raise ValueError("on_select must be an async callback")
        router = Router(name=f"inline-calendar-{self.scope}")

        @router.callback_query(F.data.startswith(f"{PREFIX}:{self.scope}:"))
        async def route_calendar(query: CallbackQuery) -> None:
            result = await self.handle_callback(query)
            if result.outcome is CalendarOutcome.SELECT and result.selected is not None:
                await on_select(query, result.selected)

        return router


def generate_calendar(
    year: int,
    month: int,
    lang: Locale = "ru",
    *,
    week_start: int = 0,
    min_date: date = date.min,
    max_date: date = date.max,
    disabled_dates: Iterable[date] = (),
    is_selectable: Selectable | None = None,
    scope: str = "calendar",
    owner_id: int | None = None,
) -> InlineKeyboardMarkup:
    """Convenient migration wrapper matching the old render-only signature.

    For callbacks, instantiate InlineCalendar with the same trusted settings;
    this wrapper does not retain or infer session state.
    """
    return InlineCalendar(
        locale=lang,
        week_start=week_start,
        min_date=min_date,
        max_date=max_date,
        disabled_dates=frozenset(disabled_dates),
        is_selectable=is_selectable,
        scope=scope,
        owner_id=owner_id,
    ).render(year, month)

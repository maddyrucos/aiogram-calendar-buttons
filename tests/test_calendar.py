from calendar import Calendar
from datetime import date, datetime

import pytest
from aiogram.types import InlineKeyboardMarkup

from maddyrucos_aiogram_calendar import (
    EN,
    RU,
    CalendarAction,
    CalendarCallback,
    CalendarLocale,
    CalendarOutcome,
    InlineCalendar,
    generate_calendar,
    get_month,
)


def data(scope, action, year=0, month=0, day=0):
    return CalendarCallback(scope=scope, action=action, year=year, month=month, day=day).pack()


def decode(button):
    assert button.callback_data is not None
    assert 1 <= len(button.callback_data.encode("utf-8")) <= 64
    return CalendarCallback.unpack(button.callback_data)


@pytest.mark.parametrize(
    "year,month,last",
    [
        (1900, 2, 28),
        (2000, 2, 29),
        (2024, 2, 29),
        (2025, 2, 28),
        (2026, 4, 30),
        (9999, 12, 31),
        (1, 1, 31),
    ],
)
@pytest.mark.parametrize("week_start", [0, 6, 2])
def test_calendar_grid_leap_year_and_week_order(year, month, last, week_start):
    cal = InlineCalendar(locale="en", week_start=week_start, scope="scope123")
    markup = cal.render(year, month)
    assert isinstance(markup, InlineKeyboardMarkup)
    rows = markup.inline_keyboard
    assert rows[0][0].text == f"{EN.months[month - 1]} {year:04}"
    assert [b.text for b in rows[1]] == [EN.weekdays[(week_start + i) % 7] for i in range(7)]
    expected = Calendar(week_start).monthdayscalendar(year, month)
    assert len(rows[2:-1]) == len(expected)
    actual = []
    for week, buttons in zip(expected, rows[2:-1]):
        assert len(buttons) == 7
        for day, button in zip(week, buttons):
            value = decode(button)
            if day:
                assert value.action == CalendarAction.SELECT
                assert (value.year, value.month, value.day) == (year, month, day)
                assert cal.resolve(button.callback_data).selected == date(year, month, day)
                actual.append(day)
            else:
                assert value.action == CalendarAction.NOOP
    assert actual == list(range(1, last + 1))
    assert all(decode(button).scope == cal.scope for row in rows for button in row)


def test_navigation_uses_exact_adjacent_month_and_edges():
    cal = InlineCalendar()
    dec = cal.render(2025, 12).inline_keyboard[-1]
    jan = cal.render(2026, 1).inline_keyboard[-1]
    assert (decode(dec[1]).year, decode(dec[1]).month) == (2026, 1)
    assert (decode(jan[0]).year, decode(jan[0]).month) == (2025, 12)
    assert cal.resolve(dec[1].callback_data).outcome == CalendarOutcome.NAVIGATE
    assert decode(cal.render(1, 1).inline_keyboard[-1][0]).action == CalendarAction.NOOP
    assert decode(cal.render(9999, 12).inline_keyboard[-1][1]).action == CalendarAction.NOOP


def test_inclusive_bounds_disabled_days_and_live_predicate():
    closed = {date(2026, 3, 5)}
    cal = InlineCalendar(
        min_date=date(2026, 3, 3),
        max_date=date(2026, 4, 2),
        disabled_dates=frozenset({date(2026, 3, 4)}),
        is_selectable=lambda value: value not in closed,
    )
    first = cal.render(2026, 3)
    buttons = [decode(button) for row in first.inline_keyboard for button in row]
    selected = {c.day for c in buttons if c.action == CalendarAction.SELECT}
    assert selected == {3, *range(6, 32)}
    assert decode(first.inline_keyboard[-1][0]).action == CalendarAction.NOOP
    assert decode(first.inline_keyboard[-1][1]).action == CalendarAction.NAVIGATE
    assert decode(cal.render(2026, 4).inline_keyboard[-1][1]).action == CalendarAction.NOOP
    for day in (2, 4, 5):
        assert (
            cal.resolve(data(cal.scope, CalendarAction.SELECT, 2026, 3, day)).outcome
            == CalendarOutcome.UNAVAILABLE
        )
    chosen = data(cal.scope, CalendarAction.SELECT, 2026, 3, 6)
    assert cal.resolve(chosen).outcome == CalendarOutcome.SELECT
    closed.add(date(2026, 3, 6))
    assert cal.resolve(chosen).outcome == CalendarOutcome.UNAVAILABLE
    assert (
        cal.resolve(data(cal.scope, CalendarAction.NAVIGATE, 2026, 2)).outcome
        == CalendarOutcome.INVALID
    )
    with pytest.raises(ValueError):
        cal.render(2026, 2)


def test_locale_defaults_custom_and_no_global_week_start_mutation():
    import calendar

    before = calendar.firstweekday()
    assert get_month(1) == "Январь" and get_month(2, "en") == "February"
    custom = CalendarLocale(
        tuple(f"Month-{i}" for i in range(1, 13)),
        ("M", "T", "W", "Th", "F", "Sa", "Su"),
        previous="Back",
        next="Next",
    )
    markup = generate_calendar(2026, 1, custom, week_start=6)
    assert markup.inline_keyboard[0][0].text == "Month-1 2026"
    assert markup.inline_keyboard[1][0].text == "Su"
    assert markup.inline_keyboard[-1][0].text == "Back"
    assert calendar.firstweekday() == before
    assert generate_calendar(2026, 1).inline_keyboard[1][0].text == RU.weekdays[0]


def test_binding_and_payload_size_and_no_user_id_exposure():
    scope = "x" * 24
    owner = 9223372036854775807
    cal = InlineCalendar(scope=scope, owner_id=owner)
    payload = data(scope, CalendarAction.SELECT, 9999, 12, 31)
    assert str(owner) not in payload and len(payload.encode("utf-8")) <= 64
    assert cal.resolve(payload, actor_id=owner).selected == date(9999, 12, 31)
    assert cal.resolve(payload, actor_id=1).outcome == CalendarOutcome.UNAUTHORIZED
    assert cal.resolve(payload).outcome == CalendarOutcome.UNAUTHORIZED
    assert (
        cal.resolve(data("other", CalendarAction.SELECT, 2026, 1, 1), actor_id=owner).outcome
        == CalendarOutcome.INVALID
    )


@pytest.mark.parametrize(
    "payload",
    [
        None,
        "",
        "dummy",
        "day_1_2_2026",
        "mrcal:calendar:d:2026:2:31",
        "mrcal:calendar:m:2026:2:1",
        "mrcal:calendar:n:2026:2:1",
        "mrcal:calendar:d:0:1:1",
        "mrcal:calendar:d:2026:13:1",
        "mrcal:calendar:d:2026:1:0",
        "mrcal:calendar:d:02026:1:1",
        "mrcal:calendar:d:2026:+1:1",
        "mrcal:calendar:d:2026:1:1:extra",
        "mrcal:calendar:x:2026:1:1",
        "mrcal:calendar:d:2026:1:1\n",
        "x" * 65,
        "🙂" * 17,
        "mrcal:other:d:2026:1:1",
    ],
)
def test_malformed_and_foreign_callbacks_fail_closed(payload):
    assert InlineCalendar().resolve(payload).outcome == CalendarOutcome.INVALID


@pytest.mark.parametrize(
    "kwargs",
    [
        {"week_start": -1},
        {"week_start": 7},
        {"week_start": True},
        {"scope": "x:y"},
        {"scope": "a" * 25},
        {"scope": "рус"},
        {"scope": "x\n"},
        {"owner_id": False},
        {"owner_id": 0},
        {"owner_id": -1},
        {"locale": "de"},
        {"min_date": date(2027, 1, 1), "max_date": date(2026, 1, 1)},
        {"min_date": datetime(2026, 1, 1)},
        {"disabled_dates": frozenset({"2026-01-01"})},
    ],
)
def test_invalid_config(kwargs):
    with pytest.raises(ValueError):
        InlineCalendar(**kwargs)


@pytest.mark.parametrize(
    "year,month", [(0, 1), (10000, 1), (2026, 0), (2026, 13), (True, 1), (2026, True), (2026, "1")]
)
def test_invalid_month(year, month):
    with pytest.raises(ValueError):
        InlineCalendar().render(year, month)


def test_nonboolean_predicate_rejected():
    cal = InlineCalendar(is_selectable=lambda _: "yes")
    with pytest.raises(TypeError):
        cal.render(2026, 1)
    with pytest.raises(TypeError):
        cal.resolve(data(cal.scope, CalendarAction.SELECT, 2026, 1, 1))


def test_async_predicate_and_wrong_locale_label_sequences_rejected():
    async def invalid(_: date) -> bool:
        return True

    with pytest.raises(ValueError):
        InlineCalendar(is_selectable=invalid)
    with pytest.raises(ValueError):
        CalendarLocale("abcdefghijkl", "abcdefg")

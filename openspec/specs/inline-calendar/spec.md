# Reusable aiogram 3 inline date picker

## Requirement: Pure deterministic month rendering
The library SHALL provide typed `InlineCalendar.render(year, month)` and
migration wrapper `generate_calendar(year, month, lang=...)`, returning
aiogram 3 `InlineKeyboardMarkup`. Years 1–9999, months 1–12, valid leap days;
month grid SHALL have seven weekday columns aligned to configurable first
weekday (0..6), RU/EN or custom 12-month and seven Monday-first labels.
Rendering SHALL NOT change process-global calendar settings or perform
Telegram network calls. Inclusive min/max date constraints, explicit disabled
dates and synchronous boolean predicate SHALL apply to rendered dates.
Adjacent navigation across year boundaries SHALL be disabled rather than
overflow or open a month outside inclusive bounds. Titles, weekday headers,
empty cells and disabled dates/navigation SHALL carry scoped no-op callbacks.

### Scenario: Leap year and boundaries
- **WHEN** a caller renders February 1900, 2000, or year 1/9999 edge months
- **THEN** only Gregorian valid days SHALL be selectable and navigation SHALL NOT overflow.

### Scenario: Locale and unavailable date
- **WHEN** another locale, week start, date bound or disabled rule is configured
- **THEN** the calendar grid SHALL align and labels reflect that instance;
  unavailable dates SHALL not encode select actions.

## Requirement: Compact validated callback and application-owned authorization
The library SHALL use typed aiogram `CallbackData` with stable namespace
`mrcal`, 1–24 ASCII scope, action plus date fields, maximum 64 UTF-8 bytes.
Untrusted raw callback inspection SHALL validate canonical encoding, exact scope,
valid action/field pairs, valid Gregorian dates and current bounds/predicate.
Wrong scope, malformed/oversize input or impossible dates SHALL fail closed.
If owner binding is configured, expected owner comes from trusted application
state and MUST equal the actual Telegram actor ID. Owner ID SHALL NOT be included
in callback payload. Selection is a proposal only; caller SHALL enforce session,
message/context binding, expiry, permissions and atomic availability when
applying business changes. No credentials in callback, no DB assumptions.

### Scenario: Forged, stale, or unavailable date
- **WHEN** a callback is malformed, wrong scope, wrong owner, disabled, or date
  availability has changed since rendering
- **THEN** selected date SHALL NOT be returned and business callback SHALL NOT run.

## Requirement: Opt-in interaction and isolation
A caller MAY inspect a callback with `resolve()` without I/O or call
`handle_callback()` with a bot-bound aiogram 3 CallbackQuery. The latter SHALL
answer once and edit markup only for valid month navigation. Inline and normal
messages SHOULD be supported, inaccessible messages SHALL not be edited, known
not-modified responses MAY be ignored, other API errors SHALL propagate.
An optional scoped Router SHALL acknowledge invalid callbacks within its own
scope, never consume unrelated callbacks, and invoke caller async selection
handler only for a valid SELECT. Library SHALL NOT start a Bot, Dispatcher polling,
webhook, storage or business workflow on import or construction.

### Scenario: Router navigation and select
- **WHEN** test Dispatcher delivers valid select, valid navigation, no-op,
  malformed scope, foreign scope or unauthorized owner callbacks
- **THEN** only valid select reaches the business handler, navigation edits markup,
  owned-scope callbacks are answered once, and unrelated callbacks remain available.

## Requirement: Distributable typed Python package
The distribution SHALL be named `aiogram-calendar-buttons`, import package
`aiogram_calendar_buttons`. The new distribution SHALL start at version 0.1.0;
previously published releases under a different name SHALL NOT be overwritten.
The package SHALL retain the existing MIT license, expose typed `src` API and
`py.typed`, use pyproject dependency/metadata compatible with supported aiogram
3 and Python 3.11+, and provide bilingual usage/migration/publishing instructions.
Wheel and sdist SHALL build and pass distribution checks and isolated import.
No automatic publication or secret handling SHALL be added; PyPI upload remains
an explicit maintainer operation. Tests SHALL run using synthetic dates and a
fake Telegram session, not real bot credentials or network requests to Telegram.

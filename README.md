# aiogram-calendar-buttons

[English](#english) · [Русский](#русский) · [Publishing / Публикация](https://github.com/maddyrucos/calendar_inline_keyboard_aiogram2/blob/main/docs/publishing.md)

Typed inline date picker for [aiogram 3](https://docs.aiogram.dev/en/latest/),
rewritten from `calendar_inline_keyboard_aiogram2`. It has no database, FSM,
network startup, scheduler or bot credentials of its own. You control your bot,
availability rules and what a selected date means.

**Status:** source distribution and wheel for the first `aiogram-calendar-buttons`
release, `0.1.0`; publication under this new name is a separate maintainer step. Python
3.11+, aiogram `>=3.32,<4` (current 3.34.0 tested). MIT license.

## English

### Features

- Month navigation and day selection across years 1–9999, leap years included.
- Russian/English month and weekday labels, custom locale, configurable week start.
- Inclusive `min_date`/`max_date`, disabled dates and a synchronous availability predicate.
- Compact namespaced aiogram `CallbackData`, byte-limit validation and explicit no-op buttons.
- Typed `CalendarResult`, optional user binding from server-side context, pure renderer,
  explicit callback handler or isolated Router.
- No automatic booking, persistence or confirmation; handle application transactions yourself.

### Install

From the reviewed source checkout **before PyPI publication**:

```sh
python -m pip install .
# Development:
uv sync --locked
uv run --locked pytest
```

After maintainers publish the new distribution on PyPI:

```sh
python -m pip install aiogram-calendar-buttons
```

### Quick example: fixed calendar context

```python
from datetime import date

from aiogram import Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiogram_calendar_buttons import InlineCalendar

# Shared demo context only. For a personal booking use the state-bound pattern below.
calendar = InlineCalendar(
    locale="en",
    week_start=0,  # Monday; 6 = Sunday
    min_date=date(2026, 1, 1),
    max_date=date(2027, 12, 31),
    disabled_dates=frozenset({date(2026, 5, 1)}),
    is_selectable=lambda day: day.weekday() < 5,
    scope="example",
)
router = Router()

@router.message(Command("calendar"))
async def show_calendar(message: Message) -> None:
    await message.answer("Choose a date:", reply_markup=calendar.render(2026, 5))

async def selected(query: CallbackQuery, day: date) -> None:
    # The callback spinner has already been answered. Do business checks here.
    if isinstance(query.message, Message):
        await query.message.answer(f"Selected: {day.isoformat()}")

router.include_router(calendar.create_router(selected))
dispatcher = Dispatcher()
dispatcher.include_router(router)
# Include in your actual bot application. The library never starts polling or a webhook.
```

`calendar.render(year, month)` builds `InlineKeyboardMarkup` synchronously.
The header and weekday cells, days outside bounds, explicit unavailable days
and disabled navigation buttons carry a clear no-op callback. Every week has
seven columns. Navigation beyond permitted dates/year bounds does not overflow.
`handle_callback()` answers once, edits valid navigation markup (including
inline messages) and returns a result; it never completes a booking or removes
the keyboard on selection. Non-modified markup errors are harmless; other
Telegram API errors propagate to the caller. Inaccessible messages cannot be
navigated. No actual Telegram I/O occurs in rendering or `resolve()`.

### Real bot: per-user/session authorization and dynamic state

Do not treat callback data as trusted authorization. Store a random context
scope (for example `secrets.token_urlsafe(12)`, 24 ASCII characters maximum),
calendar owner, chat/message ID or inline message ID, expiry, date limits and
business state server-side. Resolve this state when receiving a callback.
Bind the calendar to the known owner, **not `query.from_user.id` taken blindly at
callback time**. Never infer ownership from a callback value supplied by the
client. The owner ID is intentionally not encoded in the payload.

For dynamic contexts, use your own Router instead of creating one Router per
user:

```python
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from aiogram_calendar_buttons import CalendarCallback, CalendarOutcome, InlineCalendar

router = Router()

@router.callback_query(CalendarCallback.filter())
async def on_calendar(query: CallbackQuery, callback_data: CalendarCallback) -> None:
    # Implement these app-specific functions in your application, not this library.
    session = await load_active_calendar_session(callback_data.scope)
    if session is None or not session.matches_message(query):
        await query.answer()  # stale context; fail closed
        return
    calendar = InlineCalendar(
        scope=session.scope,
        owner_id=session.owner_id,
        locale=session.locale,
        min_date=session.min_date,
        max_date=session.max_date,
        disabled_dates=frozenset(await list_disabled_dates(session)),
    )
    result = await calendar.handle_callback(query)
    if result.outcome is CalendarOutcome.SELECT and result.selected is not None:
        # Recheck authorization, session/version and availability in your DB transaction.
        # A concurrent slot reservation can invalidate the display before the click.
        await reserve_date_if_still_available(session, query.from_user.id, result.selected)
```

The `CallbackData.filter()` above only routes well-formed calendar callbacks;
consider a subsequent scoped raw-prefix filter that silently answers malformed
payloads. For example `F.data.startswith("mrcal:")` **after** typed handlers
and only if your application owns that prefix. `create_router()` handles malformed
payloads for its configured scope automatically. Use a unique scope for a
fixed context; do not register competing routers for the same scope.

`CalendarResult` has `outcome` (`SELECT`, `NAVIGATE`, `NOOP`, `INVALID`,
`UNAUTHORIZED`, `UNAVAILABLE`), `selected: date | None`, and `year/month` for
navigation. `resolve(raw, actor_id=...)` is pure (no Telegram I/O), accepts
only canonical payloads, revalidates the calendar date and current availability.
It cannot establish business ownership, session expiry, message binding, or
atomic booking by itself. A forged payload targeting another in-range available
date can be a valid selection; never treat it as a committed action without
server-side authorization and business constraints.

`is_selectable` must be a fast synchronous `Callable[[date], bool]`; do not do
blocking/async database I/O inside it. Fetch availability in your application
first, pass a snapshot of disabled dates/predicate, then recheck on selection.

### API overview

```python
from aiogram_calendar_buttons import (
    CalendarAction, CalendarCallback, CalendarLocale, CalendarOutcome,
    CalendarResult, InlineCalendar, EN, RU, generate_calendar, get_month,
)

markup = generate_calendar(2026, 5, lang="ru", week_start=0)
assert get_month(1, "en") == "January"
```

Locale can be `"ru"`, `"en"`, or `CalendarLocale(months=(...), weekdays=(...))`
with 12 month names and seven weekday names in Monday-first order, plus optional
`previous`, `next`, `empty`, `disabled` labels. Default locale is Russian and
week starts Monday. Locale is per instance; it never mutates global Python
calendar/locale state. Scope uses 1–24 ASCII alphanumeric/underscore/hyphen
characters, encoded with the compact namespace:

```text
mrcal:<scope>:n:0:0:0         no-op
mrcal:<scope>:m:2026:5:0      navigate to month
mrcal:<scope>:d:2026:5:12     select date
```

Payload is at most 64 UTF-8 bytes. `CalendarCallback` is interoperable with
aiogram 3 filters, e.g. `CalendarCallback.filter(F.scope == "booking")`.
Raw format is an implementation contract for the current version; favor the
public factory and inspect `CalendarResult` rather than splitting strings.

### Migrate from the first package name

The original Python distribution `maddyrucos-aiogram-calendar==0.1.0` used
`maddyrucos_aiogram_calendar` as its import. The project is now
`aiogram-calendar-buttons`, with import `aiogram_calendar_buttons`. Update
your dependency and imports. These are separate PyPI projects: the old release
is not overwritten, and the new name starts with its own `0.1.0`. The date picker
API and callback wire format remain unchanged. After verifying the migration,
remove the old dependency only if nothing else in your project uses it.

### Migrate from aiogram 2

| Before | Now |
|---|---|
| `from inline_calendar import generate_calendar` | `from aiogram_calendar_buttons import generate_calendar` |
| `generate_calendar(year, month, lang)` | Same render-only signature, optional keyword configuration |
| `InlineKeyboardMarkup(row_width=7).insert(...).row()` | `InlineKeyboardMarkup(inline_keyboard=[...])` generated internally |
| `day_...`, `next_...`, `prev_...`, `dummy` | Typed namespaced callbacks + `InlineCalendar.resolve/handle_callback` |
| `Dispatcher.callback_query_handler` | aiogram 3 `Router.callback_query` / `create_router` |
| Old example with `Database.database` and worker-specific rules | App provides availability from its DB and owns business transactions |

`get_month()` now fails explicitly on invalid month or unsupported locale.
Do not reuse old callback markup after upgrade: edit/reissue it, or answer stale
legacy callbacks separately while transitioning. Old aiogram 2 files remain in
Git history; they are intentionally not shipped in the new Python package.

## Русский

### Возможности

Готовый переиспользуемый календарь для ботов: **aiogram >=3.32,<4**,
Python 3.11+. Пакет сохраняет
идею старого календаря с семью колонками и переключением месяцев, но не содержит
жёстко привязанных к приложению БД, токенов, запуска polling или логики записи.

- Високосные годы и переход декабрь/январь, годы от 1 до 9999.
- RU/EN и свои названия, начало недели от понедельника (0) до воскресенья (6).
- Включительные границы дат, невыбираемые дни, проверка доступности при нажатии.
- `CallbackData`, короткий префикс, заглушки/no-op, безопасная проверка дат и scope.
- Типизированный результат, свой Router либо готовый обработчик, опциональный
  владелец календаря из доверенного server-side state.

### Установка и использование

До публикации на PyPI устанавливайте из просмотренного checkout:

```sh
python -m pip install .
# Для разработки:
uv sync --locked
uv run --locked pytest
```

После публикации под новым именем будет доступно `pip install aiogram-calendar-buttons`.
Версия `0.1.0` для нового distribution подготовлена; публикация остаётся отдельным шагом.

Минимальный вариант, если вам нужно только отображение:

```python
from datetime import date
from aiogram_calendar_buttons import InlineCalendar, generate_calendar

markup = generate_calendar(2026, 5, lang="ru")
calendar = InlineCalendar(
    locale="ru",
    week_start=0,
    min_date=date(2026, 5, 5),
    max_date=date(2026, 7, 31),
    disabled_dates=frozenset({date(2026, 5, 9)}),
    is_selectable=lambda day: day.weekday() != 6,
    scope="booking-demo",
)
markup = calendar.render(2026, 5)
```

Чтобы обработать кнопки, подключите Router в ваше приложение:

```python
from datetime import date
from aiogram import Router
from aiogram.types import CallbackQuery, Message

async def on_selected(query: CallbackQuery, day: date) -> None:
    # Сначала реальные проверки прав и доступности в транзакции вашей БД.
    if isinstance(query.message, Message):
        await query.message.answer(f"Выбрана дата: {day:%d.%m.%Y}")

router = Router()
router.include_router(calendar.create_router(on_selected))
# Если Dispatcher создан в вашем приложении:
# dispatcher.include_router(router)
```

Показать `calendar.render(year, month)` можно через
`await message.answer("Выберите дату", reply_markup=markup)`. При переходе месяца
обработчик обновит только клавиатуру, при выборе отдаст `datetime.date`; при
пустой/недоступной кнопке — ответит на callback, не меняя состояние.
Вы сами подтверждаете запись и решаете, когда закрыть/очистить клавиатуру.

Для календаря отдельного пользователя используйте схему из английского раздела
**Real bot: per-user/session authorization and dynamic state**. Создавайте `scope`
и связывайте его с реальным владельцем, чатом/сообщением, сроком и настройками
в серверном состоянии (FSM/БД). `owner_id` задаётся из этого состояния;
не доверяйте ID или контексту, которые сообщает клиент, и не назначайте владельца
из `query.from_user.id` прямо на этапе обработки поддельного callback. Библиотека
не хранит сессии и не может проверить бронирование транзакционно. Доступность из
БД сначала получите асинхронно, затем передайте snapshot; `is_selectable` —
быстрый синхронный предикат, не запрос к БД. Проверяйте доступность ещё раз на
момент фактической записи.

Для собственной логики используйте `CalendarCallback.filter()` и
`calendar.resolve(query.data, actor_id=query.from_user.id)` без Telegram I/O;
`await calendar.handle_callback(query)` выполняет answer + допустимую навигацию.
Результаты `CalendarOutcome`: SELECT (выбранная дата), NAVIGATE (год/месяц),
NOOP, INVALID, UNAUTHORIZED, UNAVAILABLE. Незнакомые namespace не поглощаются
`create_router`; ошибки Telegram, кроме «message is not modified», передаются
вызывающему приложению.

### Миграция с первого имени пакета

Предыдущий distribution `maddyrucos-aiogram-calendar==0.1.0` импортировался как
`maddyrucos_aiogram_calendar`. Теперь зависимость — `aiogram-calendar-buttons`,
импорт — `aiogram_calendar_buttons`. Замените имя в зависимостях и импортах.
API и формат callback не изменились; версия `0.1.0` начинается заново для нового
имени PyPI. Старый проект и его релиз не перезаписываются.

### Миграция

Из старого `inline_calendar.py` перенесены `get_month()` и `generate_calendar()`
как публичные функции, но импортировать их теперь нужно из
`aiogram_calendar_buttons`. В aiogram 3 разметка задаётся списком строк,
а не `markup.insert()/row()`. Старые `day_...`, `prev_...`, `next_...`, `dummy`
заменены typed callback; старые сообщения с клавиатурами нужно обновить.
`old.py` зависел от неизвестной бизнес-БД; вместо него передавайте правила
доступности в `InlineCalendar` и проверяйте бизнес-операцию в своём обработчике.

### Тестирование, сборка и выпуск

```sh
uv sync --locked
uv run --locked ruff check src tests
uv run --locked pytest
RELEASE_DIST=$(mktemp -d)
uv run --locked python -m build --outdir "$RELEASE_DIST"
uv run --locked twine check --strict "$RELEASE_DIST"/*
```

Тесты работают без токена и без внешнего Telegram API; для Router используется
aiogram Dispatcher и фиктивная session. Для публикации нужен отдельный осознанный
шаг владельца. Подробное руководство по прямой публикации на PyPI, необязательному TestPyPI и Trusted Publishing:
[docs/publishing.md](https://github.com/maddyrucos/calendar_inline_keyboard_aiogram2/blob/main/docs/publishing.md). Спеки: [inline calendar](https://github.com/maddyrucos/calendar_inline_keyboard_aiogram2/blob/main/openspec/specs/inline-calendar/spec.md).

[MIT License](LICENSE)

import asyncio
from datetime import date, datetime, timezone

from aiogram import Bot, Dispatcher, Router
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import AnswerCallbackQuery, EditMessageReplyMarkup
from aiogram.types import CallbackQuery, Chat, InaccessibleMessage, Message, Update, User

from maddyrucos_aiogram_calendar import (
    CalendarAction,
    CalendarCallback,
    CalendarOutcome,
    InlineCalendar,
)

# Syntactically valid synthetic token only. Fake session is the complete I/O boundary.
TOKEN = "123456:synthetic_token_only_for_local_tests"


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []
        self.edit_error = None

    async def close(self):
        pass

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if isinstance(method, EditMessageReplyMarkup) and self.edit_error:
            raise TelegramBadRequest(method=method, message=self.edit_error)
        return True

    async def stream_content(self, url, headers, timeout, chunk_size, raise_for_status=True):
        raise AssertionError("No actual network is permitted")
        yield b""


def payload(scope, action, year=0, month=0, day=0):
    return CalendarCallback(scope=scope, action=action, year=year, month=month, day=day).pack()


def update(raw, update_id=1, actor=123, inline=False, inaccessible=False):
    user = User(id=actor, is_bot=False, first_name="Synthetic")
    chat = Chat(id=actor, type="private")
    message = (
        None
        if inline
        else (
            InaccessibleMessage(message_id=7, chat=chat, date=0)
            if inaccessible
            else Message(
                message_id=7, date=datetime.now(timezone.utc), chat=chat, text="Synthetic calendar"
            )
        )
    )
    return Update(
        update_id=update_id,
        callback_query=CallbackQuery(
            id=f"cq-{update_id}",
            from_user=user,
            chat_instance="synthetic",
            data=raw,
            message=message,
            inline_message_id="synthetic-inline" if inline else None,
        ),
    )


def test_actual_aiogram_dispatcher_routes_and_answers_once():
    async def run():
        session = FakeSession()
        bot = Bot(TOKEN, session=session)
        dp = Dispatcher()
        other = Router()
        seen = []
        unrelated = []
        cal = InlineCalendar(scope="booking", owner_id=123)

        async def selected(query, value):
            seen.append((query.from_user.id, value))

        @other.callback_query()
        async def other_callback(query):
            unrelated.append(query.data)

        dp.include_router(cal.create_router(selected))
        dp.include_router(other)
        cases = [
            update(payload("booking", CalendarAction.SELECT, 2026, 2, 1), 1),
            update(payload("booking", CalendarAction.SELECT, 2026, 2, 1), 2, actor=999),
            update(payload("booking", CalendarAction.NOOP), 3),
            update(payload("booking", CalendarAction.NAVIGATE, 2026, 3), 4),
            update("mrcal:booking:bad", 5),
            update(payload("different", CalendarAction.SELECT, 2026, 2, 1), 6),
        ]
        for item in cases:
            await dp.feed_update(bot, item)
        assert seen == [(123, date(2026, 2, 1))]
        assert unrelated == [cases[-1].callback_query.data]
        assert len([m for m in session.calls if isinstance(m, AnswerCallbackQuery)]) == 5
        edits = [m for m in session.calls if isinstance(m, EditMessageReplyMarkup)]
        assert len(edits) == 1 and edits[0].chat_id == 123 and edits[0].message_id == 7
        assert edits[0].reply_markup.inline_keyboard[0][0].text == "Март 2026"
        await session.close()

    asyncio.run(run())


def test_inline_navigation_inaccessible_and_not_modified():
    async def run():
        session = FakeSession()
        bot = Bot(TOKEN, session=session)
        cal = InlineCalendar(scope="inline")
        raw = payload("inline", CalendarAction.NAVIGATE, 2026, 4)
        item = update(raw, inline=True).callback_query.as_(bot)
        result = await cal.handle_callback(item)
        assert (
            result.outcome == CalendarOutcome.NAVIGATE
            and session.calls[-1].inline_message_id == "synthetic-inline"
        )
        item = update(raw, inaccessible=True).callback_query.as_(bot)
        assert (await cal.handle_callback(item)).outcome == CalendarOutcome.UNAVAILABLE
        session.edit_error = "Bad Request: message is not modified"
        item = update(raw).callback_query.as_(bot)
        assert (await cal.handle_callback(item)).outcome == CalendarOutcome.NAVIGATE
        session.edit_error = "Bad Request: message to edit not found"
        try:
            await cal.handle_callback(item)
        except TelegramBadRequest:
            pass
        else:
            raise AssertionError("Unexpected Telegram error suppressed")
        assert len([m for m in session.calls if isinstance(m, AnswerCallbackQuery)]) == 4
        await session.close()

    asyncio.run(run())

import asyncio
import types

import pytest

from cogs.chat import Chat
from tests.fakes import FakeBot, FakeMessage
from utils import ai


@pytest.fixture
def brain(monkeypatch):
    """Replaces Gemini: answers with `answer` and records what it was asked."""
    state = types.SimpleNamespace(answer="pong", asked=[])

    async def fake_ask_gemini(user_message, username):
        state.asked.append((user_message, username))
        return state.answer

    monkeypatch.setattr(ai, "ask_gemini", fake_ask_gemini)
    return state


def ping(cog, bot, text="hello", **kwargs):
    message = FakeMessage(f"<@{bot.user.id}> {text}", mentions=[bot.user], **kwargs)
    asyncio.run(cog.on_message(message))
    return message


def test_a_ping_gets_an_ai_reply_and_the_mention_is_not_sent_to_the_ai(brain):
    bot = FakeBot()
    message = ping(Chat(bot), bot, "how sharp are you?")

    assert message.replies == ["pong"]
    assert brain.asked == [("how sharp are you?", "Ed")]


def test_a_message_that_does_not_mention_the_bot_is_ignored(brain):
    bot = FakeBot()
    message = FakeMessage("just chatting")
    asyncio.run(Chat(bot).on_message(message))

    assert message.replies == []
    assert brain.asked == []


def test_other_bots_are_ignored(brain):
    bot = FakeBot()
    message = ping(Chat(bot), bot, is_bot=True)

    assert message.replies == []
    assert brain.asked == []


def test_a_second_ping_inside_the_cooldown_gets_an_hourglass_instead_of_a_reply(brain):
    bot = FakeBot()
    cog = Chat(bot)

    first = ping(cog, bot, author_id=1)
    second = ping(cog, bot, author_id=1)
    someone_else = ping(cog, bot, author_id=2)

    assert first.replies == ["pong"]
    assert second.replies == [] and second.reactions == ["⏳"]
    assert someone_else.replies == ["pong"]
    assert len(brain.asked) == 2


def test_ai_text_cannot_ping_anyone_while_the_asker_is_still_notified(brain):
    bot = FakeBot()
    brain.answer = "@everyone <@123> <@&456> hello"
    message = ping(Chat(bot), bot)

    allowed = message.reply_options[0]["allowed_mentions"]
    assert (allowed.everyone, allowed.users, allowed.roles) == (False, False, False)
    assert allowed.replied_user is True


def test_a_long_ai_answer_is_sent_as_several_messages(brain):
    bot = FakeBot()
    brain.answer = "y" * 4500
    message = ping(Chat(bot), bot)

    assert message.replies == ["y" * 2000]
    assert message.channel.sent == ["y" * 2000, "y" * 500]
    assert all(options["allowed_mentions"].users is False for options in message.channel.options)

import asyncio
import datetime
import types

import pytest

from cogs.general import General
from tests.fakes import FakeBot, FakeInteraction
from tests.sample import LEADERBOARD
from utils import aoc, season, storage


@pytest.fixture
def hq(monkeypatch):
    """Replaces the AoC request. Set `answer` to a leaderboard, None, or an AocError."""
    state = types.SimpleNamespace(answer=LEADERBOARD)

    async def get_leaderboard(year=None):
        if isinstance(state.answer, Exception):
            raise state.answer
        return state.answer

    async def get_leaderboard_data(year=None):
        return None if isinstance(state.answer, Exception) else state.answer

    monkeypatch.setattr(aoc, "get_leaderboard", get_leaderboard)
    monkeypatch.setattr(aoc, "get_leaderboard_data", get_leaderboard_data)
    return state


def use(command, *args, user_id=1):
    """Run a slash command of the General cog and return the interaction."""
    interaction = FakeInteraction(user_id=user_id)
    asyncio.run(command.callback(General(FakeBot()), interaction, *args))
    return interaction


# --- /link -------------------------------------------------------------------

def test_link_saves_the_name_as_it_is_spelled_on_the_leaderboard(data_dir, hq):
    interaction = use(General.link, "ada", user_id=111)

    assert storage.load_users() == {"Ada": 111}
    assert interaction.replies() == ["✅ **Identity Verified.** Linked `Ada` to <@111>."]


def test_link_accepts_an_anonymous_member_by_its_anon_label(data_dir, hq):
    use(General.link, "anon #4", user_id=111)

    assert storage.load_users() == {"Anon #4": 111}


def test_link_refuses_a_name_that_is_not_on_the_leaderboard(data_dir, hq):
    interaction = use(General.link, "Zed", user_id=111)

    assert storage.load_users() == {}
    assert interaction.replies() == [
        "\U0001f6ab **User Not Found:** The username `Zed` does not exist on the leaderboard."
    ]


def test_link_refuses_a_second_name_for_the_same_person(data_dir, hq):
    storage.save_user("Ada", 111)

    interaction = use(General.link, "Bob", user_id=111)

    assert storage.load_users() == {"Ada": 111}
    assert interaction.replies() == [
        "\U0001f6ab **Access Denied:** You are already registered as `Ada`.\n"
        "One operative cannot man two stations. Contact an admin if this is an error."
    ]


def test_link_refuses_a_name_that_someone_else_has_claimed(data_dir, hq):
    storage.save_user("Ada", 111)

    interaction = use(General.link, "ada", user_id=222)

    assert storage.load_users() == {"Ada": 111}
    assert interaction.replies() == [
        "\U0001f6ab **Identity Conflict:** The user `Ada` is already claimed by <@111>."
    ]


def test_link_reports_when_the_leaderboard_cannot_be_fetched(data_dir, hq):
    hq.answer = aoc.AocUnreachable("down")

    interaction = use(General.link, "Ada", user_id=111)

    assert storage.load_users() == {}
    assert interaction.replies() == [
        "❌ **Network Error:** Could not fetch leaderboard. Try again later."
    ]


# --- /check_api --------------------------------------------------------------

def test_check_api_reports_the_number_of_members(hq):
    interaction = use(General.check_api)

    assert interaction.replies() == [
        "\U0001f50d Verifying credentials with HQ...",
        "✅ **Connection Established.** Linked to leaderboard with 4 operatives.",
    ]


def test_check_api_points_at_the_view_key_when_aoc_rejects_the_request(hq):
    hq.answer = aoc.AocRejected(400)

    verdict = use(General.check_api).replies()[-1]

    assert verdict.startswith("❌ **Connection Failed.**")
    assert "HTTP 400" in verdict
    assert "AOC_VIEW_KEY" in verdict
    assert "cookie" not in verdict.lower()


def test_check_api_says_so_when_aoc_cannot_be_reached(hq):
    hq.answer = aoc.AocUnreachable("timeout")

    verdict = use(General.check_api).replies()[-1]

    assert verdict.startswith("❌ **Connection Failed.**")
    assert "could not be reached" in verdict
    assert "AOC_VIEW_KEY" not in verdict


def test_check_api_keeps_the_old_message_for_missing_settings(hq):
    hq.answer = aoc.AocNotConfigured("Missing AoC credentials in config.")

    assert use(General.check_api).replies()[-1] == (
        "❌ **Connection Failed.** Check credentials in config.")


# --- /next -------------------------------------------------------------------

def test_next_counts_down_to_midnight_in_aoc_time(monkeypatch):
    evening = datetime.datetime(2026, 12, 1, 18, 30, 15, tzinfo=season.AOC_TZ)
    monkeypatch.setattr(season, "aoc_now", lambda: evening)

    assert use(General.next).replies() == ["⏳ **Next Puzzle Unlock:** 5h 29m 45s"]

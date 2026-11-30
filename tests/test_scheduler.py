import asyncio
import datetime
import types

import pytest

from cogs.scheduler import Scheduler
from tests.fakes import FakeBot, FakeChannel, FakeInteraction
from tests.sample import LEADERBOARD
from utils import aoc, season, storage


def at(year, month, day, hour=3):
    """A moment in AoC time. 03:00 there is 08:00 UTC, when the daily report runs."""
    return datetime.datetime(year, month, day, hour, tzinfo=season.AOC_TZ)


DEC_1 = at(2026, 12, 1)


@pytest.fixture
def aoc_data(monkeypatch):
    """Replaces the AoC request. `answers` are served in order (None is a failed
    request); the last one repeats. `asked` records the year of every request."""
    state = types.SimpleNamespace(answers=[LEADERBOARD], asked=[])

    async def fake_get_leaderboard_data(year=None):
        state.asked.append(year)
        return state.answers.pop(0) if len(state.answers) > 1 else state.answers[0]

    monkeypatch.setattr(aoc, "get_leaderboard_data", fake_get_leaderboard_data)
    return state


def play(scenario, channel=None):
    """Run `scenario(cog, sleeps)` with a scheduler whose waits are recorded, not slept."""
    async def main():
        cog = Scheduler(FakeBot(channel))
        sleeps = []

        async def fake_sleep(seconds):
            sleeps.append(seconds)

        cog._sleep = fake_sleep
        try:
            await scenario(cog, sleeps)
        finally:
            cog.cog_unload()
        return sleeps

    return asyncio.run(main())


# --- Daily mission report ----------------------------------------------------

def test_report_names_members_without_two_stars_and_pings_the_linked_ones(data_dir, aoc_data):
    storage.save_user("Bob", 222)
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.run_mission_check(now=DEC_1)

    play(scenario, channel)

    assert channel.sent == [
        "\U0001f335 **Day 1 Mission Report**\n"
        "⚠ **MIA (0/2 Stars):** Cy, Anon #4\n"
        "⏳ **In the Field (1/2 Stars):** <@222>\n"
        "\n"
        "Move out: https://adventofcode.com/2026/day/1"
    ]
    assert aoc_data.asked == [2026]


def test_report_when_everyone_has_both_stars(data_dir, aoc_data):
    done = {"1": {"1": {"get_star_ts": 1, "star_index": 1}, "2": {"get_star_ts": 2, "star_index": 2}}}
    members = {key: dict(member, completion_day_level=done)
               for key, member in LEADERBOARD["members"].items()}
    aoc_data.answers = [{"members": members}]
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.run_mission_check(now=DEC_1)

    play(scenario, channel)

    assert channel.sent == [
        "\U0001f389 **Day 1 Debrief:** Mission Accomplished! The entire squad has secured 2 stars."
    ]


# --- The timers --------------------------------------------------------------

@pytest.mark.parametrize("day", [at(2026, 11, 30), at(2026, 12, 14), at(2027, 1, 1)])
def test_nothing_is_posted_or_requested_outside_the_season(data_dir, aoc_data, day):
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.daily_reminder_tick(now=day)
        await cog.daily_leaderboard_tick(now=day)

    play(scenario, channel)

    assert channel.sent == []
    assert aoc_data.asked == []


@pytest.mark.parametrize("day_of_month", [1, 12])
def test_both_daily_posts_run_on_puzzle_days(data_dir, aoc_data, day_of_month):
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.daily_reminder_tick(now=at(2026, 12, day_of_month))
        await cog.daily_leaderboard_tick(now=at(2026, 12, day_of_month, 18))

    play(scenario, channel)

    assert len(channel.sent) == 2
    assert f"**Day {day_of_month} Mission Report**" in channel.sent[0]
    assert "**Tactical Standings (Current Score)**" in channel.sent[1]


def test_the_day_after_the_season_brings_final_standings_and_a_farewell(data_dir, aoc_data):
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.daily_reminder_tick(now=at(2026, 12, 13))

    play(scenario, channel)

    assert len(channel.sent) == 2
    assert channel.sent[0].startswith(
        "\U0001f384✨ **FINAL SEASON REPORT: MISSION ACCOMPLISHED** ✨\U0001f384\n")
    assert channel.sent[1] == (
        "\U0001f335 **At ease, soldiers!** The 12-Day Advent season has concluded.\n"
        "Automated daily directives are now suspended. Rest up for next year.\n"
        "\n"
        "*CactiBot out.*"
    )


def test_the_timers_are_still_running_after_the_season_ends(data_dir, aoc_data):
    seen = {}

    async def scenario(cog, sleeps):
        await cog.daily_reminder_tick(now=at(2026, 12, 13))
        await asyncio.sleep(0)
        seen["cancelled"] = (cog.daily_reminder.is_being_cancelled(),
                             cog.daily_leaderboard.is_being_cancelled())
        seen["running"] = (cog.daily_reminder.is_running(), cog.daily_leaderboard.is_running())

    play(scenario, FakeChannel())

    assert seen == {"cancelled": (False, False), "running": (True, True)}


def test_a_crash_in_a_daily_post_does_not_stop_its_timer(data_dir, aoc_data):
    async def scenario(cog, sleeps):
        async def explode(now=None):
            raise RuntimeError("boom")

        cog.daily_reminder_tick = explode
        cog.daily_leaderboard_tick = explode
        await cog.daily_reminder()          # must swallow the error, or discord.py stops the timer
        await cog.daily_leaderboard()

    play(scenario, FakeChannel())


# --- Standings ---------------------------------------------------------------

def test_standings_are_ranked_with_medals_and_pings(data_dir, aoc_data):
    storage.save_user("Bob", 222)
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.run_leaderboard_post(now=DEC_1)

    play(scenario, channel)

    assert channel.sent == [
        "\U0001f3c6 **Tactical Standings (Current Score)**\n"
        "-----------------------------------\n"
        "\U0001f947 **Ada** • 30 pts (2 ⭐)\n"
        "\U0001f948 **<@222>** • 30 pts (1 ⭐)\n"
        "\U0001f949 **Cy** • 5 pts (0 ⭐)\n"
        "#4 **Anon #4** • 0 pts (0 ⭐)"
    ]


def test_long_standings_are_posted_as_several_messages(data_dir, aoc_data):
    members = {
        str(i): {"id": i, "name": f"Member number {i:03d}", "stars": 0, "local_score": 1000 - i,
                 "global_score": 0, "last_star_ts": 0, "completion_day_level": {}}
        for i in range(1, 151)
    }
    aoc_data.answers = [{"members": members}]
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.run_leaderboard_post(now=DEC_1)

    play(scenario, channel)

    assert len(channel.sent) > 1
    assert all(len(message) <= 2000 for message in channel.sent)
    assert sum(message.count("\n") + 1 for message in channel.sent) == 152   # title, rule, 150 rows
    assert "Member number 150" in channel.sent[-1]


# --- When Advent of Code does not answer -------------------------------------

def test_an_automatic_post_waits_and_tries_again_when_aoc_fails(data_dir, aoc_data):
    aoc_data.answers = [None, None, LEADERBOARD]
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.run_mission_check(now=DEC_1)

    sleeps = play(scenario, channel)

    assert len(channel.sent) == 1
    assert sleeps == [905, 905]


def test_an_automatic_post_gives_up_quietly_after_three_retries(data_dir, aoc_data):
    aoc_data.answers = [None]
    channel = FakeChannel()

    async def scenario(cog, sleeps):
        await cog.run_mission_check(now=DEC_1)
        await cog.run_leaderboard_post(now=DEC_1)

    sleeps = play(scenario, channel)

    assert channel.sent == []
    assert sleeps == [905] * 6
    assert len(aoc_data.asked) == 8


def test_a_wrong_channel_id_does_not_crash_the_automatic_posts(data_dir, aoc_data):
    async def scenario(cog, sleeps):
        await cog.run_mission_check(now=DEC_1)
        await cog.run_leaderboard_post(now=DEC_1)

    play(scenario, channel=None)            # the bot cannot find its channel


# --- The same posts, run by hand with a slash command -----------------------

def test_a_manual_report_acknowledges_first_and_never_waits(data_dir, aoc_data):
    aoc_data.answers = [None]
    interaction = FakeInteraction()

    async def scenario(cog, sleeps):
        await cog.run_mission_check(manual_interaction=interaction, now=DEC_1)

    sleeps = play(scenario, FakeChannel())

    assert interaction.log[0] == ("defer", True)
    assert interaction.replies() == ["❌ Error: Could not retrieve intel from HQ (AoC API)."]
    assert sleeps == []
    assert len(aoc_data.asked) == 1


def test_a_manual_report_is_posted_where_the_command_was_run(data_dir, aoc_data):
    home = FakeChannel()
    interaction = FakeInteraction()

    async def scenario(cog, sleeps):
        await cog.run_mission_check(manual_interaction=interaction, now=DEC_1)

    play(scenario, home)

    assert home.sent == []
    assert len(interaction.channel.sent) == 1
    assert interaction.replies() == ["✅ Manual check initiated."]


def test_a_manual_report_outside_the_season_posts_nothing(data_dir, aoc_data):
    interaction = FakeInteraction()

    async def scenario(cog, sleeps):
        await cog.run_mission_check(manual_interaction=interaction, now=at(2026, 11, 30))

    play(scenario, FakeChannel())

    assert interaction.channel.sent == []
    assert aoc_data.asked == []
    assert len(interaction.replies()) == 1
    assert "December" in interaction.replies()[0]


def test_manual_standings_acknowledge_first_then_post(data_dir, aoc_data):
    interaction = FakeInteraction()

    async def scenario(cog, sleeps):
        await cog.run_leaderboard_post(manual_interaction=interaction)

    play(scenario, FakeChannel())

    assert interaction.log[0] == ("defer", True)
    assert interaction.replies() == ["✅ Leaderboard requested."]
    assert len(interaction.channel.sent) == 1


def test_manual_standings_report_a_failed_request(data_dir, aoc_data):
    aoc_data.answers = [None]
    interaction = FakeInteraction()

    async def scenario(cog, sleeps):
        await cog.run_leaderboard_post(manual_interaction=interaction)

    sleeps = play(scenario, FakeChannel())

    assert interaction.replies() == ["❌ Error: Intel retrieval failed."]
    assert interaction.channel.sent == []
    assert sleeps == []

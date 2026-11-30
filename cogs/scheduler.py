import asyncio
import logging

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
from utils import aoc, leaderboard, season, storage
from utils.text import split_message

log = logging.getLogger(__name__)


class Scheduler(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._sleep = asyncio.sleep
        self.daily_reminder.start()
        self.daily_leaderboard.start()

    def cog_unload(self):
        self.daily_reminder.cancel()
        self.daily_leaderboard.cancel()

    async def _load_leaderboard(self, year, manual):
        """Leaderboard data for a post.

        A command gets one attempt, so its user is not kept waiting. The
        automatic posts try again when AoC fails, one request per allowed
        interval, so a short outage does not cost the squad its daily post.
        """
        attempts = 1 if manual else config.SCHEDULED_RETRIES + 1
        for attempt in range(attempts):
            data = await aoc.get_leaderboard_data(year)
            if data:
                return data
            if attempt < attempts - 1:
                await self._sleep(config.AOC_MIN_INTERVAL + 5)
        return None

    # --- SHARED: MISSION CHECK (SHAME LIST) ---
    async def run_mission_check(self, manual_interaction=None, now=None):
        # All dates follow Advent of Code's clock (UTC-5)
        today = now or season.aoc_now()

        if manual_interaction:
            # Answer Discord right away; fetching can take longer than its 3-second limit
            await manual_interaction.response.defer(ephemeral=True)
            if not season.is_puzzle_day(today, config.LAST_PUZZLE_DAY):
                await manual_interaction.followup.send(
                    f"🚫 **No active mission.** Puzzles unlock on 1-{config.LAST_PUZZLE_DAY} December.",
                    ephemeral=True,
                )
                return

        data = await self._load_leaderboard(season.event_year(today), manual=bool(manual_interaction))
        if not data:
            if manual_interaction:
                await manual_interaction.followup.send("❌ Error: Could not retrieve intel from HQ (AoC API).", ephemeral=True)
            return

        day_str = str(today.day)

        # Get the target channel
        channel = self.bot.get_channel(config.CHANNEL_ID)

        if manual_interaction:
            channel = manual_interaction.channel

        if not channel:
            print(f"❌ Error: Could not find channel {config.CHANNEL_ID}")
            return

        # 0 stars and 1 star, with a ping for everyone who used /link
        no_stars, one_star = leaderboard.mission_status(data.get('members', {}), today.day)
        slackers = [storage.get_discord_mention(name) for name in no_stars]
        in_progress = [storage.get_discord_mention(name) for name in one_star]

        if manual_interaction:
            await manual_interaction.followup.send("✅ Manual check initiated.", ephemeral=True)

        if not slackers and not in_progress:
            await channel.send(f"🎉 **Day {day_str} Debrief:** Mission Accomplished! The entire squad has secured 2 stars.")
            return

        # Build the message
        msg = f"🌵 **Day {day_str} Mission Report**\n"

        if slackers:
            msg += f"⚠ **MIA (0/2 Stars):** {', '.join(slackers)}\n"

        if in_progress:
            msg += f"⏳ **In the Field (1/2 Stars):** {', '.join(in_progress)}\n"

        msg += f"\nMove out: https://adventofcode.com/{season.event_year(today)}/day/{today.day}"

        for chunk in split_message(msg, config.DISCORD_MESSAGE_LIMIT):
            await channel.send(chunk)

    # --- SHARED: LEADERBOARD POST ---
    async def run_leaderboard_post(self, manual_interaction=None, custom_title=None, now=None):
        today = now or season.aoc_now()

        if manual_interaction:
            await manual_interaction.response.defer(ephemeral=True)

        data = await self._load_leaderboard(season.event_year(today), manual=bool(manual_interaction))
        if not data:
            if manual_interaction:
                await manual_interaction.followup.send("❌ Error: Intel retrieval failed.", ephemeral=True)
            return

        channel = self.bot.get_channel(config.CHANNEL_ID)
        if manual_interaction:
            channel = manual_interaction.channel
            await manual_interaction.followup.send("✅ Leaderboard requested.", ephemeral=True)

        if not channel:
            print(f"❌ Error: Could not find channel {config.CHANNEL_ID}")
            return

        title = custom_title or "🏆 **Tactical Standings (Current Score)**"
        lines = [title, "-----------------------------------"]

        medals = ["🥇", "🥈", "🥉"]

        # Sorted by score (highest first), then by stars
        for index, member in enumerate(leaderboard.standings(data.get('members', {}))):
            raw_name = leaderboard.member_name(member['id'], member)
            display_name = storage.get_discord_mention(raw_name)
            score = member['local_score']
            stars = member['stars']

            # Add medal for top 3, numbers for rest
            rank = medals[index] if index < 3 else f"#{index+1}"

            lines.append(f"{rank} **{display_name}** • {score} pts ({stars} ⭐)")

        # A big leaderboard does not fit in one Discord message
        for chunk in split_message("\n".join(lines), config.DISCORD_MESSAGE_LIMIT):
            await channel.send(chunk)

    # --- TIMER 1: DAILY SHAME (8:00 UTC) ---
    async def daily_reminder_tick(self, now=None):
        today = now or season.aoc_now()

        # --- END OF SEASON LOGIC (the day after the last puzzle) ---
        if season.is_final_report_day(today, config.LAST_PUZZLE_DAY):
            await self.run_leaderboard_post(custom_title="🎄✨ **FINAL SEASON REPORT: MISSION ACCOMPLISHED** ✨🎄", now=today)

            channel = self.bot.get_channel(config.CHANNEL_ID)
            if channel:
                await channel.send(
                    f"🌵 **At ease, soldiers!** The {config.LAST_PUZZLE_DAY}-Day Advent season has concluded.\n"
                    "Automated daily directives are now suspended. Rest up for next year.\n\n"
                    "*CactiBot out.*"
                )

            # The timers keep running and simply do nothing until next December,
            # so the bot needs no restart for the next season.
            print("🏁 Season ended.")
            return
        # --------------------------------------

        # Regular Season Logic
        if season.is_puzzle_day(today, config.LAST_PUZZLE_DAY):
            await self.run_mission_check(now=today)

    @tasks.loop(time=config.CHECK_TIME)
    async def daily_reminder(self):
        try:
            await self.daily_reminder_tick()
        except Exception:
            # An error that escapes here would stop the timer for good
            log.exception("The daily mission report failed")

    # --- TIMER 2: DAILY RECAP (23:55 UTC) ---
    async def daily_leaderboard_tick(self, now=None):
        today = now or season.aoc_now()

        # Only run recap during the active season
        if season.is_puzzle_day(today, config.LAST_PUZZLE_DAY):
            await self.run_leaderboard_post(now=today)

    @tasks.loop(time=config.LEADERBOARD_TIME)
    async def daily_leaderboard(self):
        try:
            await self.daily_leaderboard_tick()
        except Exception:
            log.exception("The daily standings post failed")

    @daily_reminder.before_loop
    async def before_daily_reminder(self):
        await self.bot.wait_until_ready()

    @daily_leaderboard.before_loop
    async def before_daily_leaderboard(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="mission_report", description="Force a manual leaderboard check right now.")
    async def mission_report(self, interaction: discord.Interaction):
        await self.run_mission_check(manual_interaction=interaction)

    @app_commands.command(name="leaderboard", description="Show the current standings.")
    async def leaderboard(self, interaction: discord.Interaction):
        await self.run_leaderboard_post(manual_interaction=interaction)

async def setup(bot):
    await bot.add_cog(Scheduler(bot))

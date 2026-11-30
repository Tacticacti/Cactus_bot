import discord
from discord import app_commands
from discord.ext import commands

from utils import aoc, leaderboard, season, storage

class General(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="test", description="Check if the bot is alive")
    async def test(self, interaction: discord.Interaction):
        await interaction.response.send_message("🌵 System Online. TacticalCacti Bot ready for orders.")

    @app_commands.command(name="next", description="Countdown to the next puzzle unlock")
    async def next(self, interaction: discord.Interaction):
        # Puzzles unlock at midnight in Advent of Code's time zone (UTC-5)
        now = season.aoc_now()
        remaining = season.next_unlock(now) - now
        hours, remainder = divmod(int(remaining.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)

        await interaction.response.send_message(f"⏳ **Next Puzzle Unlock:** {hours}h {minutes}m {seconds}s")

    @app_commands.command(name="check_api", description="Verify Advent of Code credentials")
    async def check_api(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔍 Verifying credentials with HQ...", ephemeral=True)

        try:
            data = await aoc.get_leaderboard()
        except aoc.AocRejected as error:
            await interaction.followup.send(
                f"❌ **Connection Failed.** {error}. The usual cause is a wrong or outdated view key: "
                "open your private leaderboard on adventofcode.com as its owner, copy the `view_key` from "
                "its read-only link into `AOC_VIEW_KEY` and restart the bot. A wrong leaderboard ID gives the same result."
            )
            return
        except aoc.AocUnreachable:
            await interaction.followup.send(
                "❌ **Connection Failed.** Advent of Code could not be reached. Try again in 15 minutes."
            )
            return
        except aoc.AocError:
            await interaction.followup.send("❌ **Connection Failed.** Check credentials in config.")
            return

        member_count = len(data.get('members', {}))
        await interaction.followup.send(f"✅ **Connection Established.** Linked to leaderboard with {member_count} operatives.")

    # --- LINK COMMAND ---
    @app_commands.command(name="link", description="Link your Advent of Code name to your Discord account for pings.")
    @app_commands.describe(aoc_name="Your exact username on the Advent of Code leaderboard")
    async def link(self, interaction: discord.Interaction, aoc_name: str):
        # 1. Check if user is ALREADY linked
        existing_name = storage.get_aoc_name_by_id(interaction.user.id)
        if existing_name:
            await interaction.response.send_message(
                f"🚫 **Access Denied:** You are already registered as `{existing_name}`.\n"
                "One operative cannot man two stations. Contact an admin if this is an error.",
                ephemeral=True
            )
            return

        # 2. Defer (loading state)
        await interaction.response.defer(ephemeral=True)

        # 3. Verify Existence on Leaderboard
        data = await aoc.get_leaderboard_data()
        if not data:
            await interaction.followup.send("❌ **Network Error:** Could not fetch leaderboard. Try again later.")
            return

        valid_members = leaderboard.valid_names(data.get('members', {}))

        # 4. Check Match
        input_lower = aoc_name.lower()
        if input_lower not in valid_members:
            await interaction.followup.send(
                f"🚫 **User Not Found:** The username `{aoc_name}` does not exist on the leaderboard.",
                ephemeral=True
            )
            return

        correct_name = valid_members[input_lower]

        # 5. Check if THIS AoC Name is already claimed by someone else
        # (Prevents two people from claiming the same leaderboard spot)
        existing_owner_ping = storage.get_discord_mention(correct_name)
        if existing_owner_ping != correct_name: # If it returned a ping, it's taken
             await interaction.followup.send(
                f"🚫 **Identity Conflict:** The user `{correct_name}` is already claimed by {existing_owner_ping}.",
                ephemeral=True
            )
             return

        # 6. Save
        success = storage.save_user(correct_name, interaction.user.id)

        if success:
            await interaction.followup.send(
                f"✅ **Identity Verified.** Linked `{correct_name}` to {interaction.user.mention}.",
                ephemeral=True
            )
        else:
            await interaction.followup.send("❌ **Database Error:** Could not save link.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(General(bot))

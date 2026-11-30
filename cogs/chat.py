import discord
from discord.ext import commands

import config
from utils import ai
from utils.cooldown import Cooldown
from utils.text import split_message

# The AI's text may contain "@everyone" or user mentions. None of them may ping;
# only the person being answered is notified.
AI_REPLY_MENTIONS = discord.AllowedMentions(everyone=False, users=False, roles=False, replied_user=True)

class Chat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # One AI reply per person per cooldown, so nobody can flood the Gemini API
        self.cooldown = Cooldown(config.CHAT_COOLDOWN)

    @commands.Cog.listener()
    async def on_message(self, message):
        # 1. Ignore messages sent by the bot itself and by other bots
        if message.author == self.bot.user or message.author.bot:
            return

        # 2. Check if the bot was mentioned (pinged)
        if self.bot.user in message.mentions:

            # 3. Too soon after this person's last question: an hourglass instead of a reply
            if self.cooldown.hit(message.author.id) > 0:
                try:
                    await message.add_reaction("⏳")
                except discord.HTTPException:
                    pass
                return

            # Show a "Typing..." indicator so the user knows we are thinking
            async with message.channel.typing():
                # Clean the message (remove the @AoCBot part so the AI reads it clearly)
                clean_text = message.content.replace(f'<@{self.bot.user.id}>', '').strip()

                # Ask the brain
                response = await ai.ask_gemini(clean_text, message.author.display_name)

            # Reply to the user, in several messages if the answer is too long for one
            chunks = split_message(response, config.DISCORD_MESSAGE_LIMIT)
            for index, chunk in enumerate(chunks):
                if index == 0:
                    await message.reply(chunk, allowed_mentions=AI_REPLY_MENTIONS)
                else:
                    await message.channel.send(chunk, allowed_mentions=AI_REPLY_MENTIONS)

async def setup(bot):
    await bot.add_cog(Chat(bot))

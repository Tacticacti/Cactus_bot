import asyncio

import bot as bot_module


def test_every_extension_loads_and_registers_its_commands():
    async def scenario():
        bot = bot_module.AoCBot()
        async with bot:                      # prepares the bot without logging in
            for extension in bot_module.EXTENSIONS:
                await bot.load_extension(extension)
            return sorted(command.name for command in bot.tree.get_commands())

    assert asyncio.run(scenario()) == [
        "check_api", "leaderboard", "link", "mission_report", "next", "test",
    ]


def test_nothing_the_bot_posts_can_ping_everyone_or_a_role():
    allowed = bot_module.AoCBot().allowed_mentions

    assert allowed.everyone is False
    assert allowed.roles is False
    assert allowed.users is not False        # the daily report still pings linked members

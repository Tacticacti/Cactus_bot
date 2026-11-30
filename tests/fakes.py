"""Stand-ins for the parts of Discord the cogs touch. Nothing here uses the network."""
import asyncio
import types


class FakeChannel:
    """Collects what the bot posts."""

    def __init__(self):
        self.sent = []
        self.options = []

    async def send(self, content, **options):
        self.sent.append(content)
        self.options.append(options)

    def typing(self):
        return _Typing()


class _Typing:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class FakeBot:
    """Enough of a bot for a cog: a user, one known channel, and never "ready"."""

    def __init__(self, channel=None):
        self.channel = channel
        self.user = types.SimpleNamespace(id=999, mention="<@999>", bot=True)

    def get_channel(self, channel_id):
        return self.channel

    async def wait_until_ready(self):
        await asyncio.Event().wait()        # keeps the timers parked during tests


class FakeInteraction:
    """A slash command being run. `log` holds everything said to its user, in order."""

    def __init__(self, user_id=1, channel=None):
        self.log = []
        self.user = types.SimpleNamespace(id=user_id, mention=f"<@{user_id}>")
        self.channel = channel or FakeChannel()
        self.response = types.SimpleNamespace(defer=self._defer, send_message=self._send_message)
        self.followup = types.SimpleNamespace(send=self._followup)

    async def _defer(self, ephemeral=False):
        self.log.append(("defer", ephemeral))

    async def _send_message(self, content, ephemeral=False):
        self.log.append(("reply", content, ephemeral))

    async def _followup(self, content, ephemeral=False):
        self.log.append(("reply", content, ephemeral))

    def replies(self):
        return [entry[1] for entry in self.log if entry[0] == "reply"]


class FakeMessage:
    """A chat message that may mention the bot."""

    def __init__(self, content, author_id=1, mentions=(), is_bot=False, display_name="Ed"):
        self.content = content
        self.author = types.SimpleNamespace(id=author_id, bot=is_bot, display_name=display_name)
        self.mentions = list(mentions)
        self.channel = FakeChannel()
        self.replies = []
        self.reply_options = []
        self.reactions = []

    async def reply(self, content, **options):
        self.replies.append(content)
        self.reply_options.append(options)

    async def add_reaction(self, emoji):
        self.reactions.append(emoji)

import os
import datetime
from dotenv import load_dotenv

# Load the .env file immediately
load_dotenv()


def env(name, default=None):
    """Read a setting. Surrounding whitespace is dropped; empty counts as not set."""
    value = (os.getenv(name) or "").strip()
    return value or default


def int_env(name, default=0):
    """Read a whole-number setting. A missing or malformed value gives the default."""
    try:
        return int(env(name, default))
    except (TypeError, ValueError):
        return default


# Secrets from .env or the host's environment variables
TOKEN = env('DISCORD_TOKEN')
# The private leaderboard's read-only share key. It is not a login: it only
# lets the bot read that one leaderboard.
AOC_VIEW_KEY = env('AOC_VIEW_KEY')
LEADERBOARD_ID = env('AOC_LEADERBOARD_ID')
# Falls back to 0, so a missing or mistyped value cannot stop the bot from starting
CHANNEL_ID = int_env('DISCORD_CHANNEL_ID')
GEMINI_API_KEY = env('GEMINI_API_KEY')

# Optional settings
# "gemini-flash-latest" is Google's alias for its current Flash model, so the
# AI chat keeps working when older models are retired.
GEMINI_MODEL = env('GEMINI_MODEL', 'gemini-flash-latest')
# Asked instead when the main model is overloaded or fails, which Gemini's
# busiest models do regularly. Give it the same name as GEMINI_MODEL to
# switch the backup off.
GEMINI_FALLBACK_MODEL = env('GEMINI_FALLBACK_MODEL', 'gemini-flash-lite-latest')
# Folder for the bot's own data (the /link table)
DATA_DIR = env('DATA_DIR', 'data')

# Advent of Code season
LAST_PUZZLE_DAY = 12  # puzzles unlock on 1-12 December
# 8:00 AM UTC daily reminder time
CHECK_TIME = datetime.time(hour=8, minute=0, tzinfo=datetime.timezone.utc)
# 23:55 UTC daily standings time
LEADERBOARD_TIME = datetime.time(hour=23, minute=55, tzinfo=datetime.timezone.utc)

# Advent of Code asks for at most one leaderboard request per 15 minutes
AOC_MIN_INTERVAL = 900  # seconds
AOC_TIMEOUT = 15  # seconds
SCHEDULED_RETRIES = 3  # extra attempts for the automatic posts, one per interval
USER_AGENT = 'Cactus_bot (https://github.com/Tacticacti/Cactus_bot)'

# AI chat
GEMINI_TIMEOUT = 30  # seconds
CHAT_COOLDOWN = 10  # seconds between AI replies to the same person

DISCORD_MESSAGE_LIMIT = 2000  # characters

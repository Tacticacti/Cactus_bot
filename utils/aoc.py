"""Talking to Advent of Code.

AoC asks automated tools to request a private leaderboard at most once every
15 minutes. Everything in the bot goes through `get_leaderboard()` so that one
shared cache enforces that, for successful and failed requests alike.
"""
import asyncio
import time

import aiohttp

import config
from utils import season


class AocError(Exception):
    """Advent of Code could not give us the leaderboard."""


class AocNotConfigured(AocError):
    """The view key or the leaderboard id is missing from the settings."""


class AocRejected(AocError):
    """AoC answered, but not with the leaderboard.

    The usual cause is a view key that is wrong or no longer valid. A wrong
    leaderboard id or a problem on AoC's side looks the same.
    """

    def __init__(self, status, detail=None):
        super().__init__(detail or f"AoC answered with HTTP {status}")
        self.status = status


class AocUnreachable(AocError):
    """No usable answer from AoC: a timeout or a connection failure."""


class LeaderboardCache:
    """Remembers the last request and refuses to repeat it too soon."""

    def __init__(self, fetch, min_interval, clock=time.monotonic):
        self._fetch = fetch
        self._min_interval = min_interval
        self._clock = clock
        self._lock = asyncio.Lock()
        self._asked_at = None
        self._year = None
        self._outcome = None            # ("data", dict) or ("error", AocError)

    async def get(self, year):
        """The leaderboard for `year`, from the cache when it was asked recently."""
        async with self._lock:
            now = self._clock()
            recent = self._asked_at is not None and now - self._asked_at < self._min_interval
            if recent and self._year == year:
                if self._outcome is None:
                    raise AocUnreachable("the last request to AoC did not finish")
                kind, value = self._outcome
                if kind == "error":
                    raise value
                return value

            self._asked_at, self._year, self._outcome = now, year, None
            try:
                data = await self._fetch(year)
            except AocError as error:
                self._outcome = ("error", error)
                raise
            self._outcome = ("data", data)
            return data


async def fetch_leaderboard(year):
    """Make one request for the private leaderboard of `year`."""
    if not config.AOC_VIEW_KEY or not config.LEADERBOARD_ID:
        raise AocNotConfigured("Missing AoC credentials in config.")

    url = f"https://adventofcode.com/{year}/leaderboard/private/view/{config.LEADERBOARD_ID}.json"
    # The view key is the leaderboard's read-only share key, so no login is sent.
    params = {"view_key": config.AOC_VIEW_KEY}
    headers = {"User-Agent": config.USER_AGENT}
    timeout = aiohttp.ClientTimeout(total=config.AOC_TIMEOUT)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            # Without a valid key AoC answers with an error or a redirect to an
            # HTML page, so redirects are not followed.
            async with session.get(url, params=params, headers=headers, allow_redirects=False) as response:
                if response.status != 200:
                    raise AocRejected(response.status)
                try:
                    return await response.json(content_type=None)
                except ValueError:
                    raise AocRejected(
                        response.status,
                        f"AoC answered with HTTP {response.status}, but not with leaderboard data",
                    ) from None
    except (aiohttp.ClientError, asyncio.TimeoutError) as error:
        raise AocUnreachable(str(error) or type(error).__name__) from error


_cache = LeaderboardCache(fetch_leaderboard, config.AOC_MIN_INTERVAL)


async def get_leaderboard(year=None):
    """The private leaderboard JSON (current event by default). Raises AocError."""
    if year is None:
        year = season.event_year(season.aoc_now())
    return await _cache.get(year)


async def get_leaderboard_data(year=None):
    """Like `get_leaderboard`, but logs the problem and returns None on failure."""
    try:
        return await get_leaderboard(year)
    except AocNotConfigured:
        print("❌ Error: Missing AoC credentials in config.")
    except AocRejected as error:
        print(f"❌ Error fetching data: Status {error.status}")
    except AocError as error:
        print(f"❌ Exception while fetching data: {error}")
    return None

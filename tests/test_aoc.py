import asyncio
import datetime
import json

import aiohttp
import pytest

import config
from utils import aoc, season


def run(coro):
    return asyncio.run(coro)


# --- The 900-second rule -----------------------------------------------------

class FakeSite:
    """Stands in for the HTTP request: counts the requests and fails on demand."""

    def __init__(self):
        self.calls = []
        self.error = None

    async def fetch(self, year):
        self.calls.append(year)
        await asyncio.sleep(0)
        if self.error:
            raise self.error
        return {"request": len(self.calls)}


def make_cache(min_interval=900):
    now = [1000.0]
    site = FakeSite()
    return aoc.LeaderboardCache(site.fetch, min_interval, clock=lambda: now[0]), site, now


def test_a_second_call_inside_the_interval_is_served_from_the_cache():
    cache, site, now = make_cache()

    async def scenario():
        first = await cache.get(2026)
        now[0] += 899
        return first, await cache.get(2026)

    assert run(scenario()) == ({"request": 1}, {"request": 1})
    assert site.calls == [2026]


def test_a_new_request_is_made_once_the_interval_has_passed():
    cache, site, now = make_cache()

    async def scenario():
        await cache.get(2026)
        now[0] += 900
        return await cache.get(2026)

    assert run(scenario()) == {"request": 2}
    assert site.calls == [2026, 2026]


def test_a_failed_request_also_blocks_new_requests_for_the_interval():
    cache, site, now = make_cache()
    site.error = aoc.AocUnreachable("down")

    async def scenario():
        with pytest.raises(aoc.AocUnreachable):
            await cache.get(2026)
        now[0] += 60
        site.error = None            # AoC is back, but it is too soon to ask again
        with pytest.raises(aoc.AocUnreachable):
            await cache.get(2026)

    run(scenario())
    assert site.calls == [2026]


def test_a_failed_request_is_retried_after_the_interval():
    cache, site, now = make_cache()
    site.error = aoc.AocRejected(500)

    async def scenario():
        with pytest.raises(aoc.AocRejected):
            await cache.get(2026)
        now[0] += 900
        site.error = None
        return await cache.get(2026)

    assert run(scenario()) == {"request": 2}


def test_callers_arriving_together_share_one_request():
    cache, site, _ = make_cache()

    async def scenario():
        return await asyncio.gather(cache.get(2026), cache.get(2026), cache.get(2026))

    assert run(scenario()) == [{"request": 1}] * 3
    assert site.calls == [2026]


def test_a_request_that_blew_up_is_not_mistaken_for_cached_data():
    cache, site, now = make_cache()
    site.error = RuntimeError("bug")

    async def scenario():
        with pytest.raises(RuntimeError):
            await cache.get(2026)
        site.error = None
        with pytest.raises(aoc.AocUnreachable):
            await cache.get(2026)

    run(scenario())
    assert site.calls == [2026]


# --- The HTTP request itself -------------------------------------------------

class FakeResponse:
    def __init__(self, status=200, payload=None, json_error=None):
        self.status = status
        self._payload = payload
        self._json_error = json_error

    async def json(self, content_type=None):
        if self._json_error:
            raise self._json_error
        return self._payload

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class FakeSession:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.requests = []

    def get(self, url, **kwargs):
        self.requests.append((url, kwargs))
        if self.error:
            raise self.error
        return self.response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


def use_session(monkeypatch, session):
    monkeypatch.setattr(aiohttp, "ClientSession", lambda **kwargs: session)
    return session


def test_fetch_asks_for_the_years_leaderboard_with_the_view_key_and_no_login(monkeypatch):
    session = use_session(monkeypatch, FakeSession(FakeResponse(200, {"members": {}})))

    assert run(aoc.fetch_leaderboard(2026)) == {"members": {}}

    url, kwargs = session.requests[0]
    assert url == "https://adventofcode.com/2026/leaderboard/private/view/424242.json"
    assert kwargs["params"] == {"view_key": "test-view-key"}
    assert "Cookie" not in kwargs["headers"]
    assert kwargs["headers"]["User-Agent"] == config.USER_AGENT
    assert kwargs["allow_redirects"] is False


@pytest.mark.parametrize("status", [302, 400, 404, 500])
def test_any_answer_other_than_200_is_reported_as_rejected_with_its_status(monkeypatch, status):
    use_session(monkeypatch, FakeSession(FakeResponse(status)))

    with pytest.raises(aoc.AocRejected) as caught:
        run(aoc.fetch_leaderboard(2026))

    assert caught.value.status == status
    assert f"HTTP {status}" in str(caught.value)


def test_a_200_answer_that_is_not_json_is_reported_as_rejected(monkeypatch):
    not_json = json.JSONDecodeError("Expecting value", "<html>", 0)
    use_session(monkeypatch, FakeSession(FakeResponse(200, json_error=not_json)))

    with pytest.raises(aoc.AocRejected):
        run(aoc.fetch_leaderboard(2026))


@pytest.mark.parametrize("failure", [asyncio.TimeoutError(), aiohttp.ClientConnectionError("refused")])
def test_no_answer_at_all_is_reported_as_unreachable(monkeypatch, failure):
    use_session(monkeypatch, FakeSession(error=failure))

    with pytest.raises(aoc.AocUnreachable):
        run(aoc.fetch_leaderboard(2026))


@pytest.mark.parametrize("missing", ["AOC_VIEW_KEY", "LEADERBOARD_ID"])
def test_fetch_refuses_to_run_when_a_setting_is_missing(monkeypatch, missing):
    monkeypatch.setattr(config, missing, None)

    with pytest.raises(aoc.AocNotConfigured):
        run(aoc.fetch_leaderboard(2026))


# --- The helpers the cogs call -----------------------------------------------

def test_get_leaderboard_asks_for_the_current_event_year(monkeypatch):
    site = FakeSite()
    monkeypatch.setattr(aoc, "_cache", aoc.LeaderboardCache(site.fetch, 900))
    monkeypatch.setattr(season, "aoc_now",
                        lambda: datetime.datetime(2026, 12, 1, 12, tzinfo=season.AOC_TZ))

    run(aoc.get_leaderboard())

    assert site.calls == [2026]


def test_get_leaderboard_data_returns_none_when_aoc_fails(monkeypatch):
    site = FakeSite()
    site.error = aoc.AocRejected(500)
    monkeypatch.setattr(aoc, "_cache", aoc.LeaderboardCache(site.fetch, 900))

    assert run(aoc.get_leaderboard_data(2026)) is None

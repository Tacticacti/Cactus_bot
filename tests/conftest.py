"""Test setup: dummy settings, no real .env, and a private data folder per test."""
import os

import dotenv
import pytest

# config.py loads .env when it is imported. Tests must never read a real one,
# so loading is switched off here and dummy values are provided instead.
dotenv.load_dotenv = lambda *args, **kwargs: False

os.environ.update({
    "DISCORD_TOKEN": "test-token",
    "AOC_VIEW_KEY": "test-view-key",
    "AOC_LEADERBOARD_ID": "424242",
    "DISCORD_CHANNEL_ID": "555",
    "GEMINI_API_KEY": "test-key",
})
os.environ.pop("GEMINI_MODEL", None)
os.environ.pop("DATA_DIR", None)

import config  # noqa: E402  (the environment has to be prepared first)


@pytest.fixture(autouse=True)
def away_from_the_project(tmp_path, monkeypatch):
    """Run every test from a scratch folder, so nothing can write into the project."""
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """Point the bot's data folder at an empty temporary folder."""
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr(config, "DATA_DIR", str(data), raising=False)
    return str(data)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests must never talk to the real Advent of Code site."""
    def refuse(*args, **kwargs):
        raise AssertionError("a test tried to open a network connection")
    monkeypatch.setattr("aiohttp.ClientSession", refuse)

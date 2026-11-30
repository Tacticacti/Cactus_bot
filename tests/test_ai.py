import asyncio
import types

import pytest
from google.genai import errors

import config
from utils import ai


def run(coro):
    return asyncio.run(coro)


def busy():
    """What Gemini answers when a model is overloaded."""
    return errors.ServerError(503, {"error": {
        "code": 503,
        "message": "This model is currently experiencing high demand.",
        "status": "UNAVAILABLE",
    }})


def rate_limited():
    """What Gemini answers when the key has used up its quota for a model."""
    return errors.ClientError(429, {"error": {
        "code": 429, "message": "Quota exceeded.", "status": "RESOURCE_EXHAUSTED",
    }})


class FakeGemini:
    """Stands in for the google-genai client.

    `answers` maps a model name to what that model does: the text it returns,
    or the error it raises. Models that are not listed do `default`. Every
    request is recorded.
    """

    def __init__(self, default="pong", answers=None, delay=0):
        self.default = default
        self.answers = answers or {}
        self.delay = delay
        self.requests = []
        models = types.SimpleNamespace(generate_content=self._generate)
        self.aio = types.SimpleNamespace(models=models)

    async def _generate(self, *, model, contents, config=None):
        self.requests.append({"model": model, "contents": contents})
        if self.delay:
            await asyncio.sleep(self.delay)
        outcome = self.answers.get(model, self.default)
        if isinstance(outcome, Exception):
            raise outcome
        return types.SimpleNamespace(text=outcome)

    def models_asked(self):
        return [request["model"] for request in self.requests]


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_MODEL", "main-model")
    monkeypatch.setattr(config, "GEMINI_FALLBACK_MODEL", "backup-model", raising=False)

    def install(**kwargs):
        fake = FakeGemini(**kwargs)
        monkeypatch.setattr(ai, "_client", fake, raising=False)
        return fake
    return install


def test_the_main_models_answer_is_returned_without_asking_the_backup(gemini):
    fake = gemini(default="pong")

    assert run(ai.ask_gemini("hi", "Ed")) == "pong"
    assert fake.models_asked() == ["main-model"]


def test_the_request_carries_the_users_name_and_message(gemini):
    fake = gemini()

    run(ai.ask_gemini("how sharp are you?", "Ed"))

    assert "The user 'Ed' said: how sharp are you?." in fake.requests[0]["contents"]


def test_a_busy_main_model_is_replaced_by_the_backup_model(gemini):
    fake = gemini(answers={"main-model": busy(), "backup-model": "backup pong"})

    assert run(ai.ask_gemini("hi", "Ed")) == "backup pong"
    assert fake.models_asked() == ["main-model", "backup-model"]


def test_a_rate_limited_main_model_is_replaced_by_the_backup_model(gemini):
    fake = gemini(answers={"main-model": rate_limited(), "backup-model": "backup pong"})

    assert run(ai.ask_gemini("hi", "Ed")) == "backup pong"
    assert fake.models_asked() == ["main-model", "backup-model"]


def test_when_every_model_is_busy_the_reply_says_to_try_again_later(gemini):
    gemini(default=busy())

    reply = run(ai.ask_gemini("hi", "Ed"))

    assert "circuits are overheating" in reply
    assert "try again" in reply.lower()
    assert "valid AI model" not in reply


def test_the_backup_is_skipped_when_it_is_the_same_model(gemini, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_FALLBACK_MODEL", "main-model", raising=False)
    fake = gemini(default=busy())

    run(ai.ask_gemini("hi", "Ed"))

    assert fake.models_asked() == ["main-model"]


def test_a_failure_that_is_not_about_load_keeps_the_old_message(gemini):
    gemini(default=RuntimeError("boom"))

    reply = run(ai.ask_gemini("hi", "Ed"))

    assert "circuits are overheating" in reply
    assert "valid AI model" in reply


@pytest.mark.parametrize("empty", [None, "", "   "])
def test_an_empty_answer_gives_the_overheating_message(gemini, empty):
    gemini(default=empty)
    assert "circuits are overheating" in run(ai.ask_gemini("hi", "Ed"))


def test_models_that_take_too_long_give_the_overheating_message(gemini, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_TIMEOUT", 0.01)
    gemini(delay=5)
    assert "circuits are overheating" in run(ai.ask_gemini("hi", "Ed"))


def test_a_missing_api_key_gives_the_missing_brain_message(gemini, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", None)
    fake = gemini()

    assert "brain is missing" in run(ai.ask_gemini("hi", "Ed"))
    assert fake.requests == []

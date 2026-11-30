import asyncio
import types

import pytest

import config
from utils import ai


def run(coro):
    return asyncio.run(coro)


class FakeGemini:
    """Stands in for the google-genai client: records the request, answers on demand."""

    def __init__(self, text="pong", error=None, delay=0):
        self.text = text
        self.error = error
        self.delay = delay
        self.requests = []
        models = types.SimpleNamespace(generate_content=self._generate)
        self.aio = types.SimpleNamespace(models=models)

    async def _generate(self, *, model, contents, config=None):
        self.requests.append({"model": model, "contents": contents})
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return types.SimpleNamespace(text=self.text)


@pytest.fixture
def gemini(monkeypatch):
    def install(**kwargs):
        fake = FakeGemini(**kwargs)
        monkeypatch.setattr(ai, "_client", fake, raising=False)
        return fake
    return install


def test_the_models_answer_is_returned(gemini):
    gemini(text="pong")
    assert run(ai.ask_gemini("hi", "Ed")) == "pong"


def test_the_request_names_the_configured_model_and_carries_the_message(gemini, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_MODEL", "some-model")
    fake = gemini()

    run(ai.ask_gemini("how sharp are you?", "Ed"))

    assert fake.requests[0]["model"] == "some-model"
    assert "The user 'Ed' said: how sharp are you?." in fake.requests[0]["contents"]


def test_a_failing_model_gives_the_overheating_message(gemini):
    gemini(error=RuntimeError("boom"))
    assert "circuits are overheating" in run(ai.ask_gemini("hi", "Ed"))


@pytest.mark.parametrize("empty", [None, "", "   "])
def test_an_empty_answer_gives_the_overheating_message(gemini, empty):
    gemini(text=empty)
    assert "circuits are overheating" in run(ai.ask_gemini("hi", "Ed"))


def test_a_model_that_takes_too_long_gives_the_overheating_message(gemini, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_TIMEOUT", 0.01)
    gemini(delay=5)
    assert "circuits are overheating" in run(ai.ask_gemini("hi", "Ed"))


def test_a_missing_api_key_gives_the_missing_brain_message(gemini, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", None)
    fake = gemini()

    assert "brain is missing" in run(ai.ask_gemini("hi", "Ed"))
    assert fake.requests == []

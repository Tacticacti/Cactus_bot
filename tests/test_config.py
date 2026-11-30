import config


def test_int_env_gives_the_default_when_the_variable_is_missing(monkeypatch):
    monkeypatch.delenv("CACTUS_TEST_INT", raising=False)
    assert config.int_env("CACTUS_TEST_INT") == 0
    assert config.int_env("CACTUS_TEST_INT", 7) == 7


def test_int_env_gives_the_default_for_an_empty_value(monkeypatch):
    monkeypatch.setenv("CACTUS_TEST_INT", "")
    assert config.int_env("CACTUS_TEST_INT") == 0


def test_int_env_gives_the_default_for_a_value_that_is_not_a_number(monkeypatch):
    monkeypatch.setenv("CACTUS_TEST_INT", "abc")
    assert config.int_env("CACTUS_TEST_INT") == 0


def test_int_env_ignores_stray_whitespace(monkeypatch):
    # What a .env file saved with Windows line endings can leave behind.
    monkeypatch.setenv("CACTUS_TEST_INT", " 42\r")
    assert config.int_env("CACTUS_TEST_INT") == 42


def test_env_strips_stray_whitespace(monkeypatch):
    monkeypatch.setenv("CACTUS_TEST_STR", " value\r")
    assert config.env("CACTUS_TEST_STR") == "value"


def test_env_gives_the_default_for_an_empty_or_missing_value(monkeypatch):
    monkeypatch.setenv("CACTUS_TEST_STR", "")
    assert config.env("CACTUS_TEST_STR", "fallback") == "fallback"
    monkeypatch.delenv("CACTUS_TEST_STR")
    assert config.env("CACTUS_TEST_STR") is None

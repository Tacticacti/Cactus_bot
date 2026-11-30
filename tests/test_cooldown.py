from utils.cooldown import Cooldown


def make(seconds=10, start=100.0):
    now = [start]
    return Cooldown(seconds, clock=lambda: now[0]), now


def test_first_hit_is_allowed():
    cooldown, _ = make()
    assert cooldown.hit("a") == 0.0


def test_second_hit_inside_the_window_reports_the_wait():
    cooldown, now = make()
    cooldown.hit("a")
    now[0] = 104.0
    assert cooldown.hit("a") == 6.0


def test_a_refused_hit_does_not_restart_the_window():
    cooldown, now = make()
    cooldown.hit("a")
    now[0] = 104.0
    cooldown.hit("a")
    now[0] = 110.0
    assert cooldown.hit("a") == 0.0


def test_keys_are_independent():
    cooldown, _ = make()
    cooldown.hit("a")
    assert cooldown.hit("b") == 0.0


def test_a_new_window_starts_with_every_allowed_hit():
    cooldown, now = make()
    cooldown.hit("a")
    now[0] = 110.0
    assert cooldown.hit("a") == 0.0
    now[0] = 115.0
    assert cooldown.hit("a") == 5.0

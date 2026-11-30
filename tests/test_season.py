import datetime

from utils import season


def at(year, month, day, hour=12):
    """A moment in Advent of Code's own time zone."""
    return datetime.datetime(year, month, day, hour, tzinfo=season.AOC_TZ)


def utc(year, month, day, hour, minute):
    return datetime.datetime(year, month, day, hour, minute, tzinfo=datetime.timezone.utc)


def test_event_year_in_december_is_the_current_year():
    assert season.event_year(at(2026, 12, 1)) == 2026


def test_event_year_before_december_is_the_previous_year():
    assert season.event_year(at(2026, 11, 30)) == 2025


def test_event_year_in_january_is_the_previous_year():
    assert season.event_year(at(2027, 1, 15)) == 2026


def test_puzzle_days_run_from_the_1st_to_the_last_day():
    days = [d for d in range(1, 32) if season.is_puzzle_day(at(2026, 12, d), 12)]
    assert days == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]


def test_no_puzzle_days_outside_december():
    assert not season.is_puzzle_day(at(2026, 11, 5), 12)
    assert not season.is_puzzle_day(at(2027, 1, 5), 12)


def test_final_report_day_is_the_day_after_the_last_puzzle():
    days = [d for d in range(1, 32) if season.is_final_report_day(at(2026, 12, d), 12)]
    assert days == [13]


def test_final_report_day_never_falls_outside_december():
    assert not season.is_final_report_day(at(2026, 11, 13), 12)


def test_aoc_now_is_five_hours_behind_utc():
    assert season.aoc_now().utcoffset() == datetime.timedelta(hours=-5)


def test_a_new_aoc_day_starts_at_0500_utc():
    assert utc(2026, 12, 1, 4, 59).astimezone(season.AOC_TZ).day == 30
    assert utc(2026, 12, 1, 5, 0).astimezone(season.AOC_TZ).day == 1


def test_next_unlock_is_the_coming_midnight():
    assert season.next_unlock(at(2026, 12, 1, 18)) == at(2026, 12, 2, 0)


def test_next_unlock_crosses_the_year_end():
    assert season.next_unlock(at(2026, 12, 31, 23)) == at(2027, 1, 1, 0)

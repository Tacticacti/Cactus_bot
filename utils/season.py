"""Advent of Code's calendar.

Puzzles unlock at midnight EST (UTC-5), so every date decision in the bot is
made in that time zone rather than in the server's own.
"""
import datetime

AOC_TZ = datetime.timezone(datetime.timedelta(hours=-5))


def aoc_now():
    """The current moment in Advent of Code's time zone."""
    return datetime.datetime.now(AOC_TZ)


def event_year(now):
    """The year of the most recent event: this year in December, else last year."""
    return now.year if now.month == 12 else now.year - 1


def is_puzzle_day(now, last_day):
    """True on the days a new puzzle unlocks (1 December up to `last_day`)."""
    return now.month == 12 and 1 <= now.day <= last_day


def is_final_report_day(now, last_day):
    """True on the day after the last puzzle, when the season is wrapped up."""
    return now.month == 12 and now.day == last_day + 1


def next_unlock(now):
    """The coming midnight in Advent of Code's time zone."""
    tomorrow = now + datetime.timedelta(days=1)
    return tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)

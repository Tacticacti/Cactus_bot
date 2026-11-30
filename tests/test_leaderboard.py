from tests.sample import MEMBERS
from utils import leaderboard


def test_mission_status_groups_members_by_stars_for_the_day():
    no_stars, one_star = leaderboard.mission_status(MEMBERS, 1)
    assert no_stars == ["Cy", "Anon #4"]
    assert one_star == ["Bob"]


def test_mission_status_counts_a_day_nobody_started_as_no_stars():
    no_stars, one_star = leaderboard.mission_status(MEMBERS, 2)
    assert no_stars == ["Cy", "Bob", "Anon #4", "Ada"]
    assert one_star == []


def test_standings_rank_by_score_then_by_stars():
    assert [m["id"] for m in leaderboard.standings(MEMBERS)] == [1, 2, 3, 4]


def test_valid_names_are_keyed_in_lower_case_and_include_anonymous_members():
    assert leaderboard.valid_names(MEMBERS) == {
        "ada": "Ada", "bob": "Bob", "cy": "Cy", "anon #4": "Anon #4",
    }

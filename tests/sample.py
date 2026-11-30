"""A small leaderboard, shaped like Advent of Code's private leaderboard JSON.

Day 1: Ada has both stars, Bob has one, Cy and the anonymous member have none.
The members are deliberately not in ranking order.
"""


def _star(ts, index):
    return {"get_star_ts": ts, "star_index": index}


MEMBERS = {
    "3": {"id": 3, "name": "Cy", "stars": 0, "local_score": 5, "global_score": 0,
          "last_star_ts": 0, "completion_day_level": {}},
    "2": {"id": 2, "name": "Bob", "stars": 1, "local_score": 30, "global_score": 0,
          "last_star_ts": 1796101500,
          "completion_day_level": {"1": {"1": _star(1796101500, 2)}}},
    "4": {"id": 4, "name": None, "stars": 0, "local_score": 0, "global_score": 0,
          "last_star_ts": 0, "completion_day_level": {}},
    "1": {"id": 1, "name": "Ada", "stars": 2, "local_score": 30, "global_score": 0,
          "last_star_ts": 1796101800,
          "completion_day_level": {"1": {"1": _star(1796101200, 1), "2": _star(1796101800, 3)}}},
}

LEADERBOARD = {"event": "2026", "owner_id": 1, "day1_ts": 1796101200, "members": MEMBERS}

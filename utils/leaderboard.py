"""Reading Advent of Code's private leaderboard JSON (the "members" object)."""


def member_name(member_id, details):
    """A member's display name; anonymous members are shown by their id."""
    return details.get("name") or f"Anon #{member_id}"


def mission_status(members, day):
    """Split the members by stars earned on `day`.

    Returns two lists of names, in leaderboard order: those with no stars and
    those with exactly one. Members with both stars appear in neither.
    """
    no_stars, one_star = [], []
    for member_id, details in members.items():
        stars = len(details.get("completion_day_level", {}).get(str(day), {}))
        if stars == 0:
            no_stars.append(member_name(member_id, details))
        elif stars == 1:
            one_star.append(member_name(member_id, details))
    return no_stars, one_star


def standings(members):
    """All members, best first: by local score, then by number of stars."""
    return sorted(members.values(), key=lambda m: (m["local_score"], m["stars"]), reverse=True)


def valid_names(members):
    """Every name on the leaderboard, keyed in lower case for matching."""
    names = {}
    for member_id, details in members.items():
        name = member_name(member_id, details)
        names[name.lower()] = name
    return names

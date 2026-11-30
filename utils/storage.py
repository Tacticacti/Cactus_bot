import json
import os

import config

FILE_NAME = "users.json"


def users_file():
    """Where the /link table lives: inside the bot's data folder."""
    return os.path.join(config.DATA_DIR, FILE_NAME)


def load_users():
    """Returns a dictionary of {AoC_Name: Discord_ID}"""
    path = users_file()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error loading users: {e}")
        return {}


def save_user(aoc_name, discord_id):
    """Saves a link between an AoC name and a Discord ID"""
    data = load_users()
    data[str(aoc_name)] = int(discord_id)

    path = users_file()
    temporary = path + ".tmp"
    try:
        os.makedirs(config.DATA_DIR, exist_ok=True)
        # Write a complete new file first, then swap it in, so a crash halfway
        # through can never leave a damaged table behind.
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        os.replace(temporary, path)
        return True
    except Exception as e:
        print(f"❌ Error saving user: {e}")
        return False


def get_discord_mention(aoc_name):
    """Returns a ping string <@123> if found, else returns the name"""
    data = load_users()
    for key, val in data.items():
        if key.lower() == str(aoc_name).lower():
            return f"<@{val}>"
    return aoc_name


def get_aoc_name_by_id(discord_id):
    """Checks if a Discord ID is already linked to ANY name. Returns the name or None."""
    data = load_users()
    for aoc_name, saved_id in data.items():
        if saved_id == int(discord_id):
            return aoc_name
    return None

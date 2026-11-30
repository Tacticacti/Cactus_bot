import json
import os

import config
from utils import storage


def test_no_file_means_no_links(data_dir):
    assert storage.load_users() == {}


def test_a_saved_link_is_written_to_users_json_in_the_data_folder(data_dir):
    assert storage.save_user("Ada", 111) is True
    with open(os.path.join(data_dir, "users.json"), encoding="utf-8") as f:
        assert json.load(f) == {"Ada": 111}


def test_saving_creates_a_missing_data_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path / "new" / "folder"), raising=False)
    assert storage.save_user("Ada", 111) is True
    assert storage.load_users() == {"Ada": 111}


def test_saving_keeps_earlier_links(data_dir):
    storage.save_user("Ada", 111)
    storage.save_user("Bob", 222)
    assert storage.load_users() == {"Ada": 111, "Bob": 222}


def test_saving_leaves_no_temporary_files_behind(data_dir):
    storage.save_user("Ada", 111)
    assert os.listdir(data_dir) == ["users.json"]


def test_save_reports_failure_when_the_data_folder_cannot_be_created(tmp_path, monkeypatch):
    blocker = tmp_path / "not-a-folder"
    blocker.write_text("x")
    monkeypatch.setattr(config, "DATA_DIR", str(blocker / "data"), raising=False)
    assert storage.save_user("Ada", 111) is False


def test_mention_lookup_ignores_case(data_dir):
    storage.save_user("Ada", 111)
    assert storage.get_discord_mention("ada") == "<@111>"


def test_mention_lookup_returns_the_name_for_an_unlinked_member(data_dir):
    assert storage.get_discord_mention("Nobody") == "Nobody"


def test_name_lookup_by_discord_id(data_dir):
    storage.save_user("Ada", 111)
    assert storage.get_aoc_name_by_id(111) == "Ada"
    assert storage.get_aoc_name_by_id("111") == "Ada"
    assert storage.get_aoc_name_by_id(999) is None


def test_a_corrupt_file_is_treated_as_empty(data_dir):
    with open(os.path.join(data_dir, "users.json"), "w", encoding="utf-8") as f:
        f.write("{not json")
    assert storage.load_users() == {}

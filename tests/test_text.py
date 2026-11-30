from utils.text import split_message


def test_short_text_stays_in_one_message():
    assert split_message("short") == ["short"]


def test_text_exactly_at_the_limit_is_not_split():
    assert split_message("z" * 2000) == ["z" * 2000]


def test_empty_text_gives_no_messages():
    assert split_message("") == []


def test_long_text_is_split_between_lines():
    text = "\n".join(["x" * 90] * 60)          # 21 lines of 90 fit in 2000 characters
    chunks = split_message(text, 2000)
    assert [len(chunk) for chunk in chunks] == [1910, 1910, 1637]
    assert "\n".join(chunks) == text


def test_a_single_overlong_line_is_cut_hard():
    assert split_message("y" * 4500, 2000) == ["y" * 2000, "y" * 2000, "y" * 500]


def test_an_overlong_line_between_normal_lines():
    text = "a\n" + "b" * 2500 + "\nc"
    assert split_message(text, 2000) == ["a", "b" * 2000, "b" * 500 + "\nc"]

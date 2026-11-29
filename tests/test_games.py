from eq_auto.games import KNOWN_GAMES, classify


def test_classify_known_game_case_insensitive():
    assert classify("Valorant.EXE") == "Shooter"
    assert {"valorant.exe", "cs2.exe", "overwatch.exe", "vlc.exe"} <= set(KNOWN_GAMES)


def test_classify_user_list_wins():
    assert classify("valorant.exe", {"valorant.exe": "Film"}) == "Film"


def test_classify_unknown_is_none():
    assert classify("notepad.exe") is None

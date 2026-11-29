from eq_auto.games import KNOWN_GAMES, classify, is_game_path


def test_classify_known_game_case_insensitive():
    assert classify("Valorant.EXE") == "Shooter"
    assert {"valorant.exe", "cs2.exe", "overwatch.exe", "vlc.exe"} <= set(KNOWN_GAMES)


def test_classify_user_list_wins():
    assert classify("valorant.exe", {"valorant.exe": "Film"}) == "Film"


def test_classify_music_and_voice_apps():
    assert classify("Spotify.exe") == "Musik"
    assert classify("discord.exe") == "Sprache"


def test_classify_unknown_is_none():
    assert classify("notepad.exe") is None


def test_game_install_folders_are_detected():
    assert is_game_path(r"C:\Program Files (x86)\Steam\steamapps\common\Foo\foo.exe")
    assert is_game_path(r"D:\EPIC GAMES\Foo\foo.exe")
    assert is_game_path(r"C:\Riot Games\VALORANT\live\x.exe")
    assert not is_game_path(r"C:\Windows\System32\notepad.exe")
    assert not is_game_path(None)

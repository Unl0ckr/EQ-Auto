from eq_auto.detector import Switcher, merge_sessions, pick_rule
from eq_auto.models import AppRule

RULES = {
    "valorant.exe": AppRule("valorant.exe", "Shooter", 3, "Shooter"),
    "spotify.exe": AppRule("spotify.exe", "Musik", 1, "Musik"),
}


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def test_merge_sessions_takes_max_per_exe():
    assert merge_sessions([("Chrome.exe", 0.1), ("chrome.exe", 0.4)]) == {"chrome.exe": 0.4}


def test_pick_rule_priority_wins():
    sounding = {"valorant.exe": 0.1, "spotify.exe": 0.9}
    assert pick_rule(sounding, RULES, "Neutral") == ("valorant.exe", "Shooter")


def test_pick_rule_unknown_app_gets_default():
    assert pick_rule({"notepad.exe": 0.5}, RULES, "Neutral") == ("*", "Neutral")


def test_pick_rule_known_app_beats_unknown_app():
    sounding = {"notepad.exe": 0.9, "spotify.exe": 0.1}
    assert pick_rule(sounding, RULES, "Neutral") == ("spotify.exe", "Musik")


def test_pick_rule_silence_returns_none():
    assert pick_rule({}, RULES, "Neutral") is None


def test_switcher_waits_stable_seconds():
    clock = Clock()
    s = Switcher(3.0, clock)
    a, b = ("spotify.exe", "Musik"), ("valorant.exe", "Shooter")
    assert s.update(a) == a  # erster Kandidat sofort
    clock.t = 1.0
    assert s.update(b) == a
    clock.t = 3.0  # 2 s stabil
    assert s.update(b) == a
    clock.t = 4.1  # 3,1 s stabil
    assert s.update(b) == b


def test_switcher_flapping_candidate_resets_timer():
    clock = Clock()
    s = Switcher(3.0, clock)
    a, b, c = ("a.exe", "Musik"), ("b.exe", "Shooter"), ("c.exe", "Sprache")
    s.update(a)
    clock.t = 1.0
    s.update(b)
    clock.t = 3.0
    s.update(c)  # Kandidat wechselt: Zeit startet neu
    clock.t = 4.5
    assert s.update(c) == a
    clock.t = 6.1
    assert s.update(c) == c


def test_switcher_silence_keeps_last_profile():
    clock = Clock()
    s = Switcher(3.0, clock)
    a = ("spotify.exe", "Musik")
    s.update(a)
    clock.t = 60.0
    assert s.update(None) == a

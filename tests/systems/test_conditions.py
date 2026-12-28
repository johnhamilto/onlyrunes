"""The words under the two health bars: what affects you, and what affects your enemy."""

from __future__ import annotations

import json

import pytest
from helpers import output, player, send

from onlyrunes.content.fremennik.lunar_isle import _lunar_venge
from onlyrunes.core.term import session
from onlyrunes.systems.combat.conditions import conditions_of_foe, conditions_of_player
from onlyrunes.systems.combat.fight import combat_prompt
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.raids.signs import cue_style, raise_ward
from onlyrunes.web.status import web_status


def _fighter():
    p = player("cow_field", 99, super_combat=1)
    p.active_prayers = ["piety", "protect from melee"]
    p.poison, p.frozen, p.stat_drain = 5, True, {"attack": 3}
    p.stat_boost = {"attack": 19, "strength": 19, "ranged": 0}
    p.potion_kills = {"fire": 4}
    output(_lunar_venge, p)
    return p


def test_what_affects_you():
    assert conditions_of_player(_fighter()) == [
        ("poisoned (5)", "bad"),
        ("frozen", "bad"),
        ("attack -3", "bad"),
        ("piety", "prayer"),
        ("protect melee", "prayer"),
        ("vengeance", "good"),
        ("boosted +19", "good"),
        ("antifire (4)", "good"),
    ]
    p = player()
    assert conditions_of_player(p) == []
    p.stat_boost = {"magic": 4}
    assert conditions_of_player(p) == [("magic +4", "good")]


def test_what_affects_an_enemy(in_browser):
    p = player("cow_field", 99)
    send(p, "fight cow")
    m = p.combat
    assert conditions_of_foe(p, m) == [("weak to stab", "")]
    m["defence"] = m["start"]["defence"] = 20
    m["defence"], m["stunned"] = 15, True
    assert conditions_of_foe(p, m)[:2] == [("dazed", "bad"), ("defence -5", "bad")]
    p.prayer_book, p.active_prayers, m["cursed"] = "curses", ["leech defence"], 7
    assert ("cursed -7%", "bad") in conditions_of_foe(p, m)


def test_a_raid_boss_shows_only_what_was_told():
    p = player("tob_sotetseg", 99)
    m = new_monster(p, "sotetseg")
    said = str(conditions_of_foe(p, m))
    assert "next attack" not in said, "he has not shown it yet"
    output(cue_style, m, "ranged", "He weighs an orb.")
    assert ("next attack: ranged", "") in conditions_of_foe(p, m)
    raise_ward(m, 0.1, "the shield", print)
    assert ("the shield: 24 left", "good") in conditions_of_foe(p, m)


@pytest.mark.parametrize(
    ("boss", "changes", "want"),
    [
        ("pestilent bloat", {}, None),
        ("pestilent bloat", {"told": True}, "thick hide"),
        ("pestilent bloat", {"down": 3}, "down: double damage"),
        ("nylocas vasilias", {"hue": "magic"}, "only magic hurts him"),
        ("verzik vitur", {"n": 1}, "shielded"),
        ("verzik vitur", {"n": 1, "act": 2}, None),
        ("xarpus", {"stare": True}, "watching who strikes him"),
        ("the wardens", {"guard": "melee"}, "guards against melee"),
    ],
)
def test_bosses_with_words_of_their_own(boss, changes, want):
    p = player("tob_lobby", 99)
    m = new_monster(p, boss) | changes
    words = [text for text, _tone in conditions_of_foe(p, m) if not text.startswith("weak to")]
    assert words == ([want] if want else []), words


def test_the_page_and_the_terminal_both_get_them(monkeypatch):
    p = _fighter()
    p.combat = new_monster(p, "cow")
    status = json.loads(web_status(p))
    assert ["piety", "prayer"] in status["you"] and ["weak to stab", ""] in status["foe"]
    monkeypatch.setattr(session, "web", False)
    said = output(combat_prompt, p)
    assert "poisoned (5)" in said and "weak to stab" in said, said

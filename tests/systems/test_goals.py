"""The game's 'next goal': sensible from the first fight to the last boss."""

from __future__ import annotations

from helpers import finish_all_quests, kitted, output, set_levels

from onlyrunes.core.player import Player
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.sheets import cmd_me
from onlyrunes.systems.records.goals import cmd_goal, next_goal
from onlyrunes.web.api import resume_summary

KINGS = ["dagannoth rex", "dagannoth prime", "dagannoth supreme"]
GENERALS = ["general graardor", "kree'arra", "k'ril tsutsaroth", "commander zilyana"]
# from the desert on: what has just been beaten, and the goal that follows
LATE_GOALS = [
    (["kalphite queen"], None, "Waterbirth", "then the three Kings"),
    (KINGS, None, "NIGHTMARE", "then the Nightmare"),
    (["the nightmare"], None, "WARLORDS", "then the warlords"),
    (
        ["callisto", "venenatis", "vet'ion", "corporeal beast"],
        None,
        "DRAGON SLAYER II",
        "then Dragon Slayer II",
    ),
    ([], "dragon_slayer_2", "VORKATH", "then Vorkath"),
    (["vorkath"], None, "SONG OF THE ELVES", "then Song of the Elves"),
    ([], "song_of_the_elves", "GAUNTLET", "then the Gauntlet"),
    (["crystalline hunllef"], None, "RECIPE FOR DISASTER", "then Recipe for Disaster"),
    ([], "recipe_for_disaster", "INFERNO", "then the Inferno"),
    (["tzkal-zuk"], None, "NEX", "then Nex"),
    (["nex"], None, "THEATRE OF BLOOD", "then the Theatre of Blood"),
    ([], "theatre_of_blood", "99", "then the 99 chase"),
]


def test_from_12_quest_points_to_the_last_boss():
    q = Player("Mid")
    q.kills = 50
    q.quests = {
        "cooks_assistant": "complete",
        "sheep_shearer": "complete",
        "dorics_quest": "complete",
    }
    set_levels(q, 30)

    g = next_goal(q)
    assert "12 quest points" in g, f"mid goal mentions quest points: {g}"
    q.quests.update(
        {"romeo_juliet": "complete", "vampyre_slayer": "complete", "ernest_chicken": "complete"}
    )
    g = next_goal(q)
    assert "DRAGON SLAYER" in g, f"post-12qp goal = dragon slayer: {g}"
    q.quests["dragon_slayer"] = "complete"
    g = next_goal(q)
    assert "membership" in g, f"then membership pitch: {g}"
    q.members = True
    q.skills["slayer"] = XP_TABLE[25]
    for s in ("attack", "strength", "defence", "hitpoints"):
        q.skills[s] = XP_TABLE[85]
    g = next_goal(q)
    assert "Warriors' Guild" in g, f"warriors' guild rung fires first: {g}"
    q.add("rune defender")
    q.bosses = ["obor"]
    q.quests["priest_in_peril"] = "complete"
    g = next_goal(q)
    assert "Barrows" in g, f"endgame ladder reaches barrows: {g}"
    q.barrows_loots = 2
    q.bosses += ["tztok-jad", *GENERALS]
    g = next_goal(q)
    assert "Slayer Tower" in g, f"tower rung before the 99 chase: {g}"
    q.skills["slayer"] = XP_TABLE[70]
    g = next_goal(q)
    assert "Kalphite" in g, f"then the desert queen: {g}"
    for bosses, quest, word, label in LATE_GOALS:
        q.bosses += bosses
        if quest:
            q.quests[quest] = "complete"
        g = next_goal(q)
        assert word in g, f"{label}: {g}"


WARLORDS = ["callisto", "venenatis", "vet'ion", "corporeal beast"]
SLAYER_BOSSES = [
    "kraken",
    "cerberus",
    "abyssal sire",
    "grotesque guardians",
    "thermonuclear smoke devil",
]
AFTER_THE_KINGS = ["obor", "tztok-jad", *GENERALS, "kalphite queen", *KINGS]
AFTER_VORKATH = [*AFTER_THE_KINGS, "the nightmare", *WARLORDS, *SLAYER_BOSSES, "vorkath"]


def _veteran(bosses, level=85, unfinished=None):
    q = kitted(level=level, rune_defender=1)
    finish_all_quests(q)
    if unfinished:
        q.quests[unfinished] = "not_started"
    q.kills, q.barrows_loots, q.bosses = 500, 3, list(bosses)
    return q


def test_after_the_dagannoth_kings():
    q = _veteran(AFTER_THE_KINGS)
    g = next_goal(q)
    assert "NIGHTMARE" in g, f"nightmare rung after the kings: {g}"
    q.bosses += ["the nightmare"]
    g = next_goal(q)
    assert "WARLORDS" in g, f"then the warlords: {g}"
    q.bosses += [
        "callisto",
        "venenatis",
        "vet'ion",
        "corporeal beast",
        "vorkath",
        "crystalline hunllef",
    ]
    g = next_goal(q)
    assert "INFERNO" in g, f"then the inferno: {g}"


def test_song_of_the_elves_then_the_gauntlet():
    q = _veteran(AFTER_VORKATH, 99, "song_of_the_elves")
    g = next_goal(q)
    assert "SONG OF THE ELVES" in g, f"goal points at Song of the Elves: {g}"
    q.quests["song_of_the_elves"] = "complete"
    g = next_goal(q)
    assert "GAUNTLET" in g, f"then the Gauntlet: {g}"


def test_recipe_for_disaster_then_the_inferno():
    q = _veteran([*AFTER_VORKATH, "crystalline hunllef"], 99, "recipe_for_disaster")
    g = next_goal(q)
    assert "RECIPE FOR DISASTER" in g, f"goal points at Recipe for Disaster: {g}"
    q.quests["recipe_for_disaster"] = "complete"
    g = next_goal(q)
    assert "INFERNO" in g, f"then the Inferno: {g}"


def test_where_the_goal_is_shown():
    p = Player("Tester")
    out = output(cmd_goal, p, "")
    assert "Next Up" in out, f"goal command works: {out}"
    out = output(resume_summary, p)
    assert "Win your first fight" in out, f"welcome-back shows the goal: {out}"
    out = output(cmd_me, p, "")
    assert "Next up" in out, f"me shows the goal: {out}"

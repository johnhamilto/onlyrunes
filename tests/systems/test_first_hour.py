"""The first hour, played as the goals suggest: cows, the Cook, cooking, the bank."""

from __future__ import annotations

import random

from helpers import do, kitted, output

from onlyrunes.core.player import Player
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.quests.journal import cmd_quests, quest_stage
from onlyrunes.systems.records.goals import next_goal


def _fight_cows(p, wanted):
    """Fight until that many are dead; rests in town when hurt."""
    kills = 0
    for _ in range(300):
        if kills == wanted:
            break
        if p.combat is None:
            do(p, "rest")
            do(p, "fight cow")
        else:
            do(p, "attack")
            kills += p.combat is None and p.hp > 0
    return kills


def test_a_new_character_follows_the_goals():
    random.seed(2026)
    p = Player("Newbie")
    g = next_goal(p)
    assert "first fight" in g, f"fresh goal = first fight: {g}"

    # first fights (goal 1)
    do(p, "travel lumbridge")
    do(p, "go west")  # cow field
    kills = _fight_cows(p, 3)
    assert kills >= 3, f"three cows slain: kills={kills} hp={p.hp}"
    assert p.has("raw beef") or p.has("cowhide"), "beef and hides looted"
    g = next_goal(p)
    assert "Cook" in g, f"goal moves to Cook's Assistant: {g}"
    _help_the_cook(p)
    if not p.has("raw beef"):
        p.add("raw beef")
    beef0 = p.count("raw beef")
    out = do(p, "cook raw beef")
    assert p.count("raw beef") == beef0 - 1, f"beef cooked (or burnt honestly): {out}"

    # bank the loot
    do(p, "deposit all")
    assert len(p.bank) > 0, "bank holds the goods"
    _train_on_goblins(p)


def _help_the_cook(p):
    do(p, "go east")  # lumbridge castle
    out = do(p, "talk")
    assert quest_stage(p, "cooks_assistant") == "started", f"quest started: {out}"
    assert p.has("bucket") and p.has("pot"), "given bucket and pot"
    # the way to the farm is not what is tested
    p.location = "lumbridge_farm"  # (bot shortcut: pathing isn't the test)
    out = do(p, "collect")
    assert p.has("egg"), f"egg collected: {out}"
    out = do(p, "milk")
    assert p.has("bucket of milk"), f"milk in bucket: {out}"
    do(p, "pick")
    assert p.has("grain"), "grain picked"
    p.location = "windmill"
    out = do(p, "mill")
    assert p.has("pot of flour"), f"flour milled: {out}"
    p.location = "lumbridge_castle"
    xp0 = p.skills["cooking"]
    out = do(p, "talk")
    assert quest_stage(p, "cooks_assistant") == "complete", f"Cook's Assistant complete: {out}"
    assert p.skills["cooking"] > xp0, "cooking xp reward"


def _train_on_goblins(p):
    p.location = "lumbridge_forest"
    guard = 0
    while p.combat_level() < 12 and guard < 120:
        guard += 1
        if p.hp < 12:
            p.hp = p.max_hp  # simulate eating the cooked beef
        do(p, "fight goblin auto")
    assert p.combat_level() >= 12, f"combat level reached 12: {p.combat_level()}"
    g = next_goal(p)
    assert "goblin" not in g.lower(), f"goal moves past goblins: {g}"


def test_the_journal_says_where_quests_start():
    p = Player("Newbie")
    out = output(cmd_quests, p, "")
    assert "start: Farmer Fred" in out, f"journal shows start hints: {out}"
    assert "the Guildmaster, Champions' Guild (12 qp)" in out, (
        f"journal shows dragon slayer gate: {out}"
    )


def test_eating_at_full_health_wastes_nothing():
    p = kitted("wilderness_edge", 20, bread=1)
    out = output(cmd_eat, p, "bread")
    assert p.has("bread") and "full health" in out, f"full-hp eat refused, food kept: {out}"
    do(p, "fight skeleton")
    assert p.combat, "a skeleton to fight"
    p.hp = p.max_hp
    m0 = p.combat["cur"]
    out = do(p, "eat bread")
    assert p.combat is None or p.combat["cur"] == m0, f"combat full-hp eat keeps your turn: {out}"

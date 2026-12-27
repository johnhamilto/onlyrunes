"""The Warriors' Guild: 130 in attack and strength, then eight defenders in order."""

from __future__ import annotations

from helpers import champion, output, settle

from onlyrunes.content.asgarnia.defenders import _best_defender
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.records.defenders import DEFENDER_ORDER
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.world.walking import cmd_go


def _warrior():
    return champion(room="warriors_guild")


def test_the_guild_weighs_your_arm():
    lo = Player("Weak")
    lo.members = True
    lo.location = "burthorpe"
    out = output(cmd_go, lo, "guild")
    assert lo.location == "burthorpe" and "130" in out, f"low levels refused: {out}"
    p = champion()
    p.location = "burthorpe"
    out = output(cmd_go, p, "guild")
    assert p.location == "warriors_guild", f"proven warrior admitted: {out}"
    settle(p)


def test_defenders_drop_in_order():
    p = _warrior()
    order_seen = []
    for _ in range(4000):
        if len(order_seen) == len(DEFENDER_ORDER):
            break
        out = output(on_kill, p, "cyclops")
        order_seen += [d for d in DEFENDER_ORDER if d.upper() in out]
    assert order_seen == DEFENDER_ORDER, f"all eight tiers awarded: {order_seen}"
    assert DEFENDER_ORDER.index("rune defender") == 6, "rune defender is the seventh"
    n0 = p.count("rune defender")
    for _ in range(60):
        output(on_kill, p, "cyclops")
    assert p.count("rune defender") == n0, "rune never drops twice"
    assert (
        ITEMS["rune defender"]["equip"]["aslash"] == 20
        and ITEMS["rune defender"]["equip"]["slot"] == "shield"
    ), "defender has attack in the shield slot"
    output(p.equip_item, "rune defender", True)
    assert p.equipment.get("shield") == "rune defender", "defender equips beside a 1h weapon"


def test_a_defender_in_the_bank_counts():
    pb = Player("Tester")
    pb.bank["adamant defender"] = 1
    assert _best_defender(pb) == DEFENDER_ORDER.index("adamant defender"), (
        "bank counts for chain position"
    )


def test_the_goal_until_you_have_one():
    q = Player("Mid")
    q.members = True
    q.kills = 100
    for k in (
        "cooks_assistant",
        "sheep_shearer",
        "dorics_quest",
        "romeo_juliet",
        "vampyre_slayer",
        "ernest_chicken",
        "dragon_slayer",
    ):
        q.quests[k] = "complete"
    for s in ("attack", "strength", "defence", "hitpoints"):
        q.skills[s] = XP_TABLE[80]
    for s in ("woodcutting", "slayer"):
        q.skills[s] = XP_TABLE[30]
    g = next_goal(q)
    assert "Warriors' Guild" in g, f"defender rung fires at 130: {g}"
    q.add("bronze defender")
    g = next_goal(q)
    assert "Warriors' Guild" not in g, f"any defender satisfies the rung: {g}"

"""Merlin's Crystal: bread for the Lady, Excalibur, and what its special does."""

from __future__ import annotations

from helpers import champion, do, kitted, output, settle, wear

from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.systems.quests.journal import quest_points, quest_stage


def test_the_quest():
    p5 = champion()
    p5.quests.pop("merlins_crystal", None)
    p5.location = "camelot"
    out = do(p5, "talk")
    assert quest_stage(p5, "merlins_crystal") == "excalibur", f"arthur sends you to the lady: {out}"
    out = output(cmd_search, p5, "")
    assert "EXCALIBUR" in out and quest_stage(p5, "merlins_crystal") == "excalibur", (
        f"crystal shrugs off bare hands: {out}"
    )
    p5.location = "catherby"
    for it in list(p5.inventory):
        if it == "bread":
            p5.take("bread", p5.count("bread"))
    out = do(p5, "talk")
    assert not p5.has("excalibur"), f"lady tests with bread (refused empty-handed): {out}"
    p5.add("bread")
    out = do(p5, "talk")
    assert (
        p5.has("excalibur")
        and not p5.has("bread")
        and quest_stage(p5, "merlins_crystal") == "shatter"
    ), f"bread buys the blade: {out}"
    qp0 = quest_points(p5)
    p5.location = "camelot"
    out = output(cmd_search, p5, "")
    assert quest_stage(p5, "merlins_crystal") == "complete", (
        f"excalibur shatters the crystal: {out}"
    )
    assert quest_points(p5) == qp0 + 6, "+6 QP"
    output(p5.equip_item, "excalibur", True)
    assert p5.equipment.get("weapon") == "excalibur", "excalibur wearable post-quest"


def test_excalibur_hardens_your_guard_for_the_fight():
    p5 = kitted("lumbridge_forest")
    p5.quests["merlins_crystal"] = "complete"
    wear(p5, "excalibur")
    do(p5, "fight goblin")
    p5.combat["cur"] = p5.combat["hp"] = 10**4
    p5.spec_energy = 100
    out = do(p5, "spec")
    assert p5.stat_boost.get("defence", 0) >= 8, f"Sanctuary hardens the guard: {out}"
    p5.combat["cur"] = 1
    settle(p5)
    assert p5.stat_boost.get("defence", 0) == 0, "excalibur ward clears after combat"

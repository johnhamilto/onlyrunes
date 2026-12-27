"""'gear <style>' puts on the best you carry for that style."""

from __future__ import annotations

from helpers import do, kitted


def test_gear_for_a_style():
    p9 = kitted(level=45)
    p9.quests["dragon_slayer"] = "complete"  # for the d'hide body
    for item in (
        "mystic robe top",
        "mystic robe bottom",
        "staff of fire",
        "maple shortbow",
        "green d'hide body",
    ):
        p9.add(item)
    p9.add("iron arrow", 50)
    out = do(p9, "gear magic")
    assert p9.style == "magic", f"gear magic switches style: {out[:300]}"
    assert p9.equipment.get("body") == "mystic robe top" or "mystic" in (
        p9.equipment.get("body") or ""
    ), f"gear magic wears the robes: {p9.equipment}"
    out = do(p9, "gear ranged")
    assert p9.style == "ranged", f"gear ranged switches back: {out[:200]}"
    assert "bow" in (p9.equipment.get("weapon") or ""), (
        f"gear ranged equips d'hide/bow: {p9.equipment}"
    )
    out = do(p9, "gear")
    assert "ranged" in out, f"bare 'gear' re-checks current style: {out[:200]}"
    out = do(p9, "gear cabbage")
    assert "melee" in out and "magic" in out, f"gear rejects nonsense styles: {out[:200]}"

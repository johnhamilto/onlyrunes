"""Special attacks: energy, what they cost, and when they are refused."""

from __future__ import annotations

from helpers import champion, do, output, wear

from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS, cmd_spec
from onlyrunes.systems.world.clock import pass_time
from onlyrunes.systems.world.travel import cmd_rest


def test_every_entry_is_complete():
    for w, sp in SPECIAL_ATTACKS.items():
        assert {"name", "cost", "hits", "acc", "dmg", "desc"} <= set(sp), (
            f"spec entry {w} well-formed: every spec entry is well-formed: {sp}"
        )
    assert all(
        w in SPECIAL_ATTACKS for w in ("dragon dagger", "granite maul", "abyssal whip", "excalibur")
    ), "classic specs present"
    assert all("after" in SPECIAL_ATTACKS[g] for g in ("bandos godsword", "saradomin godsword")), (
        "godsword specs carry after-effects"
    )


def test_energy_comes_back_outside_a_fight():
    p = champion()
    p.spec_energy = 0
    output(pass_time, p)
    assert p.spec_energy > 0, "spec regens out of combat"
    p.spec_energy = 10
    p.combat = {"name": "goblin", "cur": 5, "hp": 5}
    e0 = p.spec_energy
    output(pass_time, p)
    assert p.spec_energy == e0, "no spec regen mid-fight"
    p.combat = None
    p.location = "lumbridge_castle"
    output(cmd_rest, p, "")
    assert p.spec_energy == 100, "rest restores spec to full"


def test_a_special_costs_energy_and_a_refusal_nothing():
    p = champion(room="lumbridge_forest")
    wear(p, "dragon dagger")
    do(p, "fight goblin")
    p.combat["cur"] = p.combat["hp"] = 10**4
    p.spec_energy = 100
    out = do(p, "spec")
    assert p.spec_energy == 75, f"dragon dagger spec fires: {out}"
    p.spec_energy = 5
    m1 = p.combat["cur"]
    out = do(p, "spec")
    assert p.spec_energy == 5 and p.combat["cur"] == m1, f"low energy refusal costs nothing: {out}"


def test_the_meter_can_be_read_anywhere():
    p2 = champion()
    out = output(cmd_spec, p2, "")
    assert "%" in out or "energy" in out.lower(), f"spec readout works: {out}"

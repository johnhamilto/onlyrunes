"""Special attacks: energy economy, the spec verb, refusal costs, and a
sample of signature specs. (Rewrite — the original suite was lost to tmp
cleanup.)"""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS, cmd_spec
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.world.clock import pass_time
from onlyrunes.systems.world.travel import cmd_rest


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def fresh_max():
    p = Player("T")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    run(dispatch, p, "style slash")
    return p


def test_registry_sanity():
    # registry sanity
    for w, sp in SPECIAL_ATTACKS.items():
        if not all(k in sp for k in ("name", "cost", "hits", "acc", "dmg",
                                     "desc")):
            assert False, (f"spec entry {w} well-formed", str(sp))
            break
    else:
        assert True, "every spec entry is well-formed"
    assert (all(w in SPECIAL_ATTACKS for w in
          ("dragon dagger", "granite maul", "abyssal whip", "excalibur"))), "classic specs present"
    # energy: regen out of combat only, full on rest
    p = fresh_max()
    p.spec_energy = 0
    run(pass_time, p)
    assert p.spec_energy > 0, "spec regens out of combat"
    p.spec_energy = 10
    p.combat = {"name": "goblin", "cur": 5, "hp": 5}
    e0 = p.spec_energy
    run(pass_time, p)
    assert p.spec_energy == e0, "no spec regen mid-fight"
    p.combat = None
    p.location = "lumbridge_castle"
    run(cmd_rest, p, "")
    assert p.spec_energy == 100, "rest restores spec to full"
    # spec in combat: cost paid, refusal at low energy keeps the turn
    p = fresh_max()
    p.add("dragon dagger")
    run(p.equip_item, "dragon dagger", True)
    p.location = "lumbridge_forest"
    run(dispatch, p, "fight goblin")
    if p.combat is not None:
        p.spec_energy = 100
        m0 = p.combat["cur"]
        out = run(dispatch, p, "spec")
        assert (p.spec_energy == 75
              or p.combat is None), ("dragon dagger spec fires", out)
        if p.combat is not None:
            p.spec_energy = 5
            m1 = p.combat["cur"]
            out = run(dispatch, p, "spec")
            assert (p.combat is None or (p.spec_energy == 5
                                       and p.combat["cur"] == m1)), ("low energy refusal costs nothing", out)
        while p.combat is not None and p.hp > 0:
            run(dispatch, p, "attack")
    # cmd_spec shows the meter anywhere
    p2 = fresh_max()
    out = run(cmd_spec, p2, "")
    assert "%" in out or "energy" in out.lower(), ("spec readout works", out)
    # godsword 'after' callbacks exist
    assert (all("after" in SPECIAL_ATTACKS[g] for g in
              ("bandos godsword", "saradomin godsword"))), "godsword specs carry after-effects"

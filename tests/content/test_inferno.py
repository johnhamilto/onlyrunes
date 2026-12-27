"""The Inferno: eight waves down to TzKal-Zuk, for one who has the fire cape."""

from __future__ import annotations

from helpers import champion, do, output

from onlyrunes.content.karamja.fight_caves import cmd_challenge
from onlyrunes.core.tables import ITEMS
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def _challenger():
    p = champion("ranged", "mor_ul_rek")
    p.equipment["cape"] = None
    return p


def test_the_gate_wants_a_fire_cape():
    pi = _challenger()
    out = output(cmd_go, pi, "inferno")
    assert pi.location == "mor_ul_rek" and "fire cape" in out, f"no fire cape, no furnace: {out}"
    pi.add("fire cape")
    output(pi.equip_item, "fire cape", True)
    output(cmd_go, pi, "inferno")
    assert pi.location == "the_inferno", "fire cape opens the crack"


def _next_command(p):
    m = p.combat
    if m is None:
        return "next"
    style = m.get("jad_next") if m["name"] == "jaltok-jad" else None
    if style and not p.prayer_protects(style):
        return f"pray protect from {'missiles' if style == 'ranged' else style}"
    return "eat shark" if p.hp < 68 else "attack"


def test_all_eight_waves():
    pi = _challenger()
    pi.location = "the_inferno"
    out = output(cmd_challenge, pi, "")
    assert pi.inferno_wave == 1 and pi.combat is not None, f"challenge lights wave 1: {out}"
    guard = 0
    while pi.inferno_wave and guard < 4000 and pi.hp > 0:
        guard += 1
        pi.prayer_points = pi.prayer_max()
        do(pi, _next_command(pi))
    assert pi.hp > 0 and pi.inferno_wave == 0 and "tzkal-zuk" in pi.bosses, (
        f"TzKal-Zuk extinguished: hp={pi.hp} wave={pi.inferno_wave} guard={guard}"
    )
    assert pi.has("infernal cape"), "infernal cape earned"
    assert "infernal" in earned_achievements(pi), "The Infernal achievement"
    output(pi.equip_item, "infernal cape", True)
    assert (
        pi.equipment.get("cape") == "infernal cape" and ITEMS["infernal cape"]["equip"]["str"] == 6
    ), "infernal cape is BIS"


def test_leaving_or_dying_ends_the_run():
    pa = champion(room="the_inferno")
    pa.inferno_wave = 3
    out = output(cmd_go, pa, "out")
    assert pa.inferno_wave == 0 and "abandoned" in out, f"walking out abandons the run: {out}"
    pa.inferno_wave = 5
    pa.hp = 0
    out = output(handle_death, pa)
    assert pa.inferno_wave == 0, f"death ends the run: {out}"


def test_the_wave_is_saved():
    ps = champion()
    ps.inferno_wave = 4
    ps.add("toktz-xil-ak")
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.inferno_wave == 4 and ps2.has("toktz-xil-ak"), "inferno wave + obsidian survive save"

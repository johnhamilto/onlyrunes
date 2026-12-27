"""Nex: her four phases, torva armour, and the Ancient Prison with its door of forty kills."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.content.art.nex import NEX_ART
from onlyrunes.content.bosses.common import add_boss, frames, fx, strike
from onlyrunes.core.animation import animate
from onlyrunes.core.gear import AMMO
from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, REGIONS, ROOMS, Monster, add_item
from onlyrunes.core.term import paint, say
from onlyrunes.systems.combat.status import end_monster_turn
from onlyrunes.systems.combat.victory import victory

# Two of Gielinor's hardest doors. In the frozen heart of the God Wars
# Dungeon a fifth prison holds NEX, the Zarosian angel of death, four
# phases of shifting elements behind a 40-kill frozen door. And beneath
# Ver Sinhaza in Morytania, the vampyre matriarch VERZIK VITUR runs her
# THEATRE OF BLOOD — three acts of blood magic that end with the scythe
# of vitur, the deadliest weapon in the world.

# --- the ancient (Zarosian) armoury ------------------------------------------------
for _piece, _slot, _stats, _val in [
    (
        "torva full helm",
        "head",
        {"dstab": 59, "dslash": 61, "dcrush": 58, "dmagic": -3, "drange": 60, "str": 4},
        6_000_000,
    ),
    (
        "torva platebody",
        "body",
        {"dstab": 111, "dslash": 106, "dcrush": 118, "dmagic": -14, "drange": 113, "str": 6},
        12_000_000,
    ),
    (
        "torva platelegs",
        "legs",
        {"dstab": 87, "dslash": 84, "dcrush": 92, "dmagic": -11, "drange": 89, "str": 4},
        10_000_000,
    ),
]:
    _eq: dict[str, Any] = {"slot": _slot, "req": {"defence": 80}}
    _eq.update(_stats)
    add_item(_piece, _val, members=True, equip=_eq)
EFFECT_NOTES["torva platebody"] = (
    "ancient Zarosian plate torn from Nex — the finest melee body in Gielinor"
)
add_item("nexling", 800000, members=True)
EFFECT_NOTES["nexling"] = "a tiny shadow that followed you out of Nex's prison"
add_item(
    "zaryte crossbow",
    8_000_000,
    members=True,
    equip={"slot": "weapon", "arange": 110, "two_handed": True, "req": {"ranged": 80}},
)
EFFECT_NOTES["zaryte crossbow"] = "Nex's own crossbow, the most accurate there is. Fires every bolt"
for _a, (_kind, _lvl) in AMMO.items():
    EFFECT_NOTES[_a] = (
        f"fired from a {'crossbow' if _kind == 'bolt' else 'bow'} of level {_lvl} or more"
    )
# --- NEX (four phases behind the frozen door) --------------------------------------
_NEX_PHASES = {
    "smoke": (
        "bwhite",
        '"Fear the shadow!" — NEX drapes herself in SMOKE, and her strikes choke. (magic)',
    ),
    "shadow": (
        "purple",
        '"Embrace the SHADOW!" — NEX drinks the light and darkens. (magic, drains your stats)',
    ),
    "blood": (
        "bred",
        '"Flee, before I bleed you dry!" — NEX turns to BLOOD, healing on every hit. (ranged)',
    ),
    "ice": ("bcyan", '"Die now, in a prison of ICE!" — NEX freezes the chamber. (ranged, freezes)'),
}
_NEX_ORDER = ["smoke", "shadow", "blood", "ice"]


def _nex_phase_effect(p: Player, m: Monster, phase: str, dmg: int) -> None:
    if phase == "blood":  # siphons your blood
        heal = min(max(1, dmg // 4), m["hp"] - m["cur"])
        m["cur"] += heal
        print("  " + paint(f"She drinks it in — Nex heals {heal}.", "bred"))
    elif phase == "shadow":  # shadow saps your stats
        for s in ("attack", "strength", "defence"):
            p.stat_drain[s] = p.stat_drain.get(s, 0) + 1
        print("  " + paint("Shadow drains your strength. (-1 combat stats)", "purple"))
    elif phase == "ice" and not p.frozen and random.random() < 0.4:
        p.frozen = True
        print("  " + paint("A prison of ice locks around you — FROZEN!", "bcyan"))


def _nex_take_turn(p: Player, m: Monster) -> str | None:
    hp_frac = m["cur"] / m["hp"] if m["hp"] else 0
    phase_idx = min(3, int((1 - hp_frac) * 4))  # a phase per quarter hp
    phase = _NEX_ORDER[phase_idx]
    if m.get("nex_phase") != phase:
        m["nex_phase"] = phase
        m["shows"] = "magic" if phase in ("smoke", "shadow") else "ranged"
        color, cry = _NEX_PHASES[phase]
        say(cry, color, "bold")
        animate(fx((NEX_ART, "grey"), (NEX_ART, color, "bold")), delay=0.12, center=True)
    kind = "magic" if phase in ("smoke", "shadow") else "ranged"
    dmg = strike(p, m, kind, "Nex strikes", "You throw yourself clear of the blow.")
    if dmg > 0 and p.hp > 0:
        _nex_phase_effect(p, m, phase, dmg)
    return end_monster_turn(p)


add_boss(
    "nex",
    {
        "abonus": 55,
        "atktype": ["magic", "ranged"],
        "att": 300,
        "cb": 1001,
        "dstab": 130,
        "dslash": 130,
        "dcrush": 130,
        "dmagic": 130,
        "drange": 130,
        "def": 140,
        "hp": 400,
        "maxhit": 26,
        "str": 250,
        "weak": "stab",
    },
    [
        ("torva full helm", 1, 1, 0.03),
        ("torva platebody", 1, 1, 0.02),
        ("torva platelegs", 1, 1, 0.02),
        ("zaryte crossbow", 1, 1, 0.02),
        ("nexling", 1, 1, 0.1),
        ("blood rune", 30, 90, 1.0),
        ("death rune", 30, 90, 1.0),
        ("coins", 20000, 60000, 1.0),
    ],
    _nex_take_turn,
    intro=frames(
        (NEX_ART, "grey", "dim"),
        (NEX_ART, "bwhite"),
        (NEX_ART, "purple", "bold"),
        (NEX_ART, "bred", "bold"),
    ),
    death=frames((NEX_ART, "bred"), (NEX_ART, "bcyan", "dim"), (NEX_ART, "grey", "dim")),
    art=NEX_ART,
)
# Nex's frozen prison, off the God Wars entrance, behind a 40-kill door.
ROOMS.update(
    {
        "ancient_prison": dict(
            name="The Ancient Prison",
            desc="A vault older than the gods' war, sealed in black ice. "
            "Zarosian followers — the last of the Ancients — stand "
            "eternal guard, and behind a frozen door of forty locks, "
            "something with wings waits to wake.",
            exits={"out": "gwd_entrance", "frozen door": "nex_lair"},
            monsters=["spiritual warrior"],
            gwd=True,
            hostile=True,
            members=True,
        ),
        "nex_lair": dict(
            name="Nex's Lair",
            desc="A cathedral of ice around a single throne. NEX opens four "
            'eyes — smoke, shadow, blood and ice — and rises. "There '
            'is no escape."',
            exits={"out": "ancient_prison"},
            monsters=["nex"],
            members=True,
            kc_lock=("ancient", 40),
        ),
    }
)
ROOMS["gwd_entrance"]["exits"]["prison"] = "ancient_prison"
ROOMS["gwd_entrance"]["desc"] += (
    " A side-passage of black ice descends to "
    "an ANCIENT PRISON ('prison') — colder "
    "than the war above."
)
REGIONS.update({"ancient_prison": "Wilderness", "nex_lair": "Wilderness"})


# spiritual warriors here feed the 'ancient' kill count that opens Nex's door
@victory.around
def _count_ancient_kill(inner: Callable[..., Any], p: Player, m: Monster) -> None:
    inner(p, m)
    if m["name"] == "spiritual warrior" and p.location == "ancient_prison":
        kc = p.gwd_kc
        if kc is None:
            kc = p.gwd_kc = {}
        kc["ancient"] = kc.get("ancient", 0) + 1
        say(f"  Ancient kill count: {kc['ancient']}/40 (the frozen door listens).", "bcyan")

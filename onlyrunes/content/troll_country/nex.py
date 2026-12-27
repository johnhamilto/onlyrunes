"""Nex & the theatre of blood  (the pre-toa apex)."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.content.art.superbosses import fx
from onlyrunes.core.animation import animate
from onlyrunes.core.gear import AMMO
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    EFFECT_NOTES,
    MONSTER_ART,
    MONSTERS,
    REGIONS,
    ROOMS,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.formulas import accuracy, player_def_roll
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
    _eq = {"slot": _slot, "req": {"defence": 80}}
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
NEX_ART = r"""
        __/\  /\__
       /  o \/ o  \       N E X —
      |    /\/\    |       Angel of Death,
      |   ( <> )   |        Zaros's blade.
       \___\  /___/
      __/ | \/ | \__
     /   /|    |\   \
    ~   ' '    ' '   ~
"""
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
    atype = "magic" if phase in ("smoke", "shadow") else "ranged"
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = player_def_roll(p, atype)
    if random.random() < accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        if p.prayer_protects(atype):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print(
            "  "
            + paint(f"Nex strikes for {dmg}.", "bred")
            + "  "
            + paint("HP ", "white")
            + bar_meter(max(p.hp, 0), p.max_hp, 18)
        )
        if dmg > 0 and p.hp > 0:
            if phase == "blood":  # siphons your blood
                heal = min(max(1, dmg // 4), m["hp"] - m["cur"])
                m["cur"] += heal
                print("  " + paint(f"She drinks it in — Nex heals {heal}.", "bred"))
            elif phase == "shadow":  # shadow saps your stats
                sd = p.stat_drain
                p.stat_drain = sd
                for s in ("attack", "strength", "defence"):
                    sd[s] = sd.get(s, 0) + 1
                print("  " + paint("Shadow drains your strength. (-1 combat stats)", "purple"))
            elif phase == "ice" and not p.frozen and random.random() < 0.4:
                p.frozen = True
                print("  " + paint("A prison of ice locks around you — FROZEN!", "bcyan"))
    else:
        print("  " + paint("You throw yourself clear of the blow.", "grey"))
    return end_monster_turn(p)


def _nex_intro(name: str) -> list[str]:
    return fx(
        (NEX_ART, "grey", "dim"),
        (NEX_ART, "bwhite"),
        (NEX_ART, "purple", "bold"),
        (NEX_ART, "bred", "bold"),
    )


def _nex_death(name: str) -> Any:
    return fx((NEX_ART, "bred"), (NEX_ART, "bcyan", "dim"), (NEX_ART, "grey", "dim"))


add_mob(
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
    members=True,
)
MONSTERS["nex"]["boss"] = True
MONSTERS["nex"]["rank"] = "boss"
BOSSES.add("nex")
BOSS_TURN["nex"] = _nex_take_turn
BOSS_INTRO["nex"] = _nex_intro
BOSS_DEATH["nex"] = _nex_death
MONSTER_ART["nex"] = NEX_ART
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
def _nex_tob_victory(inner: Callable[..., Any], p: Player, m: Monster) -> None:
    inner(p, m)
    if m["name"] == "spiritual warrior" and p.location == "ancient_prison":
        kc = p.gwd_kc
        if kc is None:
            kc = p.gwd_kc = {}
        kc["ancient"] = kc.get("ancient", 0) + 1
        say(f"  Ancient kill count: {kc['ancient']}/40 (the frozen door listens).", "bcyan")


# --- the scythe & vampyric arsenal -------------------------------------------------
add_item(
    "scythe of vitur",
    15_000_000,
    members=True,
    equip={
        "slot": "weapon",
        "astab": 30,
        "aslash": 110,
        "acrush": 70,
        "str": 105,
        "two_handed": True,
        "req": {"attack": 80, "strength": 80},
    },
)
EFFECT_NOTES["scythe of vitur"] = (
    "a vampyre matriarch's scythe — it reaps in a wide arc, the deadliest slash ever forged"
)
add_item(
    "justiciar faceguard",
    5_000_000,
    members=True,
    equip={
        "slot": "head",
        "dstab": 65,
        "dslash": 68,
        "dcrush": 71,
        "dmagic": 5,
        "drange": 70,
        "req": {"defence": 75},
    },
)
EFFECT_NOTES["justiciar faceguard"] = (
    "saradomin justiciar plate, recovered from the Theatre — a wall of defence"
)
add_item(
    "avernic defender",
    4_000_000,
    members=True,
    equip={
        "slot": "shield",
        "astab": 30,
        "aslash": 30,
        "acrush": 30,
        "str": 8,
        "dstab": 65,
        "dslash": 68,
        "dcrush": 71,
        "req": {"defence": 70},
    },
)
EFFECT_NOTES["avernic defender"] = (
    "the finest defender in Gielinor — offhand offence and defence both"
)

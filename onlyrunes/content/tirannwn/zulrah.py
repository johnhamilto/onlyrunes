"""Zulrah."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.core.animation import tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
    Monster,
    add_mob,
)
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.formulas import accuracy, player_def_roll
from onlyrunes.systems.combat.status import end_monster_turn
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- the serpent ----------------------------------------------------------------
ZULRAH_ART = r"""
              ______
           .-'      '-.
          /   .-""-.   \
         |   /  @@  \   |
          \  \ vvvv /  /
        ~~~\  '----' /~~~
      ~~~~  '-.____.-'  ~~~~
"""
_ZULRAH_FORMS = {
    "green": {
        "atype": "ranged",
        "weak": "magic",
        "dbonus": {"stab": 120, "slash": 120, "crush": 120, "magic": 10, "ranged": 120},
        "cry": "ZULRAH surfaces GREEN — scales rattle and venom "
        "spines fan wide! (magic bites deepest now)",
    },
    "red": {
        "atype": "crush",
        "weak": "slash",
        "dbonus": {"stab": 10, "slash": 10, "crush": 10, "magic": 120, "ranged": 120},
        "cry": "ZULRAH surfaces CRIMSON — it rears to strike with "
        "its whole body! (steel bites deepest now)",
    },
    "blue": {
        "atype": "magic",
        "weak": "ranged",
        "dbonus": {"stab": 120, "slash": 120, "crush": 120, "magic": 120, "ranged": 10},
        "cry": "ZULRAH surfaces BLUE — sea-magic crackles along "
        "its hood! (arrows bite deepest now)",
    },
}
_ZULRAH_ORDER = ["green", "red", "blue"]


def _zulrah_poison(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and not p.poison and random.random() < 0.4:
        p.poison = 3
        print("  " + paint("Zulrah's venom takes hold — POISONED!", "green"))


def _zulrah_take_turn(p: Player, m: Monster) -> Any:
    turn = m.get("zul_turn", 0)
    m["zul_turn"] = turn + 1
    if turn % 3 == 0:  # a new form every three turns
        form = _ZULRAH_ORDER[(turn // 3) % 3]
        f = _ZULRAH_FORMS[form]
        m["zul_form"] = form
        m["shows"] = _ZULRAH_FORMS[form]["atype"]
        m["dbonus"] = dict(f["dbonus"])
        m["weakness"] = f["weak"]
        say(f["cry"], {"green": "bgreen", "red": "bred", "blue": "bblue"}[form], "bold")
    f = _ZULRAH_FORMS[m.get("zul_form", "green")]
    atype = f["atype"]
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = player_def_roll(p, atype)
    if random.random() < accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        prot = "magic" if atype == "magic" else ("ranged" if atype == "ranged" else "melee")
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print(
            "  "
            + paint(f"Zulrah strikes for {dmg}.", "bred")
            + "  "
            + paint("HP ", "white")
            + bar_meter(max(p.hp, 0), p.max_hp, 18)
        )
        if dmg > 0 and p.hp > 0:
            _zulrah_poison(p, m, dmg)
    else:
        print("  " + paint("You slip aside from the strike.", "grey"))
    return end_monster_turn(p)


def _zulrah_intro(name: str) -> list[str]:
    return [tint(ZULRAH_ART, "grey"), tint(ZULRAH_ART, "bgreen", "bold")]


def _zulrah_death(name: str) -> list[str]:
    return [tint(ZULRAH_ART, "bgreen"), tint(ZULRAH_ART, "grey", "dim")]


add_mob(
    "zulrah",
    {
        "abonus": 50,
        "atktype": ["ranged", "magic"],
        "att": 190,
        "cb": 725,
        "dstab": 120,
        "dslash": 120,
        "dcrush": 120,
        "dmagic": 10,
        "drange": 120,
        "def": 100,
        "hp": 300,
        "maxhit": 21,
        "str": 190,
        "weak": "magic",
    },
    [
        ("tanzanite fang", 1, 1, 0.03),
        ("magic fang", 1, 1, 0.03),
        ("serpentine visage", 1, 1, 0.03),
        ("coins", 8000, 25000, 1.0),
        ("raw shark", 4, 10, 0.8),
        ("grimy ranarr", 3, 8, 0.5),
        ("antipoison", 2, 4, 0.6),
    ],
    members=True,
)
MONSTERS["zulrah"]["boss"] = True
MONSTERS["zulrah"]["rank"] = "boss"
BOSSES.add("zulrah")
BOSS_TURN["zulrah"] = _zulrah_take_turn
BOSS_INTRO["zulrah"] = _zulrah_intro
BOSS_DEATH["zulrah"] = _zulrah_death
MONSTER_ART["zulrah"] = ZULRAH_ART
# --- zul-andra --------------------------------------------------------------------
ROOMS.update(
    {
        "zul_andra": dict(
            name="Zul-Andra",
            desc="A stilt-village where the jungle river meets the sea. "
            "Snake-priests chant over a sacrificial pool that breathes "
            "green mist — ZULRAH waits below ('pool').",
            exits={"river": "shilo_village", "pool": "zulrah_shrine"},
            members=True,
        ),
        "zulrah_shrine": dict(
            name="Zulrah's Shrine",
            desc="A drowned altar ringed by offerings. The water heaves — "
            "and the serpent god rises, form flowing into form.",
            exits={"out": "zul_andra"},
            monsters=["zulrah"],
            members=True,
        ),
    }
)
ROOMS["shilo_village"]["exits"]["river"] = "zul_andra"
ROOMS["shilo_village"]["desc"] += (
    " A reed boat waits on the river, poled by a silent snake-priest ('river')."
)
REGIONS.update({"zul_andra": "Karamja", "zulrah_shrine": "Karamja"})
TRAVEL_HUBS["zul-andra"] = "zul_andra"
TRAVEL_NAMES.append("Zul-Andra")

"""Zulrah, who changes form every three turns, and Zul-Andra."""

from __future__ import annotations

from typing import Any

from onlyrunes.content.art.zulrah import ZULRAH_ART
from onlyrunes.content.bosses.common import add_boss, frames, poisons, strike
from onlyrunes.core.player import Player
from onlyrunes.core.tables import REGIONS, ROOMS, TRAVEL_HUBS, Monster
from onlyrunes.core.term import say
from onlyrunes.systems.combat.status import end_monster_turn
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- the serpent ----------------------------------------------------------------
_ZULRAH_FORMS: dict[str, dict[str, Any]] = {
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


_zulrah_poison = poisons(0.4, 3, "Zulrah's venom takes hold — POISONED!")


def _zulrah_take_turn(p: Player, m: Monster) -> str | None:
    turn = m.get("zul_turn", 0)
    m["zul_turn"] = turn + 1
    if turn % 3 == 0:  # a new form every three turns
        form = _ZULRAH_ORDER[(turn // 3) % 3]
        f = _ZULRAH_FORMS[form]
        m["zul_form"] = form
        m["shows"] = f["atype"]
        m["dbonus"] = dict(f["dbonus"])
        m["weakness"] = f["weak"]
        say(f["cry"], {"green": "bgreen", "red": "bred", "blue": "bblue"}[form], "bold")
    kind = _ZULRAH_FORMS[m.get("zul_form", "green")]["atype"]
    dmg = strike(p, m, kind, "Zulrah strikes", "You slip aside from the strike.")
    if dmg > 0 and p.hp > 0:
        _zulrah_poison(p, m, dmg)
    return end_monster_turn(p)


add_boss(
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
    _zulrah_take_turn,
    intro=frames((ZULRAH_ART, "grey"), (ZULRAH_ART, "bgreen", "bold")),
    death=frames((ZULRAH_ART, "bgreen"), (ZULRAH_ART, "grey", "dim")),
    art=ZULRAH_ART,
)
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

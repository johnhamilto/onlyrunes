"""What the Theatre of Blood gives: seven rare rewards and its common loot."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, add_item
from onlyrunes.core.term import say
from onlyrunes.systems.combat.attacks import prayer_style, soften
from onlyrunes.systems.records.recipes import recipe_source
from onlyrunes.systems.skills.crafting import cmd_craft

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
add_item("avernic defender hilt", 1_500_000, members=True)
EFFECT_NOTES["avernic defender hilt"] = (
    "turns a dragon defender into an avernic defender ('craft avernic defender')"
)
add_item(
    "ghrazi rapier",
    3_000_000,
    members=True,
    equip={"slot": "weapon", "astab": 100, "aslash": 55, "str": 93, "req": {"attack": 80}},
)
EFFECT_NOTES["ghrazi rapier"] = "the best one-handed weapon for stabbing"
add_item(
    "sanguinesti staff",
    3_000_000,
    members=True,
    equip={
        "slot": "weapon",
        "amagic": 25,
        "dstab": 2,
        "dslash": 3,
        "dcrush": 1,
        "dmagic": 15,
        "powered": 27,
        "leech": 0.2,
        "rune_fed": {"blood rune": 2},
        "req": {"magic": 82},
    },
)
EFFECT_NOTES["sanguinesti staff"] = (
    "casts its own magic for 2 blood runes, up to a third of your Magic level. One hit in five "
    "does 8 more, and heals you for half of the damage"
)
_ARMOUR = ("dstab", "dslash", "dcrush", "dmagic", "drange", "prayer")
for _name, _slot, _stats in (
    ("justiciar chestguard", "body", (132, 130, 117, -16, 142, 4)),
    ("justiciar legguards", "legs", (95, 92, 93, -14, 102, 4)),
):
    add_item(
        _name,
        3_000_000,
        members=True,
        equip={"slot": _slot, **dict(zip(_ARMOUR, _stats, strict=True)), "req": {"defence": 75}},
    )
JUSTICIAR = ("justiciar faceguard", "justiciar chestguard", "justiciar legguards")
for _name in JUSTICIAR:
    EFFECT_NOTES[_name] = (
        "with all three pieces, every hit you take is smaller by a thirtieth of your defence "
        "bonus against it, in percent: 300 takes off 10%"
    )

#: weight of each unique in the chest, out of 19, as in Old School RuneScape
TOB_UNIQUES = {
    "avernic defender hilt": 8,
    "ghrazi rapier": 2,
    "sanguinesti staff": 2,
    "justiciar faceguard": 2,
    "justiciar chestguard": 2,
    "justiciar legguards": 2,
    "scythe of vitur": 1,
}
TOB_COMMON = (
    ("blood rune", 90, 180),
    ("death rune", 120, 240),
    ("wine of zamorak", 10, 20),
    ("grimy toadflax", 8, 16),
    ("grimy torstol", 4, 8),
    ("runite ore", 6, 12),
    ("magic seed", 1, 3),
    ("grimy dwarf weed", 6, 12),
    ("uncut diamond", 10, 20),
    ("coins", 60000, 140000),
)


@soften.around
def _justiciar(inner: Callable[..., int], p: Player, style: str, dmg: int) -> int:
    dmg = inner(p, style, dmg)
    if dmg <= 0 or not set(JUSTICIAR) <= set(p.equipment.values()):
        return dmg
    kind = style if style in ("stab", "slash", "crush") else prayer_style(style)
    bonus = p.equip_bonus({"melee": "dslash", "ranged": "drange"}.get(kind, f"d{kind}"))
    return dmg - max(1, round(dmg * bonus / 3000)) if bonus > 0 else dmg


@cmd_craft.around
def _craft_defender(inner: Callable[..., bool | None], p: Player, arg: str) -> bool | None:
    if "avernic" not in arg.lower():
        return inner(p, arg)
    if not (p.has("avernic defender hilt") and p.has("dragon defender")):
        say("The avernic defender takes its hilt and a dragon defender, both in your pack.")
        return None
    p.take("avernic defender hilt")
    p.take("dragon defender")
    p.add("avernic defender")
    say("You fit the hilt to the dragon defender. AVERNIC DEFENDER.", "bgreen", "bold")
    return True


@recipe_source
def _defender_recipe() -> Iterator[Any]:
    needs = {"avernic defender hilt": 1, "dragon defender": 1}
    yield ("craft avernic defender", "avernic defender", 1, needs, "", "")

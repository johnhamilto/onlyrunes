"""Shops and drops for items that had no other way to be found."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.tables import ITEMS, MONSTERS, ROOMS, SHOPS
from onlyrunes.systems.skills.jewellery import ENCHANT


# The Grand Exchange sells you only what you have had before, so nothing may come
# from there alone.
def _stock(shop: str, *items: Any, room: str | None = None, note: str = "") -> None:
    if room:
        ROOMS[room]["shop"] = shop
        ROOMS[room]["desc"] += note
    SHOPS.setdefault(shop, {}).update({i: ITEMS[i]["value"] for i in items})


_stock(
    "staves and clothes",
    "staff of air",
    "staff of water",
    "staff of earth",
    "staff of fire",
    "wizard hat",
    "wizard robe",
    "blue cape",
    "black cape",
    "red cape",
    "green cape",
    "yellow cape",
    "purple cape",
    room="varrock_square",
    note=" A shop sells staves and clothes ('shop').",
)
_stock(
    "black armour",
    "black sword",
    "black scimitar",
    "black med helm",
    "black full helm",
    "black chainbody",
    "black platelegs",
    "black platebody",
    room="falador_square",
    note=" An armourer sells black steel ('shop').",
)
_stock(
    "champions",
    "rune med helm",
    "rune chainbody",
    "rune crossbow",
    "coif",
    "hardleather gloves",
    "team cape",
    "cape of legends",
    room="champions_guild",
    note=" The guild shop is open to members of the guild ('shop').",
)
_stock("monastery", "holy symbol", room="monastery", note=" A monk sells holy symbols ('shop').")
_stock("burthorpe", "climbing boots", room="burthorpe", note=" A climber sells boots ('shop').")
_stock(
    "chainmail", "mithril med helm", "mithril chainbody", "adamant med helm", "adamant chainbody"
)
_stock("general", "garlic", "chef's hat")
_stock("neitiznot", "berserker helm")
_stock("tai_bwo", "snakeskin body")
_stock("magic_guild", "mystic robe top", "mystic robe bottom", "mystic gloves", "mystic boots")


def _new_drops() -> None:
    for foe, item, chance in (
        ("giant rat", "raw rat meat", 1.0),
        ("imp", "amulet of accuracy", 0.05),
        ("fire giant", "dragon longsword", 0.01),
        ("mithril dragon", "dragon boots", 0.03),
        ("adamant dragon", "amulet of glory", 0.04),
        ("rune dragon", "dragon kiteshield", 0.01),
    ):
        MONSTERS[foe]["drops"].append((item, 1, 1, chance))


_new_drops()
# gem amulets take the same enchantments as the rings, as in Old School
for _gem, _made in (
    ("sapphire", "amulet of magic"),
    ("emerald", "amulet of defence"),
    ("ruby", "amulet of strength"),
    ("diamond", "amulet of power"),
):
    ENCHANT[f"{_gem} amulet"] = (_made, *ENCHANT[f"{_gem} ring"][1:])

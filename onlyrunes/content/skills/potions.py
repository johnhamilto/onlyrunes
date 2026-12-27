"""Herbs and potions of higher levels, and where their ingredients come from."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, HERBS, MONSTERS, POTIONS, ROOMS, add_item
from onlyrunes.systems.character.consumables import BREW_HEAL
from onlyrunes.systems.skills.potions import HIGH_POTIONS

# Levels, ingredients and XP are Old School's, except the overload. Nothing
# here can be bought before you have had one: seeds are in 81_farming.py, and every
# second ingredient is picked, dropped or found in a nest.
for _h, (_leaf, _lvl, _xp, _v) in {
    "grimy toadflax": ("toadflax", 30, 8, 60),
    "grimy avantoe": ("avantoe", 48, 10, 90),
    "grimy snapdragon": ("snapdragon", 59, 12, 250),
    "grimy lantadyme": ("lantadyme", 67, 13, 200),
    "grimy dwarf weed": ("dwarf weed", 70, 14, 220),
    "grimy torstol": ("torstol", 75, 15, 400),
}.items():
    HERBS[_h] = (_leaf, _lvl, _xp)
    add_item(_h, _v, members=True, no_ge=True)
    add_item(_leaf, _v, members=True, no_ge=True)
for _i, _v in (
    ("red spiders' eggs", 40),
    ("mort myre fungus", 60),
    ("dragon scale dust", 150),
    ("wine of zamorak", 200),
    ("potato cactus", 120),
):
    add_item(_i, _v, members=True, no_ge=True)
for _rm, _i in (
    ("varrock_sewers", "red spiders' eggs"),
    ("mort_myre", "mort myre fungus"),
    ("chaos_temple", "wine of zamorak"),
    ("kalphite_hive", "potato cactus"),
):
    ROOMS[_rm]["pick"] = ROOMS[_rm].get("pick", []) + [_i]
    ROOMS[_rm]["desc"] += f" You could pick some {_i} here."
for _mob, _i, _chance in (
    ("deadly red spider", "red spiders' eggs", 0.5),
    ("aberrant spectre", "grimy avantoe", 0.12),
    ("gargoyle", "grimy lantadyme", 0.08),
    ("abyssal demon", "grimy snapdragon", 0.08),
):
    MONSTERS[_mob]["drops"].append((_i, 1, 2, _chance))
for _n, (_lvl, _gained, _v, _eff, _mats, _note) in HIGH_POTIONS.items():
    POTIONS[_n] = {"lvl": _lvl, "xp": _gained, "value": _v, "effect": _eff}
    if isinstance(_mats, dict):
        POTIONS[_n]["needs"] = _mats
    else:
        POTIONS[_n]["herb"], POTIONS[_n]["second"] = _mats
    add_item(
        _n,
        _v,
        members=True,
        no_ge=True,
        potion=True,
        **({"heal": BREW_HEAL} if _n == "saradomin brew" else {}),
    )
    EFFECT_NOTES[_n] = _note
POTIONS["overload"]["makes"] = 4

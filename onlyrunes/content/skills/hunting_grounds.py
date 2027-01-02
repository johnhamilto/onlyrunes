"""More hunting: antelopes, falcons, black chinchompas, the Mushroom Forest, and what the
catch is good for."""

from __future__ import annotations

from onlyrunes.core.tables import (
    COOK_XP,
    EFFECT_NOTES,
    ITEMS,
    NPC_NAMES,
    QUEST_TALK,
    RAW_TO_COOKED,
    REGIONS,
    ROOMS,
    SHOPS,
    add_item,
)
from onlyrunes.core.term import say
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES
from onlyrunes.systems.skills.falconry import GLOVE

SHOPS["hunter"]["hunters' crossbow"] = 1300
ROOMS.update(
    {
        "avium_savannah": dict(
            name="Avium Savannah",
            desc="Yellow grass to the horizon. Antelopes graze by old pits, sunlight and "
            "moonlight, and lift their heads as you come. ('settrap <antelope>' covers a pit "
            "with logs, then 'check' later)",
            exits={"back": "feldip_hills"},
            members=True,
        ),
        "wilderness_hunting": dict(
            name="Wilderness Hunting Grounds",
            desc="A burnt hillside with more holes than grass. Black chinchompas watch you from "
            "them, and something else might too. ('settrap black chinchompa')",
            exits={"out": "wilderness_wastes"},
            members=True,
        ),
        "piscatoris_falconry": dict(
            name="Piscatoris Falconry",
            desc="Short grass, dead trees, and a row of perches. MATTHIAS the falconer feeds a "
            "gyr falcon from his glove, and the kebbits keep low. ('falcon')",
            exits={"south": "tree_gnome_stronghold"},
            shop="falconer",
            npc="matthias",
            members=True,
        ),
        "mushroom_forest": dict(
            name="Mushroom Forest",
            desc="Mushrooms as tall as houses, and a wet green dark between them. Something has "
            "been digging here, and left tracks. ('track')",
            exits={"out": "fossil_island"},
            members=True,
        ),
    }
)
for _room, _way, _to, _text in (
    (
        "feldip_hills",
        "savannah",
        "avium_savannah",
        " A path leads on to the Avium Savannah ('savannah').",
    ),
    (
        "wilderness_wastes",
        "holes",
        "wilderness_hunting",
        " A hillside to the north is full of holes ('holes').",
    ),
    (
        "tree_gnome_stronghold",
        "north",
        "piscatoris_falconry",
        " North lies Piscatoris, where falcons fly.",
    ),
    (
        "fossil_island",
        "forest",
        "mushroom_forest",
        " Four posts stand ready for bird houses ('birdhouse'), and the Mushroom Forest "
        "rises inland ('forest').",
    ),
):
    ROOMS[_room]["exits"][_way] = _to
    ROOMS[_room]["desc"] += _text
REGIONS.update(
    avium_savannah="Kandarin",
    piscatoris_falconry="Kandarin",
    mushroom_forest="Morytania",
    wilderness_hunting=REGIONS["wilderness_wastes"],
)
ROOMS["ardougne"]["exits"]["south"] = "feldip_hills"
ROOMS["ardougne"]["desc"] += " Hunting grounds stretch to the south."
REGIONS["feldip_hills"] = "Kandarin"

# --- falconry ------------------------------------------------------------------------
add_item(GLOVE, 500, members=True)
EFFECT_NOTES[GLOVE] = "Matthias lends you a falcon while you carry it ('falcon')"
SHOPS["falconer"] = {GLOVE: 500}
NPC_NAMES["matthias"] = "Matthias"
QUEST_TALK["matthias"] = lambda _p: say(
    'Matthias: "Glove first, then the bird. Spotted kebbits are slow, dark ones are clever, and '
    "dashing ones are both of neither.\" ('shop' sells the glove, 'falcon' sends the bird)"
)
for _fur, _value in (("spotted", 90), ("dark", 180), ("dashing", 300)):
    add_item(f"{_fur} kebbit fur", _value, members=True)
# name: (fur, how many, Crafting level, XP, slot, Hunter level to wear, what it does)
for _name, _fur, _lvl, _xp, _slot, _req, _does in (
    ("spotted cape", "spotted", 43, 60, "cape", 40, "traps and falcons catch 5% more often"),
    ("gloves of silence", "dark", 64, 90, "gloves", 54, "pickpockets succeed 5% more often"),
    ("spottier cape", "dashing", 69, 120, "cape", 66, "traps and falcons catch 10% more often"),
):
    add_item(_name, 800, members=True, equip={"slot": _slot, "req": {"hunter": _req}})
    CRAFT_RECIPES[_name] = (f"{_fur} kebbit fur", 2, _lvl, _xp)
    EFFECT_NOTES[_name] = _does

# --- antelopes -------------------------------------------------------------------------
# meat: (value, heals, Cooking level, XP)
for _which, _value, _heal, _lvl, _xp in (
    ("sunlight", 900, 21, 68, 175),
    ("moonlight", 1300, 26, 92, 220),
):
    add_item(f"raw {_which} antelope", _value, members=True)
    add_item(f"cooked {_which} antelope", _value + 100, members=True, heal=_heal)
    add_item(f"burnt {_which} antelope", 1, members=True)
    RAW_TO_COOKED[f"raw {_which} antelope"] = (
        f"cooked {_which} antelope",
        f"burnt {_which} antelope",
        _lvl,
    )
    COOK_XP[f"raw {_which} antelope"] = _xp
    add_item(f"{_which} antelope antler", 1100, members=True)
    add_item(f"{_which} antelope fur", 170, members=True)

# --- hunters' crossbows -----------------------------------------------------------------
# In Old School they shoot faster than other crossbows: three ticks against five. Every
# weapon here has one attack a turn, so their bolts hit harder by as much: Ranged
# strength 28, 55 and 60 there, and (strength + 64) * 5/3 - 64 here.
add_item(
    "hunters' crossbow",
    1300,
    members=True,
    equip={"slot": "weapon", "arange": 55, "fires": "kebbit", "req": {"ranged": 50}},
)
add_item(
    "hunters' sunlight crossbow",
    12000,
    members=True,
    equip={
        "slot": "weapon",
        "arange": 79,
        "fires": "antler",
        "two_handed": True,
        "req": {"ranged": 66, "hunter": 50},
    },
)
EFFECT_NOTES["hunters' crossbow"] = "fires only kebbit bolts"
EFFECT_NOTES["hunters' sunlight crossbow"] = "fires only bolts of antelope antler"
for _bolts, _value, _rstr, _req in (
    ("kebbit bolts", 20, 89, 50),
    ("sunlight antler bolts", 90, 134, 66),
    ("moonlight antler bolts", 110, 143, 66),
):
    add_item(
        _bolts, _value, members=True, equip={"slot": "ammo", "rstr": _rstr, "req": {"ranged": _req}}
    )

# --- chinchompas, thrown ------------------------------------------------------------------
# The same sum for speed: Ranged strength 0, 15 and 30 in Old School.
add_item("black chinchompa", 2400, members=True)
for _chin, _arange, _rstr, _req, _share in (
    ("chinchompa", 45, 43, 45, 0.5),
    ("red chinchompa", 70, 68, 55, 0.75),
    ("black chinchompa", 80, 93, 65, 1.0),
):
    ITEMS[_chin]["equip"] = {
        "slot": "weapon",
        "arange": _arange,
        "rstr": _rstr,
        "thrown": _share,
        "req": {"ranged": _req},
    }
    ITEMS[_chin]["members"] = True
    EFFECT_NOTES[_chin] = (
        f"thrown, one an attack. {_share:.0%} of each hit also hurts the next monster of its "
        "kind, and so does any damage left over from a kill. Not against bosses"
    )

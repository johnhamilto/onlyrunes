"""The Wintertodt Camp, the prison behind the Doors of Dinh, and what the crates can hold."""

from __future__ import annotations

from onlyrunes.core.tables import (
    EFFECT_NOTES,
    ITEMS,
    NPC_NAMES,
    PETS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
    add_item,
)
from onlyrunes.core.term import say
from onlyrunes.systems.skills.firemaking import PYROMANCER
from onlyrunes.systems.world.maps import TRAVEL_NAMES

ROOMS.update(
    {
        "wintertodt_camp": dict(
            name="Wintertodt Camp",
            desc="A ring of tents on blue ice, so far north that the sun only looks over the edge. "
            "IGNISIA of the pyromancers counts crates by a fire. North stand the Doors of Dinh, "
            "and the storm they keep in.",
            exits={"north": "wintertodt_prison", "boat": "port_sarim"},
            npc="ignisia",
            shop="wintertodt",
            bank=True,
            fire=True,
            members=True,
        ),
        "wintertodt_prison": dict(
            name="Behind the Doors of Dinh",
            desc="A round hall without a roof. Four braziers, three pyromancers, and roots thick as "
            "trees in the walls. In the middle the snow goes round and round something: the "
            "WINTERTODT ('wintertodt').",
            exits={"south": "wintertodt_camp"},
            members=True,
        ),
    }
)
ROOMS["port_sarim"]["exits"]["camp"] = "wintertodt_camp"
ROOMS["port_sarim"]["desc"] += (
    " A whaler with ice in her ropes sails to the Wintertodt Camp ('camp')."
)
REGIONS.update(wintertodt_camp="Northern Tundras", wintertodt_prison="Northern Tundras")
TRAVEL_HUBS["wintertodt"] = TRAVEL_HUBS["wintertodt camp"] = "wintertodt_camp"
TRAVEL_NAMES.append("Wintertodt Camp")
SHOPS["wintertodt"] = {
    "tinderbox": 1,
    "hammer": 1,
    "knife": 6,
    "steel axe": 200,
    "bread": 12,
    "cooked salmon": 60,
}
NPC_NAMES["ignisia"] = "Ignisia"
QUEST_TALK["ignisia"] = lambda _p: say(
    'Ignisia: "You cannot cut it, shoot it or curse it. You can be warmer than it. Bring an axe, a '
    "knife, a hammer and a tinderbox, and bring food: the cold bites at every move. Chop, cut, "
    "feed the fire. And when it shows you something, answer THAT first. Five hundred points, and "
    "you share the crates.\" ('north', then 'wintertodt')"
)

_ROBES = {"hood": (4, 4, 6), "garb": (8, 8, 15), "robe": (6, 6, 12), "boots": (1, 1, 3)}
for _piece, _slot in PYROMANCER.items():
    _low, _mid, _magic = _ROBES[_piece]
    add_item(
        f"pyromancer {_piece}",
        20000,
        members=True,
        no_ge=True,
        equip={
            "slot": _slot,
            "amagic": _mid,
            "dstab": _low,
            "dslash": _low,
            "dcrush": _low,
            "dmagic": _magic,
            "req": {"firemaking": 50},
        },
    )
    EFFECT_NOTES[f"pyromancer {_piece}"] = (
        "warm: the Wintertodt's cold bites 10% less for each warm piece, up to four. All four "
        "give 2.5% more Firemaking XP"
    )
add_item(
    "warm gloves",
    8000,
    members=True,
    no_ge=True,
    equip={"slot": "gloves", "dstab": 1, "dslash": 1, "dcrush": 1, "req": {"firemaking": 50}},
)
add_item(
    "bruma torch",
    8000,
    members=True,
    no_ge=True,
    tool="tinderbox",
    equip={"slot": "weapon", "acrush": 5, "str": 3, "req": {"firemaking": 50}},
)
add_item(
    "tome of fire",
    400000,
    members=True,
    provides="fire rune",
    equip={"slot": "shield", "amagic": 8, "dmagic": 8, "req": {"magic": 50}},
)
EFFECT_NOTES["warm gloves"] = "warm: the Wintertodt's cold bites 10% less"
EFFECT_NOTES["bruma torch"] = "lights fires without a tinderbox. Warm: the cold bites 10% less"
EFFECT_NOTES["tome of fire"] = "supplies fire runes without end, from the shield hand"
PETS["wintertodt"] = "phoenix"
add_item("phoenix", 1, members=True, no_ge=True)
EFFECT_NOTES["phoenix"] = "a pet from the Wintertodt's crates. 'pet phoenix' lets it follow you"
assert "dragon axe" in ITEMS

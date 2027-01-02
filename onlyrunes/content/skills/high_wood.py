"""The last levels of Woodcutting, Mining and Fletching: redwood, amethyst, the two strongest
arrows, and the dark beasts that carry a bow for them."""

from __future__ import annotations

from onlyrunes.core.gear import AMMO
from onlyrunes.core.tables import (
    EFFECT_NOTES,
    FIRE_LEVELS,
    MONSTER_ART,
    MONSTERS,
    REGIONS,
    ROCKS,
    ROOMS,
    TREES,
    add_item,
    add_mob,
)
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.skills.firemaking import BONFIRE_KILLS
from onlyrunes.systems.skills.fletching import FLETCH_AMMO
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS

# levels and XP are Old School's
add_item("redwood logs", 900, members=True, log_fm_xp=350)
TREES["redwood"] = ("redwood logs", 90, 380)
FIRE_LEVELS["redwood logs"] = 90
BONFIRE_KILLS["redwood logs"] = 75
ROOMS["mushroom_forest"]["trees"] = ["redwood"]
ROOMS["mushroom_forest"]["desc"] += " One redwood stands taller than all of them."

add_item("amethyst", 2900, members=True)
ROCKS["amethyst"] = ("amethyst", 92, 240)
ROOMS["mining_guild"]["rocks"].append("amethyst")
ROOMS["mining_guild"]["desc"] += " Amethyst crystals glint at the back."

add_item("dragon arrowtips", 700, members=True)
EFFECT_NOTES["dragon arrowtips"] = "fifteen make fifteen dragon arrows at your fletching bench"
for _arrow, _value, _rstr, _level in (
    ("amethyst arrow", 190, 55, 50),
    ("dragon arrow", 700, 60, 60),
):
    add_item(
        _arrow,
        _value,
        members=True,
        equip={"slot": "ammo", "rstr": _rstr, "req": {"ranged": _level}},
    )
    AMMO[_arrow] = ("arrow", _level)
# As for the others, the XP includes the shafts and headless arrows: 20 for fifteen.
FLETCH_AMMO["amethyst arrow"] = (82, "amethyst", 15, 222.5)
FLETCH_AMMO["dragon arrow"] = (90, "dragon arrowtips", 15, 245)

# --- dark beasts ------------------------------------------------------------------------
# In Old School the dark bow shoots two arrows every eight ticks, where others shoot one in
# five or so. With one attack a turn here, each does 1.25 times as much.
add_item(
    "dark bow",
    900_000,
    members=True,
    equip={"slot": "weapon", "arange": 95, "rstr": 30, "two_handed": True, "req": {"ranged": 60}},
)
SPECIAL_ATTACKS["dark bow"] = {
    "name": "Descent of Dragons",
    "cost": 55,
    "hits": 2,
    "acc": 1.0,
    "dmg": 1.2,
    "desc": "two arrows at once, each up to 20% harder",
}
DARK_BEAST_ART = r"""
   \\                    //
    \\__   .------.   __//
     '--\_/  _  _  \_/--'
        |   o    o   |
     .-'|     __     |'-.
   .'   \   /vvvv\   /   '.
  /  /|  '-.\^^^^/.-'  |\  \
 |  / |     '--'      | \  |
 | |  |  |        |   |  | |
 (_|  |__|        |___|  |_)
"""
add_mob(
    "dark beast",
    {
        "abonus": 0,
        "atktype": ["crush", "magic"],
        "att": 140,
        "cb": 182,
        "dstab": 30,
        "dslash": 40,
        "dcrush": 100,
        "dmagic": 90,
        "drange": 100,
        "def": 120,
        "hp": 220,
        "maxhit": 17,
        "str": 160,
        "weak": "stab",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("coins", 300, 1800, 0.7),
        ("death rune", 10, 30, 0.25),
        ("blood rune", 5, 15, 0.15),
        ("dragon arrowtips", 15, 30, 0.10),
        ("grimy kwuarm", 1, 2, 0.08),
        ("dark bow", 1, 1, 0.01),
    ],
    members=True,
    rank="elite",
)
MONSTERS["dark beast"]["slayer_req"] = 90
MONSTER_ART["dark beast"] = DARK_BEAST_ART
DURADEL_TARGETS.append("dark beast")
for _dragon, _low, _high, _chance in (
    ("adamant dragon", 15, 30, 0.2),
    ("rune dragon", 15, 45, 0.3),
):
    MONSTERS[_dragon]["drops"].append(("dragon arrowtips", _low, _high, _chance))
ROOMS["mourner_tunnels"] = dict(
    name="Mourner Tunnels",
    desc="Tunnels cut by people who did not want to be asked about it. It is darker than it "
    "should be, and the dark has horns.",
    exits={"out": "ardougne"},
    monsters=["dark beast"],
    members=True,
)
ROOMS["ardougne"]["exits"]["tunnels"] = "mourner_tunnels"
ROOMS["ardougne"]["desc"] += " A cellar door in the west leads to the Mourner Tunnels ('tunnels')."
REGIONS["mourner_tunnels"] = "Kandarin"

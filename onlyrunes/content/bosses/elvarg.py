"""Elvarg and the green dragons of Crandor, their hides and bones, and the island itself."""

from __future__ import annotations

from onlyrunes.content.art.elvarg import ELVARG_ART
from onlyrunes.content.bosses.common import add_boss, frames
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS, add_item, add_mob
from onlyrunes.systems.combat.attacks import Attack, moveset
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, TAN_HIDES
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# New loot loop: green dragons & Elvarg drop dragon bones (bury -> big prayer
# xp) and green dragonhide (tan -> craft the green d'hide armour that already
# exists in the gear tables).
add_item("dragon bones", 90, bury=("prayer", 72))
add_item("green dragonhide", 1500)
add_item("green dragon leather", 1700)
TAN_HIDES["green dragonhide"] = ("green dragon leather", 20)
CRAFT_RECIPES.update(
    {
        "green d'hide vambraces": ("green dragon leather", 1, 57, 62),
        "green d'hide chaps": ("green dragon leather", 2, 60, 124),
        "green d'hide body": ("green dragon leather", 3, 63, 186),
    }
)
# --- Elvarg the dragon: art + a dragonfire moveset -------------------------
_bite = frames((ELVARG_ART, "bgreen", "bold"), (ELVARG_ART, "bred", "bold"))
ELVARG_ATTACKS = [
    Attack(
        label="a searing blast of dragonfire",
        verb="breathes",
        color=("orange", "bold"),
        frames=frames(
            (ELVARG_ART, "orange", "bold"),
            (ELVARG_ART, "byellow", "bold"),
            (ELVARG_ART, "bred", "bold"),
        ),
        mult=1.5,
        weight=3,
        style="magic",
        dragonfire=True,
    ),
    Attack(
        label="her great fangs",
        verb="snaps with",
        color=("bgreen", "bold"),
        frames=_bite,
        mult=1.0,
        weight=3,
        style="stab",
    ),
    Attack(
        label="a lashing tail swipe",
        verb="strikes with",
        color=("green", "bold"),
        frames=_bite,
        mult=1.1,
        weight=2,
        style="crush",
    ),
]
# --- Dragons (green dragon is farmable; Elvarg is the boss) ----------------
add_mob(
    "green dragon",
    {
        "abonus": 0,
        "atktype": ["slash", "dragonfire"],
        "att": 68,
        "cb": 79,
        "dstab": 20,
        "dslash": 20,
        "dcrush": 20,
        "dmagic": -20,
        "drange": 10,
        "def": 68,
        "hp": 75,
        "maxhit": 8,
        "str": 68,
        "weak": "ranged",
    },
    [("dragon bones", 1, 1, 1.0), ("green dragonhide", 1, 1, 1.0), ("coins", 30, 120, 0.8)],
    rank="hard",
)
add_boss(
    "elvarg",
    {
        "abonus": 0,
        "atktype": ["slash", "dragonfire"],
        "att": 120,
        "cb": 83,
        "dstab": 10,
        "dslash": 45,
        "dcrush": 45,
        "dmagic": 25,
        "drange": 30,
        "def": 75,
        "hp": 120,
        "maxhit": 10,
        "str": 120,
        "weak": "stab",
    },
    [
        ("dragon bones", 1, 1, 1.0),
        ("green dragonhide", 2, 3, 1.0),
        ("coins", 1000, 3000, 1.0),
        ("dragon med helm", 1, 1, 0.04),
    ],
    moveset(ELVARG_ATTACKS),
    intro=frames(
        (ELVARG_ART, "green"),
        (ELVARG_ART, "bgreen", "bold"),
        (ELVARG_ART, "orange", "bold"),
        (ELVARG_ART, "byellow", "bold"),
        (ELVARG_ART, "bgreen", "bold"),
    ),
    death=frames((ELVARG_ART, "bred"), (ELVARG_ART, "grey"), (ELVARG_ART, "grey", "dim")),
    art=ELVARG_ART,
    members=False,
)
# --- Crandor: a volcanic dragon isle reached by sailing from Karamja -------
ROOMS.update(
    {
        "crandor": dict(
            name="Crandor",
            desc="A volcanic island long shunned by sailors. Black sand, the bones "
            "of failed adventurers, and green dragons basking in the heat. A "
            "dragon's roar rolls down from the caldera.",
            exits={"sail": "karamja_port", "caldera": "elvarg_lair"},
            monsters=["skeleton", "green dragon"],
        ),
        "elvarg_lair": dict(
            name="Elvarg's Lair",
            desc="The molten heart of Crandor. Elvarg, the dread green dragon, "
            "coils atop a hoard of charred bones and gold.",
            exits={"out": "crandor"},
            monsters=["elvarg"],
        ),
    }
)
ROOMS["karamja_port"]["exits"]["sail"] = "crandor"
TRAVEL_HUBS["crandor"] = "crandor"
TRAVEL_NAMES.append("Crandor")

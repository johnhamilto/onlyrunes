"""House upgrades: rooms that need other skills to build."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, HOUSE_UPGRADES, add_item

# Each is built once with 'build <name>' and joins p.house. Whatever else they
# remember lives in p.home (saved): core.belongings.Home.

# name: (construction level, {other skill: level}, {material: n}, xp, perk)
# "any" in the skills means: that many OTHER skills at the level given.
HOUSE_UPGRADES.update(
    {
        "fire pit": (
            15,
            {"firemaking": 15},
            {"plank": 10, "steel bar": 4, "coins": 2000},
            290,
            "+25% XP for logs you light at home",
        ),
        "bird table": (
            20,
            {"hunter": 20},
            {"plank": 12, "feather": 20, "coins": 2000},
            350,
            "a bird's nest every 60 actions, up to 5 waiting ('nests')",
        ),
        "garden": (
            28,
            {"farming": 30},
            {"oak plank": 10, "guam seed": 3, "coins": 5000},
            600,
            "a herb patch and a vegetable patch at home",
        ),
        "fish pond": (
            35,
            {"fishing": 40},
            {"oak plank": 15, "raw lobster": 10, "coins": 10000},
            900,
            "every kind of fishing at home",
        ),
        "brewing bench": (
            42,
            {"herblore": 45},
            {"oak plank": 15, "vial of water": 10, "coins": 15000},
            900,
            "10% chance of an extra potion when you brew at home",
        ),
        "fletching bench": (
            48,
            {"fletching": 50, "ranged": 45},
            {"oak plank": 20, "steel bar": 10, "feather": 50, "coins": 20000},
            1200,
            "makes arrows and bolts, and 10% of bows cost no materials",
        ),
        "practice beams": (
            52,
            {"agility": 50},
            {"teak plank": 15, "coins": 30000},
            1350,
            "travel costs 25% less energy, everywhere",
        ),
        "vault": (
            55,
            {"thieving": 55},
            {"teak plank": 20, "gold bar": 5, "coins": 250000},
            1800,
            "a bank and the Grand Exchange at home",
        ),
        "forge": (
            58,
            {"smithing": 60, "mining": 60},
            {"teak plank": 20, "mithril bar": 15, "coal": 50, "coins": 75000},
            1800,
            "a furnace; 10% chance to gain or save a bar at home",
        ),
        "training dummies": (
            62,
            {"attack": 60, "strength": 60, "defence": 60},
            {"teak plank": 20, "leather": 10, "coins": 60000},
            1800,
            "'dummy <monster>' shows your hit chance and max hit",
        ),
        "jewellery box": (
            66,
            {"crafting": 65, "magic": 55},
            {"mahogany plank": 15, "diamond": 5, "law rune": 100, "coins": 200000},
            2100,
            "travel from home to any city is free",
        ),
        "pantry": (
            70,
            {"cooking": 70},
            {"mahogany plank": 20, "shark": 20, "coins": 100000},
            2800,
            "'feast' eats one good meal and puts you 10 over full health",
        ),
        "servant": (
            72,
            {"woodcutting": 70},
            {"mahogany plank": 20, "coins": 150000},
            2800,
            "'servant' has all your logs sawn, for the sawmill fee plus 10%",
        ),
        "restoration pool": (
            76,
            {"herblore": 75, "prayer": 70},
            {"mahogany plank": 25, "prayer potion": 10, "dragon bones": 10, "coins": 300000},
            3500,
            "'bathe' restores everything; prayer drains 25% slower for 10 kills",
        ),
        "trophy hall": (
            80,
            {"slayer": 78},
            {"mahogany plank": 30, "gold bar": 10, "coins": 400000},
            4200,
            "'mount' a boss you have beaten 25 times: +3% damage to it",
        ),
        "dungeon": (
            83,
            {"hitpoints": 80, "slayer": 80},
            {"mahogany plank": 40, "adamant bar": 20, "coins": 750000},
            5600,
            "keeps three monsters you choose at home ('dungeon')",
        ),
        "rune altar": (
            86,
            {"runecrafting": 80},
            {"mahogany plank": 30, "rune essence": 1000, "coins": 500000},
            4200,
            "'craftrune <rune>' makes any rune you know, at home",
        ),
        "boss portals": (
            89,
            {"magic": 85, "runecrafting": 75},
            {"mahogany plank": 40, "law rune": 500, "coins": 1500000},
            5600,
            "'portal <boss>' opens the way to bosses you have beaten 10 times",
        ),
        "ring workbench": (
            92,
            {"crafting": 88, "smithing": 85},
            {"mahogany plank": 40, "diamond": 10, "coins": 2000000},
            5600,
            "'fuse' two rings into one that does both jobs",
        ),
        "hall of mastery": (
            95,
            {"any": 5},
            {"mahogany plank": 60, "gold bar": 20, "coins": 5000000},
            8400,
            "+5% XP in every skill, for good",
        ),
    }
)
add_item("fused ring", 1, members=True, no_ge=True, equip={"slot": "ring"})
EFFECT_NOTES["fused ring"] = "two rings in one. 'unfuse' at home parts them"

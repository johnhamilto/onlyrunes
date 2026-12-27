"""Kandarin completion  (camelot, the waterfall, gnomes, and two guilds)."""

from __future__ import annotations

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    COOK_XP,
    EFFECT_NOTES,
    FISH,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    QUEST_TALK,
    RAW_TO_COOKED,
    REGIONS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
    Monster,
    add_item,
    add_mob,
)
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.searching import searches
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, TAN_HIDES
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# Camelot rises by Seers' Village; Baxtorian Falls thunders north of
# Ardougne; the Tree Gnome Stronghold and Yanille fill the west. The
# Fishing Guild (68) and Magic Guild (66) reuse the stat_lock gate, and
# sharks arrive as the endgame food.

# --- sharks: the food upgrade -------------------------------------------------
add_item("raw shark", 300, members=True)
add_item("shark", 450, heal=20, members=True)
FISH["harpoon"].append(("raw shark", 76, 110))
RAW_TO_COOKED["raw shark"] = ("shark", "burnt fish", 80)
COOK_XP["raw shark"] = 210
# --- excalibur + odds and ends ------------------------------------------------
add_item(
    "excalibur",
    20000,
    members=True,
    equip={
        "slot": "weapon",
        "astab": 20,
        "aslash": 29,
        "str": 25,
        "req": {"attack": 30},
        "quest": "merlins_crystal",
    },
)


def _excal_guard(p: Player, m: Monster) -> None:
    p.stat_boost["defence"] = p.stat_boost.get("defence", 0) + 8
    print(
        "  " + paint("Excalibur flares — your guard hardens! (+8 defence for this fight)", "bcyan")
    )


SPECIAL_ATTACKS["excalibur"] = {
    "name": "Sanctuary",
    "cost": 100,
    "hits": 1,
    "acc": 1.0,
    "dmg": 0.5,
    "desc": "a warding strike: +8 defence for the rest of the fight",
    "after": _excal_guard,
}
EFFECT_NOTES["excalibur"] = (
    "the Lady of the Lake's blade — its special hardens your defence by 8 for the fight"
)
add_item("gnome cocktail", 30, heal=5, members=True)
add_item("glarial's amulet", 100, members=True)
SHOPS["gnome"] = {"gnome cocktail": 30, "banana": 5}
SHOPS["fishing_guild"] = {"harpoon": 5, "lobster pot": 20, "small fishing net": 5}
SHOPS["magic_guild"] = {
    "air rune": 4,
    "water rune": 4,
    "earth rune": 4,
    "fire rune": 4,
    "mind rune": 3,
    "chaos rune": 90,
    "death rune": 180,
    "cosmic rune": 100,
    "law rune": 240,
    "nature rune": 180,
    "blood rune": 380,
    "mystic hat": 15000,
}
# --- fire giants ----------------------------------------------------------------
add_mob(
    "fire giant",
    {
        "abonus": 25,
        "atktype": ["slash"],
        "att": 70,
        "cb": 86,
        "dstab": 40,
        "dslash": 40,
        "dcrush": 40,
        "dmagic": 15,
        "drange": 45,
        "def": 65,
        "hp": 111,
        "maxhit": 10,
        "str": 80,
        "weak": "slash",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("coins", 30, 300, 0.8),
        ("fire rune", 10, 30, 0.6),
        ("blood rune", 2, 5, 0.1),
        ("grimy ranarr", 1, 1, 0.05),
        ("rune scimitar", 1, 1, 0.015),
    ],
    members=True,
    rank="elite",
)
# --- the region -------------------------------------------------------------------
ROOMS.update(
    {
        "camelot": dict(
            name="Camelot Castle",
            desc="White towers over blue banners. King Arthur keeps an "
            "improbable court here — and high in the tallest tower, "
            "something glitters man-shaped in a shard of crystal "
            "('search').",
            exits={"south": "seers_village"},
            npc="merlins_crystal",
            members=True,
        ),
        "baxtorian_falls": dict(
            name="Baxtorian Falls",
            desc="The river throws itself off the cliff in a standing wall of "
            "thunder. Almera's cottage clings to the bank, an old "
            "tombstone leans in the spray ('search'), and a ledge runs "
            "behind the water ('cave').",
            exits={"south": "ardougne", "cave": "waterfall_cave"},
            npc="waterfall_quest",
            members=True,
        ),
        "waterfall_cave": dict(
            name="Chambers of Baxtorian",
            desc="A drowned elven hall behind the falls. FIRE GIANTS doze "
            "against pillars that remember better kings, and an altar "
            "waits at the heart of it ('search').",
            exits={"out": "baxtorian_falls"},
            monsters=["fire giant"],
            hostile=True,
            members=True,
            qlock=(
                "waterfall_quest",
                ("amulet", "complete"),
                "The wall of water hurls you back. (Quest: Waterfall Quest "
                "— Almera at the falls; Glarial's amulet opens the way)",
            ),
        ),
        "tree_gnome_stronghold": dict(
            name="Tree Gnome Stronghold",
            desc="A city in the boughs of a single vast tree. Gnome gliders "
            "creak overhead, cocktail waiters weave along the walkways, "
            "and the beginners' agility course loops the roots "
            "('agility').",
            exits={"east": "ardougne"},
            shop="gnome",
            agility_course=(1, 10, 1),
            members=True,
        ),
        "fishing_guild": dict(
            name="Fishing Guild",
            desc="Hemenster's guild of master anglers — harpoon wharves, "
            "lobster pools, and water that practically boils with "
            "SHARKS.",
            exits={"out": "seers_village"},
            bank=True,
            fish_tools=["harpoon", "cage"],
            shop="fishing_guild",
            members=True,
            stat_lock=(
                ["fishing"],
                68,
                "The guild master blocks the gate: 'Members catch "
                "their own weight, friend. Fishing 68 and you're "
                "in.'",
            ),
        ),
        "yanille": dict(
            name="Yanille",
            desc="A walled frontier town at Kandarin's southern edge, all "
            "watchtowers and wizardry. The Magic Guild's spire hums "
            "behind the market ('guild').",
            exits={"north": "ardougne", "guild": "magic_guild"},
            bank=True,
            members=True,
        ),
        "magic_guild": dict(
            name="Magic Guild",
            desc="The Wizards' Guild of Yanille: floating candles, arguing "
            "portals, and a shop that sells every rune a war could "
            "want.",
            exits={"out": "yanille"},
            shop="magic_guild",
            members=True,
            stat_lock=(
                ["magic"],
                66,
                "The doorman's eyes glow: 'Magic 66, or the door stays a wall.'",
            ),
        ),
    }
)
ROOMS["seers_village"]["exits"]["castle"] = "camelot"
ROOMS["seers_village"]["exits"]["guild"] = "fishing_guild"
ROOMS["seers_village"]["desc"] += (
    " Camelot's banners fly to the "
    "north-east ('castle'), and the Fishing "
    "Guild works the water at Hemenster "
    "('guild')."
)
ROOMS["ardougne"]["exits"]["falls"] = "baxtorian_falls"
ROOMS["ardougne"]["exits"]["gnome"] = "tree_gnome_stronghold"
ROOMS["ardougne"]["exits"]["yanille"] = "yanille"
for _rm in (
    "camelot",
    "baxtorian_falls",
    "waterfall_cave",
    "tree_gnome_stronghold",
    "fishing_guild",
    "yanille",
    "magic_guild",
):
    REGIONS[_rm] = "Kandarin"
TRAVEL_HUBS["yanille"] = "yanille"
TRAVEL_NAMES.append("Yanille")
TRAVEL_HUBS["gnome stronghold"] = "tree_gnome_stronghold"
TRAVEL_NAMES.append("Gnome Stronghold")
# --- Waterfall Quest (1 QP) -----------------------------------------------------
ALL_QUESTS["waterfall_quest"] = "Waterfall Quest"
QUEST_POINTS["waterfall_quest"] = 1
NPC_NAMES["waterfall_quest"] = "Almera"
QUEST_STARTS["waterfall_quest"] = "Almera, Baxtorian Falls (north of Ardougne)"
QUEST_HINTS["waterfall_quest"] = {
    "started": "search the tombstone by the falls for Glarial's amulet",
    "amulet": "enter the cave behind the falls and 'search' the altar",
}


def talk_arthur(p: Player) -> None:
    stage = quest_stage(p, "merlins_crystal")
    if stage == "not_started":
        banner("Quest Start: Merlin's Crystal", color="purple", line_color="bmagenta")
        say(
            'King Arthur: "My wizard MERLIN out-clevered himself and is '
            "sealed in his own crystal atop the tower. Steel won't scratch "
            "it — only EXCALIBUR. The Lady of the Lake keeps it; she "
            'waits at Catherby. A warning: she tests strangers."'
        )
        p.quests["merlins_crystal"] = "excalibur"
    elif stage == "excalibur":
        say(
            'King Arthur: "The Lady of the Lake, at Catherby. Take her '
            'test — and take bread, is my advice."'
        )
    elif stage == "shatter":
        say(
            'King Arthur: "You bear Excalibur! The tower stair is yours '
            "— 'search' and set my wizard free.\""
        )
    elif stage == "complete":
        say(
            'Merlin (mid-argument with Arthur): "— and I MEANT to be in '
            'the crystal. Ah, my rescuer! Camelot thanks you."'
        )


def talk_lady(p: Player) -> None:
    stage = quest_stage(p, "merlins_crystal")
    if stage == "excalibur":
        if p.has("bread"):
            p.take("bread")
            p.add("excalibur")
            p.quests["merlins_crystal"] = "shatter"
            say(
                "A beggar woman asks you for bread. You hand it over — and "
                'she stands transformed, robed in lake-light. "Kindness '
                'before strength. The sword is yours." She lays EXCALIBUR '
                "in your hands.",
                "bcyan",
                "bold",
            )
        else:
            say(
                'A beggar woman by the shore asks: "Spare a loaf of '
                'bread, traveller?" (You have none. The general store '
                "sells bread.)"
            )
    elif stage == "shatter":
        say('The Lady of the Lake: "The sword knows its work. To Camelot."')
    else:
        say("A woman watches the water at the shore's edge. Lake-light clings to her.")


@searches("camelot")
def _strike_the_crystal(p: Player) -> bool:
    if quest_stage(p, "merlins_crystal") not in ("excalibur", "shatter"):
        return False
    if p.has("excalibur") or "excalibur" in p.equipment.values():
        complete_banner("Merlin's Crystal")
        say(
            "You climb the tower and strike the crystal with EXCALIBUR. "
            "It rings once, like a bell, and falls away in shards. "
            "Merlin steps out, brushing centuries off his robes: "
            '"Took your time." King Arthur is overjoyed!',
            "gold",
            "bold",
        )
        p.quests["merlins_crystal"] = "complete"
    else:
        say(
            "The crystal atop the tower shrugs off everything you try. "
            "Only EXCALIBUR will crack it.",
            "byellow",
        )
    return True


QUEST_TALK["merlins_crystal"] = talk_arthur
QUEST_TALK["lady_lake"] = talk_lady
ROOMS["camelot"]["npc"] = "merlins_crystal"
ROOMS["catherby"]["npc"] = "lady_lake"
ROOMS["catherby"]["desc"] += " A woman stands at the water's edge, watching the lake."
# South of Brimhaven the jungle swallows the road: Tai Bwo Wannai's
# tribesmen poison their spears, Shilo Village mines nothing but gems, and
# Saniboch charges admission to a dungeon full of dragons. Inside the
# volcano, the TzHaar city Mor Ul Rek trades in tokkul — and beneath it
# the INFERNO burns: eight waves, then TzKal-Zuk, then the infernal cape.

# --- red dragonhide line (ranged tier above green) ---------------------------
add_item("red dragonhide", 2600, members=True)
add_item("red dragon leather", 2800, members=True)
add_item(
    "red d'hide body",
    10500,
    members=True,
    equip={
        "amagic": -15,
        "arange": 20,
        "dstab": 24,
        "dslash": 33,
        "dcrush": 30,
        "dmagic": 26,
        "drange": 41,
        "slot": "body",
        "req": {"ranged": 60, "defence": 40},
    },
)
add_item(
    "red d'hide chaps",
    7000,
    members=True,
    equip={
        "amagic": -8,
        "arange": 10,
        "dstab": 12,
        "dslash": 15,
        "dcrush": 14,
        "dmagic": 12,
        "drange": 20,
        "slot": "legs",
        "req": {"ranged": 60},
    },
)
add_item(
    "red d'hide vambraces",
    3500,
    members=True,
    equip={
        "amagic": -6,
        "arange": 9,
        "dstab": 3,
        "dslash": 3,
        "dcrush": 3,
        "slot": "gloves",
        "req": {"ranged": 60},
    },
)
TAN_HIDES["red dragonhide"] = ("red dragon leather", 40)
CRAFT_RECIPES.update(
    {
        "red d'hide vambraces": ("red dragon leather", 1, 73, 156),
        "red d'hide chaps": ("red dragon leather", 2, 75, 312),
        "red d'hide body": ("red dragon leather", 3, 77, 468),
    }
)
# --- obsidian gear (tokkul-priced in Mor Ul Rek) ------------------------------
add_item(
    "obsidian cape",
    25000,
    members=True,
    equip={"dstab": 9, "dslash": 9, "dcrush": 9, "dmagic": 9, "drange": 9, "slot": "cape"},
)
add_item(
    "toktz-xil-ak",
    40000,
    members=True,
    equip={"slot": "weapon", "astab": 47, "aslash": 40, "str": 49, "req": {"attack": 60}},
)
add_item(
    "toktz-ket-xil",
    35000,
    members=True,
    equip={
        "slot": "shield",
        "dstab": 40,
        "dslash": 42,
        "dcrush": 38,
        "drange": 42,
        "str": 5,
        "req": {"defence": 60},
    },
)
add_item(
    "infernal cape",
    200000,
    members=True,
    equip={
        "astab": 4,
        "aslash": 4,
        "acrush": 4,
        "amagic": 4,
        "arange": 4,
        "dstab": 12,
        "dslash": 12,
        "dcrush": 12,
        "dmagic": 12,
        "drange": 12,
        "str": 6,
        "prayer": 2,
        "slot": "cape",
    },
)
EFFECT_NOTES["infernal cape"] = "the greatest cape in Gielinor, quenched in TzKal-Zuk's own fire"

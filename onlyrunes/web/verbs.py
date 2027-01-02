"""What the command box knows about each command: help, the place it needs, its kind."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import HANDLERS, Room
from onlyrunes.systems.skills.falconry import FALCON_ROOM
from onlyrunes.systems.skills.herbiboar import HERBIBOAR_ROOM
from onlyrunes.systems.skills.hunter import prey_here

# web_suggest() reads the half-typed command and says what each part means.
# A pool lists what can follow a verb: [(name, note, usable now), ...].
VERB_HELP = {
    "look": "Describe where you are",
    "go": "Walk one step: go north",
    "goto": "Walk to a place you know: goto bank",
    "travel": "Go to a city",
    "stats": "Your skills",
    "lookup": "Items, prices, monsters and how to train",
    "buttons": "Make words of your own that run several commands",
    "button": "Make a word that runs this: button look; inventory",
    "inventory": "What you carry. Add a word to filter: inventory bar",
    "equipment": "What you wear",
    "equip": "Wear or wield an item",
    "unequip": "Take off an item",
    "drop": "Drop an item",
    "gear": "Wear your best kit for a style",
    "style": "Set your combat style",
    "autocast": "Pick a combat spell",
    "train": "Choose which melee skill gets the XP",
    "fight": "Attack something here. Add a number or all to keep fighting",
    "spec": "Use your weapon's special attack",
    "eat": "Eat food",
    "drink": "Drink a potion",
    "pray": "Use a prayer",
    "autoeat": "Eat automatically when badly hurt",
    "cast": "Cast a spell",
    "spells": "Your spells and the runes each needs. Add a rune or a name: spells law",
    "chop": "Cut a tree",
    "mine": "Mine a rock",
    "fish": "Fish here",
    "cook": "Cook raw food",
    "light": "Light a fire",
    "bonfire": "Burn 5 logs for extra hitpoints",
    "rack": "Hang skill capes at home",
    "unrack": "Take a cape down",
    "grace": "Marks of grace for graceful clothes",
    "pet": "Choose who follows you",
    "bury": "Bury bones",
    "smelt": "Turn ore into bars",
    "smith": "Make metal items from bars",
    "craft": "Make leather and jewellery",
    "cut": "Cut a gem or a tree",
    "fletch": "Make a bow",
    "string": "String a bow",
    "spin": "Spin wool or flax",
    "tan": "Tan hides",
    "clean": "Clean a herb",
    "brew": "Mix a potion",
    "enchant": "Enchant a ring or amulet",
    "craftrune": "Turn essence into runes",
    "bank": "See your bank",
    "deposit": "Put items in the bank",
    "withdraw": "Take items from the bank",
    "shop": "See what the shop sells",
    "buy": "Buy from the shop",
    "sell": "Sell to the shop at 40% of value",
    "ge": "Buy what you have had before, or sell for 40% of value",
    "alch": "Turn an item into coins: 60% of value with high alchemy",
    "talk": "Talk to someone here",
    "examine": "Details of an item or monster",
    "use": "What an item is for",
    "log": "Your collection log",
    "quests": "Your quest journal",
    "goal": "What to do next",
    "task": "Your slayer task",
    "auto": "Your slayer unlocks, on or off",
    "slayerbuy": "Spend slayer points",
    "pickpocket": "Pick a pocket",
    "steal": "Steal from a stall",
    "plant": "Plant a seed",
    "harvest": "Harvest a patch",
    "farm": "Plant, water or pick a patch; alone, lists yours",
    "hire": "Hire the gardener here",
    "gardeners": "Who plants from your bank",
    "wyson": "Trade mole parts for seeds",
    "saw": "Saw logs into planks",
    "build": "Build furniture at home",
    "contract": "Carpentry jobs in three towns",
    "imbue": "Make a god cape save more runes, at the Mage Arena",
    "ava": "Make an ammo-saving backpack",
    "translate": "Work out Ava's notes",
    "upgrades": "Big projects for your house",
    "nests": "Empty the bird table",
    "feast": "Eat to 10 over full health",
    "bathe": "Use the restoration pool",
    "servant": "Have your logs sawn",
    "dummy": "Your odds against a monster",
    "mount": "Hang a boss trophy",
    "dungeon": "Keep monsters at home",
    "portal": "Go to a boss",
    "fuse": "Join two rings",
    "unfuse": "Part a fused ring",
    "settrap": "Set a hunting trap",
    "check": "Check your traps",
    "falcon": "Send the falcon after a kebbit",
    "birdhouse": "Empty bird houses, or build one",
    "track": "Follow a herbiboar's tracks",
    "rest": "Recover in a city",
    "map": "World map",
    "help": "All commands",
    "me": "Your character",
    "bestiary": "What you have killed",
    "agility": "Run a lap",
    "ritual": "Touch the four seals",
    "raid": "Your raid: start, progress, leave",
    "invoke": "Set the raid level",
    "claim": "Open the sarcophagus",
    "dial": "Turn the three dials",
    "membership": "Unlock members content, free",
}
# commands that need something in the room: (test, what is missing)
#: verb -> (is it here?, what the place is called)
VERB_PLACE: dict[str, tuple[Callable[[Player, Room], Any], str]] = {
    "smelt": (lambda p, r: r.get("furnace"), "furnace"),
    "smith": (lambda p, r: r.get("anvil") or house_perk(p, "workbench"), "anvil"),
    "deposit": (lambda p, r: r.get("bank"), "bank"),
    "withdraw": (lambda p, r: r.get("bank"), "bank"),
    "bank": (lambda p, r: r.get("bank"), "bank"),
    "buy": (lambda p, r: r.get("shop"), "shop"),
    "sell": (lambda p, r: r.get("shop"), "shop"),
    "shop": (lambda p, r: r.get("shop"), "shop"),
    "ge": (lambda p, r: r.get("ge"), "Grand Exchange"),
    "tan": (lambda p, r: r.get("tanner"), "tanner"),
    "agility": (lambda p, r: r.get("agility_course"), "agility course"),
    "cook": (
        lambda p, r: (
            r.get("range")
            or house_perk(p, "kitchen range")
            or ((p.fire or {}).get("room") == p.location)
        ),
        "range or fire",
    ),
    "spin": (lambda p, r: r.get("spinning_wheel"), "spinning wheel"),
    "plant": (lambda p, r: r.get("patches"), "farming patch"),
    "harvest": (lambda p, r: r.get("patches"), "farming patch"),
    "saw": (lambda p, r: p.location == "sawmill", "sawmill"),
    "build": (lambda p, r: p.location == "your_house", "house of yours"),
    "settrap": (lambda p, r: bool(prey_here(p.location)), "hunting ground"),
    "falcon": (lambda p, r: p.location == FALCON_ROOM, "falconry"),
    "track": (lambda p, r: p.location == HERBIBOAR_ROOM, "herbiboar's forest"),
    "slayerbuy": (lambda p, r: p.location == "edgeville", "Vannaka"),
    "worship": (lambda p, r: r.get("ectofuntus"), "Ectofuntus"),
}
COMBAT_VERBS = [
    "attack",
    "spec",
    "eat",
    "drink",
    "pray",
    "flee",
    "style",
    "gear",
    "autocast",
    "examine",
    "inventory",
    "stats",
    "spells",
]


def canonical_verb(verb: str) -> str:
    """The first name a handler was registered under: 'inv' -> 'inventory'."""
    if verb in ("chop", "cut", "fletch", "string"):  # same code, other pools
        return verb
    fn = HANDLERS.get(verb)
    return next((v for v, f in HANDLERS.items() if f is fn), verb)


# --- did that command work? ----------------------------------------------------
# The box keeps your text when a command fails. Most handlers do not report
# failure, so: a command that should do something and changed nothing failed.
READ_ONLY = {
    "spells",
    "look",
    "stats",
    "inventory",
    "equipment",
    "quests",
    "achievements",
    "examine",
    "use",
    "log",
    "bestiary",
    "map",
    "automap",
    "rest",
    "task",
    "save",
    "load",
    "tutorial",
    "feedback",
    "help",
    "stop",
    "goal",
    "me",
    "farm",
    "gardeners",
    "kingdom",
    "membership",
    "talk",
    "search",
    "check",
    "bank",
    "shop",
}
SETTINGS = {"style", "autocast", "train", "gear", "autoeat"}

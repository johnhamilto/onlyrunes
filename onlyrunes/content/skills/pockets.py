"""Richer pockets: master farmers, knights, paladins, heroes, vyres, elves and TzHaar. The Rogues'
Den below Burthorpe, and the amulets that an onyx and a blood shard make."""

from __future__ import annotations

from collections.abc import Callable, Iterator

from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, PICKPOCKET, REGIONS, ROOMS, add_item
from onlyrunes.core.term import say
from onlyrunes.systems.records.collection_log import MINIGAME_UNIQUES
from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.records.recipes import Recipe, recipe_source
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.systems.skills.rogues_den import PIECE_CHANCE, SAFE_LOOT
from onlyrunes.systems.skills.thieving import ONE_OF, POCKETS, RARE_POCKETS, ROGUE

BLOOD_SHARD_CHANCE = 1 / 500  # Old School: one in 5,000 pockets, or 1,500 kills
# Levels, XP and damage are Old School's: who: (level, XP, most coins, damage)
PICKPOCKET.update(
    {
        "master farmer": (38, 43, 0, 3),
        "knight of ardougne": (55, 84.3, 100, 3),
        "paladin": (70, 131.8, 160, 3),
        "hero": (80, 163.3, 400, 3),
        "vyre": (82, 306.9, 500, 5),
        "elf": (85, 353.3, 600, 5),
        "tzhaar-hur": (90, 103.4, 0, 4),
    }
)
ONE_OF["master farmer"] = [
    ("potato seed", 20),
    ("onion seed", 16),
    ("cabbage seed", 10),
    ("sweetcorn seed", 8),
    ("watermelon seed", 4),
    ("guam seed", 10),
    ("marrentill seed", 8),
    ("tarromin seed", 6),
    ("harralander seed", 5),
    ("ranarr seed", 3),
    ("toadflax seed", 3),
    ("irit seed", 2),
    ("avantoe seed", 2),
    ("kwuarm seed", 1.5),
    ("snapdragon seed", 1),
    ("cadantine seed", 1),
    ("lantadyme seed", 0.8),
    ("dwarf weed seed", 0.6),
    ("torstol seed", 0.4),
]
POCKETS.update(
    {
        "paladin": [("chaos rune", 2, 2, 1.0)],
        "hero": [
            ("death rune", 2, 2, 0.08),
            ("blood rune", 1, 1, 0.06),
            ("wine of zamorak", 1, 1, 0.05),
            ("gold ore", 1, 1, 0.05),
            ("uncut diamond", 1, 1, 0.02),
        ],
        "vyre": [
            ("blood rune", 2, 4, 0.20),
            ("death rune", 2, 2, 0.10),
            ("uncut ruby", 1, 1, 0.06),
            ("uncut diamond", 1, 1, 0.02),
            ("blood shard", 1, 1, BLOOD_SHARD_CHANCE),
        ],
        "elf": [
            ("death rune", 2, 2, 0.10),
            ("nature rune", 3, 3, 0.07),
            ("gold ore", 1, 1, 0.05),
            ("uncut diamond", 1, 1, 0.02),
            ("crystal shard", 1, 2, 0.05),
        ],
        "tzhaar-hur": [
            ("tokkul", 10, 30, 1.0),
            ("uncut sapphire", 1, 1, 0.06),
            ("uncut emerald", 1, 1, 0.04),
            ("uncut ruby", 1, 1, 0.03),
            ("uncut diamond", 1, 1, 0.02),
        ],
    }
)
RARE_POCKETS["blood shard"] = ("vyre", BLOOD_SHARD_CHANCE)
MINIGAME_UNIQUES["pickpocketing"] = ("vyre", {"blood shard": BLOOD_SHARD_CHANCE})
for _room, _who, _text in (
    ("draynor_village", ["master farmer"], " A MASTER FARMER inspects the allotments."),
    (
        "ardougne",
        ["knight of ardougne", "paladin", "hero", "master farmer"],
        " Knights of Ardougne stand about the market, and a hero or two stands to be looked at.",
    ),
    ("ver_sinhaza", ["vyre"], " Vyres stroll by in velvet, purses at their belts."),
    ("prifddinas", ["elf"], " Elves pass in twos and threes."),
    ("mor_ul_rek", ["tzhaar-hur"], ""),
):
    ROOMS[_room]["pickpocket"] = [*ROOMS[_room].get("pickpocket", []), *_who]
    ROOMS[_room]["desc"] += _text

# --- the Rogues' Den --------------------------------------------------------------------
ROOMS["rogues_den"] = dict(
    name="Rogues' Den",
    desc="A cellar with more exits than it admits to. Wall SAFES for practice ('crack'), a bar "
    "nobody pays at, and behind a gate the MAZE ('maze'): five traps, one crate.",
    exits={"up": "burthorpe"},
    bank=True,
    fire=True,
    members=True,
)
ROOMS["burthorpe"]["exits"]["den"] = "rogues_den"
ROOMS["burthorpe"]["desc"] += " A trapdoor behind the inn leads to the Rogues' Den ('den')."
REGIONS["rogues_den"] = REGIONS["burthorpe"]
for _piece, _slot in ROGUE.items():
    add_item(
        f"rogue {_piece}",
        5000,
        members=True,
        no_ge=True,
        equip={"slot": _slot, "dstab": 2, "dslash": 3, "dcrush": 3, "drange": 3},
    )
    EFFECT_NOTES[f"rogue {_piece}"] = (
        "each piece gives a 15% chance that a pocket pays twice. With all five it always does"
    )

# --- onyx and blood ------------------------------------------------------------------------
_FURY = {
    "slot": "amulet",
    **dict.fromkeys(("astab", "aslash", "acrush", "amagic", "arange"), 10),
    **dict.fromkeys(("dstab", "dslash", "dcrush", "dmagic", "drange"), 15),
    "str": 8,
    "prayer": 5,
}
add_item("uncut onyx", 1_500_000, members=True, no_ge=True)
add_item("blood shard", 2_000_000, members=True, no_ge=True)
add_item("amulet of fury", 1_600_000, members=True, equip=_FURY)
add_item("amulet of blood fury", 3_500_000, members=True, equip={**_FURY, "blood": 0.3})
EFFECT_NOTES["uncut onyx"] = "set in gold, it makes an amulet of fury ('craft amulet of fury')"
EFFECT_NOTES["blood shard"] = "feeds an amulet of fury ('craft amulet of blood fury')"
EFFECT_NOTES["amulet of blood fury"] = "one melee hit in five heals you for 30% of its damage"
#: what it makes -> (Crafting level, XP, materials)
AMULETS: dict[str, tuple[int, float, dict[str, int]]] = {
    "amulet of fury": (90, 165, {"uncut onyx": 1, "gold bar": 1, "ball of wool": 1}),
    "amulet of blood fury": (1, 0, {"amulet of fury": 1, "blood shard": 1}),
}


@cmd_craft.around
def _craft_amulets(inner: Callable[..., bool | None], p: Player, arg: str) -> bool | None:
    want = arg.strip().lower()
    name = next((n for n in AMULETS if want in (n, n.removeprefix("amulet of "))), None)
    if not name:
        return inner(p, arg)
    level, xp, mats = AMULETS[name]
    if p.lvl("crafting") < level:
        say(f"You need crafting level {level} to make an {name}.", "byellow")
        return None
    short = [item for item, n in mats.items() if not p.has(item, n)]
    if short:
        say(f"For an {name} you still need: {', '.join(short)}.", "byellow")
        return None
    for item, n in mats.items():
        p.take(item, n)
    p.add(name)
    say(f"It closes around the stone: {name.upper()}.", "bgreen", "bold")
    if xp:
        p.gain_xp("crafting", xp)
    return True


@recipe_source
def _amulet_recipes() -> Iterator[Recipe]:
    for name, (level, _xp, mats) in AMULETS.items():
        yield f"craft {name}", name, 1, mats, f"crafting {level}" if level > 1 else "", ""


@guide_rows.listen(order=33)
def _guide_pockets(guide: ItemGuide) -> None:
    for who, pocket in POCKETS.items():
        for item, _low, _high, chance in pocket:
            often = "" if chance >= 0.02 else f", 1 in {round(1 / chance)}"
            guide.put(item, "get", f"'pickpocket {who}', thieving {PICKPOCKET[who][0]}{often}")
    for who, rows in ONE_OF.items():
        for item, _weight in rows:
            guide.put(item, "get", f"'pickpocket {who}', thieving {PICKPOCKET[who][0]}")
    for item, _chance in SAFE_LOOT:
        guide.put(item, "get", "wall safes in the Rogues' Den ('crack'), thieving 50")
    for piece in ROGUE:
        guide.put(
            f"rogue {piece}",
            "get",
            f"the maze of the Rogues' Den ('maze'), thieving and agility 50. {PIECE_CHANCE:.0%} "
            "of its crates hold a piece that you lack",
        )

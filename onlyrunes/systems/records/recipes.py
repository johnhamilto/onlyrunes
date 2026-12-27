"""Every recipe in the game, as one list for the item guide to read."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from itertools import chain

from onlyrunes.core.tables import (
    HERBS,
    ITEMS,
    POTIONS,
    RAW_TO_COOKED,
    RUNECRAFT,
    SMELT,
    SMITH_BARS,
    SMITH_METAL_LVL,
)
from onlyrunes.systems.house.building import SAW
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, CRYSTAL_HARPOON, TAN_HIDES
from onlyrunes.systems.skills.farming import SEEDS, crop_name
from onlyrunes.systems.skills.fletching import FLETCH_AMMO, FLETCH_CUT, FLETCH_STRING, ammo_mats
from onlyrunes.systems.skills.jewellery import ENCHANT, GEM_CUT, JEWELLERY
from onlyrunes.systems.skills.potions import brew_needs
from onlyrunes.systems.skills.tools import smith_level

# (command, made, how many, {material: n}, "skill n", where)
Recipe = tuple[str, str, int, dict[str, int], str, str]
RecipeSource = Callable[[], Iterable[Recipe]]
RECIPE_SOURCES: list[RecipeSource] = []


def recipe_source(fn: RecipeSource) -> RecipeSource:
    """Add a function that lists recipes to the item guide."""
    RECIPE_SOURCES.append(fn)
    return fn


@recipe_source
def _herb_and_food_recipes() -> Iterator[Recipe]:
    for grimy, (leaf, lvl, _x) in HERBS.items():
        yield f"clean {grimy}", leaf, 1, {grimy: 1}, f"herblore {lvl}", ""
    for n, r in POTIONS.items():
        yield (f"brew {n}", n, r.get("makes", 1), brew_needs(n), f"herblore {r['lvl']}", "")
    for raw, (done, _burnt, lvl) in RAW_TO_COOKED.items():
        yield f"cook {raw}", done, 1, {raw: 1}, f"cooking {lvl}", "a range or a fire"


@recipe_source
def _smithing_recipes() -> Iterator[Recipe]:
    anvil = "an anvil"
    for bar, (ores, lvl, _x) in SMELT.items():
        yield f"smelt {bar}", bar, 1, ores, f"smithing {lvl}", "a furnace"
    for metal in SMITH_METAL_LVL:
        for kind, n in SMITH_BARS.items():
            if f"{metal} {kind}" in ITEMS:
                yield (
                    f"smith {metal} {kind}",
                    f"{metal} {kind}",
                    1,
                    {f"{metal} bar": n},
                    f"smithing {smith_level(metal, kind)}",
                    anvil,
                )
    yield ("smith godsword", "godsword blade", 1, {"godsword shard": 3}, "smithing 80", anvil)
    for god in ("bandos", "armadyl", "zamorak", "saradomin"):
        yield (
            f"smith {god} godsword",
            f"{god} godsword",
            1,
            {"godsword blade": 1, f"{god} hilt": 1},
            "",
            anvil,
        )


@recipe_source
def _crafting_recipes() -> Iterator[Recipe]:
    for hide, (made, fee) in TAN_HIDES.items():
        yield f"tan {hide}", made, 1, {hide: 1, "coins": fee}, "", "a tanner"
    yield "spin wool", "ball of wool", 1, {"wool": 1}, "", "a spinning wheel"
    yield "spin flax", "bow string", 1, {"flax": 1}, "", "a spinning wheel"
    yield "mill", "pot of flour", 1, {"grain": 1, "pot": 1}, "", "the windmill"
    yield "milk", "bucket of milk", 1, {"bucket": 1}, "", "Lumbridge Farm"
    for n, (mat, q, lvl, _x) in CRAFT_RECIPES.items():
        yield f"craft {n}", n, 1, {mat: q}, f"crafting {lvl}", "a needle and thread"
    yield ("craft crystal harpoon", "crystal harpoon", 1, CRYSTAL_HARPOON, "crafting 76", "")
    yield (
        "craft trident of the swamp",
        "trident of the swamp",
        1,
        {"magic fang": 1, "trident of the seas": 1},
        "crafting 59",
        "",
    )


@recipe_source
def _jewellery_recipes() -> Iterator[Recipe]:
    for n, (gem, lvl, _x) in JEWELLERY.items():
        yield (
            f"craft {n}",
            n,
            1,
            {"gold bar": 1, **({gem: 1} if gem else {})},
            f"crafting {lvl}",
            "a furnace",
        )
    for ring, (made, lvl, _x, runes) in ENCHANT.items():
        yield f"enchant {ring}", made, 1, {ring: 1, **runes}, f"magic {lvl}", ""
    for uncut, (gem, lvl, _x) in GEM_CUT.items():
        yield f"cut {gem}", gem, 1, {uncut: 1}, f"crafting {lvl}", "a chisel"


@recipe_source
def _wood_recipes() -> Iterator[Recipe]:
    for logs, bows in FLETCH_CUT.items():
        for bow, lvl, _x in bows:
            yield f"fletch {bow}", bow, 1, {logs: 1}, f"fletching {lvl}", "a knife"
    for bare, (bow, lvl, _x) in FLETCH_STRING.items():
        yield f"string {bow}", bow, 1, {bare: 1, "bow string": 1}, f"fletching {lvl}", ""
    for ammo, (lvl, _bar, n, _x) in FLETCH_AMMO.items():
        yield (
            f"fletch {ammo}",
            ammo,
            n,
            ammo_mats(ammo),
            f"fletching {lvl}",
            "your fletching bench",
        )
    for logs, (plank, fee) in SAW.items():
        yield f"saw {logs}", plank, 1, {logs: 1, "coins": fee}, "", "the sawmill"


@recipe_source
def _other_recipes() -> Iterator[Recipe]:
    for rune, (lvl, _x) in RUNECRAFT.items():
        yield (
            "craftrune",
            rune,
            1,
            {"rune essence": 1},
            f"runecrafting {lvl}",
            f"the {rune[:-5]} altar",
        )
    for seed, (patch, lvl, _px, crop, *_r) in SEEDS.items():
        yield (
            f"farm {crop_name(seed)}",
            crop,
            0,
            {seed: 1},
            f"farming {lvl}",
            f"{'an' if patch == 'allotment' else 'a'} {patch} patch",
        )
    yield (
        "bless spirit shield",
        "blessed spirit shield",
        1,
        {"spirit shield": 1, "holy elixir": 1},
        "prayer 85",
        "an altar",
    )


def all_recipes() -> Iterator[Recipe]:
    return chain.from_iterable(source() for source in RECIPE_SOURCES)

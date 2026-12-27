"""Item guide: where an item comes from, how it is made, what it is for."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from itertools import chain
from typing import Any

from onlyrunes.core.gear import AMMO
from onlyrunes.core.hooks import Event
from onlyrunes.core.parsing import ASKED, resolve_named
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BARROWS_GEAR,
    FISH,
    HERBS,
    HOUSE_UPGRADES,
    ITEMS,
    MONSTERS,
    PETS,
    POTIONS,
    RAW_TO_COOKED,
    ROCKS,
    ROOMS,
    RUNECRAFT,
    SHOPS,
    SMELT,
    SMITH_BARS,
    SMITH_METAL_LVL,
    SPELLS,
    TREES,
    command,
)
from onlyrunes.core.term import say
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.house.building import FURNITURE, SAW
from onlyrunes.systems.house.contracts import CONTRACTS
from onlyrunes.systems.quests.journal import quest_note
from onlyrunes.systems.records.defenders import DEFENDER_ORDER
from onlyrunes.systems.records.pets import PET_CHANCE
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, CRYSTAL_HARPOON, TAN_HIDES
from onlyrunes.systems.skills.farming import SEEDS, crop_name
from onlyrunes.systems.skills.firemaking import BONFIRE_KILLS, BONFIRE_LOGS
from onlyrunes.systems.skills.fishing import FISH_SPOTS
from onlyrunes.systems.skills.fletching import FLETCH_AMMO, FLETCH_CUT, FLETCH_STRING, ammo_mats
from onlyrunes.systems.skills.graceful import MARK_CHANCE
from onlyrunes.systems.skills.hunter import HUNT
from onlyrunes.systems.skills.jewellery import ENCHANT, GEM_CUT, JEWELLERY
from onlyrunes.systems.skills.nests import NEST_LOOT
from onlyrunes.systems.skills.potions import brew_needs
from onlyrunes.systems.skills.skillcapes import SKILLCAPE_PRICE
from onlyrunes.systems.skills.slayer import SLAYER_REWARDS
from onlyrunes.systems.skills.thieving import STALLS
from onlyrunes.systems.skills.tools import TOOL_SKILL, smith_level
from onlyrunes.systems.world.energy import GRACE

# Shown by 'examine', by 'use <item>' and in the Look Up panel. Everything that
# has a table is read from it, so new shops, drops and recipes appear by
# themselves. What only exists in code (quests, one-off recipes) is listed here.
_GUIDE = {}
# item: quests that ask for it / hand it out
QUEST_NEEDS = {
    "cooks_assistant": ["egg", "bucket of milk", "pot of flour"],
    "sheep_shearer": ["ball of wool"],
    "dorics_quest": ["clay", "copper ore", "iron ore"],
    "romeo_juliet": ["message"],
    "vampyre_slayer": ["stake"],
    "restless_ghost": ["ghost's skull"],
    "rune_mysteries": ["air talisman"],
    "imp_catcher": ["red bead", "yellow bead", "black bead", "white bead"],
    "witch_potion": ["raw rat meat", "bucket of milk", "egg"],
    "ernest_chicken": ["oil can", "pressure gauge", "rubber tube"],
    "dragon_slayer": [
        "melzar's map piece",
        "lozar's map piece",
        "wormbrain's map piece",
        "steel bar",
        "hammer",
        "anti-dragon shield",
    ],
    "knights_sword": ["redberry pie", "iron bar", "blurite ore", "knight's sword"],
    "prince_ali": ["ball of wool", "clay", "bronze bar", "blonde wig", "bronze key"],
    "black_knights": ["cabbage", "bronze med helm", "iron chainbody"],
    "waterfall_quest": ["glarial's amulet"],
    "merlins_crystal": ["bread", "excalibur"],
    "fremennik_trials": ["swordfish", "maple logs", "ball of wool", "lyre"],
    "fenkenstrain": ["big bones", "needle", "thread"],
    "desert_treasure": ["blood diamond", "ice diamond", "smoke diamond", "shadow diamond"],
    "animal_magnetism": [
        "bones",
        "undead chicken",
        "iron bar",
        "bar magnet",
        "mithril axe",
        "holy symbol",
        "blessed axe",
        "undead twigs",
        "research notes",
        "leather",
    ],
    "dragon_slayer_2": ["dragonkin relic"],
    "monkey_madness": ["monkey bones", "monkey greegree"],
    "throne_of_miscellania": ["maple logs", "raw tuna"],
}
QUEST_GIVES = {
    "cooks_assistant": ["bucket", "pot"],
    "romeo_juliet": ["message"],
    "vampyre_slayer": ["stake"],
    "restless_ghost": ["ghost's skull"],
    "rune_mysteries": ["air talisman"],
    "ernest_chicken": ["oil can", "pressure gauge", "rubber tube"],
    "dragon_slayer": [
        "melzar's map piece",
        "lozar's map piece",
        "wormbrain's map piece",
        "anti-dragon shield",
    ],
    "knights_sword": ["knight's sword"],
    "prince_ali": ["blonde wig", "bronze key"],
    "waterfall_quest": ["glarial's amulet"],
    "merlins_crystal": ["excalibur"],
    "fremennik_trials": ["lyre"],
    "fenkenstrain": ["ring of charos"],
    "animal_magnetism": [
        "undead chicken",
        "bar magnet",
        "blessed axe",
        "undead twigs",
        "research notes",
        "ava's attractor",
        "ava's accumulator",
    ],
    "desert_treasure": ["blood diamond", "ice diamond", "smoke diamond", "shadow diamond"],
    "dragon_slayer_2": ["dragonkin relic", "dragon hunter lance"],
    "song_of_the_elves": ["crystal shard"],
    "monkey_madness": ["monkey greegree", "dragon scimitar"],
    "lunar_diplomacy": ["seal of passage", "astral rune", "waterskin"],
    "recipe_for_disaster": ["cooking gauntlets", "barrows gloves"],
    "theatre_of_blood": ["scythe of vitur"],
}
_TOOL_USES = {
    "tinderbox": "light logs",
    "hammer": "smithing and building",
    "needle": "crafting (keep thread with it)",
    "chisel": "cut gems",
    "shears": "shear sheep",
    "knife": "fletch bows from logs",
    "spade": "dig at the Barrows",
    "rock hammer": "finish off gargoyles",
}
# Gear or items a monster or a place asks for.
_OTHER_USES = {
    "thread": ["crafting: one for each piece you sew"],
    "bucket of water": ["carry it for the fight with Flambeed"],
    "waterskin": ["carry some to cross the desert"],
    "fire cape": ["worn to enter Mor Ul Rek"],
    "infernal cape": ["worn to enter Mor Ul Rek"],
    "monkey greegree": ["worn to walk among the monkeys of Marim"],
}


def _rooms_with(test: Callable[..., Any], most: int = 4) -> str:
    names = []
    for r in ROOMS.values():
        if test(r) and r["name"] not in names:
            names.append(r["name"])
    return ", ".join(names[:most]) + (" and more" if len(names) > most else "")


# (command, made, how many, {material: n}, "skill n", where)
Recipe = tuple[str, str, int, dict[str, int], str, str]
RECIPE_SOURCES: list[Callable[[], Iterable[Recipe]]] = []


def recipe_source(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Add a function that lists recipes to the item guide."""
    RECIPE_SOURCES.append(fn)
    return fn


@recipe_source
def _herb_and_food_recipes() -> Iterator[Any]:
    for grimy, (leaf, lvl, _x) in HERBS.items():
        yield f"clean {grimy}", leaf, 1, {grimy: 1}, f"herblore {lvl}", ""
    for n, r in POTIONS.items():
        yield (f"brew {n}", n, r.get("makes", 1), brew_needs(n), f"herblore {r['lvl']}", "")
    for raw, (done, _burnt, lvl) in RAW_TO_COOKED.items():
        yield f"cook {raw}", done, 1, {raw: 1}, f"cooking {lvl}", "a range or a fire"


@recipe_source
def _smithing_recipes() -> Iterator[Any]:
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
def _crafting_recipes() -> Iterator[Any]:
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
def _jewellery_recipes() -> Iterator[Any]:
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
def _wood_recipes() -> Iterator[Any]:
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
def _other_recipes() -> Iterator[Any]:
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


def all_recipes() -> Any:
    return chain.from_iterable(source() for source in RECIPE_SOURCES)


def _odds(chance: float) -> str:
    if chance >= 1:
        return "always"
    return f"1 in {max(2, round(1 / chance)):,}" if chance < 0.67 else "often"


def _materials(needs: dict[str, int]) -> str:
    return " + ".join(f"{q:,} {i}" for i, q in needs.items())


class ItemGuide:
    """item -> how to get it, make it and use it, a line for each way."""

    def __init__(self) -> None:
        self.rows = {i: {"get": [], "make": [], "use": []} for i in ITEMS}

    def put(self, item: str, part: str, text: str) -> None:
        if item in self.rows and text not in self.rows[item][part]:
            self.rows[item][part].append(text)


#: Listeners write their rows. The order they are told in is the order shown.
guide_rows: Event[[ItemGuide]] = Event()


@guide_rows.listen(order=0)
def _guide_recipes(guide: ItemGuide) -> None:
    smith = {}
    for cmd, made, n, needs, skill, where in all_recipes():
        extra = "; " + ", ".join(x for x in (skill, where) if x) if skill or where else ""
        some = f" (makes {n})" if n > 1 else " (makes several)" if not n else ""
        guide.put(made, "make", f"'{cmd}' from {_materials(needs)}{some}{extra}")
        for m in needs:
            if m == "coins":
                continue
            if cmd.startswith("smith ") and m.endswith(" bar"):
                smith.setdefault(m, []).append(f"{made.split(' ', 1)[1]} {needs[m]}")
                continue
            rest = _materials({i: q for i, q in needs.items() if i != m})
            guide.put(m, "use", f"{made}: '{cmd}'" + (f" with {rest}" if rest else "") + extra)
    for bar, kinds in smith.items():
        guide.put(
            bar, "use", f"'smith {bar[:-4]} <item>' at an anvil, bars needed: " + ", ".join(kinds)
        )


@guide_rows.listen(order=10)
def _guide_shops_and_drops(guide: ItemGuide) -> None:
    for key, stock in SHOPS.items():
        where = _rooms_with(lambda r, shop=key: r.get("shop") == shop)
        for i, cost in stock.items():
            if where:
                guide.put(i, "get", f"shop: {where}, {cost:,} coins")
    homes = {}
    for r in ROOMS.values():
        for m in r.get("monsters") or []:
            homes.setdefault(m, r["name"])
    drops = {}
    for m, d in MONSTERS.items():
        for i, _lo, _hi, chance in d.get("drops") or []:
            drops.setdefault(i, []).append((-chance, m))
    for i, by in drops.items():
        best = sorted(by)
        guide.put(
            i,
            "get",
            "dropped by "
            + ", ".join(
                m + (f" ({homes[m]}, {_odds(-c)})" if m in homes else f" ({_odds(-c)})")
                for c, m in best[:4]
            )
            + (f" and {len(best) - 4} more" if len(best) > 4 else ""),
        )


def _rooms_listing(key: str, thing: str) -> str:
    return _rooms_with(lambda r: thing in (r.get(key) or []))


@guide_rows.listen(order=20)
def _guide_gathering(guide: ItemGuide) -> None:
    for t, (i, lvl, _x) in TREES.items():
        guide.put(i, "get", f"'chop {t}', woodcutting {lvl}: " + _rooms_listing("trees", t))
    for t, (i, lvl, _x) in ROCKS.items():
        guide.put(i, "get", f"'mine {t}', mining {lvl}: " + _rooms_listing("rocks", t))
    gem_rock = _rooms_listing("rocks", "gem rock")
    for i in GEM_CUT:
        guide.put(
            i,
            "get",
            "a rare find while mining any ore"
            + (f"; often from the gem rock: {gem_rock}" if gem_rock else ""),
        )
    for tool, fish in FISH.items():
        for i, lvl, _x in fish:
            guide.put(
                i,
                "get",
                f"'fish {i.replace('raw ', '')}', fishing {lvl}, "
                f"{FISH_SPOTS[tool][1]}: " + _rooms_listing("fish_tools", tool),
            )
    for r in ROOMS.values():
        for i in r.get("pick") or []:
            guide.put(i, "get", f"'pick {i}': {r['name']}")
        if r.get("key"):
            guide.put(r["key"], "use", f"opens the way to {r['name']} (used up)")


@guide_rows.listen(order=30)
def _guide_stalls_and_traps(guide: ItemGuide) -> None:
    for stall, (lvl, _x, loot) in STALLS.items():
        for i, _w in loot:
            guide.put(
                i, "get", f"'steal {stall}', thieving {lvl}: " + _rooms_listing("stalls", stall)
            )
    for prey, (trap, lvl, _t, _x, loot) in HUNT.items():
        guide.put(trap, "use", f"'settrap {prey}', hunter {lvl}")
        for i in loot:
            guide.put(i, "get", f"'settrap {prey}', hunter {lvl}")
    for i, _w in NEST_LOOT:
        guide.put(i, "get", "bird's nests, a rare find while chopping trees")


@guide_rows.listen(order=50)
def _guide_rewards(guide: ItemGuide) -> None:
    for i, d in SEEDS.items():
        if d[0] != "tree":
            guide.put(i, "use", "'deposit seeds' for your gardeners to plant")
    for i in BARROWS_GEAR:
        guide.put(i, "get", "the Barrows chest ('loot' after all six brothers)")
    for i in DEFENDER_ORDER:
        guide.put(
            i,
            "get",
            "cyclopes in the Warriors' Guild, one tier at a time"
            + (", 1 in 100" if i == "dragon defender" else ", 1 in 5"),
        )
    for i in SLAYER_REWARDS:
        guide.put(i, "get", f"'slayerbuy {i}' in Edgeville, {SLAYER_REWARDS[i][0]} points")


_FOUND = (
    ("bird's nest", "chopping trees, a rare find"),
    ("bird's nest", "Wyson in Falador Park, one for each mole claw or skin"),
    ("bird's nest", "the bird table at your house"),
    ("egg", "'collect' at Lumbridge Farm"),
    ("wool", "'shear' the sheep at Lumbridge Farm or the cow field"),
    ("fire cape", "win the Fight Caves"),
    ("infernal cape", "win the Inferno"),
    ("pharaoh's sceptre", "'plunder' the last room in Sophanem, rare"),
    ("rotten food", "a ghast's touch spoils the food you carry"),
    ("fused ring", "'fuse <ring> with <ring>' at your ring workbench"),
    ("death rune", "the Barrows chest"),
    ("chaos rune", "the Barrows chest"),
    ("nature rune", "the Barrows chest"),
)


@guide_rows.listen(order=70)
def _guide_found(guide: ItemGuide) -> None:
    for s in SKILLS:
        guide.put(
            f"{s} cape",
            "get",
            f"'skillcape {s}' in Draynor Village at level 99, {SKILLCAPE_PRICE:,} coins",
        )
    for burnt in [row[1] for row in RAW_TO_COOKED.values()]:
        guide.put(burnt, "get", "food that burns while you cook")
    for i, text in _FOUND:
        guide.put(i, "get", text)
    starter = Player("guide")
    for i in [*starter.inventory, *filter(None, starter.equipment.values())]:
        guide.put(i, "get", "you start with it")


@guide_rows.listen(order=80)
def _guide_materials(guide: ItemGuide) -> None:
    casts = {}
    for n, s in SPELLS.items():
        for rune in s["runes"]:
            casts.setdefault(rune, []).append(n)
    for rune, spells in casts.items():
        guide.put(rune, "use", "spells: " + ", ".join(spells))
    for needs, title in (
        ({n: row[1] for n, row in FURNITURE.items()}, "furniture"),
        ({n: row[2] for n, row in HOUSE_UPGRADES.items()}, "house upgrades"),
    ):
        parts = {}
        for n, row in needs.items():
            for i, q in row.items():
                parts.setdefault(i, []).append(f"{n} {q}")
        for i, names in parts.items():
            guide.put(i, "use", f"{title} ('build <name>'): " + ", ".join(names))
    for kind, row in CONTRACTS.items():
        guide.put(row[1], "use", f"{kind} carpentry contracts")


def _tool_use(tool: str | None) -> str | None:
    if tool in TOOL_SKILL:
        return TOOL_SKILL[tool]
    if tool in [k for k, _n in FISH_SPOTS.values()]:
        return "fishing: " + ", ".join(
            f[0] for t, fish in FISH.items() if FISH_SPOTS[t][0] == tool for f in fish
        )
    return _TOOL_USES.get(tool)


@guide_rows.listen(order=90)
def _guide_item_uses(guide: ItemGuide) -> None:
    for i, d in ITEMS.items():
        if "log_fm_xp" in d:
            guide.put(
                i,
                "use",
                f"'light {i}' for firemaking XP; 'bonfire {i}' burns "
                f"{BONFIRE_LOGS} for extra hitpoints over {BONFIRE_KILLS[i]} kills",
            )
        if "bury" in d:
            guide.put(i, "use", f"'bury {i}' or 'worship {i}' at the Ectofuntus, for prayer XP")
        use = _tool_use(d.get("tool"))
        if use:
            guide.put(i, "use", use)
        if i in AMMO:
            guide.put(
                i, "use", "ammunition for " + ("bows" if AMMO[i][0] == "arrow" else "crossbows")
            )
        elif d.get("equip"):
            guide.put(i, "use", f"'equip {i}'")
        if i in POTIONS:
            guide.put(i, "use", f"'drink {i}'")
        elif d.get("heal"):
            guide.put(i, "use", f"'eat {i}', heals {d['heal']}")


@guide_rows.listen(order=100)
def _guide_quests_and_pets(guide: ItemGuide) -> None:
    for i, uses in _OTHER_USES.items():
        for u in uses:
            guide.put(i, "use", u)
    for table, part in ((QUEST_NEEDS, "use"), (QUEST_GIVES, "get")):
        for q, items in table.items():
            for i in items:
                guide.put(i, part, quest_note(q))
    for boss, pet in PETS.items():
        guide.put(pet, "get", f"{boss}, about 1 in {round(1 / PET_CHANCE)} kills")


@guide_rows.listen(order=120)
def _guide_grace_and_exchange(guide: ItemGuide) -> None:
    guide.put("mark of grace", "get", f"one finished rooftop lap in {round(1 / MARK_CHANCE)}")
    for s, (n, _slot) in GRACE.items():
        guide.put(f"graceful {s}", "get", f"Grace in Burthorpe, {n} marks of grace")
    for i, d in ITEMS.items():
        if i != "coins" and not d.get("no_ge"):
            guide.put(i, "get", f"Grand Exchange, {d['value']:,} coins, once you have had one")


def _item_guide(item: str) -> dict[str, list[str]]:
    if not _GUIDE:
        guide = ItemGuide()
        guide_rows(guide)
        _GUIDE.update(guide.rows)
    return _GUIDE.get(item)


_GUIDE_TITLES = (("get", "Get it"), ("make", "Make it"), ("use", "Use it"))


def guide_lines(item: str, only: str | None = None, most: int = 8) -> list[tuple[str, str]]:
    """['Get it: ...'] for the panel and for 'examine'."""
    g, out = _item_guide(item), []
    for part, title in _GUIDE_TITLES:
        rows = g[part]
        if only and part != only:
            continue
        if part == "use" and not rows:
            rows = ["nothing but selling it"]
        for row in rows[:most]:
            out.append((title, row))
        if len(rows) > most:
            out.append((title, f"and {len(rows) - most} more"))
    return out


def say_guide(item: str, only: str | None = None) -> None:
    last = None
    for title, row in guide_lines(item, only):
        if title != last:
            say(f"  {title}:", "gold")
        last = title
        say(f"   - {row}", "white")


@command("use")
def cmd_use(p: Player, arg: str) -> None:
    want = arg.strip().lower()
    if not want:
        say("Use what? 'use <item>' lists what an item is for.", "grey")
        return
    item = want if want in ITEMS else resolve_named(want, p.inventory)
    if item is ASKED:
        return
    if not item:
        item = resolve_named(want, ITEMS)
        if item is ASKED:
            return
    if not item:
        say(f"No such item: {want}.")
        return
    say(f"{item} (you have {p.count(item):,})", "bwhite")
    say_guide(item, "use")

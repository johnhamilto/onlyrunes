"""What the item guide says about each item, one listener for each kind of source or use.

Everything that has a table is read from it, so new shops, drops and recipes appear by
themselves. What only exists in code (one-off finds and uses) is listed here."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.gear import AMMO
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BARROWS_GEAR,
    FISH,
    HOUSE_UPGRADES,
    ITEMS,
    MONSTERS,
    PETS,
    POTIONS,
    RAW_TO_COOKED,
    ROCKS,
    ROOMS,
    SHOPS,
    SPELLS,
    TREES,
    Room,
)
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.house.building import FURNITURE
from onlyrunes.systems.house.contracts import CONTRACTS
from onlyrunes.systems.quests.journal import quest_note
from onlyrunes.systems.records.defenders import DEFENDER_ORDER
from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.records.pets import PET_CHANCE
from onlyrunes.systems.records.quest_items import QUEST_GIVES, QUEST_NEEDS
from onlyrunes.systems.records.recipes import all_recipes
from onlyrunes.systems.skills.farming import SEEDS
from onlyrunes.systems.skills.firemaking import BONFIRE_KILLS, BONFIRE_LOGS
from onlyrunes.systems.skills.fishing import FISH_SPOTS
from onlyrunes.systems.skills.graceful import MARK_CHANCE
from onlyrunes.systems.skills.hunter import HUNT
from onlyrunes.systems.skills.jewellery import GEM_CUT
from onlyrunes.systems.skills.nests import NEST_LOOT
from onlyrunes.systems.skills.skillcapes import SKILLCAPE_PRICE
from onlyrunes.systems.skills.slayer import SLAYER_REWARDS
from onlyrunes.systems.skills.thieving import STALLS
from onlyrunes.systems.skills.tools import TOOL_SKILL
from onlyrunes.systems.world.energy import GRACE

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


def _rooms_with(test: Callable[[Room], object], most: int = 4) -> str:
    names: list[str] = []
    for r in ROOMS.values():
        if test(r) and r["name"] not in names:
            names.append(r["name"])
    return ", ".join(names[:most]) + (" and more" if len(names) > most else "")


def _rooms_selling(shop: str) -> str:
    return _rooms_with(lambda r: r.get("shop") == shop)


def _odds(chance: float) -> str:
    if chance >= 1:
        return "always"
    return f"1 in {max(2, round(1 / chance)):,}" if chance < 0.67 else "often"


def _materials(needs: dict[str, int]) -> str:
    return " + ".join(f"{q:,} {i}" for i, q in needs.items())


@guide_rows.listen(order=0)
def _guide_recipes(guide: ItemGuide) -> None:
    smith: dict[str, list[str]] = {}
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
        where = _rooms_selling(key)
        for i, cost in stock.items():
            if where:
                guide.put(i, "get", f"shop: {where}, {cost:,} coins")
    homes: dict[str, str] = {}
    for r in ROOMS.values():
        for m in r.get("monsters") or []:
            homes.setdefault(m, r["name"])
    drops: dict[str, list[tuple[float, str]]] = {}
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
    for prey, (trap, lvl, _t, _xp, caught) in HUNT.items():
        guide.put(trap, "use", f"'settrap {prey}', hunter {lvl}")
        for i in caught:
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
    casts: dict[str, list[str]] = {}
    for n, s in SPELLS.items():
        for rune in s["runes"]:
            casts.setdefault(rune, []).append(n)
    for rune, spells in casts.items():
        guide.put(rune, "use", "spells: " + ", ".join(spells))
    for needs, title in (
        ({n: row[1] for n, row in FURNITURE.items()}, "furniture"),
        ({n: row[2] for n, row in HOUSE_UPGRADES.items()}, "house upgrades"),
    ):
        parts: dict[str, list[str]] = {}
        for n, row in needs.items():
            for i, q in row.items():
                parts.setdefault(i, []).append(f"{n} {q}")
        for i, names in parts.items():
            guide.put(i, "use", f"{title} ('build <name>'): " + ", ".join(names))
    for kind, contract in CONTRACTS.items():
        guide.put(contract[1], "use", f"{kind} carpentry contracts")


def _tool_use(tool: str | None) -> str | None:
    if tool is None:
        return None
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

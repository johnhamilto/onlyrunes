"""Suggest."""

from __future__ import annotations

import copy
import difflib
import json
import re
from collections.abc import Callable
from typing import Any

from onlyrunes.content.quests.animal_magnetism import AVA_DEVICES, ava_short
from onlyrunes.content.toa.puzzles import BABOONS, puzzle
from onlyrunes.content.toa.state import INVOCATIONS, toa
from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player, house_perk, racked
from onlyrunes.core.tables import (
    BATCHABLE,
    COOK_XP,
    EFFECT_NOTES,
    FIRE_LEVELS,
    FISH,
    HANDLERS,
    HERBS,
    HOUSE_UPGRADES,
    ITEMS,
    MONSTERS,
    NPC_NAMES,
    PETS,
    PICKPOCKET,
    POTIONS,
    PRAYERS,
    RAW_TO_COOKED,
    ROCKS,
    ROOMS,
    RUNECRAFT,
    SHOPS,
    SMELT,
    SMITH_BARS,
    SMITH_METAL_LVL,
    SPELLS,
    TRAVEL_HUBS,
    TREES,
)
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.combat.autofight import brothers_left
from onlyrunes.systems.combat.boss_access import boss_auto_block, boss_kills, has_unlock
from onlyrunes.systems.economy.shops import resale
from onlyrunes.systems.house.building import FURNITURE, SAW
from onlyrunes.systems.house.cape_rack import CAPE_PERKS
from onlyrunes.systems.house.contracts import CARPENTER_SHOP, CARPENTERS, CONTRACTS, job_text
from onlyrunes.systems.house.dungeon import keepable
from onlyrunes.systems.house.portal import portal_rooms
from onlyrunes.systems.house.upgrades import MOUNT_COST, MOUNT_KILLS, room_view, upgrade_short
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.collection_log import LOG_SECTIONS, log_count, log_pages
from onlyrunes.systems.saves import clean_macros
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, TAN_HIDES
from onlyrunes.systems.skills.farming import SEEDS, crop_name, patch_state, plant_xp
from onlyrunes.systems.skills.firemaking import BONFIRE_KILLS, BONFIRE_LOGS
from onlyrunes.systems.skills.fletching import FLETCH_AMMO, FLETCH_CUT, FLETCH_STRING, ammo_mats
from onlyrunes.systems.skills.gardeners import GARDENERS
from onlyrunes.systems.skills.hunter import HUNT
from onlyrunes.systems.skills.jewellery import ENCHANT, GEM_CUT, JEWELLERY
from onlyrunes.systems.skills.potions import brew_needs
from onlyrunes.systems.skills.prayer import in_book, prayer_words
from onlyrunes.systems.skills.slayer import SLAYER_REWARDS
from onlyrunes.systems.skills.slayer_unlocks import AUTO_TOGGLES
from onlyrunes.systems.skills.smithing import smelt_needs
from onlyrunes.systems.skills.thieving import STALLS
from onlyrunes.systems.skills.tools import smith_level
from onlyrunes.systems.world.energy import GRACE
from onlyrunes.systems.world.maps import TRAVEL_NAMES
from onlyrunes.systems.world.walking import GOTO_SERVICES, bfs_path
from onlyrunes.web.status import HIDDEN_VERBS
from onlyrunes.web.verbs import COMBAT_VERBS, READ_ONLY, VERB_HELP, VERB_PLACE, canonical_verb


def _recipe(p: Player, skill: str, level: int, mats: dict[str, int], xp: float) -> tuple[str, bool]:
    """(note, usable) for something made from materials you carry."""
    if p.lvl(skill) < level:
        return f"Needs {skill} {level}", False
    short = [f"{q - p.count(i):,} more {i}" for i, q in mats.items() if p.count(i) < q]
    if short:
        return "Needs " + ", ".join(short), False
    times = min(p.count(i) // q for i, q in mats.items())
    uses = ", ".join(f"{q} {i}" for i, q in mats.items())
    return (f"Uses {uses}. You can make {times:,}. {int(xp * XP_RATE):,} XP each", True)


def _have(
    p: Player, names: dict[str, Any] | list[str], note: Callable[..., Any] | None = None
) -> list[tuple[str, str, bool]]:
    return [
        (i, note(i) if note else f"You have {p.count(i):,}", True)
        for i in sorted(names)
        if p.count(i)
    ]


def _alch_pool(p: Player, name: str | None = None) -> list[tuple[str, str, bool]]:
    """What you could turn into coins, and for how much each."""
    s = SPELLS[name or ("high alchemy" if p.lvl("magic") >= 55 else "low alchemy")]
    return [
        (
            f"{name} {i}" if name else i,
            f"{max(1, int(ITEMS[i]['value'] * s['ratio'])):,} coins each. You have {p.count(i):,}",
            p.lvl("magic") >= s["lvl"],
        )
        for i in sorted(p.inventory)
        if i != "coins" and i in ITEMS
    ]


def _spell_pool(p: Player, combat_only: bool) -> list[tuple[str, str, bool]]:
    out = []
    for n, s in SPELLS.items():
        if s.get("book", "standard") != p.spellbook or (combat_only and s["type"] != "combat"):
            continue
        ok = p.lvl("magic") >= s["lvl"]
        runes = ", ".join(f"{q} {r}" for r, q in s["runes"].items())
        if s["type"] == "alch":  # needs an item: offer the ones you hold
            out += _alch_pool(p, n)
            continue
        out.append((n, runes if ok else f"Needs magic {s['lvl']}", ok))
    return out


def _monster_note(m: str) -> str:
    d = MONSTERS[m]
    weak = d.get("weakness") or d.get("weak")
    return f"Level {d.get('level', '?')}, {d['hp']} hitpoints, max hit {d['max_hit']}" + (
        f", weak to {weak}" if weak else ""
    )


def command_pool(p: Player, verb: str) -> list[tuple[str, str, bool]] | None:
    """What can follow this verb, or None if it takes nothing."""
    r = room_view(p)
    inv = p.inventory
    lv = p.lvl
    if verb == "go":
        return [(d, ROOMS[t]["name"], True) for d, t in r["exits"].items() if t in ROOMS]
    if verb == "goto":
        seen = p.seen | {p.location}
        names = {ROOMS[k]["name"].lower() for k in seen if k in ROOMS}
        return [(s, "The nearest one you know", True) for s in GOTO_SERVICES] + [
            (n, "You have been there", True) for n in sorted(names)
        ]
    if verb == "travel":
        out = []
        for n in TRAVEL_NAMES:
            to = ROOMS.get(TRAVEL_HUBS.get(n.lower()))
            if not to:
                continue
            lock = to.get("qlock")
            shut = (
                "Needs membership"
                if to.get("members") and not p.members
                else "Locked by a quest"
                if lock and quest_stage(p, lock[0]) not in lock[1]
                else ""
            )
            out.append((n.lower(), shut, not shut))
        return out
    if verb == "stats":
        return [(s, f"Level {lv(s)}", True) for s in SKILLS]
    if verb in ("inventory", "drop", "deposit"):
        return (
            [("seeds", "All your seeds, for the gardeners", True)]
            if verb == "deposit" and any(i in SEEDS for i in inv)
            else []
        ) + _have(
            p,
            inv,
            lambda i: (
                f"You have {p.count(i):,}, worth {ITEMS.get(i, {}).get('value', 0) * p.count(i):,}"
            ),
        )
    if verb == "sell":
        return _have(
            p,
            [i for i in inv if i != "coins"],
            lambda i: (
                f"The shop pays {max(1, int(ITEMS.get(i, {}).get('value', 1) * 0.4)):,}"
                f" each. You have {p.count(i):,}"
            ),
        )
    if verb == "withdraw":
        return [(i, f"{q:,} in the bank", True) for i, q in sorted(p.bank.items()) if q > 0]
    if verb == "buy":
        stock = SHOPS.get(r.get("shop"), {})
        return [(i, f"Costs {c:,}", p.coins >= c) for i, c in stock.items()]
    if verb == "ge":
        return [("buy", "ge buy <item> [n]", True), ("sell", "ge sell <item> [n|all]", True)]
    if verb == "ge buy":
        return [
            (i, f"Costs {d['value']:,}", p.coins >= d["value"])
            for i, d in sorted(ITEMS.items())
            if i in p.owned and i != "coins" and not d.get("no_ge")
        ]
    if verb == "alch":
        return _alch_pool(p)
    if verb == "ge sell":
        return _have(
            p,
            [i for i in inv if i != "coins" and i in ITEMS],
            lambda i: f"Sells for {resale(i):,} each. You have {p.count(i):,}",
        )
    if verb == "log":
        done = lambda items: f"{log_count(p, items)}/{len(items)} found"
        return (
            [
                (
                    s,
                    done(
                        {i for g in log_pages().values() if g["section"] == s for i in g["items"]}
                    ),
                    True,
                )
                for s in LOG_SECTIONS
            ]
            + [("missing", "Pages closest to done", True), ("recent", "Your latest finds", True)]
            + [(n, done(g["items"]), True) for n, g in log_pages().items()]
        )
    if verb == "use":
        return _have(p, inv)
    if verb == "examine":
        near = [m for m in room_monsters(p) if m in MONSTERS]
        return (
            [(m, _monster_note(m), True) for m in near]
            + _have(p, inv)
            + [(i, f"Worth {d['value']:,}", True) for i, d in sorted(ITEMS.items()) if i not in inv]
        )
    if verb == "equip":
        out = []
        for i in sorted(inv):
            eq = ITEMS.get(i, {}).get("equip")
            if eq:
                need = [f"{n} {s}" for s, n in (eq.get("req") or {}).items() if lv(s) < n]
                out.append(
                    (
                        i,
                        "Needs " + ", ".join(need) if need else f"Goes in your {eq['slot']} slot",
                        not need,
                    )
                )
        return out
    if verb == "unequip":
        return [(s, i, True) for s, i in p.equipment.items() if i]
    if verb == "eat":
        full = p.hp >= p.max_hp
        return [
            (
                i,
                "You are at full health"
                if full
                else f"Heals {ITEMS[i]['heal']}. You have {p.count(i):,}",
                not full,
            )
            for i in foods_carried(p)
        ]
    if verb == "drink":
        return _have(
            p,
            [i for i in inv if ITEMS.get(i, {}).get("potion")],
            lambda i: (
                f"You have {p.count(i):,}" + (f": {EFFECT_NOTES[i]}" if i in EFFECT_NOTES else "")
            ),
        )
    if verb == "style":
        return [(s, "", True) for s in ("melee", "ranged", "magic", "stab", "slash", "crush")]
    if verb == "gear":
        return [(s, "", True) for s in ("melee", "ranged", "magic")]
    if verb == "train":
        return [(s, "", True) for s in ("attack", "strength", "defence", "shared")]
    if verb == "autoeat":
        return [("on", "", True), ("off", "", True)]
    if verb == "automap":
        return [("off", "", True), ("compass", "", True), ("full", "", True)]
    if verb == "pray":
        altar = bool(r.get("prayer_altar"))
        return (
            [("recharge", "" if altar else "No altar here", altar)]
            + [
                (n, f"Prayer {v[0]}: {prayer_words(n)}", lv("prayer") >= v[0])
                for n, v in PRAYERS.items()
                if in_book(p, n)
            ]
            + [
                (
                    b,
                    "Change prayer book",
                    p.location == "senntisten" or house_perk(p, "chapel altar"),
                )
                for b in ("curses", "normal")
                if quest_stage(p, "temple_senntisten") == "complete" and b != p.prayer_book
            ]
        )
    if verb == "raid":
        return [
            ("start", "Begin at the lobby", p.location == "toa_lobby"),
            ("leave", "End the raid", bool(p.raid)),
        ]
    if verb == "invoke":
        return [("none", "Clear them all", True)] + [
            (n, f"+{lvl}{' (on)' if n in toa(p)['inv'] else ''}: {text}", True)
            for n, (lvl, _g, text) in INVOCATIONS.items()
        ]
    if verb in ("turn", "fill", "empty", "pour", "press", "accuse"):
        path, z = puzzle(p)
        return (
            []
            if not path
            else [
                (n, "", True)
                for n in {
                    "turn": list(z.get("mirrors", [])),
                    "press": [str(n) for n in range(1, 10)],
                    "accuse": list(BABOONS),
                }.get(verb, ["small", "big"])
            ]
        )
    if verb == "ritual":
        return []
    if verb == "cast":
        return _spell_pool(p, False)
    if verb == "autocast":
        return _spell_pool(p, True)
    if verb == "dig" and p.location == "barrows_mounds":
        return [
            (
                "auto",
                "Fight every brother left",
                not any(boss_auto_block(p, b) for b in brothers_left(p)),
            )
        ] + [(b.split()[0], "", True) for b in brothers_left(p)]
    if verb == "fight":
        return [(m, _monster_note(m), True) for m in room_monsters(p) if m in MONSTERS]
    if verb == "talk":
        npc = r.get("npc") or []
        return [
            (NPC_NAMES[k].lower(), "", True)
            for k in (npc if isinstance(npc, list) else [npc])
            if k in NPC_NAMES
        ]
    if verb == "task":
        ring = has_unlock(p, "slayer ring")
        return [
            ("go", "Teleport to your task" if ring else "Needs the slayer ring", ring),
            ("new", "Get a new task" if ring else "Needs the slayer ring", ring),
        ]
    if verb == "auto":
        return [
            (f"{k} {s}", "" if has_unlock(p, u) else "Not unlocked yet", has_unlock(p, u))
            for k, u in AUTO_TOGGLES.items()
            for s in ("on", "off")
        ]
    if verb == "slayerbuy":
        return [
            (
                n,
                "Already yours" if has_unlock(p, n) else f"{c} points: {d}",
                p.slayer_points >= c and not has_unlock(p, n),
            )
            for n, (c, d) in SLAYER_REWARDS.items()
        ]

    def gather(rows: list[tuple[str, int, int]], skill: str) -> list[tuple[str, str, bool]]:
        return [
            (
                n,
                f"{int(xp * XP_RATE):,} {skill} XP"
                if lv(skill) >= need
                else f"Needs {skill} {need}",
                lv(skill) >= need,
            )
            for n, need, xp in rows
        ]

    trees = [(t, TREES[t][1], TREES[t][2]) for t in r.get("trees", [])]
    if verb == "chop":
        return gather(trees, "woodcutting")
    if verb == "cut":
        return gather(trees, "woodcutting") + [
            (g, *_recipe(p, "crafting", need, {un: 1}, xp)) for un, (g, need, xp) in GEM_CUT.items()
        ]
    if verb == "mine":
        return gather([(k, ROCKS[k][1], ROCKS[k][2]) for k in r.get("rocks", [])], "mining")
    if verb == "fish":
        return gather(
            [
                (f.replace("raw ", ""), need, xp)
                for t in r.get("fish_tools", [])
                for f, need, xp in FISH[t]
            ],
            "fishing",
        )
    if verb == "pickpocket":
        return gather(
            [(t, *PICKPOCKET[t][:2]) for t in r.get("pickpocket", []) if t in PICKPOCKET],
            "thieving",
        )
    if verb == "steal":
        return gather([(t, *STALLS[t][:2]) for t in r.get("stalls", []) if t in STALLS], "thieving")
    if verb == "pick":
        return [(i, "", True) for i in r.get("pick", [])]
    if verb == "harvest":
        out = []
        for t in r.get("patches", []):
            crop = p.farm.get(f"{p.location}:{t}")
            ready = bool(crop) and patch_state(p, crop)[0]
            out.append(
                (t, "Ready" if ready else "Still growing" if crop else "Nothing planted", ready)
            )
        return out
    if verb == "cook":
        return [
            (i, *_recipe(p, "cooking", RAW_TO_COOKED[i][2], {i: 1}, xp))
            for i, xp in COOK_XP.items()
            if i in RAW_TO_COOKED
        ]
    if verb == "rack":
        return [("all", "Every skill cape you carry", True)] + [
            (s, CAPE_PERKS[s], True) for s in SKILLS if p.has(f"{s} cape")
        ]
    if verb == "unrack":
        return [(s, CAPE_PERKS[s], True) for s in racked(p)]
    if verb == "grace":
        return [
            (s, f"{n} marks. You have {p.count('mark of grace')}", p.has("mark of grace", n))
            for s, (n, _slot) in GRACE.items()
        ]
    if verb == "pet":
        return [("off", "Walk alone", True)] + [
            (i, "", True) for i in PETS.values() if p.has(i) or p.bank.get(i)
        ]
    if verb == "bonfire":
        return [
            (
                i,
                *_recipe(
                    p,
                    "firemaking",
                    FIRE_LEVELS.get(i, 1),
                    {i: BONFIRE_LOGS},
                    BONFIRE_LOGS * ITEMS[i]["log_fm_xp"],
                ),
            )
            for i in BONFIRE_KILLS
        ]
    if verb == "light":
        return [
            (i, *_recipe(p, "firemaking", FIRE_LEVELS.get(i, 1), {i: 1}, d["log_fm_xp"]))
            for i, d in ITEMS.items()
            if "log_fm_xp" in d
        ]
    if verb in ("bury", "worship"):
        return [
            (i, *_recipe(p, "prayer", 1, {i: 1}, d["bury"][1] * (2.5 if verb == "worship" else 1)))
            for i, d in ITEMS.items()
            if "bury" in d
        ]
    if verb == "smelt":
        return [
            (b, *_recipe(p, "smithing", need, smelt_needs(p, b), xp))
            for b, (_o, need, xp) in SMELT.items()
        ]
    if verb == "smith":
        return [
            (
                f"{m} {k}",
                *_recipe(p, "smithing", smith_level(m, k), {f"{m} bar": n}, n * (12 + base // 3)),
            )
            for m, base in SMITH_METAL_LVL.items()
            for k, n in SMITH_BARS.items()
            if f"{m} {k}" in ITEMS
        ]
    if verb == "craft":
        return [
            (n, *_recipe(p, "crafting", need, {mat: q}, xp))
            for n, (mat, q, need, xp) in CRAFT_RECIPES.items()
        ] + [
            (n, *_recipe(p, "crafting", need, {"gold bar": 1, **({gem: 1} if gem else {})}, xp))
            for n, (gem, need, xp) in JEWELLERY.items()
            if r.get("furnace")
        ]
    if verb == "fletch":
        return [
            (b, *_recipe(p, "fletching", need, {logs: 1}, xp))
            for logs, bows in FLETCH_CUT.items()
            for b, need, xp in bows
        ] + (
            [
                (n, *_recipe(p, "fletching", d[0], ammo_mats(n), d[3]))
                for n, d in FLETCH_AMMO.items()
            ]
            if house_perk(p, "fletching bench")
            else []
        )
    if verb == "string":
        return [
            (b, *_recipe(p, "fletching", need, {un: 1, "bow string": 1}, xp))
            for un, (b, need, xp) in FLETCH_STRING.items()
        ]
    if verb == "spin":
        return _have(p, ["wool", "flax"])
    if verb == "tan":
        return _have(
            p, TAN_HIDES, lambda i: f"{TAN_HIDES[i][1]} coins each. You have {p.count(i):,}"
        )
    if verb == "clean":
        return [
            (g, *_recipe(p, "herblore", need, {g: 1}, xp)) for g, (_h, need, xp) in HERBS.items()
        ]
    if verb == "brew":
        return [
            (n, *_recipe(p, "herblore", d["lvl"], brew_needs(n), d["xp"]))
            for n, d in POTIONS.items()
        ]
    if verb == "enchant":
        return [
            (b, *_recipe(p, "magic", need, {b: 1, **runes}, xp))
            for b, (_m, need, xp, runes) in ENCHANT.items()
        ]
    if verb in ("plant", "farm"):
        here = r.get("patches", [])
        return (
            [(t, "Plant, water or pick this patch", True) for t in here] if verb == "farm" else []
        ) + [
            (
                i if verb == "plant" else crop_name(i),
                *_recipe(p, "farming", d[1], {i: 1}, plant_xp(i)),
            )
            for i, d in SEEDS.items()
        ]
    if verb == "hire":
        who = GARDENERS.get(p.location)
        return (
            [
                (
                    "gardener",
                    f"{who[0]}: farming {who[1]}, {who[2]:,} coins",
                    lv("farming") >= who[1] and p.coins >= who[2],
                )
            ]
            if who
            else []
        )
    if verb == "wyson":
        return [("all", "Trade every mole part you carry", True)]
    if verb == "saw":
        return _have(p, SAW, lambda i: f"{SAW[i][1]} coins each. You have {p.count(i):,}")
    if verb == "build":
        return [
            (n, *_recipe(p, "construction", need, mats, xp))
            for n, (need, mats, xp, _d) in FURNITURE.items()
        ] + [
            (n, "Needs " + ", ".join(sum(short, [])) if any(short) else d[4], not any(short))
            for n, d in HOUSE_UPGRADES.items()
            if n not in p.house
            for short in [upgrade_short(p, n)]
        ]
    if verb in ("upgrades", "upgrade"):
        return [(n, "Built" if n in p.house else d[4], True) for n, d in HOUSE_UPGRADES.items()]
    if verb == "dummy":
        return [(m, "", True) for m in (p.kill_log or MONSTERS)]
    if verb == "portal":
        return [(b, "", True) for b in portal_rooms(p)]
    if verb == "mount":
        return [
            (
                b,
                "Up already" if b in p.home["mounted"] else f"{MOUNT_COST:,} coins",
                b not in p.home["mounted"],
            )
            for b in MONSTERS
            if MONSTERS[b].get("boss") and boss_kills(p, b) >= MOUNT_KILLS
        ]
    if verb == "dungeon":
        return [(m, "", True) for m in keepable(p)] + [
            (f"remove {m}", "Let it go", True) for m in p.home["monsters"]
        ]
    if verb == "fuse":
        rings = [
            i
            for i in p.inventory
            if i != "fused ring" and (ITEMS.get(i, {}).get("equip") or {}).get("slot") == "ring"
        ]
        return [(f"{x} with {y}", "", True) for n, x in enumerate(rings) for y in rings[n + 1 :]]
    if verb == "craftrune" and house_perk(p, "rune altar"):
        return [
            (
                n[:-5],
                "" if p.lvl("runecrafting") >= d[0] else f"Needs runecrafting {d[0]}",
                p.lvl("runecrafting") >= d[0],
            )
            for n, d in RUNECRAFT.items()
        ]
    if verb == "ava":
        return [
            (d, "Needs " + ", ".join(short) if short else "Ready to make", not short)
            for d in AVA_DEVICES
            for short in [ava_short(p, d)]
        ]
    if verb == "contract":
        job = p.carpentry["job"]
        office = p.location in CARPENTERS
        return (
            [("new", "Get a job", office and not job)]
            + [
                (
                    f"new {t}",
                    f"{d[1]}s" if p.lvl("construction") >= d[0] else f"Needs construction {d[0]}",
                    office and not job and p.lvl("construction") >= d[0],
                )
                for t, d in CONTRACTS.items()
            ]
            + [
                ("go", job_text(job) if job else "No job yet", bool(job)),
                (
                    "fix",
                    job_text(job) if job else "No job yet",
                    bool(job) and job["town"] == p.location,
                ),
                ("drop", "Give up the job", bool(job)),
                ("shop", "Spend carpenter points", True),
            ]
            + [
                (f"buy {i}", f"{c} points: {d}", office and p.carpentry["points"] >= c)
                for i, (c, d) in CARPENTER_SHOP.items()
            ]
        )
    if verb == "settrap":
        return [(n, *_recipe(p, "hunter", h[1], {h[0]: 1}, h[3])) for n, h in HUNT.items()]
    return None


def _amounts_for(verb: str) -> tuple[bool, bool, bool]:
    """(takes a number, takes 'all', amount may come first)"""
    if verb in BATCHABLE:
        return True, True, True
    if verb == "ge sell":
        return True, True, False
    if verb in ("drop", "deposit", "withdraw", "fight"):
        return True, True, False
    return verb in ("ge buy", "buy", "sell"), False, False


def _suggest(p: Player, text: str) -> dict[str, Any]:
    spans, out = [], {"spans": [], "suggest": [], "hint": "", "ghost": ""}
    whole = " ".join(text.lower().split())
    if " " in whole and whole in ROOMS[p.location]["exits"]:  # 'frozen door'
        out["spans"] = [[text, "verb"]]
        out["hint"] = "Go to " + ROOMS[ROOMS[p.location]["exits"][whole]]["name"]
        return out
    low = text.lower()
    lead = len(low) - len(low.lstrip())
    body = low[lead:]
    if not body:
        return out

    def finish(
        cands: list[tuple[str, str, bool]], base: str, hint: str, more: str = "", ghost: bool = True
    ) -> dict[str, Any]:
        """cands: [(name, note, ok)]; base: the text they replace."""
        out["spans"] = [[text[a:b], k] for a, b, k in spans if b > a]
        out["hint"] = hint
        out["suggest"] = [[base + n + more, n, bool(ok)] for n, _note, ok in cands[:8]]
        first = out["suggest"][0][0] if out["suggest"] else ""
        if (
            ghost
            and not low[-1:].isspace()
            and first.startswith(low)
            and first.strip() != low.strip()
        ):
            out["ghost"] = first[len(low) :].rstrip()
        return out

    if lead:
        spans.append((0, lead, ""))
    fighting = p.combat is not None
    exits = ROOMS[p.location]["exits"]
    verb = body.split()[0]
    vend = lead + len(verb)
    if fighting:
        known = verb in COMBAT_VERBS or verb in HANDLERS
        verbs = [(v, VERB_HELP.get(v, ""), True) for v in COMBAT_VERBS]
    else:
        known = verb in HANDLERS or verb in DIRECTIONS or verb in exits
        first_names = [v for v in VERB_HELP if v in HANDLERS]
        others = sorted(set(HANDLERS) - HIDDEN_VERBS - set(first_names) - {"?"})
        verbs = (
            [(e, "Go to " + ROOMS[t]["name"], True) for e, t in exits.items() if t in ROOMS]
            + [(v, VERB_HELP[v], True) for v in first_names]
            + [(v, "", True) for v in others]
        )
    base_verb = canonical_verb(verb)

    # --- still typing the verb ---
    if len(body) == len(verb):
        hits = [v for v in verbs if v[0].startswith(verb) and v[0] != verb]
        # an alias suggests its main name only once ('inv' -> inventory)
        seen, short = set(), []
        for v in hits:
            key = v[0] if fighting else canonical_verb(v[0])
            if key not in seen:
                seen.add(key)
                short.append(v)
        place = VERB_PLACE.get(base_verb) if known else None
        missing = place and not fighting and not place[0](p, room_view(p))
        spans.append(
            (lead, vend, "warn" if missing else "verb" if known else "part" if hits else "bad")
        )
        if known:
            if verb in exits and exits[verb] in ROOMS and not fighting:
                hint = "Go to " + ROOMS[exits[verb]]["name"]
            elif missing:
                hint = f"No {place[1]} here"
            else:
                hint = VERB_HELP.get(base_verb, "")
        elif short:
            hint = short[0][1] if len(short) == 1 else ""
        else:
            close = difflib.get_close_matches(verb, [v[0] for v in verbs], 1, 0.65)
            short = [v for v in verbs if v[0] in close][:1]
            hint = "Not a command" + (f". Did you mean {close[0]}?" if close else "")
        if (
            known
            and len(verb) > 1
            and base_verb != "inventory"
            and verb not in DIRECTIONS
            and verb not in exits
        ):
            # a complete verb: show what can follow it
            nexts = sorted(command_pool(p, base_verb) or [], key=lambda c: not c[2])[:6]
            finish(nexts, low.rstrip() + " ", hint, ghost=False)
            out["suggest"] += [[low[:lead] + v[0], v[0], True] for v in short][: 8 - len(nexts)]
            return out
        return finish(short, low[:lead], hint, ghost=not known)

    # --- the rest of the command ---
    place = VERB_PLACE.get(base_verb)
    missing = place and not fighting and not place[0](p, room_view(p))
    spans.append((lead, vend, "warn" if missing else "verb" if known else "bad"))
    if not known:
        spans.append((vend, len(text), ""))
        return finish([], "", "Not a command")
    pos = vend
    if base_verb == "ge":
        rest = low[pos:]
        word = rest.split()[0] if rest.split() else ""
        start = pos + (len(rest) - len(rest.lstrip()))
        if word in ("buy", "sell") and len(low) > start + len(word):
            spans.append((pos, start, ""))
            spans.append((start, start + len(word), "key"))
            pos = start + len(word)
            base_verb = "ge " + word
        else:
            hits = [c for c in command_pool(p, "ge") if c[0].startswith(word)]
            spans.append((pos, start, ""))
            spans.append(
                (start, len(text), "key" if word in ("buy", "sell") else "part" if hits else "bad")
            )
            return finish(
                [c for c in hits if c[0] != word],
                low[:start] if word else low[:pos] + " ",
                "No Grand Exchange here"
                if missing
                else "ge buy <item> [n]  or  ge sell <item> [n|all]",
                " ",
            )

    pool = command_pool(p, base_verb)
    if pool is None:
        spans.append((pos, len(text), ""))
        return finish([], "", VERB_HELP.get(base_verb, ""))
    number, everything, leading = _amounts_for(base_verb)

    def amount(w: str) -> bool:
        return (number and w.isdigit()) or (everything and w == "all")

    rest = low[pos:]
    words = [(m.start() + pos, m.end() + pos) for m in re.finditer(r"\S+", rest)]
    qty, qspan = None, None
    if (
        words
        and amount(low[slice(*words[0])])
        and (leading or (base_verb == "ge sell" and low[slice(*words[0])] == "all"))
    ):
        qspan = words.pop(0)
    elif (
        len(words) > 1
        and amount(low[slice(*words[-1])])
        and " ".join(low[slice(*w)] for w in words) not in {n for n, _x, _o in pool}
    ):
        qspan = words.pop()
    if qspan:
        qty = low[slice(*qspan)]
    if words:
        ostart, oend = words[0][0], words[-1][1]
    else:
        ostart = oend = len(low) if not qspan or qspan[1] < len(low) else qspan[1]
    obj = " ".join(low[ostart:oend].split())
    exact = next((c for c in pool if c[0] == obj), None)
    if base_verb == "inventory":  # a filter: every word must match
        hits = [c for c in pool if all(w in c[0] for w in obj.split())]
        kind = "ok" if hits else "bad"
        hint = (
            f"{len(hits)} matching item type" + "s" * (len(hits) != 1)
            if hits
            else "Nothing you carry matches"
        )
        exact = None
    else:
        hits = [c for c in pool if obj in c[0]] if obj else list(pool)
        kind = "ok" if exact and exact[2] else "warn" if exact else "part" if hits else "bad"
        hint = ""
    hits.sort(key=lambda c: (not c[2], not c[0].startswith(obj)))
    cur = vend if base_verb[:3] != "ge " else pos
    for a, b, k in sorted(
        ([(ostart, oend, kind)] if obj else []) + ([(*qspan, "num")] if qspan else [])
    ):
        spans.append((cur, a, ""))
        spans.append((a, b, k))
        cur = b
    spans.append((cur, len(text), ""))

    one = exact or (hits[0] if obj and len(hits) == 1 else None)
    if hint:
        pass
    elif one:
        hint = one[1]
        n = None
        if qty and base_verb in ("ge buy", "ge sell", "buy", "sell"):
            held = p.count(one[0])
            n = held if qty == "all" else int(qty)
            if base_verb == "buy":
                each = SHOPS.get(ROOMS[p.location].get("shop"), {}).get(one[0], 0)
            elif base_verb == "sell":
                each = max(1, int(ITEMS.get(one[0], {}).get("value", 1) * 0.4))
            elif base_verb == "ge sell":
                each = resale(one[0])
            else:
                each = ITEMS[one[0]]["value"]
            total = each * n
            if base_verb in ("buy", "ge buy"):
                hint = f"Costs {total:,}. You have {p.coins:,} coins"
                short = total > p.coins
            else:
                hint = f"Sells {n:,} for {total:,}"
                short = n > held
                if short:
                    hint = f"You only have {held:,}"
            if short:
                spans[:] = [(a, b, "warn" if k == "num" else k) for a, b, k in spans]
        if not exact and hint:
            hint = f"{one[0]}: {hint}"
    elif (
        not hits
        and obj in ITEMS
        and base_verb in ("ge sell", "sell", "drop", "deposit", "equip", "eat", "drink")
    ):
        hint = f"You don't have any {obj}" if not p.count(obj) else f"You can't {base_verb} that"
    elif not pool:
        hint = "Nothing here for that"
    elif not hits:
        hint = "No match"
    elif obj:
        hint = f"{len(hits)} matches"
    else:
        hint = VERB_HELP.get(base_verb.split()[0], "")
    if missing:
        hint = f"No {place[1]} here" + (f". {hint}" if hint else "")

    if exact:  # the name is complete: offer amounts
        if qty or not number:
            return finish([], "", hint)
        opts = (["all"] if everything else []) + ["5", "10"]
        if base_verb in ("ge buy", "buy"):
            opts = ["5", "10", "100"]
        return finish([(o, "", True) for o in opts], low[:oend].rstrip() + " ", hint, ghost=False)
    before = low[:ostart] if obj else low.rstrip() + " "
    if qspan and qspan[0] > ostart:  # keep an amount typed after the name
        return finish(hits, before, hint, " " + qty, ghost=False)
    return finish(hits, before, hint, ghost=bool(obj) and base_verb != "inventory")


def _after_step(p: Player, line: str) -> tuple[Player, bool]:
    """(a stand-in player placed where a movement command would lead, True),
    or (p, False) for any other command. Only for reading, never for saving."""
    words = line.lower().split()
    if not words:
        return p, True
    exits = ROOMS[p.location]["exits"]
    verb, arg = words[0], " ".join(words[1:])
    if " ".join(words) in exits:
        verb, arg = " ".join(words), ""
    base = canonical_verb(verb)
    to = None
    if verb in DIRECTIONS or verb in exits:
        to = exits.get(DIRECTIONS.get(verb, verb))
    elif base == "travel":
        to = TRAVEL_HUBS.get(arg)
    elif base in ("go", "goto"):
        to = exits.get(DIRECTIONS.get(arg, arg)) if base == "go" else None
        svc = GOTO_SERVICES.get(arg)
        if not to and svc:
            path = bfs_path(p, lambda room: ROOMS[room].get(svc))
            if path is not None:
                to = path[-1] if path else p.location
                to = to if to in ROOMS else None
        elif not to:
            to = next(
                (k for k in ROOMS if ROOMS[k]["name"].lower() == arg or k.replace("_", " ") == arg),
                TRAVEL_HUBS.get(arg),
            )
    else:
        return p, base in READ_ONLY
    if to not in ROOMS:
        return p, True
    ghost = copy.copy(p)
    ghost.location = to
    return ghost, True


def _suggest_chain(p: Player, text: str) -> dict[str, Any]:
    """Like _suggest, for 'one command; then another'. Each command is read
    where the ones before it would leave you."""
    parts = text.split(";")
    if len(parts) == 1:
        return _suggest(p, text)
    spans, sure, done = [], True, ""
    for i, part in enumerate(parts):
        r = _suggest(p, part)
        here = r["spans"] or ([[part, ""]] if part else [])
        if not sure:  # an earlier step changes things we cannot foresee
            verb_at = next((j for j, (t, _k) in enumerate(here) if t.strip()), 0)
            here = [
                [t, "part" if k in ("bad", "warn") and j > verb_at else k]
                for j, (t, k) in enumerate(here)
            ]
        spans += here
        if i < len(parts) - 1:
            spans.append([";", "sep"])
            done += part + ";"
            p, moved = _after_step(p, part)
            sure = sure and moved
    if not parts[-1].strip():
        r = {"suggest": [], "hint": "Add another command", "ghost": ""}
    return {
        "spans": spans,
        "hint": r["hint"],
        "ghost": r["ghost"],
        "suggest": [
            [done + (" " if not s[0].startswith(" ") else "") + s[0], s[1], s[2]]
            for s in r["suggest"]
        ],
    }


def web_macros(player: Player, new: str | None = None) -> str:
    """The player's own buttons as JSON; pass JSON to replace them."""
    if new is not None:
        player.macros = clean_macros(json.loads(new))
    return json.dumps(player.macros)


def web_suggest(player: Player, text: str) -> str:
    """JSON for the command box: {spans, suggest, hint, ghost}. spans always
    join back to the exact text; suggest rows are [full command, label, usable]."""
    try:
        return json.dumps(_suggest_chain(player, text))
    except Exception:  # typing must never break the game
        return json.dumps({"spans": [[text, ""]], "suggest": [], "hint": "", "ghost": ""})

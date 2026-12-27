"""Look up  (item, monster and training reference for the browser panel)."""

from __future__ import annotations

import json
from typing import Any

from onlyrunes.content.desert.pyramid_plunder import PLUNDER_TIERS
from onlyrunes.core.tables import (
    ALL_QUESTS,
    COOK_XP,
    CURSES,
    EFFECT_NOTES,
    FIRE_LEVELS,
    FISH,
    HERBS,
    ITEMS,
    MONSTERS,
    PICKPOCKET,
    POTIONS,
    PRAYERS,
    RAW_TO_COOKED,
    ROCKS,
    ROOMS,
    RUNECRAFT,
    SLAYER_TARGETS,
    SMELT,
    SMITH_BARS,
    SMITH_METAL_LVL,
    SPELLS,
    TREES,
)
from onlyrunes.core.term import XP_RATE
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.house.building import FURNITURE
from onlyrunes.systems.house.contracts import CONTRACTS
from onlyrunes.systems.quests.kills import SLAYER_POINTS
from onlyrunes.systems.records.examine import drop_rarity
from onlyrunes.systems.records.guide import guide_lines
from onlyrunes.systems.skills.agility import AGILITY_COURSE
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES
from onlyrunes.systems.skills.farming import SEEDS, crop_name, crop_xp
from onlyrunes.systems.skills.firemaking import BONFIRE_KILLS, BONFIRE_LOGS
from onlyrunes.systems.skills.fishing import FISH_SPOTS
from onlyrunes.systems.skills.fletching import FLETCH_CUT, FLETCH_STRING
from onlyrunes.systems.skills.gardeners import GARDENERS
from onlyrunes.systems.skills.graceful import MARK_CHANCE
from onlyrunes.systems.skills.hunter import HUNT
from onlyrunes.systems.skills.jewellery import ENCHANT, GEM_CUT, JEWELLERY
from onlyrunes.systems.skills.potions import brew_needs
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS, SLAYER_REWARDS, TURAEL_TARGETS
from onlyrunes.systems.skills.thieving import STALLS
from onlyrunes.systems.skills.tools import smith_level

# Built from the live tables, so new content shows up without extra work.
_ATTACK_LABELS = [
    ("astab", "stab"),
    ("aslash", "slash"),
    ("acrush", "crush"),
    ("arange", "ranged"),
    ("amagic", "magic"),
]
_DEFENCE_LABELS = [
    ("dstab", "stab"),
    ("dslash", "slash"),
    ("dcrush", "crush"),
    ("drange", "ranged"),
    ("dmagic", "magic"),
]
_BONUS_LABELS = [
    ("str", "strength"),
    ("rstr", "ranged strength"),
    ("mdmg", "magic damage"),
    ("prayer", "prayer"),
]


def _lookup_places() -> dict[str, list[str]]:
    """{monster: [room names]} for everything that lives in a room. Monsters
    that only appear in quests and scripted fights are left out on purpose."""
    places = {}
    for r in ROOMS.values():
        for m in r.get("monsters") or []:
            if m in MONSTERS and r["name"] not in places.setdefault(m, []):
                places[m].append(r["name"])
    return places


def _lookup_items(places: dict[str, list[str]]) -> list[list[int | str]]:
    """[name, value, category, members only, details]"""
    out = []
    for name, it in sorted(ITEMS.items()):
        if name == "coins":
            continue
        eq = it.get("equip") or {}
        slot = eq.get("slot", "")
        info = []
        if it.get("heal"):
            info.append(f"Heals {it['heal']}")
        if eq:
            info.append(slot.capitalize() + (" (two-handed)" if eq.get("two_handed") else ""))
            for title, labels in (
                ("Attack", _ATTACK_LABELS),
                ("Defence", _DEFENCE_LABELS),
                ("Bonus", _BONUS_LABELS),
            ):
                bits = [f"{lbl} {eq[k]:+d}" for k, lbl in labels if eq.get(k)]
                if bits:
                    info.append(f"{title}: " + ", ".join(bits))
            if eq.get("req"):
                info.append("Needs " + ", ".join(f"{n} {s}" for s, n in eq["req"].items()))
            if eq.get("quest"):
                info.append("Quest-locked: " + ALL_QUESTS.get(eq["quest"], eq["quest"]))
        sp = SPECIAL_ATTACKS.get(name)
        if sp:
            info.append(f"Special: {sp['name']} ({sp['cost']}%), {sp['desc']}")
        if name in EFFECT_NOTES:
            info.append("Effect: " + EFFECT_NOTES[name])
        for title, row in guide_lines(name):
            info.append(f"{title}: {row}")
        if slot in ("weapon", "ammo"):
            cat = "w"
        elif eq and not it.get("tool"):
            cat = "a"
        elif it.get("heal") or it.get("potion"):
            cat = "f"
        elif name.endswith(" rune"):
            cat = "r"
        elif it.get("tool"):
            cat = "t"
        elif name.endswith("seed"):
            cat = "s"
        else:
            cat = "m"
        out.append([name, it["value"], cat, int(bool(it.get("members"))), "|".join(info)])
    return out


def _lookup_monsters(places: dict[str, list[str]]) -> list[list[int | str]]:
    """[name, level, slayer masters (t, v, d) and boss (b), members only,
    details]"""
    out = []
    for name, rooms in places.items():
        m = MONSTERS[name]
        tags = "".join(
            c
            for c, pool in (("t", TURAEL_TARGETS), ("v", SLAYER_TARGETS), ("d", DURADEL_TARGETS))
            if name in pool
        )
        info = [
            f"Hitpoints {m['hp']}, max hit {m['max_hit']}, attacks with "
            + "/".join(m.get("atktype", ["crush"]))
        ]
        weak = m.get("weakness") or m.get("weak")
        if weak:
            info.append(f"Weak to {weak}")
        if m.get("slayer_req"):
            info.append(f"Needs slayer {m['slayer_req']}")
        info.append("Found at: " + ", ".join(rooms))
        drops = []
        for item, lo, hi, chance in sorted(m["drops"], key=lambda d: -d[3]):
            qty = f" {lo}-{hi}" if hi > lo else f" x{lo}" if lo > 1 else ""
            drops.append(f"{item}{qty} ({drop_rarity(chance)[0]})")
        if drops:
            info.append("Drops: " + ", ".join(drops))
        out.append(
            [
                name,
                m.get("level", 0),
                tags + ("b" if m.get("boss") else ""),
                int(bool(m.get("members"))),
                "|".join(info),
            ]
        )
    return sorted(out, key=lambda x: (x[1], x[0]))


def _slayer_rate(pool: list[str], lo: int, hi: int, level: int) -> int:
    """Average slayer xp per kill for a master, with points spent on tomes."""
    pool = [m for m in pool if MONSTERS[m].get("slayer_req", 0) <= level]
    kills = (lo + hi) / 2
    hp = sum(MONSTERS[m]["hp"] for m in pool) / len(pool)
    pts = (
        sum(SLAYER_POINTS.get(MONSTERS[m].get("rank"), 5) for m in pool) / len(pool) * 1.6
    )  # streak: x3 5th, x5 10th
    tome = pts / SLAYER_REWARDS["slayer tome"][0] * 2500
    return int(round((hp + tome / kills) * XP_RATE, -1))


def _lookup_skills() -> dict[str, Any]:
    """{skill: [notes, [[level, command, xp per action, details], ...]]}"""
    out = {}

    def where(key: str, val: bool | str) -> str:
        found = []
        for r in ROOMS.values():
            v = r.get(key)
            if ((v is True and val is True) or (isinstance(v, (list, tuple)) and val in v)) and r[
                "name"
            ] not in found:
                found.append(r["name"])
        return ", ".join(found)

    def add(
        skill: str, notes: list[str], rows: list[tuple[int, str, float, str]] | tuple[Any, ...] = ()
    ) -> None:
        out[skill] = [
            notes,
            [
                [lv, cmd, round(xp * XP_RATE), more]
                for lv, cmd, xp, more in sorted(rows, key=lambda x: (x[0], x[2]))
            ],
        ]

    def mats(d: dict[str, int]) -> str:
        return ", ".join(f"{q} {i}" for i, q in d.items())

    members = "Members skill. Membership is free: type membership."
    by_level = lambda pool: ", ".join(sorted(pool, key=lambda m: MONSTERS[m].get("level", 0)))
    add(
        "slayer",
        [
            members,
            "Three slayer masters give tasks. Talk to one to start. All three "
            "share one task, so finish it before taking another.",
            "Turael, Taverley: 8 to 15 kills of " + by_level(TURAEL_TARGETS) + ".",
            "Vannaka, Edgeville: 10 to 25 kills of " + by_level(SLAYER_TARGETS) + ".",
            "Duradel, Brimhaven: 15 to 35 kills, needs combat 100 and slayer 50. "
            + ", ".join(
                m
                + (
                    f" (slayer {MONSTERS[m]['slayer_req']})"
                    if MONSTERS[m].get("slayer_req")
                    else ""
                )
                for m in sorted(DURADEL_TARGETS, key=lambda m: MONSTERS[m].get("slayer_req", 0))
            )
            + ".",
            f"XP: only kills on your task count. Each gives slayer XP equal to "
            f"{XP_RATE} times the monster's hitpoints.",
            "Points per finished task: "
            + ", ".join(f"{k} {v}" for k, v in SLAYER_POINTS.items())
            + ", set by the monster. Every 5th task in a row pays 3 times as "
            "many, every 10th pays 5 times.",
            "Spend points with slayerbuy in Edgeville: "
            + "; ".join(f"{n} {c}" for n, (c, _d) in SLAYER_REWARDS.items())
            + f". A slayer tome gives {2500 * XP_RATE:,} slayer XP. "
            "Task skip resets your streak.",
            "Estimated slayer XP per kill, if all points go on tomes: "
            f"Turael {_slayer_rate(TURAEL_TARGETS, 8, 15, 1)}, "
            f"Vannaka {_slayer_rate(SLAYER_TARGETS, 10, 25, 1)}, "
            f"Duradel {_slayer_rate(DURADEL_TARGETS, 15, 35, 50)}. "
            "Turael's monsters have the fewest hitpoints.",
        ],
    )
    add(
        "attack, strength, defence",
        [
            f"Each melee kill gives {4 * XP_RATE} times the monster's hitpoints "
            "as XP, split across the three skills.",
            "train attack, train strength or train defence puts all of it in one skill.",
            "Every kill also trains hitpoints, at a third of that amount.",
        ],
    )
    add(
        "ranged",
        [
            f"Each kill with a bow gives {4 * XP_RATE} times the monster's hitpoints as XP.",
            "Use style ranged or gear ranged.",
        ],
    )
    rows = []
    for n, s in SPELLS.items():
        if s["type"] == "combat":
            rows.append(
                (
                    s["lvl"],
                    "autocast " + n,
                    int(max(1, s["xp"] // 2)),
                    f"Per cast, plus {round(s['xp'] * 2 * XP_RATE):,} per "
                    f"kill. Max hit {s['max']}. "
                    + mats(s["runes"])
                    + (" (ancient spellbook)" if s.get("book") else ""),
                )
            )
        else:
            rows.append(
                (
                    s["lvl"],
                    n + " (lunar spellbook)" if s.get("book") else "cast " + n,
                    s["xp"],
                    mats(s["runes"]),
                )
            )
    for n, (made, lv, xp, runes) in ENCHANT.items():
        rows.append((lv, "enchant " + n, xp, f"Makes a {made}. " + mats(runes)))
    add("magic", ["Combat spells give XP for each cast and again for the kill."], rows)
    add(
        "prayer",
        [
            "The Ectofuntus in Port Phasmatys (worship) gives 2.5 times this XP. "
            "Burying at the Wilderness Chaos Temple gives 1.5 times.",
            "Prayers: "
            + "; ".join(f"{n} {PRAYERS[n][0]}" for n in PRAYERS if n not in CURSES)
            + ".",
            "Curses, after The Temple at Senntisten: "
            + "; ".join(f"{n} {v[0]}" for n, v in CURSES.items())
            + ".",
        ],
        [(1, "bury " + n, it["bury"][1], "") for n, it in ITEMS.items() if "bury" in it],
    )
    add(
        "woodcutting",
        ["XP is per log cut. Better axes chop faster in repeated runs."],
        [(lv, "chop " + t, xp, where("trees", t)) for t, (_i, lv, xp) in TREES.items()],
    )
    add(
        "mining",
        ["XP is per ore. Better pickaxes mine faster in repeated runs."],
        [(lv, "mine " + t, xp, where("rocks", t)) for t, (_i, lv, xp) in ROCKS.items()],
    )
    add(
        "fishing",
        [
            "Each fish needs the tool shown in brackets. 'fish <name>' picks one.",
            "A dragon harpoon (61) or crystal harpoon (71) catches faster at harpoon spots.",
        ],
        [
            (
                lv,
                f"fish {f.replace('raw ', '')} ({FISH_SPOTS[tool][1]})",
                xp,
                where("fish_tools", tool),
            )
            for tool, fish in FISH.items()
            for f, lv, xp in fish
        ],
    )
    add(
        "cooking",
        [
            "Use a range or a fire. Burnt food gives no cooked item.",
            "Ranges: " + where("range", True) + ".",
        ],
        [(RAW_TO_COOKED[n][2], "cook " + n, xp, "") for n, xp in COOK_XP.items()],
    )
    add(
        "firemaking",
        [
            "Needs a tinderbox.",
            f"'bonfire <logs>' burns {BONFIRE_LOGS} logs for more maximum hitpoints, "
            "up to 5.6%. Your level sets how much, the logs set how many kills: "
            + ", ".join(f"{i} {n}" for i, n in BONFIRE_KILLS.items())
            + ".",
        ],
        [
            (FIRE_LEVELS.get(n, 1), "light " + n, it["log_fm_xp"], "")
            for n, it in ITEMS.items()
            if "log_fm_xp" in it
        ],
    )
    rows = [
        (
            lv,
            "smelt " + bar,
            xp,
            mats(ores)
            + (". Half are ruined without a ring of forging" if bar == "iron bar" else ""),
        )
        for bar, (ores, lv, xp) in SMELT.items()
    ]
    for metal, base in SMITH_METAL_LVL.items():
        for kind, nbars in SMITH_BARS.items():
            if f"{metal} {kind}" in ITEMS:
                rows.append(
                    (
                        smith_level(metal, kind),
                        f"smith {metal} {kind}",
                        nbars * (12 + base // 3),
                        f"{nbars} {metal} bar" + ("s" if nbars > 1 else ""),
                    )
                )
    add(
        "smithing",
        [
            "Smelt at a furnace: " + where("furnace", True) + ".",
            "Smith at an anvil with a hammer: " + where("anvil", True) + ".",
            "Add all to make as many as you can, for example smith bronze dagger all.",
            "Every item of one metal gives the same XP per bar.",
        ],
        rows,
    )
    rows = [
        (lv, "craft " + n, xp, f"{q} {mat}")
        for n, (mat, q, lv, xp) in CRAFT_RECIPES.items()
        if mat.endswith("leather")
    ]
    rows += [
        (lv, "craft " + n, xp, "gold bar" + (f" and {gem}" if gem else "") + ", at a furnace")
        for n, (gem, lv, xp) in JEWELLERY.items()
    ]
    rows += [(lv, "cut " + n.replace("uncut ", ""), xp, n) for n, (_g, lv, xp) in GEM_CUT.items()]
    add("crafting", ["Some rare monster drops can also be crafted. They are left out here."], rows)
    add(
        "herblore",
        [],
        [(lv, "clean " + n, xp, "") for n, (_c, lv, xp) in HERBS.items()]
        + [
            (
                r["lvl"],
                "brew " + n,
                r["xp"],
                mats({i: q for i, q in brew_needs(n).items() if i != "vial of water"}),
            )
            for n, r in POTIONS.items()
        ],
    )
    add(
        "fletching",
        ["Bow strings are spun from flax, which grows at " + where("pick", "flax") + "."],
        [
            (lv, "fletch " + bow, xp, logs)
            for logs, bows in FLETCH_CUT.items()
            for bow, lv, xp in bows
        ]
        + [
            (lv, "string " + bow, xp, f"{un} and a bow string")
            for un, (bow, lv, xp) in FLETCH_STRING.items()
        ],
    )
    altars = {r["altar"]: r["name"] for r in ROOMS.values() if r.get("altar")}
    add(
        "runecrafting",
        [
            "XP is per essence. Each 'craftrune' uses up to 28.",
            "Mine essence at " + where("rocks", "rune essence") + ". Each swing gives 1, "
            "plus 1 more for every 10 Mining levels.",
        ],
        [(lv, n, xp, altars.get(n.replace(" rune", ""), "")) for n, (lv, xp) in RUNECRAFT.items()],
    )
    add(
        "thieving",
        [members, "Plunder moves up a room each time, as far as your level allows."],
        [(v[0], "pickpocket " + n, v[1], where("pickpocket", n)) for n, v in PICKPOCKET.items()]
        + [(v[0], "steal " + n, v[1], where("stalls", n)) for n, v in STALLS.items()]
        + [
            (lv, f"plunder, room {i}", xp, ROOMS["plunder_pyramid"]["name"])
            for i, (lv, xp) in enumerate(PLUNDER_TIERS, 1)
        ],
    )
    rows = []
    for r in ROOMS.values():
        course = r.get("agility_course")
        if course:
            lv, xp, _dmg, *n = AGILITY_COURSE if course is True else course
            rows.append((lv, "agility at " + r["name"], xp, f"{n[0]} obstacles a lap" if n else ""))
    add(
        "agility",
        [
            members,
            "XP is per obstacle. A fall gives half.",
            "Agility makes each room you run cost less energy, from 8 to 3, "
            "and brings energy back up to three times as fast.",
            f"One finished rooftop lap in {round(1 / MARK_CHANCE)} gives a mark of grace. "
            "Grace in Burthorpe trades them for graceful clothes.",
        ],
        rows,
    )
    add(
        "farming",
        [
            members,
            "'farm <seed>' plants, waters and picks. XP is per harvest; "
            "watering a crop adds more, and makes it grow twice as fast.",
            "Trees grow slowly by themselves. The XP is for the grown tree.",
            "Gardeners plant the seeds in your bank and bank the harvest, with no XP "
            "for you: "
            + ", ".join(
                f"{ROOMS[r]['name']} (level {lv}, {fee:,} coins)"
                for r, (_n, lv, fee) in GARDENERS.items()
            )
            + ".",
            "Wyson in Falador Park trades mole claws and skins for seeds.",
        ],
        [
            (s[1], "farm " + crop_name(n), crop_xp(n, (s[4] + s[5]) / 2), where("patches", s[0]))
            for n, s in SEEDS.items()
        ],
    )
    add(
        "construction",
        [
            members,
            "Build in your house, reached from Rimmington. Build a piece "
            "again as often as you like, for example build oak larder all.",
            "Planks come from the sawmill north of the Grand Exchange. Teak and "
            "mahogany grow at Tai Bwo Wannai.",
            "Contracts give more XP per plank. Get one in Varrock, Falador or "
            "Ardougne with contract new, then contract go and contract fix. "
            + " ".join(
                f"{t.capitalize()}, level {d[0]}: {d[3]} to {d[4]} {d[1]}s, "
                f"{d[5] * XP_RATE:,} bonus XP."
                for t, d in CONTRACTS.items()
            ),
        ],
        [(f[0], "build " + n, f[2], mats(f[1])) for n, f in FURNITURE.items()],
    )
    add(
        "hunter",
        [members, "Set traps at Feldip Hunting Grounds, then check them after a few actions."],
        [
            (h[1], "settrap " + n, h[3], f"{h[0]}, ready after {h[2]} actions")
            for n, h in HUNT.items()
        ],
    )
    return out


def web_lookup() -> str:
    """Everything the browser's Look Up panel shows, as one JSON object."""
    places = _lookup_places()
    return json.dumps(
        {
            "items": _lookup_items(places),
            "monsters": _lookup_monsters(places),
            "skills": _lookup_skills(),
        }
    )

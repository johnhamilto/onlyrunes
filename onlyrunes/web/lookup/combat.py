"""How to train the combat skills, slayer and prayer."""

from __future__ import annotations

from onlyrunes.core.tables import CURSES, ITEMS, MONSTERS, PRAYERS, SLAYER_TARGETS, SPELLS
from onlyrunes.core.term import XP_RATE, an
from onlyrunes.core.training import MEMBERS, Guide, Row, trains
from onlyrunes.systems.quests.kills import SLAYER_POINTS
from onlyrunes.systems.skills.jewellery import ENCHANT
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS, SLAYER_REWARDS, TURAEL_TARGETS
from onlyrunes.web.lookup.wording import mats


def _by_level(pool: list[str]) -> str:
    return ", ".join(sorted(pool, key=lambda m: MONSTERS[m].get("level", 0)))


def _slayer_rate(pool: list[str], lo: int, hi: int, level: int) -> int:
    """Average slayer xp per kill for a master, with points spent on tomes."""
    pool = [m for m in pool if MONSTERS[m].get("slayer_req", 0) <= level]
    kills = (lo + hi) / 2
    hp = sum(MONSTERS[m]["hp"] for m in pool) / len(pool)
    pts = (
        sum(SLAYER_POINTS.get(MONSTERS[m].get("rank", ""), 5) for m in pool) / len(pool) * 1.6
    )  # streak: x3 5th, x5 10th
    tome = pts / SLAYER_REWARDS["slayer tome"][0] * 2500
    return int(round((hp + tome / kills) * XP_RATE, -1))


@trains("slayer")
def _slayer() -> Guide:
    return (
        [
            MEMBERS,
            "Three slayer masters give tasks. Talk to one to start. All three "
            "share one task, so finish it before taking another.",
            "Turael, Taverley: 8 to 15 kills of " + _by_level(TURAEL_TARGETS) + ".",
            "Vannaka, Edgeville: 10 to 25 kills of " + _by_level(SLAYER_TARGETS) + ".",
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
        [],
    )


@trains("attack, strength, defence")
def _melee() -> Guide:
    return (
        [
            f"Each melee kill gives {4 * XP_RATE} times the monster's hitpoints "
            "as XP, split across the three skills.",
            "train attack, train strength or train defence puts all of it in one skill.",
            "Every kill also trains hitpoints, at a third of that amount.",
        ],
        [],
    )


@trains("ranged")
def _ranged() -> Guide:
    return (
        [
            f"Each kill with a bow gives {4 * XP_RATE} times the monster's hitpoints as XP.",
            "Use style ranged or gear ranged.",
        ],
        [],
    )


@trains("magic")
def _magic() -> Guide:
    rows: list[Row] = []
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
        rows.append((lv, "enchant " + n, xp, f"Makes {an(made)}. " + mats(runes)))
    return (["Combat spells give XP for each cast and again for the kill."], rows)


@trains("prayer")
def _prayer() -> Guide:
    return (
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

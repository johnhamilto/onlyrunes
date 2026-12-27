"""What can follow the commands for fights, prayers, spells, slayer and the raid."""

from __future__ import annotations

from onlyrunes.content.toa.puzzles import BABOONS, puzzle
from onlyrunes.content.toa.state import INVOCATIONS, toa
from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import MONSTERS, PRAYERS, SPELLS
from onlyrunes.systems.character.spells import in_your_book, runes_short
from onlyrunes.systems.combat.autofight import brothers_left
from onlyrunes.systems.combat.boss_access import boss_auto_block, has_unlock
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.raids.state import RAIDS
from onlyrunes.systems.skills.prayer import in_book, prayer_words
from onlyrunes.systems.skills.slayer import SLAYER_REWARDS
from onlyrunes.systems.skills.slayer_unlocks import AUTO_TOGGLES
from onlyrunes.web.completions.belongings import alch_pool
from onlyrunes.web.completions.wording import monster_note


def _spell_pool(p: Player, combat_only: bool) -> list[Offer]:
    out = []
    for n, s in SPELLS.items():
        if s.get("book", "standard") != p.spellbook or (combat_only and s["type"] != "combat"):
            continue
        ok = p.lvl("magic") >= s["lvl"]
        runes = ", ".join(f"{q} {r}" for r, q in s["runes"].items())
        short = runes_short(p, s["runes"])
        if short:
            runes += ". Short of " + ", ".join(f"{q} {r}" for r, q in short.items())
        if s["type"] == "alch":  # needs an item: offer the ones you hold
            out += alch_pool(p, n)
            continue
        out.append((n, runes if ok else f"Needs magic {s['lvl']}", ok and not short))
    return out


@completes("style")
def _style(p: Player, _verb: str) -> list[Offer]:
    return [(s, "", True) for s in ("melee", "ranged", "magic", "stab", "slash", "crush")]


@completes("gear")
def _gear(p: Player, _verb: str) -> list[Offer]:
    return [(s, "", True) for s in ("melee", "ranged", "magic")]


@completes("train")
def _train(p: Player, _verb: str) -> list[Offer]:
    return [(s, "", True) for s in ("attack", "strength", "defence", "shared")]


@completes("autoeat")
def _autoeat(p: Player, _verb: str) -> list[Offer]:
    return [("on", "", True), ("off", "", True)]


@completes("pray")
def _pray(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    altar = bool(r.get("prayer_altar"))
    return (
        [("recharge", "" if altar else "No altar here", altar)]
        + [
            (n, f"Prayer {v[0]}: {prayer_words(n)}", p.lvl("prayer") >= v[0])
            for n, v in PRAYERS.items()
            if in_book(p, n)
        ]
        + [
            (b, "Change prayer book", p.location == "senntisten" or house_perk(p, "chapel altar"))
            for b in ("curses", "normal")
            if quest_stage(p, "temple_senntisten") == "complete" and b != p.prayer_book
        ]
    )


@completes("raid")
def _raid(p: Player, _verb: str) -> list[Offer]:
    here = next((kind for kind in RAIDS.values() if kind.lobby == p.location), None)
    modes = (
        [(n, text) for n, (_l, group, text) in here.options.items() if group == "mode"]
        if here
        else []
    )
    if modes:
        modes.insert(1, ("normal", "three deaths end it, 11% for a rare reward"))
    return [
        ("start", "Begin at the lobby", bool(here)),
        *((f"start {mode}", text.capitalize(), True) for mode, text in modes),
        ("leave", "End the raid", bool(p.raid)),
    ]


@completes("invoke")
def _invoke(p: Player, _verb: str) -> list[Offer]:
    return [("none", "Clear them all", True)] + [
        (n, f"+{lvl}{' (on)' if n in toa(p)['inv'] else ''}: {text}", True)
        for n, (lvl, _g, text) in INVOCATIONS.items()
    ]


@completes("turn", "fill", "empty", "pour", "press", "accuse")
def _turn(p: Player, verb: str) -> list[Offer]:
    path, z = puzzle(p)
    return (
        []
        if not path or z is None
        else [
            (n, "", True)
            for n in {
                "turn": list(z.get("mirrors", [])),
                "press": [str(n) for n in range(1, 10)],
                "accuse": list(BABOONS),
            }.get(verb, ["small", "big"])
        ]
    )


@completes("ritual")
def _ritual(p: Player, _verb: str) -> list[Offer]:
    return []


@completes("cast")
def _cast(p: Player, _verb: str) -> list[Offer]:
    return _spell_pool(p, False)


@completes("spells")
def _spells(p: Player, _verb: str) -> list[Offer]:
    runes = {r.removesuffix(" rune") for s in in_your_book(p).values() for r in s["runes"]}
    return [(r, f"Spells that use {r} runes", True) for r in sorted(runes)]


@completes("autocast")
def _autocast(p: Player, _verb: str) -> list[Offer]:
    return _spell_pool(p, True)


@completes("dig")
def _dig(p: Player, _verb: str) -> list[Offer] | None:
    if p.location != "barrows_mounds":
        return None
    return [
        (
            "auto",
            "Fight every brother left",
            not any(boss_auto_block(p, b) for b in brothers_left(p)),
        )
    ] + [(b.split()[0], "", True) for b in brothers_left(p)]


@completes("fight")
def _fight(p: Player, _verb: str) -> list[Offer]:
    return [(m, monster_note(m), True) for m in room_monsters(p) if m in MONSTERS]


@completes("task")
def _task(p: Player, _verb: str) -> list[Offer]:
    ring = has_unlock(p, "slayer ring")
    return [
        ("go", "Teleport to your task" if ring else "Needs the slayer ring", ring),
        ("new", "Get a new task" if ring else "Needs the slayer ring", ring),
    ]


@completes("auto")
def _auto(p: Player, _verb: str) -> list[Offer]:
    return [
        (f"{k} {s}", "" if has_unlock(p, u) else "Not unlocked yet", has_unlock(p, u))
        for k, u in AUTO_TOGGLES.items()
        for s in ("on", "off")
    ]


@completes("slayerbuy")
def _slayerbuy(p: Player, _verb: str) -> list[Offer]:
    return [
        (
            n,
            "Already yours" if has_unlock(p, n) else f"{c} points: {d}",
            p.slayer_points >= c and not has_unlock(p, n),
        )
        for n, (c, d) in SLAYER_REWARDS.items()
    ]

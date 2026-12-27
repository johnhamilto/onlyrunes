"""Starting, leaving and finishing the raid: invocations, progress, the chest and the rooms."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.content.art.tombs_of_amascut import CHEST_OPEN, CHEST_SHUT
from onlyrunes.content.toa.puzzles import puzzle_shown
from onlyrunes.content.toa.rewards import TOA_UNIQUES
from onlyrunes.content.toa.scenes import layer_frames
from onlyrunes.content.toa.state import (
    INVOCATIONS,
    TOA_PACK,
    TOA_PATHS,
    TOA_ROOMS,
    current_raid,
    end_raid,
    invoked,
    raid,
    toa,
)
from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    ITEMS,
    MONSTERS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_SPAWNS,
    QUEST_STARTS,
    REGIONS,
    ROOMS,
    command,
    npcs_in,
)
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.walking import cmd_go


def toa_level(names: list[str]) -> int:
    return sum(INVOCATIONS[n][0] for n in names)


def _highest_level() -> int:
    best: dict[str, int] = {}
    for n, (lvl, g, _t) in INVOCATIONS.items():
        best[g or n] = max(best.get(g or n, 0), lvl)
    return sum(best.values())


def _list_invocations(chosen: list[str]) -> None:
    banner("Invocations", color="gold", line_color="brown")
    group = None
    for n, (lvl, g, text) in INVOCATIONS.items():
        if g and g != group:
            say(f"  One of these ({g}):", "grey")
        group = g
        on = n in chosen
        print(
            "  "
            + paint("✓ " if on else "  ", "bgreen")
            + paint(f"{n:18}", "bgreen" if on else "bwhite")
            + paint(f"+{lvl:<3}", "gold")
            + paint(text, "grey")
        )
    say(
        f"  Raid level {toa_level(chosen)} of {_highest_level()}. 'invoke <name>' switches one, "
        "'invoke none' clears them.",
        "bcyan",
    )


def _switch_invocation(t: dict[str, Any], name: str) -> None:
    """Turn one on or off. Only one of a group can be on, and insanity needs overclocked."""
    _level, group, text = INVOCATIONS[name]
    if name in t["inv"]:
        t["inv"].remove(name)
        if name == "overclocked" and "insanity" in t["inv"]:
            t["inv"].remove("insanity")
    else:
        t["inv"] = [n for n in t["inv"] if not group or INVOCATIONS[n][1] != group] + [name]
        if name == "insanity" and "overclocked" not in t["inv"]:
            t["inv"].append("overclocked")
    say(
        f"{name.capitalize()} {'on' if name in t['inv'] else 'off'}: {text}. Raid level "
        f"{toa_level(t['inv'])}.",
        "bcyan",
    )


@command("invoke", "invocations")
def cmd_invoke(p: Player, arg: str) -> bool | None:
    t, want = toa(p), arg.strip().lower().rstrip("?!")
    if p.raid:
        say(
            "The raid has begun. Its invocations are: "
            + (", ".join(p.raid["inv"]) or "none")
            + f". Raid level {p.raid['level']}.",
            "bcyan",
        )
        return None
    if want in ("none", "clear", "off"):
        t["inv"] = []
        say("No invocations. Raid level 0.", "bcyan")
        return None
    if not want:
        _list_invocations(t["inv"])
        return None
    name = want if want in INVOCATIONS else next((n for n in INVOCATIONS if want in n), None)
    if not name:
        say("No such invocation. 'invoke' lists them.")
        return None
    _switch_invocation(t, name)
    return True


def _start_raid(p: Player) -> bool | None:
    t = toa(p)
    if raid(p):
        say("You are already in a raid. ('raid leave' ends it)", "byellow")
        return None
    if p.location != "toa_lobby":
        say("Raids start in the lobby of the Tombs of Amascut, south of Sophanem.", "grey")
        return None
    packed = sum(
        n
        for i, n in p.inventory.items()
        if "heal" in ITEMS.get(i, {}) or ITEMS.get(i, {}).get("potion")
    )
    if packed > TOA_PACK:
        say(
            f"The Tombs let you bring {TOA_PACK} pieces of food and potion in all. You carry "
            f"{packed}. The camp bank and the lobby bank take the rest ('deposit').",
            "byellow",
        )
        return None
    p.raid = {
        "inv": list(t["inv"]),
        "level": toa_level(t["inv"]),
        "done": [],
        "solved": [],
        "puzzle": {},
        "deaths": 0,
        "points": 0,
        "loot": None,
    }
    p.location = "toa_nexus"
    say(f"The stone closes behind you. Raid level {p.raid['level']}.", "gold", "bold")
    cmd_look(p, "")
    return True


def _leave_raid(p: Player) -> bool | None:
    if not raid(p):
        say("You are not in a raid.", "grey")
        return None
    end_raid(p)
    p.location = "toa_lobby"
    say("You leave the Tombs. The raid is over.", "byellow")
    cmd_look(p, "")
    return True


def _show_progress(p: Player) -> None:
    r, t = raid(p), toa(p)
    if not r:
        say(
            f"Raids finished: {t['clears']}."
            + (f" Best raid level: {t['best']}." if t["best"] >= 0 else "")
            + f" Next raid level: {toa_level(t['inv'])}. In the lobby, 'invoke' sets the level "
            "and 'raid start' begins.",
            "bcyan",
        )
        return
    say(f"Raid level {r['level']}. Deaths: {r['deaths']}. Points: {r['points']:,}.", "bcyan")
    for path, boss in TOA_PATHS.items():
        print(
            "  "
            + paint("✓ " if path in r["done"] else "  ", "bgreen")
            + paint(f"{path.capitalize():9}", "bwhite")
            + paint(
                "done"
                if path in r["done"]
                else f"{boss.title()} waits"
                if path in r["solved"]
                else "challenge first",
                "grey",
            )
        )
    if len(r["done"]) == 4:
        say("  The Wardens' door is open ('wardens').", "gold")


@command("raid")
def cmd_raid(p: Player, arg: str) -> bool | None:
    want = arg.strip().lower()
    raid(p)  # ends one that you walked out of
    toa(p)
    if want in ("start", "begin", "enter"):
        return _start_raid(p)
    if want in ("leave", "quit", "end"):
        return _leave_raid(p)
    _show_progress(p)
    return None


def _leave_supplies(p: Player) -> None:
    share = next(
        (
            s
            for i, s in (("no help needed", 0), ("need less help", 1), ("need some help", 2))
            if invoked(p, i)
        ),
        3,
    )
    if not share:
        return
    p.add("honey locust", 2 * share)
    if share == 3 or len(current_raid(p)["done"]) % 2 == 0:
        p.add("ambrosia")
    say(
        f"A helpful spirit leaves supplies: {2 * share} honey locusts"
        + (" and ambrosia" if share == 3 or len(current_raid(p)["done"]) % 2 == 0 else "")
        + ".",
        "bgreen",
    )


@on_kill.listen(order=AFTER_SLAYER)
def _raid_kill(p: Player, target: str) -> None:
    if target == "menaphite akh" and quest_stage(p, "beneath_cursed_sands") == "akh":
        p.quests["beneath_cursed_sands"] = "door"
        say(
            "The akh comes apart in the wind. Behind it, the pyramid's door has three dials. "
            "('dial')",
            "byellow",
            "bold",
        )
        return
    r = p.raid
    if not r or not MONSTERS[target].get("toa"):
        return
    if target == "the wardens":
        r["points"] += 3000
        t = toa(p)
        t["clears"] += 1
        t["best"] = max(t["best"], r["level"])
        r["loot"] = "waiting"
        p.location = "toa_vault"
        banner("TOMBS OF AMASCUT: COMPLETE", color="byellow", line_color="gold")
        say(
            f"The second Warden falls, and the floor opens onto the vault. Raids finished: "
            f"{t['clears']}. Open the sarcophagus with 'claim'.",
            "gold",
            "bold",
        )
        return
    path = next(k for k, b in TOA_PATHS.items() if b == target)
    r["done"].append(path)
    r["points"] += 1000
    p.location = "toa_nexus"
    p.hp = min(p.max_hp, p.hp + p.max_hp // 3)
    say(
        f"The path of {path.capitalize()} is finished. You return to the nexus. "
        + (
            f"{4 - len(r['done'])} to go."
            if len(r["done"]) < 4
            else "All four are done, and the Wardens' door is open ('wardens')."
        ),
        "bgreen",
        "bold",
    )
    _leave_supplies(p)


def unique_chance(r: Any) -> Any:
    """Chance of a unique: 3% at raid level 0, 15% at 300, less for lost points."""
    return min(0.25, 0.03 + r["level"] * 0.0004) * min(1, r["points"] / 9000)


TOA_COMMON = [
    ("soul rune", 30, 60),
    ("blood rune", 80, 160),
    ("death rune", 120, 240),
    ("raw monkfish", 25, 50),
    ("grimy torstol", 4, 8),
    ("runite ore", 6, 12),
    ("magic logs", 50, 100),
    ("uncut diamond", 10, 20),
    ("dragon bones", 15, 30),
    ("coins", 60000, 140000),
]


@command("claim")
def cmd_claim(p: Player, arg: str) -> bool | None:
    r = raid(p)
    if not r or p.location != "toa_vault" or r["loot"] != "waiting":
        say("There is nothing here to claim.", "grey")
        return None
    r["loot"] = "taken"
    unique = None
    if random.random() < unique_chance(r):
        unique = random.choices(list(TOA_UNIQUES), weights=list(TOA_UNIQUES.values()))[0]
    glow = "purple" if unique else "white"
    layer_frames(
        (CHEST_SHUT, "brown"),
        (CHEST_SHUT, glow),
        (CHEST_SHUT, glow, "bold"),
        (CHEST_OPEN, glow),
        (CHEST_OPEN, "gold", "bold"),
        delay=0.3,
    )
    if unique:
        p.add(unique)
        log_loot(p, unique, 1, "the wardens")
        say(f"The light turns PURPLE. {unique.upper()}!", "bmagenta", "bold")
        return True
    size = (0.5 + min(1, r["points"] / 9000) / 2) * (1 + r["level"] / 150)
    for item, lo, hi in random.sample(TOA_COMMON, 3):
        n = max(1, int(random.randint(lo, hi) * size))
        p.add(item, n)
        log_loot(p, item, n, "the wardens")
        print("  " + paint(f"Loot: {item} x{n:,}", "byellow"))
    return True


@guide_rows.listen(order=110)
def _guide_rewards(guide: ItemGuide) -> None:
    for i, w in TOA_UNIQUES.items():
        guide.put(i, "get", f"the Tombs of Amascut, {w} in 24 of its rare rewards")
    for i in ("honey locust", "ambrosia"):
        guide.put(i, "get", "a helpful spirit, between bosses in the Tombs of Amascut")


# --- the rooms ------------------------------------------------------------------------
ROOMS.update(
    {
        "jaltevas": dict(
            name="Jaltevas",
            desc="A camp of tents at the foot of a pyramid with no name on any map. The "
            "pyramid's door faces the camp ('pyramid').",
            exits={"north": "sophanem", "pyramid": "toa_lobby"},
            bank=True,
            members=True,
        ),
        "toa_lobby": dict(
            name="Tombs of Amascut: Lobby",
            desc="A quiet hall. An obelisk by the wall holds the invocations ('invoke'), and a "
            "stairway goes down to the raid ('raid start'). You may bring 28 pieces of food "
            "and potion.",
            exits={"out": "jaltevas"},
            bank=True,
            prayer_altar=True,
            members=True,
            qlock=(
                "beneath_cursed_sands",
                ("complete",),
                "The pyramid is sealed. (Quest: Beneath Cursed Sands, Maisa in Sophanem)",
            ),
        ),
        "toa_nexus": dict(
            name="Tombs of Amascut: Nexus",
            desc="Four doors around a dark pool: a crocodile ('crondis'), an eye ('het'), a scarab "
            "('scabaras') and a baboon ('apmeken'). A fifth door, sealed until the four are "
            "done, goes down ('wardens').",
            exits={**{path: f"toa_{path}" for path in TOA_PATHS}, "wardens": "toa_wardens"},
            members=True,
        ),
        "toa_crondis": dict(
            name="The Path of Crondis",
            desc="A dying palm stands over a dry basin. Beyond it, something large moves in the "
            "water.",
            exits={"back": "toa_nexus"},
            members=True,
        ),
        "toa_het": dict(
            name="The Path of Het",
            desc="A shaft of light crosses a hall of mirrors. The far door has a seal of dark glass.",
            exits={"back": "toa_nexus"},
            members=True,
        ),
        "toa_scabaras": dict(
            name="The Path of Scabaras",
            desc="Nine tiles in a square, in front of a shut door. The walls tick with insects.",
            exits={"back": "toa_nexus"},
            members=True,
        ),
        "toa_apmeken": dict(
            name="The Path of Apmeken",
            desc="Incense and damp fur. Three baboons sit in a row and watch you.",
            exits={"back": "toa_nexus"},
            members=True,
        ),
        "toa_wardens": dict(
            name="The Wardens' Chamber",
            desc="Two stone giants sit on either side of an obelisk, and light runs between them.",
            exits={"back": "toa_nexus"},
            members=True,
        ),
        "toa_vault": dict(
            name="The Vault",
            desc="A low room of gold and dust, with one sarcophagus ('claim'). The stairs go up "
            "('up').",
            exits={"up": "toa_lobby"},
            members=True,
        ),
    }
)
for _rm in ("jaltevas", "toa_lobby", *TOA_ROOMS):
    REGIONS[_rm] = "AlKharid"
ROOMS["sophanem"]["exits"]["south"] = "jaltevas"
ROOMS["sophanem"]["desc"] += " MAISA waits by the south gate, on the road to Jaltevas."
ROOMS["sophanem"]["npc"] = npcs_in("sophanem") + ["beneath_cursed_sands"]
for _path, _boss in TOA_PATHS.items():
    QUEST_SPAWNS.append(
        (
            f"toa_{_path}",
            _boss,
            (
                lambda k: (
                    lambda p: (
                        bool(p.raid) and k in p.raid["solved"] and k not in current_raid(p)["done"]
                    )
                )
            )(_path),
        )
    )
QUEST_SPAWNS.append(
    (
        "toa_wardens",
        "the wardens",
        lambda p: bool(p.raid) and not p.raid["loot"] and len(current_raid(p)["done"]) == 4,
    )
)


@cmd_go.around
def _guard_the_doors(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    here = p.location
    dest = ROOMS[here]["exits"].get(DIRECTIONS.get(arg.strip().lower(), arg.strip().lower()))
    if dest == "toa_wardens" and len((raid(p) or {"done": ()})["done"]) < 4:
        say("The Wardens' door is sealed until all four paths are done.", "byellow")
        return None
    if here == "toa_vault" and dest and (p.raid or {}).get("loot") == "waiting":
        say("Open the sarcophagus first ('claim'). It will not wait for you.", "byellow")
        return None
    r = inner(p, arg)
    raid(p)  # walking out ends the raid
    return r


@cmd_look.around
def _look_at_puzzle(inner: Callable[..., Any], p: Player, _a: str) -> Any:
    r = inner(p, _a)
    if p.raid:
        puzzle_shown(p)
    return r


ALL_QUESTS["beneath_cursed_sands"] = "Beneath Cursed Sands"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["beneath_cursed_sands"] = 2
QUEST_STARTS["beneath_cursed_sands"] = "Maisa, Sophanem"
NPC_NAMES["beneath_cursed_sands"] = "Maisa"
QUEST_HINTS["beneath_cursed_sands"] = {
    "akh": "defeat the Menaphite akh at Jaltevas, south of Sophanem",
    "door": "open the pyramid at Jaltevas ('dial')",
}

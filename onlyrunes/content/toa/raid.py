"""Starting, leaving and finishing the raid: invocations, progress, the chest and the rooms."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.content.art.tombs_of_amascut import CHEST_OPEN, CHEST_SHUT
from onlyrunes.content.toa.puzzles import puzzle_shown
from onlyrunes.content.toa.rewards import TOA_UNIQUES
from onlyrunes.content.toa.state import INVOCATIONS, TOA_PATHS, path_level, toa
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    REGIONS,
    ROOMS,
    Monster,
    command,
    npcs_in,
)
from onlyrunes.core.term import banner, col, paint, say
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.raids.runs import add_raid
from onlyrunes.systems.raids.state import (
    Chest,
    Raid,
    Run,
    Stage,
    Step,
    chosen,
    current_raid,
    raid_level,
)
from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.world.look import cmd_look


def toa_level(names: list[str]) -> int:
    return sum(INVOCATIONS[n][0] for n in names)


def _highest_level() -> int:
    best: dict[str, int] = {}
    for n, (lvl, g, _t) in INVOCATIONS.items():
        best[g or n] = max(best.get(g or n, 0), lvl)
    return sum(best.values())


def _list_invocations(chosen: list[str]) -> None:
    banner("Invocations", color="gold")
    group = None
    for n, (lvl, g, text) in INVOCATIONS.items():
        if g and g != group:
            say(f"  One of these ({g}):", "grey")
        group = g
        on = n in chosen
        print(
            "  "
            + paint("✓ " if on else "  ", "bgreen")
            + paint(f"{col(n, 18)}", "bgreen" if on else "bwhite")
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


def _leave_supplies(p: Player) -> None:
    share = next(
        (
            s
            for i, s in (("no help needed", 0), ("need less help", 1), ("need some help", 2))
            if chosen(p, i)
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
def _akh_falls(p: Player, target: str) -> None:
    if target == "menaphite akh" and quest_stage(p, "beneath_cursed_sands") == "akh":
        p.quests["beneath_cursed_sands"] = "door"
        say(
            "The akh comes apart in the wind. Behind it, the pyramid's door has three dials. "
            "('dial')",
            "byellow",
            "bold",
        )


TOA_COMMON = (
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
)


@guide_rows.listen(order=110)
def _guide_supplies(guide: ItemGuide) -> None:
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
for _rm in (
    "jaltevas",
    "toa_lobby",
    "toa_nexus",
    "toa_wardens",
    "toa_vault",
    *(f"toa_{path}" for path in TOA_PATHS),
):
    REGIONS[_rm] = "AlKharid"
ROOMS["sophanem"]["exits"]["south"] = "jaltevas"
ROOMS["sophanem"]["desc"] += " MAISA waits by the south gate, on the road to Jaltevas."
ROOMS["sophanem"]["npc"] = npcs_in("sophanem") + ["beneath_cursed_sands"]


class Tombs(Raid):
    """Four paths in any order, each a puzzle and a boss, then the Wardens."""

    key, name = "toa", "the Tombs of Amascut"
    lobby, first, hub, vault = "toa_lobby", "toa_nexus", "toa_nexus", "toa_vault"
    steps = {
        **{path: Step(f"toa_{path}", boss) for path, boss in TOA_PATHS.items()},
        "wardens": Step("toa_wardens", "the wardens", 3000),
    }
    options = INVOCATIONS
    pack, magic_times = 28, 4
    chest = Chest(
        "the wardens",
        "tombs of amascut",
        TOA_UNIQUES,
        TOA_COMMON,
        usual_chance=0.09,
        art=(CHEST_SHUT, CHEST_OPEN),
    )

    def plan(self, options: list[str]) -> list[Stage]:
        return [(list(TOA_PATHS), len(TOA_PATHS)), (["wardens"], 1)]

    def extras(self) -> Run:
        return {"solved": [], "puzzle": {}}

    def ready(self, p: Player, run: Run, step: str) -> bool:
        return step == "wardens" or step in run["solved"]

    def sealed(self, step: str) -> str:
        if step == "wardens":
            return "The Wardens' door is sealed until all four paths are done."
        return "The door will not open. ('raid start' in the lobby)"

    def on_start(self, p: Player, run: Run) -> None:
        say(f"The stone closes behind you. Raid level {run['level']}.", "gold", "bold")

    def on_step(self, p: Player, run: Run, step: str) -> None:
        p.hp = min(p.max_hp, p.hp + p.max_hp // 3)
        left = len(TOA_PATHS) - len(run["done"])
        say(
            f"The path of {step.capitalize()} is finished. You return to the nexus. "
            + (
                f"{left} to go."
                if left
                else "All four are done, and the Wardens' door is open ('wardens')."
            ),
            "bgreen",
            "bold",
        )
        _leave_supplies(p)

    def on_win(self, p: Player, run: Run) -> None:
        banner("TOMBS OF AMASCUT: COMPLETE", color="byellow")
        say(
            "The second Warden falls, and the floor opens onto the vault. Raids finished: "
            f"{toa(p)['clears']}. Open the sarcophagus with 'claim'.",
            "gold",
            "bold",
        )

    def on_end(self, p: Player) -> None:
        for item in ("honey locust", "ambrosia"):
            p.inventory.pop(item, None)

    def scale(self, p: Player, m: Monster) -> None:
        lvl = raid_level(p)
        f = 1 + lvl * 0.002  # gentler than Old School, which adds 2% for every 5 levels
        path = 1 + 0.05 * path_level(p) * (m["name"] != "the wardens")
        m["hp"] = m["cur"] = int(m["hp"] * f)
        m["attack"], m["defence"] = int(m["attack"] * f), int(m["defence"] * f)
        m["max_hit"] = int(m["max_hit"] * min(2.5, f) * path)
        m["hun_style"] = "melee" if m["name"] == "ba-ba" else "magic"
        if m["name"] == "akkha":
            m["guard"] = "melee"

    def big_hit_scale(self, p: Player) -> float:
        return min(1.5, 1 + raid_level(p) * 0.001)

    def prayer_lets_through(self, p: Player) -> float:
        return 0.6 if chosen(p, "quiet prayers") else 0.5

    def after_turn(self, p: Player, lost: int) -> None:
        if lost and chosen(p, "deadly prayers"):
            p.prayer_points = max(0, p.prayer_points - lost * 0.2)

    def death_limit(self, run: Run) -> int | None:
        limits = {"persistence": 5, "softcore run": 3, "hardcore run": 1}
        return next((n for name, n in limits.items() if name in run["inv"]), None)

    def unique_chance(self, run: Run) -> float:
        """3% at raid level 0, 15% at 300, less for lost points."""
        base = min(0.25, 0.03 + run["level"] * 0.0004)
        return base * min(1, float(run["points"]) / self.full_points)

    def loot_size(self, run: Run) -> float:
        return super().loot_size(run) * (1 + float(run["level"]) / 150)


add_raid(Tombs())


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

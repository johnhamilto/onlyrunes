"""Repeated skilling commands: 'mine iron 10', 'cook all'."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import HANDLERS, ITEMS, Command
from onlyrunes.core.term import paint, say, session
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.character.consumables import eat_up
from onlyrunes.systems.commands.runs import REPEAT_SECONDS, RUNS, RunKind, current_run, play_run
from onlyrunes.systems.skills.fishing import harpoon_seconds
from onlyrunes.systems.skills.jewellery import gem_uncut
from onlyrunes.systems.skills.tools import TOOL_SECONDS, best_tool

# Skilling verbs that repeat: 'mine iron 10', 'cook all', 'bury 5'. The run
# goes on a timer: REPEAT_SECONDS an action, or the speed of your axe or pickaxe.
INSTANT = {"saw", "tan"}  # paid services without XP: the whole order at once


def _tool_kind(p: Player, verb: str, arg: str) -> str | None:
    if verb == "mine":
        return "pickaxe"
    if verb in ("chop", "cut") and not (arg and gem_uncut(arg)):
        return "axe"
    return None


def _repeat_beat(p: Player) -> float:
    """Seconds until the next action: a better tool is a faster one."""
    run = current_run(p)
    verb, arg = run["repeat"], run["arg"]
    if verb == "fish":
        return harpoon_seconds(p, arg)
    kind = _tool_kind(p, verb, arg)
    if not kind:
        return REPEAT_SECONDS
    tool = best_tool(p, kind)  # one that is above your level works as bronze
    return TOOL_SECONDS[ITEMS[tool]["tier"] if tool else 0]


def split_count(arg: str) -> tuple[str, int | None]:
    """Split a count, 'all' or 'auto' off an argument: (rest, n). n is None for
    'all': repeat until something stops it."""
    parts = (arg or "").strip().lower().split()
    auto = [w for w in parts if w == "auto"]
    parts = [w for w in parts if w != "auto"]
    for at in (-1, 0):
        if parts and (parts[at].isdigit() or parts[at] == "all"):
            w = parts.pop(at)
            return " ".join(parts), None if w == "all" else max(1, int(w))
    return " ".join(parts), None if auto else 1


def _quietly(
    p: Player, handler: Command, arg: str
) -> tuple[bool | None, dict[str, int], dict[str, int]]:
    """One action without its chatter: (result, what it used, what it made)."""
    before = dict(p.inventory)
    session.quiet = True
    try:
        r = handler(p, arg)
    finally:
        session.quiet = False
    return (r, *changes(p, before))


def changes(p: Player, before: dict[str, int]) -> tuple[dict[str, int], dict[str, int]]:
    used = {i: q - p.count(i) for i, q in before.items() if p.count(i) < q}
    made = {i: q - before.get(i, 0) for i, q in p.inventory.items() if q > before.get(i, 0)}
    return used, made


def tally_line(
    p: Player, used: dict[str, int], made: dict[str, int], planned: int | None = None
) -> str:
    """'9 left, 214 held': actions until the materials or the planned number
    run out, and how many of the product you own. '' when neither applies."""
    left = [p.count(i) // q for i, q in used.items()]
    if planned is not None:
        left.append(planned)
    out = [f"{min(left):,} left"] if left else []
    item = next((i for i in made if i != "coins"), next(iter(made), None))
    if item:
        banked = p.bank.get(item, 0)
        out.append(f"{p.count(item):,} held" + (f" + {banked:,} banked" if banked else ""))
    return ", ".join(out)


def _summary(p: Player, done: int, inv0: dict[str, int], sk0: dict[str, int]) -> None:
    parts = []
    for item in sorted(set(p.inventory) | set(inv0)):
        d = p.inventory.get(item, 0) - inv0.get(item, 0)
        if d:
            parts.append(f"{'+' if d > 0 else ''}{d:,} {item}")
    for s in SKILLS:
        d = p.skills[s] - sk0.get(s, 0)
        if d:
            parts.append(f"+{int(d):,} {s} xp")
    say(
        f"({done:,} action{'s' if done != 1 else ''})  "
        + ("  ".join(parts) if parts else "nothing to show for it"),
        "bcyan",
    )


def run_instant(p: Player, handler: Command, arg: str, n: int | None) -> None:
    """A service that fills the whole order at once."""
    inv0, sk0, done = dict(p.inventory), dict(p.skills), 0
    while n is None or done < n:
        if _quietly(p, handler, arg)[0] is None:
            handler(p, arg)  # again, aloud, to say why it stopped
            break
        done += 1
    if done:
        session.attempted = True
        _summary(p, done, inv0, sk0)


def start_repeat(p: Player, verb: str, arg: str, n: int | None) -> None:
    p.auto = {
        "repeat": verb,
        "arg": arg,
        "count": n,
        "done": 0,
        "tries": 0,
        "used": {},
        "hurt": False,
        "room": p.location,
        "inv": dict(p.inventory),
        "xp": dict(p.skills),
    }
    play_run(p, crowded=_repeat_finish if n is None else None)


def _repeat_finish(p: Player, why: str = "") -> None:
    a, p.auto = current_run(p), None
    if a["tries"]:
        _summary(p, a["done"] or a["tries"], a["inv"], a["xp"])
    if why:
        say(why, "byellow")


def _repeat_step(p: Player) -> None:
    """One action of a repeated skilling command. An action counts when it
    worked or used something up, so 'chop magic 10' ends with ten logs."""
    a = current_run(p)
    handler, arg = HANDLERS[a["repeat"]], a["arg"]
    if a["hurt"] and p.hp <= p.max_hp * 0.4:
        eat_up(p)
        if p.hp <= p.max_hp * 0.4:
            _repeat_finish(p, "You stop: badly hurt, and out of food.")
            return
    hp, xp = p.hp, sum(p.skills.values())
    session.step_note = ""
    r, used, made = _quietly(p, handler, arg)
    if r is None:  # blocked: no materials, tool or level
        _repeat_finish(p)
        handler(p, arg)  # again, aloud, to say why
        return
    session.attempted = True
    kind = _tool_kind(p, a["repeat"], arg)
    if kind and not a["tries"]:
        print(
            "  "
            + paint(
                f"({best_tool(p, kind) or 'basic tool'}: {_repeat_beat(p):g}s an action)", "grey"
            )
        )
    a["tries"] += 1
    a["used"] = used or a["used"]
    if r or used:
        a["done"] += 1
    a["hurt"] = a["hurt"] or p.hp < hp
    planned = None if a["count"] is None else a["count"] - a["done"]
    _say_repeat_step(p, made, planned, int(sum(p.skills.values()) - xp), hp - p.hp)
    if planned == 0 or p.location != a["room"] or p.combat is not None:
        _repeat_finish(p)


def _say_repeat_step(
    p: Player, made: dict[str, int], planned: int | None, xp: int, lost: int
) -> None:
    """The one line that a step of a run prints."""
    got = [session.step_note] if session.step_note else []
    got += [f"+{q:,} {i}" for i, q in made.items()]
    if xp:
        got.append(f"+{xp:,} xp")
    if lost > 0:
        got.append(f"-{lost} hp ({p.hp}/{p.max_hp})")
    tally = tally_line(p, current_run(p)["used"], made, planned)
    print(
        "  "
        + paint("  ".join(got) or "no luck", "bcyan" if xp else "grey")
        + (paint(f"  ({tally})", "grey") if tally else "")
    )


RUNS["repeat"] = RunKind(_repeat_step, _repeat_finish, _repeat_beat)

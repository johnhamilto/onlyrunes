"""The quest journal: stages, hints and quest points."""

from __future__ import annotations

from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, QUEST_HINTS, QUEST_POINTS, QUEST_STARTS, command
from onlyrunes.core.term import banner, paint, say, show_art


def quest_stage(p: Player, key: str) -> str:
    return p.quests.get(key, "not_started")


@command("quests", "quest", "journal")
def cmd_quests(p: Player, _a: str) -> None:
    done = sum(1 for k in ALL_QUESTS if quest_stage(p, k) == "complete")
    banner(f"Quest Journal  ({done}/{len(ALL_QUESTS)})", color="gold")
    print(
        "  "
        + paint(f"Quest points: {quest_points(p)}", "byellow")
        + paint(f"   ({GUILD_QP} needed for the Champions' Guild)", "grey")
    )
    for key, title in ALL_QUESTS.items():
        raw = quest_stage(p, key)
        st = raw if raw in ("not_started", "started", "complete") else "started"
        st = st.replace("_", " ")
        color = {"complete": "bgreen", "started": "byellow"}.get(st, "grey")
        print(
            f"  {title:20} "
            + paint(st, color)
            + paint(f"  ({QUEST_POINTS.get(key, 1)} qp)", "grey")
        )
        if raw == "not_started":  # where it begins
            start = QUEST_STARTS.get(key)
            if start:
                print("    " + paint("start: " + start, "grey"))
        elif raw != "complete":  # current objective
            hint = QUEST_HINTS.get(key, {}).get(raw)
            if hint:
                print("    " + paint("→ " + hint, "bcyan"))


def quest_note(key: str) -> str:
    return "quest: " + ALL_QUESTS.get(key, key)


GUILD_QP = 12  # quest points needed to enter the Champions' Guild


def quest_points(p: Player) -> int:
    return sum(QUEST_POINTS.get(k, 1) for k in ALL_QUESTS if quest_stage(p, k) == "complete")


def complete_quest(
    p: Player,
    key: str,
    text: str,
    *styles: str,
    xp: dict[str, int] | None = None,
    items: dict[str, int] | None = None,
) -> None:
    """Finish a quest: the scroll, what happened, then the experience and items it gives."""
    show_art(ART_QUEST, "gold", center=True)
    banner(f"QUEST COMPLETE: {ALL_QUESTS[key]}", color="byellow", line_color="gold")
    say(text, *styles)
    for skill, amount in (xp or {}).items():
        p.gain_xp(skill, amount)
    for item, count in (items or {}).items():
        p.add(item, count)
    p.quests[key] = "complete"

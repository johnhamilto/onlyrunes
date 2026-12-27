"""The functions the page calls, through Pyodide. Everything goes in and out as text or JSON.

These let JavaScript run the game one command at a time, capturing the coloured
(ANSI) text so that xterm.js can draw it.
"""

from __future__ import annotations

import contextlib
import io
import json
from typing import Any

import onlyrunes.web.panels
import onlyrunes.web.room  # noqa: F401  (links the words of a room)
from onlyrunes.core.banners import LOGO
from onlyrunes.core.player import Player
from onlyrunes.core.term import banner, say, session, show_art
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.commands.runs import auto_step, run_beat
from onlyrunes.systems.help import intro_tips
from onlyrunes.systems.records.achievements import check_achievements
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.saves import clean_macros, deserialize, serialize
from onlyrunes.systems.world.clock import pass_time
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.chain import suggest_chain
from onlyrunes.web.lookup import web_lookup
from onlyrunes.web.offers import web_offers
from onlyrunes.web.outcome import Attempt, command_failed, progress
from onlyrunes.web.status import web_commands, web_panel, web_status

__all__ = [
    "enable_beta",
    "enable_web",
    "player_from_json",
    "player_to_json",
    "web_autostep",
    "web_command",
    "web_commands",
    "web_logo",
    "web_lookup",
    "web_macros",
    "web_new_player",
    "web_offers",
    "web_panel",
    "web_resume",
    "web_room_actions",
    "web_status",
    "web_suggest",
    "web_welcome",
]


def enable_web() -> None:
    """Force ANSI colour on (Pyodide stdout is not a TTY) + enable web anims."""
    session.color = True
    session.web = True


def enable_beta() -> None:
    """Unlock dev/test-only commands (the browser calls this on beta/localhost)."""
    session.beta = True


def _capture(fn: Any, *args: Any, **kwargs: Any) -> Any:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args, **kwargs)
    return buf.getvalue()


def web_logo() -> Any:
    """The title, and what this is."""

    def _show() -> None:
        show_art(LOGO, "gold")
        print()
        say("A text adventure in a world that is totally not Gielinor.", "white")
        say(
            "An unofficial fork of OnlyRunes, a fan-made tribute and parody. It is not "
            "affiliated with, endorsed by or connected to Jagex Ltd. or RuneScape.",
            "grey",
        )

    return _capture(_show)


def web_new_player(name: str) -> Player:
    return Player(name)


def web_welcome(player: Player) -> Any:
    """Welcome line + getting-started guide + room, for a brand-new session."""

    def _show() -> None:
        banner(f"Welcome, {player.name}")
        intro_tips()
        cmd_look(player, "")

    return _capture(_show)


def resume_summary(player: Player) -> None:
    """Greet a player who comes back, and show the room."""
    print()
    say(f"Welcome back, {player.name}. {next_goal(player)}", "white")
    cmd_look(player, "")


def web_resume(player: Player) -> Any:
    """Status summary + location, shown when a saved game is loaded."""
    return _capture(resume_summary, player)


def web_command(player: Player, line: str) -> str:
    """Run one command; return JSON {text, alive, auto, failed} for the
    browser. 'failed' tells the command box to keep what was typed."""
    buf = io.StringIO()
    before, hp = progress(player), player.hp
    fighting = player.combat is not None
    with contextlib.redirect_stdout(buf):
        alive = dispatch(player, line)
    failed = bool(alive) and command_failed(
        Attempt(player, line, before, hp, session.attempted, buf.getvalue()), fighting
    )
    return json.dumps(
        {
            "text": buf.getvalue(),
            "alive": alive,
            "auto": player.auto is not None,
            "beat": int(run_beat(player) * 1000),
            "steady": bool((player.auto or {}).get("steady")),
            "failed": failed,
        }
    )


def web_autostep(player: Player) -> str:
    """One autopilot kill or repeated action, browser-paced. Same shape as web_command."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        auto_step(player)
        pass_time(player)
        check_achievements(player)
    return json.dumps(
        {
            "text": buf.getvalue(),
            "alive": True,
            "auto": player.auto is not None,
            "beat": int(run_beat(player) * 1000),
            "steady": bool((player.auto or {}).get("steady")),
        }
    )


def web_macros(player: Player, new: str | None = None) -> str:
    """The player's own buttons as JSON; pass JSON to replace them."""
    if new is not None:
        player.macros = clean_macros(json.loads(new))
    return json.dumps(player.macros)


def web_suggest(player: Player, text: str) -> str:
    """JSON for the command box: {spans, suggest, hint, ghost}. spans always
    join back to the exact text; suggest rows are [full command, label, usable]."""
    try:
        return json.dumps(suggest_chain(player, text))
    except Exception:  # typing must never break the game
        return json.dumps({"spans": [[text, ""]], "suggest": [], "hint": "", "ghost": ""})


def player_to_json(player: Player) -> str:
    return json.dumps(serialize(player))


def player_from_json(text: str) -> Player:
    return deserialize(json.loads(text))

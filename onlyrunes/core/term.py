"""Text output: colours, wrapping, banners and meters, and the state of this session."""

from __future__ import annotations

import os
import re
import sys
import textwrap
from dataclasses import dataclass, field


# ANSI colors that gracefully disable when output isn't an interactive
# terminal (so piped/scripted runs stay clean) or when NO_COLOR is set.
def _supports_color() -> bool:
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR") is not None:
        return True
    try:
        return sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
    except Exception:
        return False


XP_RATE = 5  # global XP multiplier (5x) — faster progression


@dataclass
class Session:
    """What is true of this run of the program, not of a player."""

    color: bool = field(default_factory=_supports_color)
    web: bool = False  # running in the browser
    beta: bool = False  # allows the test-only commands
    quiet: bool = False  # batches silence each step's chatter
    step_note: str = ""  # a few words from a quiet step, for the run's own line
    attempted: bool = False  # did the last command get as far as trying something?
    spell_cast: str | None = None  # by this attack, for its on-hit effect


session = Session()
# Style/colour codes
_CODES = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "italic": "\033[3m",
    "underline": "\033[4m",
    "black": "\033[30m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "grey": "\033[90m",
    "bred": "\033[91m",
    "bgreen": "\033[92m",
    "byellow": "\033[93m",
    "bblue": "\033[94m",
    "bmagenta": "\033[95m",
    "bcyan": "\033[96m",
    "bwhite": "\033[97m",
    "gold": "\033[38;5;220m",
    "orange": "\033[38;5;208m",
    "brown": "\033[38;5;130m",
    "purple": "\033[38;5;141m",
    "lime": "\033[38;5;154m",
    "teal": "\033[38;5;44m",
}


def paint(text: str, *styles: str) -> str:
    """Wrap text in ANSI style codes (no-op when colour is disabled)."""
    if not session.color or not styles:
        return str(text)
    prefix = "".join(_CODES.get(s, "") for s in styles)
    return f"{prefix}{text}{_CODES['reset']}"


def strip_ansi(text: str) -> str:
    return re.sub(r"\033\[[0-9;]*m", "", text)


def visible_len(text: str) -> int:
    return len(strip_ansi(text))


def say(text: str = "", *styles: str) -> None:
    """Print word-wrapped narration, optionally tinted with ANSI styles."""
    if session.quiet:
        return
    if text == "":
        print()
        return
    wrapped = textwrap.fill(str(text), width=78)
    print(paint(wrapped, *styles) if styles else wrapped)


def banner(text: str, color: str = "gold", line_color: str = "brown") -> None:
    """A framed, centered title bar."""
    bar = paint("=" * 78, line_color)
    title = paint(str(text).center(78), color, "bold")
    print(f"\n{bar}\n{title}\n{bar}")


def rule(color: str = "grey") -> None:
    print(paint("-" * 78, color))


def show_art(art: str, *styles: str, center: bool = False) -> None:
    """Print multi-line ASCII art without word-wrapping, optionally tinted."""
    for raw in art.strip("\n").splitlines():
        line = raw.center(78) if center else raw
        print(paint(line, *styles) if styles else line)


def an(name: str) -> str:
    """The name with its article: "a ruby", "an iron dagger"."""
    vowel = name.lower().startswith(("a", "e", "i", "o", "u")) and not name.startswith("uni")
    return f"{'an' if vowel else 'a'} {name}"


def bar_meter(
    current: int,
    maximum: int,
    width: int = 20,
    fill_color: str = "bgreen",
    empty_color: str = "grey",
) -> str:
    """Return a colored [#####-----] style meter."""
    current = max(0, current)
    ratio = (current / maximum) if maximum else 0
    filled = min(width, int(round(ratio * width)))  # food can heal past the maximum
    if ratio > 0.5:
        fc = fill_color
    elif ratio > 0.25:
        fc = "byellow"
    else:
        fc = "bred"
    bar = paint("█" * filled, fc) + paint("░" * (width - filled), empty_color)
    return f"{bar} {current}/{maximum}"


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))

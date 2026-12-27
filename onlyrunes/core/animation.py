"""Plays text art as an animation, in a terminal or on the page."""

from __future__ import annotations

import json
import sys
import time

from onlyrunes.core.term import paint, session, visible_len

# Plays a sequence of ASCII-art frames as a real animation:
#   * in a terminal (TTY): redraws frames in place using ANSI cursor moves.
#   * in the browser (Pyodide): emits a marked block that index.html parses
#     out and plays with JS timers + xterm cursor control.
#   * otherwise (piped/tests): prints the final frame once, no control codes.
# Frames may carry their own ANSI colour (built with paint()); centering is by
# *visible* width so embedded colour codes don't throw off the alignment.
ANIM_OPEN = "\x00\x00ONLYRUNES_ANIM\x00"  # sentinels never appear in game text
ANIM_CLOSE = "\x00ONLYRUNES_ANIM\x00\x00"


def tint(art: str, *styles: str) -> str:
    """Paint every line of an art block (so a frame can be one solid colour)."""
    return "\n".join(paint(ln, *styles) for ln in art.strip("\n").splitlines())


def animate(
    frames: list[str],
    delay: float = 0.14,
    loops: int = 1,
    color: str | tuple[str, ...] | None = None,
    center: bool = True,
    hold: float = 0.0,
    still: str | None = None,
) -> None:
    """Play `frames` (list of multi-line art strings) as an animation.

    Frames are *block*-centered with one shared offset (so the art stays
    rock-steady from frame to frame, even as colour/details change).
    `still` is what a page set to reduced motion shows instead of the last frame."""
    blocks = [f.strip("\n").splitlines() for f in frames if f.strip("\n")]
    if not blocks:
        return
    height = max(len(b) for b in blocks)
    rendered = _align(blocks, height, (color,) if isinstance(color, str) else color or (), center)
    loops = max(1, loops)
    if session.web:
        spec = {
            "frames": rendered,
            "delay": int(delay * 1000),
            "loops": loops,
            "hold": int(hold * 1000),
            "height": height,
            **({"still": still} if still else {}),
        }
        sys.stdout.write(ANIM_OPEN + json.dumps(spec) + ANIM_CLOSE + "\n")
    elif session.color and _is_tty():
        _play_in_terminal(rendered, height, delay, loops, hold)
    else:
        print(rendered[-1])  # static fallback (pipes / tests)


def _align(blocks: list[list[str]], height: int, color: tuple[str, ...], center: bool) -> list[str]:
    """The frames as text of equal height and indent, so that nothing moves between them."""
    indent = 0
    if center:
        maxw = max((visible_len(ln) for b in blocks for ln in b), default=0)
        indent = max(0, (78 - maxw) // 2)
    pad = " " * indent
    rendered = []
    for b in blocks:
        lines = [""] * (height - len(b)) + b  # bottom-align (things sink)
        rendered.append("\n".join(paint(pad + ln, *color) if ln else ln for ln in lines))
    return rendered


def _play_in_terminal(
    rendered: list[str], height: int, delay: float, loops: int, hold: float
) -> None:
    """Draw each frame over the one before it."""
    up_clear = f"\x1b[{height}A\x1b[0J"  # cursor up `height` rows, clear below
    for li in range(loops):
        for fi, frame in enumerate(rendered):
            sys.stdout.write(frame + "\n")
            sys.stdout.flush()
            if li == loops - 1 and fi == len(rendered) - 1:
                break
            time.sleep(delay)
            sys.stdout.write(up_clear)
            sys.stdout.flush()
    if hold:
        time.sleep(hold)


def _is_tty() -> bool:
    try:
        return sys.stdout.isatty()
    except Exception:
        return False

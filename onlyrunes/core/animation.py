"""Animation engine."""

from __future__ import annotations

import json
import sys
import time
from typing import Any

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
    color: Any = None,
    center: bool = True,
    hold: float = 0.0,
    still: Any = None,
) -> None:
    """Play `frames` (list of multi-line art strings) as an animation.

    Frames are *block*-centered with one shared offset (so the art stays
    rock-steady from frame to frame, even as colour/details change).
    `still` is what a page set to reduced motion shows instead of the last frame."""
    if isinstance(color, str):
        color = (color,)
    blocks = [f.strip("\n").splitlines() for f in frames if f.strip("\n")]
    if not blocks:
        return
    height = max(len(b) for b in blocks)
    indent = 0
    if center:
        maxw = max((visible_len(ln) for b in blocks for ln in b), default=0)
        indent = max(0, (78 - maxw) // 2)
    pad = " " * indent
    rendered = []  # equal height, equal indent => no jitter
    for b in blocks:
        lines = [""] * (height - len(b)) + list(b)  # bottom-align (things sink)
        out = []
        for ln in lines:
            ln = (pad + ln) if ln else ""
            out.append(paint(ln, *color) if (color and ln) else ln)
        rendered.append("\n".join(out))
    loops = max(1, loops)

    if session.web:
        sys.stdout.write(
            ANIM_OPEN
            + json.dumps(
                {
                    "frames": rendered,
                    "delay": int(delay * 1000),
                    "loops": loops,
                    "hold": int(hold * 1000),
                    "height": height,
                    **({"still": still} if still else {}),
                }
            )
            + ANIM_CLOSE
            + "\n"
        )
        return

    if not session.color or not _is_tty():
        print(rendered[-1])  # static fallback (pipes / tests)
        return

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


def _is_tty() -> Any:
    try:
        return sys.stdout.isatty()
    except Exception:
        return False

#!/usr/bin/env python3
# ===========================================================================
#  GENERATED FILE — do not hand-edit.  Edit the fragments in src/ and run
#  `python3 build.py` (build_site.sh does this automatically).  See src/.
# ===========================================================================
"""
OnlyRunes  —  A Text Adventure in Gielinor
==========================================
A terminal text adventure inspired by Old School RuneScape. Explore the cities
of Misthalin, Asgarnia and the Kharidian Desert, train your skills, fight
monsters, bank your loot, trade on the Grand Exchange, unlock members content,
and complete classic quests.

A love letter to Old School RuneScape — not every item, monster or quest, but a
broad, coherent world built to be easy to extend (see the data tables below).

Run with:  python3 adventure.py
"""

import contextlib
import copy
import difflib
import io
import json
import math
import os
import random
import re
import sys
import textwrap
import time


# ===========================================================================
#  COLOR & TEXT-ART TOOLKIT
# ===========================================================================
# ANSI colors that gracefully disable when output isn't an interactive
# terminal (so piped/scripted runs stay clean) or when NO_COLOR is set.

def _supports_color():
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR") is not None:
        return True
    try:
        return sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
    except Exception:
        return False


COLOR = _supports_color()
WEB = False          # set by enable_web() when running in the browser (Pyodide)
BETA = False         # set by enable_beta(); gates dev/test-only commands
XP_RATE = 5          # global XP multiplier (5x) — faster progression

# Style/colour codes
_CODES = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "italic": "\033[3m", "underline": "\033[4m",
    "black": "\033[30m", "red": "\033[31m", "green": "\033[32m",
    "yellow": "\033[33m", "blue": "\033[34m", "magenta": "\033[35m",
    "cyan": "\033[36m", "white": "\033[37m", "grey": "\033[90m",
    "bred": "\033[91m", "bgreen": "\033[92m", "byellow": "\033[93m",
    "bblue": "\033[94m", "bmagenta": "\033[95m", "bcyan": "\033[96m",
    "bwhite": "\033[97m",
    "gold": "\033[38;5;220m", "orange": "\033[38;5;208m",
    "brown": "\033[38;5;130m", "purple": "\033[38;5;141m",
    "lime": "\033[38;5;154m", "teal": "\033[38;5;44m",
}


def paint(text, *styles):
    """Wrap text in ANSI style codes (no-op when colour is disabled)."""
    if not COLOR or not styles:
        return str(text)
    prefix = "".join(_CODES.get(s, "") for s in styles)
    return f"{prefix}{text}{_CODES['reset']}"


def strip_ansi(text):
    import re
    return re.sub(r"\033\[[0-9;]*m", "", text)


def visible_len(text):
    return len(strip_ansi(text))


# ===========================================================================
#  OUTPUT HELPERS
# ===========================================================================

_QUIET = False    # batch actions silence per-swing chatter (not level-ups)


def say(text="", *styles):
    """Print word-wrapped narration, optionally tinted with ANSI styles."""
    if _QUIET:
        return
    if text == "":
        print()
        return
    wrapped = textwrap.fill(str(text), width=78)
    print(paint(wrapped, *styles) if styles else wrapped)


def banner(text, color="gold", line_color="brown"):
    """A framed, centered title bar."""
    bar = paint("=" * 78, line_color)
    title = paint(str(text).center(78), color, "bold")
    print(f"\n{bar}\n{title}\n{bar}")


def rule(color="grey"):
    print(paint("-" * 78, color))


def show_art(art, *styles, center=False):
    """Print multi-line ASCII art without word-wrapping, optionally tinted."""
    for raw in art.strip("\n").splitlines():
        line = raw.center(78) if center else raw
        print(paint(line, *styles) if styles else line)


def bar_meter(current, maximum, width=20, fill_color="bgreen", empty_color="grey"):
    """Return a colored [#####-----] style meter."""
    current = max(0, current)
    ratio = (current / maximum) if maximum else 0
    filled = int(round(ratio * width))
    if ratio > 0.5:
        fc = fill_color
    elif ratio > 0.25:
        fc = "byellow"
    else:
        fc = "bred"
    bar = paint("█" * filled, fc) + paint("░" * (width - filled), empty_color)
    return f"{bar} {current}/{maximum}"


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


# ===========================================================================
#  ANIMATION ENGINE
# ===========================================================================
# Plays a sequence of ASCII-art frames as a real animation:
#   * in a terminal (TTY): redraws frames in place using ANSI cursor moves.
#   * in the browser (Pyodide): emits a marked block that index.html parses
#     out and plays with JS timers + xterm cursor control.
#   * otherwise (piped/tests): prints the final frame once, no control codes.
# Frames may carry their own ANSI colour (built with paint()); centering is by
# *visible* width so embedded colour codes don't throw off the alignment.

ANIM_OPEN = "\x00\x00ONLYRUNES_ANIM\x00"     # sentinels never appear in game text
ANIM_CLOSE = "\x00ONLYRUNES_ANIM\x00\x00"


def _tint(art, *styles):
    """Paint every line of an art block (so a frame can be one solid colour)."""
    return "\n".join(paint(ln, *styles) for ln in art.strip("\n").splitlines())


def animate(frames, delay=0.14, loops=1, color=None, center=True, hold=0.0):
    """Play `frames` (list of multi-line art strings) as an animation.

    Frames are *block*-centered with one shared offset (so the art stays
    rock-steady from frame to frame, even as colour/details change)."""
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
    rendered = []                        # equal height, equal indent => no jitter
    for b in blocks:
        lines = [""] * (height - len(b)) + list(b)   # bottom-align (things sink)
        out = []
        for ln in lines:
            ln = (pad + ln) if ln else ""
            out.append(paint(ln, *color) if (color and ln) else ln)
        rendered.append("\n".join(out))
    loops = max(1, loops)

    if WEB:
        sys.stdout.write(ANIM_OPEN + json.dumps({
            "frames": rendered, "delay": int(delay * 1000),
            "loops": loops, "hold": int(hold * 1000), "height": height,
        }) + ANIM_CLOSE + "\n")
        return

    if not COLOR or not _is_tty():
        print(rendered[-1])              # static fallback (pipes / tests)
        return

    up_clear = f"\x1b[{height}A\x1b[0J"   # cursor up `height` rows, clear below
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


def _is_tty():
    try:
        return sys.stdout.isatty()
    except Exception:
        return False


# ===========================================================================
#  TEXT ART
# ===========================================================================

LOGO = r"""
   ____                  _____
  |  _ \ _   _ _ __   ___/ ____|  ___ __ _ _ __   ___
  | |_) | | | | '_ \ / _ \____ \ / __/ _` | '_ \ / _ \
  |  _ <| |_| | | | |  __/____) | (_| (_| | |_) |  __/
  |_| \_\\__,_|_| |_|\___|_____/ \___\__,_| .__/ \___|
        T E X T   A D V E N T U R E       |_|
"""

ART_SWORDS = r"""
        ,                       ,
       /|          _____        |\
      | |        .'     '.      | |
      |/        / Battle! \      \|
   >==[]========(  vs  )========[]==<
              \         /
               '._____.'
"""

ART_LEVELUP = r"""
       .    *        .   ___   .       *      .
   *      .     LEVEL UP!  / _ \    .      *
       .------------------| | | |------------------.
        '*.   .  *    .    \_\_/    *   .   .*'
"""

ART_VICTORY = r"""
   __      ___ ___ _____ ___  _____   __
   \ \    / /_ _/ __|_   _/ _ \| _ \ \ / /
    \ \/\/ / | | (__  | || (_) |   /\ V /
     \_/\_/ |___\___| |_| \___/|_|_\ |_|
"""

ART_DEATH = r"""
        _____
      .'     '.        Oh dear, you are dead!
     /  x   x  \
    |    ___    |      You wake up in Lumbridge...
     \  \___/  /
      '._____.'
"""

ART_QUEST = r"""
    .-----------------------------------------.
   ( ~ ~ ~  Q U E S T   C O M P L E T E  ~ ~ ~ )
    '-----------------------------------------'
"""

# ---- Boss animation frames -----------------------------------------------
# The KBD's varied attacks (faithful to OSRS): melee + four dragonfire breaths,
# each with its own short animation played on the dragon's turn. (The dragon
# itself is the braille KBD_ART further down.)
KBD_BR_FIRE1 = r"""
               (vv) (vv) (vv)
                }    |    {
                ( ~≈≈≈≈~ )
"""
KBD_BR_FIRE2 = r"""
               (VV) (VV) (VV)
              }}}  \|/  {{{
           (  ~≈≈≈ FIRE ≈≈≈~  )
            ~~≈≈≈≈≈≈≈≈≈≈≈≈≈~~
"""
KBD_BR_BITE1 = r"""
               (oo) (oo) (oo)
               /VV\ /VV\ /VV\
              >=== CHOMP ===<
"""
KBD_BR_BITE2 = r"""
               (><) (><) (><)
               \WW/ \WW/ \WW/
             >>=== CRUNCH ===<<
"""
KBD_BR_SHOCK1 = r"""
               (oo) (oo) (oo)
                \z/  \z/  \z/
               z ~=ZAP=~ z
"""
KBD_BR_SHOCK2 = r"""
               (@@) (@@) (@@)
              \_z_\ /_z_/ z
             z~=*= SHOCK =*=~z
"""
KBD_BR_ICE1 = r"""
               (oo) (oo) (oo)
                *.   .*   *.
               *.* . . *.*
"""
KBD_BR_ICE2 = r"""
               (oo) (oo) (oo)
              .*+. *+* .+*.
             *+* FREEZE! +*+
              .  *  .  *  .
"""
KBD_BR_POISON1 = r"""
               (oo) (oo) (oo)
                o O  o O  O o
               ( ~ o ~ o ~ )
"""
KBD_BR_POISON2 = r"""
               (oo) (oo) (oo)
              O o O  o  O o O
            ( ~o~ POISON ~o~ )
             ~ . ~ . ~ . ~ .
"""

# Count Draynor: a giant vampyre that flares its wings and bares its fangs.
BAT_CALM = r"""
       /\                 /\
      /  \    _     _    /  \
     /    \__/ \   / \__/    \
     \    (  o  ) (  o  )    /
      \    \___/   \___/    /
       \______\_____/______/
"""
BAT_FANG = r"""
     \/\                 /\/
      \ \    _     _    / /
       \ \__/ \   / \__/ /
        (  O  ) ^ (  O  )
         \VVV/  |  \VVV/
          \____\|/____/
"""
BAT_DIE1 = r"""
       /\                 /\
      /  \    _     _    /  \
     /    \__/ \   / \__/    \
     \    (  x  ) (  x  )    /
      \    \___/   \___/    /
       \______\_____/______/
"""
BAT_DIE2 = r"""
      ^v^       ^v^      ^v^
          ^v^       ^v^
       a shrieking cloud of bats
"""

# Fallback for any boss without bespoke art.
GEN_ROAR = r"""
       \  |  /        R O A R !
     --=[ >< ]=--
       /  |  \
"""


# King Black Dragon: a three-headed braille dragon (fine dots via JuliaMono).
KBD_ART = '''
                                 ⣠⠴⠋⠁⢀⡼ ⢀⡴⠞⠉⠁  ⢀⡤⠊
                               ⣰⢿⠁  ⢠⢾⣤⠞⠉   ⢀⣠⠞⠋
                             ⣠⡾⠵⠎⠉⣉⡷⠿⣏⠁ ⢸⠃⢀⡴⠛⠳⢤⡀
                         ⣰⣶⠖⠋⣠⢶⠏⣀⣼⡥  ⠈⠳⢤⣟⣠⡟⠁  ⢀⣩⡷⠔
                        ⡼⠁⠁⣠⠞⠁⠘⠋⢁⡟  ⣠   ⣠⡴⣷⠖⠒⠋⠉
                       ⣴⠟⢠⠞⠁ ⢀⣀⣴⠏  ⢰⡷ ⠳⡏⠁⢠⡇     ⣠⠔
                      ⢀⡇ ⣾ ⢀⣾⣟⣿⡽    ⣷  ⢹  ⢣⡀⣀⡤⠖⠋⠁
                    ⣀⢠⠞⠁ ⠉⠠⠟⢛⡿⠋⢀⡤⢶⣶⡞⠁  ⡿⠴⣄ ⣿⠁⠙⣆
                  ⢀⣼⢹⡯    ⣀ ⡞ ⢀⡼⣟⣆⡟   ⢠⣇⡴⠛⠛⢧⡀ ⠈⢧⡀
                  ⡏⠘⠋⣡⡔ ⣠⣞⣭⣤⠤⠤⠶⢿⣆⣷⠃   ⢠⢣⠃   ⠹⡆  ⢸⡂
                  ⣧⡀ ⠃⢀⣠⣾⣿⡺⣳⠖⠚⠉⠉⠈⡏    ⣨⠟⠚⠋⠉⠉⠓⠓   ⢣
                   ⠙⣿⣿⣿⣿⢮⣧⣾⠁ ⣠⠤⠭⠭⡇  ⢠⠞⠑⢦⡀        ⠈
                         ⠈⠹⡄⢀⣿⡆ ⣾⡇ ⣴⠋   ⠙⣦⡀
               ⣠⠴⠋⠁⢀⡼ ⣀⣴⢾⣟⣻⠵⠋⣹⡧⢪⣯⡇⢰⠃⠈⠢⣄  ⢸⣿⡙⠶⣄ ⠸⣄ ⠉⠳⢤⡀
             ⣰⢿⠁  ⢠⢾⣤⣾⠟⠋⣩⣵⢃⣠⣿⣿⣿⣺⡿⢀⡏   ⠈⠛⢦⣸⡇⢳⡀⠈⠙⢦⣼⢦   ⢹⢷⡀
           ⣠⡾⠵⠎⠉⣉⡷⠿⣏⠙⠻⢽⠿⢿⡿⠛⠳⢼⣿⣛⣋⣁⡼     ⣠⠴⡿⠳⣄⢷⢻  ⢉⡿⠷⣏⡉⠉⠶⠽⣦⡀
       ⣰⣶⠖⠋⣠⢶⠏⣀⣼⡥  ⠈⠳⢤⣟⣠⡟⠁  ⢀⣩⡷⠔    ⠐⠴⣯⣁⠚⠁ ⠙⣿⣘⣧⠴⠋  ⠠⣽⣄⡈⢷⢦⡈⠓⢶⣶⡀
      ⡼⠁⠁⣠⠞⠁⠘⠋⢁⡟  ⣠   ⣠⡴⣷⠖⠒⠋⠉          ⠈⠉⠓⠒⢶⡷⣤⡀  ⢠⡀ ⠘⣇⠉⠛ ⠙⢦⡀⠁⠹⡄
     ⣴⠟⢠⠞⠁ ⢀⣀⣴⠏  ⢰⡷ ⠳⡏⠁⢠⡇     ⣠⠔    ⠐⢤⡀     ⣧ ⠉⡷⠃⠰⣷  ⠈⢷⣄⣀  ⠙⢦⠘⢷⡄
    ⢀⡇ ⣾ ⢀⣾⣟⣿⡽    ⣷  ⢹  ⢣⡀⣀⡤⠖⠋⠁       ⠉⠓⠦⣄⡀⣠⠃ ⢸⠁ ⢰⡇   ⠸⣽⣟⣿⣆ ⢸⡆ ⣇
  ⣀⢠⠞⠁ ⠉⠠⠟⢛⡿⠋⢀⡤⢶⣶⡞⠁  ⡿⠴⣄ ⣿⠁⠙⣆          ⢀⡞⠁⢹⡇⢀⡴⠼⡇  ⠙⣶⣶⠦⣄⠈⠻⣟⠛⠧⠈⠁ ⠙⢦⢀⡀
⢀⣼⢹⡯    ⣀ ⡞ ⢀⡼⣟⣆⡟   ⢠⣇⡴⠛⠛⢧⡀ ⠈⢧⡀       ⣠⠏  ⣠⠟⠛⠳⣄⣧   ⠘⣇⣞⡿⣄ ⠘⡆⢀⡀   ⠨⣿⢹⣄
⡏⠘⠋⣡⡔ ⣠⣞⣭⣤⠤⠤⠶⢿⣆⣷⠃   ⢠⢣⠃   ⠹⡆  ⢸⡂     ⣺   ⡾⠁   ⢣⢣    ⢳⣇⣾⠷⠦⠤⢤⣬⣝⣦⡀⠐⣤⡉⠛⠈⡇
⣧⡀ ⠃⢀⣠⣾⣿⡺⣳⠖⠚⠉⠉⠈⡏    ⣨⠟⠚⠋⠉⠉⠓⠓   ⢣    ⢠⠃  ⠐⠓⠋⠉⠉⠛⠚⢯⡀   ⠈⡏⠈⠉⠙⠒⢶⡻⣺⣿⣦⣀ ⠃ ⣠⡇
 ⠙⣿⣿⣿⣿⢮⣧⣾⠁ ⣠⠤⠭⠭⡇  ⢠⠞⠑⢦⡀        ⠈    ⠈         ⣠⠖⠙⢦   ⡯⠭⠥⢤⡀ ⢹⣦⣯⢾⣿⣿⣿⡟⠁
       ⠈⠹⡄⢀⣿⡆ ⣾⡇ ⣴⠋   ⠙⣦⡀                   ⣠⡞⠁  ⠈⢳⡄ ⣿⡆ ⣾⣇ ⡼⠉
    ⣀⣠⢴⣖⣺⠵⠋⣹⡇⢠⣯⡇⢰⠃     ⢸⣷⡀                 ⣰⣿      ⢳ ⣯⣧ ⣿⡉⠳⢽⣒⣶⢤⣀⡀
  ⢠⣾⠟⠋⣩⣵⠃ ⣿⣿⣿⣺⡿⢀⡏      ⢸⡇⢳⡀               ⣰⠃⣿      ⠈⣇⠸⣿⣺⣿⣿⡇ ⢳⣭⡉⠛⢿⣦
  ⠘⠻⠭⠽⠿⠛⠁ ⠸⢿⣛⣋⣁⡼       ⡼  ⢷              ⢰⠇ ⠸⡄      ⠸⣄⣉⣛⣻⠿  ⠙⠻⠿⠭⠽⠛
                      ⠚⠁  ⠘              ⠘   ⠙⠂
'''


def _kbd_intro(name):
    return [_tint(KBD_ART, "grey"), _tint(KBD_ART, "bred"),
            _tint(KBD_ART, "bred", "bold"), _tint(KBD_ART, "grey"),
            _tint(KBD_ART, "bred", "bold")]


def _kbd_death(name):
    return [_tint(KBD_ART, "bred"), _tint(KBD_ART, "grey"),
            _tint(KBD_ART, "grey", "dim")]


def _kbd_br_fire(_=None):
    return [_tint(KBD_BR_FIRE1, "orange", "bold"),
            _tint(KBD_BR_FIRE2, "byellow", "bold"),
            _tint(KBD_BR_FIRE2, "bred", "bold")]


def _kbd_br_bite(_=None):
    return [_tint(KBD_BR_BITE1, "grey"), _tint(KBD_BR_BITE2, "bred", "bold")]


def _kbd_br_shock(_=None):
    return [_tint(KBD_BR_SHOCK1, "bblue", "bold"),
            _tint(KBD_BR_SHOCK2, "bcyan", "bold"),
            _tint(KBD_BR_SHOCK2, "bwhite", "bold")]


def _kbd_br_ice(_=None):
    return [_tint(KBD_BR_ICE1, "bcyan"), _tint(KBD_BR_ICE2, "bwhite", "bold"),
            _tint(KBD_BR_ICE1, "bcyan", "bold")]


def _kbd_br_poison(_=None):
    return [_tint(KBD_BR_POISON1, "green"), _tint(KBD_BR_POISON2, "bgreen", "bold"),
            _tint(KBD_BR_POISON1, "green", "bold")]


# Each KBD turn picks one of these (weighted). Mults scale its base max hit;
# normal dragonfire hits hardest, the elemental breaths trade damage for an
# effect (faithful to OSRS: shock drains stats, ice freezes, poison poisons).
KBD_ATTACKS = [
    {"key": "fire",   "label": "a torrent of dragonfire", "verb": "unleashes",
     "color": ("orange", "bold"),  "builder": _kbd_br_fire,   "mult": 1.4, "w": 3},
    {"key": "melee",  "label": "its three fanged maws",   "verb": "snaps with",
     "color": ("bred", "bold"),    "builder": _kbd_br_bite,   "mult": 1.0, "w": 3},
    {"key": "shock",  "label": "a crackling shock breath", "verb": "breathes",
     "color": ("bblue", "bold"),   "builder": _kbd_br_shock,  "mult": 0.85, "w": 2},
    {"key": "ice",    "label": "a freezing ice breath",    "verb": "breathes",
     "color": ("bcyan", "bold"),   "builder": _kbd_br_ice,    "mult": 0.8, "w": 2},
    {"key": "poison", "label": "a cloud of poison breath", "verb": "breathes",
     "color": ("bgreen", "bold"),  "builder": _kbd_br_poison, "mult": 0.8, "w": 2},
]


def _count_intro(name):
    return [_tint(BAT_CALM, "grey"), _tint(BAT_FANG, "bred", "bold"),
            _tint(BAT_CALM, "bmagenta"), _tint(BAT_FANG, "bred", "bold"),
            _tint(BAT_CALM, "bmagenta", "bold")]


def _count_death(name):
    return [_tint(BAT_DIE1, "bred"), _tint(BAT_DIE1, "grey"),
            _tint(BAT_DIE2, "bmagenta", "dim")]


def _generic_boss_intro(name):
    # a boss with a portrait gets its own art flashed; GEN_ROAR otherwise
    art = MONSTER_ART.get(name, GEN_ROAR)
    return [_tint(art, "grey"), _tint(art, "bred", "bold"),
            _tint(art, "byellow", "bold"), _tint(art, "bred", "bold")]


def _generic_boss_death(name):
    art = MONSTER_ART.get(name, GEN_ROAR)
    return [_tint(art, "bred"), _tint(art, "grey", "dim")]


# Obor, the Hill Giant boss — a braille hill giant (image->braille via JuliaMono).
OBOR_ART = '''
            ⢀⡶⠲⢦⡀
            ⣾⣀⣀⣀⣳
            ⡿⠘⠰⠘⣸⡆
         ⣠⡴⠋⠁ ⢀⡾⠁⠳⣤⡀
     ⣤⠶⠚⠋⠁    ⠈    ⠙⠶⣄
     ⡇               ⠈⠳⢤⡀
     ⡇                  ⠙⢦
     ⢻                   ⢸
     ⠸⣇                  ⢻⡀
      ⠈⠳⢤⣀       ⢀⣀⣀⡀    ⢸⣇
       ⢀⣾⣿        ⢹⣿⡗⣆   ⢸⣿
       ⢹⠉⠉        ⣾⡟ ⠹⡄   ⣿
       ⢸⡆        ⢠⣿⠁  ⠹⡄ ⢀⡇
        ⢧⣠⡄⢀⣀⣀⣀⣠⣤⣤⣼⣇   ⡟  ⣇
 ⣴⣤⣤⣤⣄ ⢀⡟⠈⠍⡿⣿⣿⣿⣿⣿⣿⡟⠛⣧ ⢸⡇  ⢸⡆
⠘⣿⣿⣿⣿⣿⣧⣼⣁⢌⣾⣿⣿⡿⣿⣿⣿⣿⡇ ⣿ ⠘⡇  ⡾
 ⠈⠙⠛⠿⠿⠿⡿⣳⣿⣿⠿⢃⣼⣿⣿⣿⣿⡇ ⣿  ⢷ ⣸⠃
       ⢹⣿⢿⣉⢠⣾⣿⡿⢋⡍⠙⠃ ⢹ ⣠⠞ ⡇
       ⢸⡇⠈⣶⣿⢿⡟ ⣞    ⠘⠘⢁⣀ ⢿
       ⢸⡇ ⠛⠁⣼⠁ ⢹⡄   ⢀⣠⠏⣸ ⠘⣇
       ⢨⡇  ⠸⡇   ⣇   ⢸⡀⢴⣃⣠⠶⠛
       ⡾    ⣧   ⢿⡀  ⠈⢳⡀⠈⠁
       ⢷⠄ ⣀⣠⣿⡇  ⢈⡇   ⣸⣿⡄
       ⠸⡦⣾⣿⣿⡟   ⠘⣷⣄⠙⢸⣿⡿
        ⢷⡙⣿⡿     ⠸⣿⣇⣮⣿⠇
        ⢸⠷⣸⠁      ⠹⣼⣿⣿
       ⣠⡞⢰⣾⡄       ⢻⡉⠙⣦
   ⣠⣴⣾⣿⣿⣟⣼⡿⠟       ⣼⣅⣀⢸⣧
   ⠘⠶⠽⠿⠟⠉        ⢀⣼⣿⣿⣿⣿⠛⠁
                ⠐⠚⠶⠤⠶⠶⠇
'''


def _obor_intro(name):
    return [_tint(OBOR_ART, "byellow"), _tint(OBOR_ART, "gold", "bold"),
            _tint(OBOR_ART, "byellow", "bold"), _tint(OBOR_ART, "gold", "bold"),
            _tint(OBOR_ART, "byellow", "bold")]


def _obor_death(name):
    return [_tint(OBOR_ART, "gold"), _tint(OBOR_ART, "brown"),
            _tint(OBOR_ART, "grey", "dim")]


def _obor_smash(_=None):
    return [_tint(OBOR_ART, "gold", "bold"), _tint(OBOR_ART, "byellow", "bold")]


def _obor_slam_fx(_=None):
    return [_tint(OBOR_ART, "byellow", "bold"), _tint(OBOR_ART, "gold", "bold")]


def _obor_rock_fx(_=None):
    return [_tint(OBOR_ART, "gold", "bold"), _tint(OBOR_ART, "orange", "bold")]


def _count_claw(_=None):
    return [_tint(BAT_CALM, "bmagenta"), _tint(BAT_FANG, "bred", "bold")]


def _count_bite(_=None):
    return [_tint(BAT_FANG, "bmagenta", "bold"), _tint(BAT_FANG, "bred", "bold")]


def _count_swarm(_=None):
    return [_tint(BAT_DIE2, "bmagenta", "bold"), _tint(BAT_DIE2, "bred", "bold")]


# Boss-attack effects (called with the player, monster, and damage dealt).
def _obor_stagger(p, m, dmg):
    sd = getattr(p, "stat_drain", None)
    if sd is None:
        sd = p.stat_drain = {}
    sd["defence"] = sd.get("defence", 0) + 3
    print("  " + paint("The impact rattles your guard! (-3 defence)", "orange"))


def _count_lifesteal(p, m, dmg):
    heal = max(1, dmg // 2)
    m["cur"] = min(m["hp"], m["cur"] + heal)
    print("  " + paint(f"The Count drinks your blood and heals {heal}!", "bmagenta")
          + "  " + bar_meter(max(m["cur"], 0), m["hp"], 18, fill_color="bred"))


def _count_disorient(p, m, dmg):
    sd = getattr(p, "stat_drain", None)
    if sd is None:
        sd = p.stat_drain = {}
    sd["attack"] = sd.get("attack", 0) + 2
    print("  " + paint("The swarm claws and screeches — you're disoriented! "
                       "(-2 attack)", "bmagenta"))


# Movesets: each turn picks one (weighted). mult scales the boss's max hit;
# atype is the damage type (vs your defence + prayer); effect fires on a hit.
OBOR_ATTACKS = [
    {"label": "his giant club", "verb": "smashes down with",
     "color": ("brown", "bold"), "builder": _obor_smash, "mult": 1.4, "w": 3,
     "atype": "crush"},
    {"label": "the ground in a thunderous stomp", "verb": "slams",
     "color": ("orange", "bold"), "builder": _obor_slam_fx, "mult": 1.0, "w": 2,
     "atype": "crush", "effect": _obor_stagger},
    {"label": "a massive boulder", "verb": "hurls", "color": ("byellow", "bold"),
     "builder": _obor_rock_fx, "mult": 1.1, "w": 2, "atype": "ranged"},
]
COUNT_ATTACKS = [
    {"label": "his raking claws", "verb": "slashes with",
     "color": ("bred", "bold"), "builder": _count_claw, "mult": 1.0, "w": 3,
     "atype": "slash"},
    {"label": "his fangs, drinking deep", "verb": "bites with",
     "color": ("bmagenta", "bold"), "builder": _count_bite, "mult": 0.9, "w": 2,
     "atype": "stab", "effect": _count_lifesteal},
    {"label": "a shrieking swarm of bats", "verb": "summons",
     "color": ("bmagenta", "bold"), "builder": _count_swarm, "mult": 0.8, "w": 2,
     "atype": "crush", "effect": _count_disorient},
]


BOSS_INTRO = {"king black dragon": _kbd_intro, "count draynor": _count_intro,
              "obor": _obor_intro}
BOSS_DEATH = {"king black dragon": _kbd_death, "count draynor": _count_death,
              "obor": _obor_death}


def play_boss_intro(name):
    """Dramatic entrance animation when a boss fight begins."""
    say("The ground shudders — something ancient stirs.", "grey", "italic")
    builder = BOSS_INTRO.get(name, _generic_boss_intro)
    animate(builder(name), delay=0.16, center=True)


def play_boss_death(name):
    """Death throes animation, finishing on a golden VICTORY."""
    builder = BOSS_DEATH.get(name, _generic_boss_death)
    animate(builder(name), delay=0.18, center=True)
    show_art(ART_VICTORY, "gold", center=True)


# Small per-monster art shown at the start of a fight.
MONSTER_ART = {
    "goblin": r"""
     ,---.
    ( o o )   a goblin!
     ) ^ (
    /_/ \_\
""",
    "chicken": r"""
      __
     <o )   a chicken
      ( )>
       ""
""",
    "cow": r"""
      ^__^
      (oo)\_______   a cow
      (__)\       )
          ||----w |
""",
    "giant rat": r"""
      (\_/)
     =(o.o)=~   a giant rat
      (")_(")
""",
    "skeleton": r"""
       .-.
      (o.o)   a skeleton
       |=|
      /| |\
""",
    "zombie": r"""
      [o_o]
      /|H|\   a zombie
      _/ \_
""",
    "barbarian": r"""
      \o/
       |  >==O   a barbarian
      / \
""",
    "guard": r"""
      .--.
     |[]|]   a guard
      |  |==|
""",
    "scorpion": r"""
     /\,,/\
    ( o.o )><  a scorpion
     >   <
""",
    "hobgoblin": r"""
     ,-^-.
    ( >.< )   a hobgoblin
     )___(
    /_/ \_\
""",
    "hill giant": r"""
      _____
     ( O O )    a HILL GIANT
     /|   |\
      || ||
""",
    "dark wizard": r"""
       /\
      (oo)    a dark wizard
     <(  )>~*
      /  \
""",
    "count draynor": r"""
      /\_/\
     ( ^_^ )   COUNT DRAYNOR
     (  V  )    ~ a vampyre ~
      """ + '"""' + r"""
""",
}

# The late-game rogues' gallery: superbosses, warlords and quest guardians.
# The generic boss intro/death animations flash whichever of these exists,
# so a new boss only ever needs one piece of art here.
MONSTER_ART.update({
    "kraken": r"""
          .-''''-.
         ( o    o )
          \  __  /        THE KRAKEN rises
       _/\/|/||\|\/\_      from the lightless deep!
      / /\ | || | /\ \
     ~~ ~~ ~ ~~ ~ ~~ ~~
""",
    "cerberus": r"""
      ,_      ,_      ,_
     (o,o)   (o,o)   (o,o)
      )v(     )v(     )v(     CERBERUS —
       \ \____ | ____/ /       three heads, one hunger.
        \____ \|/ ____/
         //   |||   \\
""",
    "thermonuclear smoke devil": r"""
         (  ~~~~  )
       (  ~~~~~~~~  )
      ( ~~ (o)(o) ~~ )     the THERMONUCLEAR SMOKE
       (  ~~~~~~~~  )       DEVIL billows upward!
         \  ~~~~  /
          '------'
""",
    "abyssal sire": r"""
         .-''''''-.
        /  -    -  \
       |  (o)  (o)  |      the ABYSSAL SIRE heaves
        \    __    /        out of the miasma...
      _/|\__/||\__/|\_
     / \|/   ||   \|/ \
""",
    "grotesque guardians": r"""
      /\ /\        /\ /\
     ( o o )      ( o o )
     /| ^ |\      /| ^ |\     DUSK and DAWN —
      |___|        |___|       stone takes wing!
     _|   |_      _|   |_
""",
    "corporeal beast": r"""
        __,--------.__
       /   \      /   \
      | (o) |    | (o) |     the CORPOREAL BEAST —
       \____|____|____/       flesh of pure spirit.
       /|   |||||   |\
      ^^    |||||    ^^
""",
    "chaos elemental": r"""
        .  ~  @  ~  .
       ~  @  \|/  @  ~
      @  ~ --(?)-- ~  @     the CHAOS ELEMENTAL
       ~  @  /|\  @  ~       crackles into being!
        '  ~  @  ~  '
""",
    "scorpia": r"""
       /\_________/\    ,-,
      ( _\       /_ )  ( x )
       / |(o) (o)| \    )-(     SCORPIA — her tail
         |__ v __|     //        arcs overhead!
        //|     |\\ __//
       '' |_|_|_| '''
""",
    "callisto": r"""
        ,--._____,--.
       /    '   '    \
      |  (o)     (o)  |     CALLISTO the great bear
       \     ___     /       rears to full height!
       /|   '---'   |\
      (_|           |_)
""",
    "venenatis": r"""
      \\   //   \\   //
       \\ ((     )) //
        (( \ .. / ))        VENENATIS descends
       //   (oo)   \\        on a dripping strand...
      //   //  \\   \\
           ''    ''
""",
    "vet'ion": r"""
         .-------.
        |  [x x]  |
        |   ___   |       VET'ION, twice-risen
       /|__|   |__|\       champion of the dead!
      | ||       || |
        ||_______||
        /_/     \_\
""",
    "kolodion": r"""
         _/\_       ,
        ( o o )    /|
        /|   |\  *  |      KOLODION raises
       / |___| \    |       his god staff!
         |   |     /
        _|___|_  *
""",
    "dessous": r"""
       /\_______/\
       \  (o o)  /
       /|  ^v^  |\        DESSOUS, vampyre lord,
      / |_______| \        unfolds from his tomb.
     /__|       |__\
""",
    "kamil": r"""
        *   /\   .
         __|  |__
        | [o  o] |  *      KAMIL strides out
      * |________|          of the blizzard!
        /| /\/\ |\   .
       * |/    \| *
""",
    "fareed": r"""
       (  (    )  )
        ) _)__(_ (
       ( | (oo) | )       FAREED — the tomb
        )|      |(         burns around him!
       ( |______| )
          /    \
""",
    "damis": r"""
        .    .    .
         ________
       .| o    o |.       DAMIS coalesces
        |    _   |         from the shadows...
       .|________|.
         /   .   \
""",
})

# Family art: any monster without its own portrait gets its family's
# silhouette (a dragon reads as a dragon), keyword-matched in order.
_FAMILY_ART = [
    (("dragon",), r"""
         /\____/\
        ( o vv o )___
        /|  ^^  |/  /\      a DRAGON — beware
       ( |______|  /  )      its fiery breath!
        \|_|__|_|_/ /
          w      w '
"""),
    (("demon", "devil", "imp"), r"""
        \        /
        (\------/)
        ( o    o )        a DEMON of the
        /|  \/  |\         lower planes!
       ( |______| )
         ^      ^
"""),
    (("spectre", "banshee", "ghast", "ghost", "shade", "draugen",
      "wraith"), r"""
        .-''''''-.
       /  o    o  \
       |     _    |       something COLD
       \    '-'   /        drifts through you...
        '~~~~~~~~'
          ~  ~  ~
"""),
    (("giant", "troll", "ogre", "cyclops", "obor"), r"""
          _______
         /       \
        | [o] [o] |       a hulking BRUTE
        /|   _   |\        blocks the way!
       d |__|_|__| b
         |   |   |
        _|   |   |_
"""),
    (("hound", "wolf", "werewolf", "dog", "jackal"), r"""
         /\      /\
        /  \____/  \
       |  -      -  |     a snarling BEAST —
        \    /\    /       all fangs and hunger!
         \   \/  _/
          '----''
"""),
    (("crab",), r"""
       ,--.       ,--.
      ( () )     ( () )
       \  \_______/  /      a CRAB scuttles
        |   o   o   |        sideways at you!
       /|___________|\
      '-'   '   '   '-'
"""),
    (("kalphite", "scarab", "locust"), r"""
        ______________
       / .----------. \
      | ( (o)    (o) ) |     a KALPHITE clicks
       \ '----++----' /       its mandibles!
       /\/\  |  |  /\/\
         \/  '--'  \/
"""),
    (("horror", "basilisk", "bloodveld", "crawling hand", "experiment",
      "jelly", "turoth", "kurask", "cockatrice"), r"""
        _.-''''''-._
       /  o   o  o  \
      |   o  __  o   |     a nameless HORROR
       \    (__)    /       writhes toward you!
        \|/|\--/|\|/
         '  '  '  '
"""),
    (("jal-", "tz-", "tzhaar"), r"""
         (   )   (
        )  _)_(_  (
       (  / (  ) \  )      a creature of LIVING
        || ( () ) ||        FLAME crackles forth!
        ((________))
           /    \
"""),
    (("dagannoth", "wallasalki", "lobster"), r"""
         /\______/\
        (  o    o  )___
        /|  ^^^^  |   /\     a DAGANNOTH slithers
         ||||||||||  ~~       from the surf!
        ~~~~~~~~~~~~~~
"""),
    (("gargoyle", "guardian", "golem", "statue"), r"""
        /\  _____  /\
       //  ( o o )  \\
       \\  \ ^^^ /  //      STONE grinds
        \ \|-----|/ /        into motion!
         \ | | | | /
        '  '-'-'-'  '
"""),
    (("monkey", "ape", "gorilla", "chimp"), r"""
         .--------.
        (  o    o  )
        /|    ..   |\        a MONKEY shrieks
       ( |   '--'  | )        from the trees!
        \|_________|/
        _/_/    \_\_
"""),
    (("yak", "bull", "bison"), r"""
       (__)      (__)
        \  '.__.'  /
         (  o  o  )        a shaggy HORNED
         |   ==   |         beast snorts!
        /|________|\
          ||    ||
"""),
    (("knight", "warrior", "duelist", "pirate", "bandit", "tribesman",
      "brigand", "rogue", "aviansie"), r"""
          ____        ,
         / __ \      /|
        | [oo] |    / |     an armed FOE
        /|____|\   /  |      draws steel!
       / |    | \ /
         |____|__X
         _|__|_
"""),
]


def _fallback_art(name):
    """Family silhouette for a monster with no portrait of its own."""
    for keys, art in _FAMILY_ART:
        if any(k in name for k in keys):
            return art
    return None


# ===========================================================================
#  BOSS SPECTACLE — multi-frame entrances, signature attacks, death throes
#  (the KBD treatment, rolled out to the whole endgame rogues' gallery)
# ===========================================================================
# --- intro stage frames ----------------------------------------------------
KRAKEN_SEA = r"""
     ~   ~    ~     ~    ~     ~
   ~    ~   ~    ~     ~   ~
      ~     .   ~   .    ~    ~
   ~    ~     ~    ~    ~   ~
"""
KRAKEN_BREACH = r"""
        (        )       (
     ~  )\  ~  ( \  ~  ~/ (  ~
   ~   / /  ~ ~ \ \  ~ / /   ~
      ~     ~    ~    ~    ~
"""
CERB_DARK = r"""
      ,_      ,_      ,_
     (--)    (--)    (--)
      ..      ..      ..
       \ \____ | ____/ /
        \____ \|/ ____/
         //   |||   \\
"""
CERB_EMBER = r"""
      ,_      ,_      ,_
     (*,*)   (--)    (*,*)
      ..      ..      ..
       \ \____ | ____/ /
        \____ \|/ ____/
         //   |||   \\
"""
THERMY_WISP = r"""

           ~  ~
          ~ ~~ ~
           ~  ~
"""
THERMY_GATHER = r"""
          ( ~~~~ )
        ( ~~~~~~~~ )
         ( ~~~~~~ )
           \ ~~ /
"""
SIRE_FOG = r"""
    . ~ .  ~  . ~ .  ~  . ~ .
   ~  .  ~  .  ~  .  ~  .  ~
    . ~ . ~  . ~ .  ~ . ~ .
"""
SIRE_LOOM = r"""
      . ~ .-''''''-. ~ .
     ~   /  ~    ~  \   ~
    . ~ |   ~    ~   | ~ .
   ~  . ~\  ~ __ ~  /~ .  ~
    .~ _/|\_/ || \_/|\_ ~.
"""
GROT_STILL = r"""
      /\ /\        /\ /\
     ( - - )      ( - - )
     /| _ |\      /| _ |\
      |___|        |___|
     _|   |_      _|   |_
"""
GROT_CRACK = r"""
      /\ /\   ,    /\ /\
     ( o - ) /    ( - o )
     /| _ |\/     /| _ |\
      |__/|   ,    |\__|
     _|   |_ /    _|   |_
"""
CORP_MIST = r"""
     .  .  .    .   .  .  .
    .    .   .    .   .   .
      .    .    .    .   .
    .   .    .     .    .
"""
CORP_EYES = r"""
     .  .  .    .   .  .  .
    .   (o)  .    . (o)  .
      .    .    .    .   .
    .   .    .     .    .
"""
CALL_PROWL = r"""

        ,--.________,--.
       /  '            \
      |  (o)    ______(o)|
       \___\___/      \__|
        ||  ||     ||  ||
"""
VEN_STRAND = r"""
              |
              |
             (o)
            //''\\
"""
VET_GRAVE = r"""

         ______________
        |  R  I  P     |
     ___|______________|___
       \/  \_/  \/  \_/  \,
          '--,  \_ __/
"""
VET_HALF = r"""
         .-------.
        |  [x x]  |
        |   ___   |
     ___|__|   |__|___
       \/  \_/  \/  \_/
"""
CHAOS_SPARK = r"""

          ~  @  ~
           \ | /
          --(?)--
           / | \
"""
SCORP_MOUND = r"""

       .  ,  .  ,  .  ,
     .  , //''\\  ,  .
    , .  ((    )) . , .
"""
# --- death frames -----------------------------------------------------------
CERB_SLUMP = r"""
      ,_      ,_      ,_
     (x,x)   (x,x)   (x,x)
      ..      ..      ..
       \ \____ | ____/ /
        \______|______/
"""
THERMY_SCATTER = r"""
     ~~     ~   ~~     ~~
   ~    ~~    (o)   ~    ~
      ~~    ~   ~~    ~~
   ~     ~~   ~    ~~    ~
"""
SIRE_SLUMP = r"""
       _____________
      /  x       x  \
      \____  __ ____/
    _/|\_ \_/||\_/ _/|\_
   / \|/    ||    \|/ \
"""
GROT_RUBBLE = r"""

      ,  /\  .    .  /\  ,
     . _|  |_  ..  _|  |_ .
    ,_|      |_,,_|      |_,
"""
VET_BONES = r"""

          _  [x x]  _
       \_/ \__ _ __/ \_/
      , \_/  \|_|/ \_/ ,
"""
VEN_CURL = r"""
         \\  //
        _ ((oo)) _
       \ \/,,,,\/ /
        \/      \/
"""
SCORP_CURL = r"""
        ______________
       ( _\        /_ )
        \ |(x)  (x)| /
          |___,____|--,
                   (x_)
"""
# --- signature attack fx ------------------------------------------------------
FX_PILLAR1 = r"""
         ) ) (
        ( ( ) )
        | | | |
        | | | |
       ~~~~~~~~~
"""
FX_PILLAR2 = r"""
        (  )  (
        ) (( ) )
       || || || |
       || || || |
      ~~~~~~~~~~~
"""
FX_TENTACLE1 = r"""

        __/\__
     __/      \__,-,
    /             \_)
"""
FX_TENTACLE2 = r"""
       ,-,__/\____
      (_/         \__
                     \
"""
FX_JAWS1 = r"""
     \/\/    \/\/    \/\/
     /\/\    /\/\    /\/\
"""
FX_JAWS2 = r"""
     \/v\/  \/v\/  \/v\/
     /\^/\  /\^/\  /\^/\
"""
FX_SOULS = r"""
      }>---   )+---   *~---
       sword    bow    staff
"""
FX_BILLOW1 = r"""
        (  ~~~  )
       ( ~~~~~~~ )
        ( ~~~~~ )
"""
FX_BILLOW2 = r"""
      ( ~~~~~~~~~ )
     ( ~~~~~~~~~~~ )
      ( ~~~~~~~~~ )
"""
FX_BOLT1 = r"""
         \
          \/\
            \
"""
FX_BOLT2 = r"""
         \\
          \\/\
           /\\
             \\
"""
FX_WEB = r"""
       \ | | | /
      --+--+--+--
       / | | | \
      --+--+--+--
"""
FX_SMASH1 = r"""

         \ | /
        -- * --
         / | \
"""
FX_SMASH2 = r"""
        \  |  /
       \ \ | / /
      --- (*) ---
       / / | \ \
        /  |  \
"""
FX_CHARGE1 = r"""
    - -  ,--.____,--.
   - -  /  '        \>>
    - - \____________/
"""
FX_CHARGE2 = r"""
   - - -  ,--.____,--.
  - - -  /  '        \>>>
   - - - \____________/
"""
FX_ROAR1 = r"""
        (  RRAAA  )
       ((         ))
"""
FX_ROAR2 = r"""
      ((  RRAAAAA  ))
     (((           )))
"""
FX_TAIL1 = r"""
              ,-,
             ( x )
              )-(
            __//
         __//
"""
FX_TAIL2 = r"""
      ,-,
     ( x )==<
      )-(
       \\__
          \\__
"""


def _fx(*pairs):
    """Build an animation from (art, styles...) tuples."""
    return [_tint(art, *styles) for art, *styles in pairs]


# intro/death builders: stage frames climax on the boss's own portrait
def _kraken_intro(name):
    return _fx((KRAKEN_SEA, "bblue", "dim"), (KRAKEN_BREACH, "bblue"),
               (MONSTER_ART["kraken"], "teal", "bold"),
               (MONSTER_ART["kraken"], "bcyan", "bold"))


def _kraken_death(name):
    return _fx((MONSTER_ART["kraken"], "bred"),
               (KRAKEN_BREACH, "bblue", "dim"), (KRAKEN_SEA, "grey", "dim"))


def _cerb_intro(name):
    return _fx((CERB_DARK, "grey", "dim"), (CERB_EMBER, "red"),
               (MONSTER_ART["cerberus"], "bred", "bold"),
               (MONSTER_ART["cerberus"], "orange", "bold"))


def _cerb_death(name):
    return _fx((MONSTER_ART["cerberus"], "bred"), (CERB_SLUMP, "grey"),
               (CERB_SLUMP, "grey", "dim"))


def _thermy_intro(name):
    return _fx((THERMY_WISP, "grey", "dim"), (THERMY_GATHER, "grey"),
               (MONSTER_ART["thermonuclear smoke devil"], "bwhite", "bold"),
               (MONSTER_ART["thermonuclear smoke devil"], "bmagenta", "bold"))


def _thermy_death(name):
    return _fx((MONSTER_ART["thermonuclear smoke devil"], "bred"),
               (THERMY_SCATTER, "grey"), (THERMY_WISP, "grey", "dim"))


def _sire_intro(name):
    return _fx((SIRE_FOG, "green", "dim"), (SIRE_LOOM, "green"),
               (MONSTER_ART["abyssal sire"], "purple", "bold"),
               (MONSTER_ART["abyssal sire"], "bmagenta", "bold"))


def _sire_death(name):
    return _fx((MONSTER_ART["abyssal sire"], "bred"), (SIRE_SLUMP, "green"),
               (SIRE_FOG, "grey", "dim"))


def _grot_intro(name):
    return _fx((GROT_STILL, "grey", "dim"), (GROT_CRACK, "grey"),
               (MONSTER_ART["grotesque guardians"], "byellow", "bold"),
               (MONSTER_ART["grotesque guardians"], "bwhite", "bold"))


def _grot_death(name):
    return _fx((MONSTER_ART["grotesque guardians"], "bred"),
               (GROT_RUBBLE, "grey"), (GROT_RUBBLE, "grey", "dim"))


def _corp_intro(name):
    return _fx((CORP_MIST, "grey", "dim"), (CORP_EYES, "bred"),
               (MONSTER_ART["corporeal beast"], "grey", "bold"),
               (MONSTER_ART["corporeal beast"], "bred", "bold"))


def _corp_death(name):
    return _fx((MONSTER_ART["corporeal beast"], "bred"),
               (CORP_EYES, "grey"), (CORP_MIST, "grey", "dim"))


def _callisto_intro(name):
    return _fx((CALL_PROWL, "grey"), (MONSTER_ART["callisto"], "brown", "bold"),
               (MONSTER_ART["callisto"], "bred", "bold"))


def _callisto_death(name):
    return _fx((MONSTER_ART["callisto"], "bred"), (CALL_PROWL, "grey"),
               (CALL_PROWL, "grey", "dim"))


def _venenatis_intro(name):
    return _fx((VEN_STRAND, "grey"), (MONSTER_ART["venenatis"], "purple", "bold"),
               (MONSTER_ART["venenatis"], "bmagenta", "bold"))


def _venenatis_death(name):
    return _fx((MONSTER_ART["venenatis"], "bred"), (VEN_CURL, "grey"),
               (VEN_CURL, "grey", "dim"))


def _vetion_intro(name):
    return _fx((VET_GRAVE, "grey", "dim"), (VET_HALF, "purple"),
               (MONSTER_ART["vet'ion"], "bmagenta", "bold"),
               (MONSTER_ART["vet'ion"], "bwhite", "bold"))


def _vetion_death(name):
    return _fx((MONSTER_ART["vet'ion"], "bred"), (VET_BONES, "grey"),
               (VET_BONES, "grey", "dim"))


def _chaosele_intro(name):
    return _fx((CHAOS_SPARK, "bmagenta", "dim"), (CHAOS_SPARK, "bmagenta"),
               (MONSTER_ART["chaos elemental"], "bmagenta", "bold"),
               (MONSTER_ART["chaos elemental"], "bcyan", "bold"))


def _chaosele_death(name):
    return _fx((MONSTER_ART["chaos elemental"], "bred"),
               (CHAOS_SPARK, "bmagenta"), (CHAOS_SPARK, "grey", "dim"))


def _scorpia_intro(name):
    return _fx((SCORP_MOUND, "brown", "dim"), (SCORP_MOUND, "brown"),
               (MONSTER_ART["scorpia"], "green", "bold"),
               (MONSTER_ART["scorpia"], "bgreen", "bold"))


def _scorpia_death(name):
    return _fx((MONSTER_ART["scorpia"], "bred"), (SCORP_CURL, "green"),
               (SCORP_CURL, "grey", "dim"))


BOSS_INTRO.update({
    "kraken": _kraken_intro, "cerberus": _cerb_intro,
    "thermonuclear smoke devil": _thermy_intro, "abyssal sire": _sire_intro,
    "grotesque guardians": _grot_intro, "corporeal beast": _corp_intro,
    "callisto": _callisto_intro, "venenatis": _venenatis_intro,
    "vet'ion": _vetion_intro, "chaos elemental": _chaosele_intro,
    "scorpia": _scorpia_intro,
})
BOSS_DEATH.update({
    "kraken": _kraken_death, "cerberus": _cerb_death,
    "thermonuclear smoke devil": _thermy_death, "abyssal sire": _sire_death,
    "grotesque guardians": _grot_death, "corporeal beast": _corp_death,
    "callisto": _callisto_death, "venenatis": _venenatis_death,
    "vet'ion": _vetion_death, "chaos elemental": _chaosele_death,
    "scorpia": _scorpia_death,
})


# attack-fx builders (wired into the boss attack tables)
def _fx_pillar():
    return _fx((FX_PILLAR1, "bblue"), (FX_PILLAR2, "bcyan", "bold"))


def _fx_tentacle():
    return _fx((FX_TENTACLE1, "teal"), (FX_TENTACLE2, "teal", "bold"))


def _fx_jaws():
    return _fx((FX_JAWS1, "bred"), (FX_JAWS2, "bred", "bold"))


def _fx_hellfire():
    return _fx((FX_BILLOW1, "orange"), (FX_BILLOW2, "bred", "bold"))


def _fx_souls():
    return _fx((FX_SOULS, "grey"), (FX_SOULS, "bcyan", "bold"))


def _fx_smoke():
    return _fx((FX_BILLOW1, "grey"), (FX_BILLOW2, "grey", "bold"))


def _fx_lash():
    return _fx((FX_TENTACLE1, "purple"), (FX_TENTACLE2, "bmagenta", "bold"))


def _fx_miasma():
    return _fx((FX_BILLOW1, "green"), (FX_BILLOW2, "bgreen", "bold"))


def _fx_darkness():
    return _fx((FX_BILLOW1, "purple"), (FX_BILLOW2, "bmagenta", "bold"))


def _fx_smash():
    return _fx((FX_SMASH1, "grey"), (FX_SMASH2, "byellow", "bold"))


def _fx_slag():
    return _fx((FX_SMASH1, "orange"), (FX_SMASH2, "bred", "bold"))


def _fx_bolt():
    return _fx((FX_BOLT1, "bmagenta"), (FX_BOLT2, "bmagenta", "bold"))


def _fx_bolt_blue():
    return _fx((FX_BOLT1, "bblue"), (FX_BOLT2, "bcyan", "bold"))


def _fx_web():
    return _fx((FX_WEB, "grey"), (FX_WEB, "bwhite", "bold"))


def _fx_charge():
    return _fx((FX_CHARGE1, "brown"), (FX_CHARGE2, "bred", "bold"))


def _fx_roar():
    return _fx((FX_ROAR1, "orange"), (FX_ROAR2, "bred", "bold"))


def _fx_tail():
    return _fx((FX_TAIL1, "green"), (FX_TAIL2, "bgreen", "bold"))


def item_rarity_color(name):
    """Colour an item by its market value (loot-rarity flavour)."""
    v = ITEMS.get(name, {}).get("value", 0)
    if name == "coins":
        return "gold"
    if v >= 8000:
        return "gold"
    if v >= 1500:
        return "bmagenta"
    if v >= 300:
        return "bblue"
    if v >= 50:
        return "bgreen"
    return "white"


# ===========================================================================
#  XP / LEVELS  (Old School RuneScape curve)
# ===========================================================================

_XP_TABLE = [0] * 100  # _XP_TABLE[level] = xp required for that level
_pts = 0
for _lvl in range(1, 99):
    _pts += int(_lvl + 300 * (2 ** (_lvl / 7.0)))
    _XP_TABLE[_lvl + 1] = _pts // 4


def level_from_xp(xp):
    level = 1
    for lvl in range(1, 100):
        if _XP_TABLE[lvl] <= xp:
            level = lvl
        else:
            break
    return level


def xp_progress(xp):
    """Progress toward the next level for a skill's total xp.

    Returns (level, xp_into_level, xp_for_this_level, xp_to_next). At level 99
    the span/remaining are 0 (maxed)."""
    lvl = level_from_xp(xp)
    if lvl >= 99:
        return (99, 0, 0, 0)
    floor = _XP_TABLE[lvl]
    nxt = _XP_TABLE[lvl + 1]
    into = xp - floor
    span = nxt - floor
    return (lvl, into, span, nxt - xp)


SKILLS = [
    "attack", "strength", "defence", "hitpoints", "ranged", "prayer", "magic",
    "cooking", "woodcutting", "fishing", "firemaking", "crafting", "smithing",
    "mining", "runecrafting",
    # members skills
    "thieving", "agility", "slayer", "herblore", "fletching", "farming",
    "construction", "hunter",
]
MEMBERS_SKILLS = {"thieving", "agility", "slayer", "herblore", "fletching",
                  "farming", "construction", "hunter"}


# ===========================================================================
#  ITEM DATABASE
# ===========================================================================
# Each item: {"value": int, optional "equip", "heal", "tool", "tier", "bury",
#             "raw"/"cooked", ...}.  Alchemy values derive from "value".

ITEMS = {}


def add_item(name, value=1, **kw):
    ITEMS[name] = {"value": value, **kw}


# --- Currency, bones, hides, raw materials --------------------------------
add_item("coins", 1)
add_item("bones", 1, bury=("prayer", 5))
add_item("big bones", 3, bury=("prayer", 15))
add_item("cowhide", 12)
add_item("leather", 20)
add_item("wool", 8)
add_item("ball of wool", 12)
add_item("feather", 2)
add_item("rune essence", 4)

# --- Logs (firemaking / woodcutting) --------------------------------------
add_item("logs", 10, log_fm_xp=40)
add_item("oak logs", 30, log_fm_xp=60)
add_item("willow logs", 40, log_fm_xp=90)

# --- Ores, bars, gems -----------------------------------------------------
for ore, val in [("copper ore", 20), ("tin ore", 20), ("iron ore", 60),
                 ("silver ore", 80), ("coal", 50), ("gold ore", 150),
                 ("mithril ore", 160), ("adamantite ore", 240), ("clay", 25)]:
    add_item(ore, val)
for bar, val in [("bronze bar", 40), ("iron bar", 70), ("steel bar", 130),
                 ("silver bar", 90), ("gold bar", 170), ("mithril bar", 330),
                 ("adamant bar", 600)]:
    add_item(bar, val)

# --- Runes ----------------------------------------------------------------
for rune, val in [("air rune", 4), ("water rune", 4), ("earth rune", 4),
                  ("fire rune", 4), ("mind rune", 3), ("body rune", 3),
                  ("chaos rune", 90), ("nature rune", 180), ("law rune", 240),
                  ("cosmic rune", 120), ("death rune", 220)]:
    add_item(rune, val)

# --- Food (heal hitpoints) -----------------------------------------------
for food, heal, val in [("bread", 5, 12), ("cooked shrimp", 3, 5),
                        ("cooked anchovies", 1, 6), ("cooked sardine", 4, 8),
                        ("cooked herring", 5, 12), ("cooked trout", 7, 20),
                        ("cooked salmon", 9, 30), ("cooked pike", 8, 25),
                        ("cooked chicken", 3, 8), ("cooked meat", 3, 8),
                        ("cake", 4, 30)]:
    add_item(food, val, heal=heal)
for burnt in ["burnt shrimp", "burnt fish", "burnt chicken", "burnt meat"]:
    add_item(burnt, 1)

# --- Herblore: herbs, secondaries, vials & potions ------------------------
add_item("vial of water", 2)
# grimy herb -> (clean herb, herblore level to clean, clean xp)
HERBS = {
    "grimy guam":        ("guam leaf", 1, 2),
    "grimy marrentill":  ("marrentill", 5, 4),
    "grimy tarromin":    ("tarromin", 11, 5),
    "grimy harralander": ("harralander", 20, 6),
    "grimy ranarr":      ("ranarr weed", 25, 8),
    "grimy irit":        ("irit leaf", 40, 9),
    "grimy kwuarm":      ("kwuarm", 54, 11),
    "grimy cadantine":   ("cadantine", 66, 13),
}
for _grimy, (_clean, _lvl, _xp) in HERBS.items():
    add_item(_grimy, 5)
    add_item(_clean, 15)
for _sec, _val in [("eye of newt", 3), ("limpwurt root", 25), ("snape grass", 30),
                   ("unicorn horn dust", 20), ("chocolate dust", 8),
                   ("white berries", 40)]:
    add_item(_sec, _val)
# potion -> {herb, secondary, level, xp, effect}.  effect = (kind, arg, tier)
#   ("boost", skill, tier)  temporary +level boost for the current fight
#   ("restore","prayer"/"energy")   ("cure","poison")
POTIONS = {
    "attack potion":   {"herb": "guam leaf", "second": "eye of newt", "lvl": 1,
                        "xp": 25, "effect": ("boost", "attack", 0), "value": 40},
    "antipoison":      {"herb": "marrentill", "second": "unicorn horn dust",
                        "lvl": 5, "xp": 38, "effect": ("cure", "poison", 0),
                        "value": 50},
    "strength potion": {"herb": "tarromin", "second": "limpwurt root", "lvl": 12,
                        "xp": 50, "effect": ("boost", "strength", 0), "value": 60},
    "energy potion":   {"herb": "harralander", "second": "chocolate dust",
                        "lvl": 26, "xp": 67, "effect": ("restore", "energy", 0),
                        "value": 80},
    "defence potion":  {"herb": "ranarr weed", "second": "white berries",
                        "lvl": 30, "xp": 75, "effect": ("boost", "defence", 0),
                        "value": 90},
    "prayer potion":   {"herb": "ranarr weed", "second": "snape grass", "lvl": 38,
                        "xp": 88, "effect": ("restore", "prayer", 0), "value": 150},
    "super attack":    {"herb": "irit leaf", "second": "eye of newt", "lvl": 45,
                        "xp": 100, "effect": ("boost", "attack", 1), "value": 180},
    "super strength":  {"herb": "kwuarm", "second": "limpwurt root", "lvl": 55,
                        "xp": 125, "effect": ("boost", "strength", 1), "value": 220},
    "super defence":   {"herb": "cadantine", "second": "white berries", "lvl": 66,
                        "xp": 150, "effect": ("boost", "defence", 1), "value": 260},
}
for _pot, _d in POTIONS.items():
    add_item(_pot, _d["value"], potion=True)

# --- Obor (Hill Giant boss) unlock + drop ---------------------------------
add_item("giant key", 1)
add_item("hill giant club", 45000,
         equip={"slot": "weapon", "att": 30, "str": 36, "req": {"attack": 40}})

# Raw food -> cooked mapping
RAW_TO_COOKED = {
    "raw shrimp": ("cooked shrimp", "burnt shrimp", 1),
    "raw anchovies": ("cooked anchovies", "burnt shrimp", 1),
    "raw sardine": ("cooked sardine", "burnt fish", 5),
    "raw herring": ("cooked herring", "burnt fish", 5),
    "raw trout": ("cooked trout", "burnt fish", 15),
    "raw salmon": ("cooked salmon", "burnt fish", 25),
    "raw pike": ("cooked pike", "burnt fish", 20),
    "raw chicken": ("cooked chicken", "burnt chicken", 1),
    "raw beef": ("cooked meat", "burnt meat", 1),
}
COOK_XP = {"raw shrimp": 30, "raw anchovies": 30, "raw sardine": 40,
           "raw herring": 50, "raw trout": 70, "raw salmon": 90,
           "raw pike": 80, "raw chicken": 30, "raw beef": 30}
for raw in RAW_TO_COOKED:
    add_item(raw, max(1, ITEMS[RAW_TO_COOKED[raw][0]]["value"] // 2))
add_item("egg", 4)
add_item("pot", 1)
add_item("pot of flour", 10)
add_item("grain", 4)
add_item("bucket", 2)
add_item("bucket of milk", 6)
add_item("garlic", 3)

# --- Tools ----------------------------------------------------------------
add_item("tinderbox", 1, tool="tinderbox")
add_item("hammer", 1, tool="hammer")
add_item("needle", 1, tool="needle")
add_item("thread", 1)
add_item("chisel", 1, tool="chisel")
add_item("shears", 1, tool="shears")
add_item("small fishing net", 5, tool="net")
add_item("fishing rod", 5, tool="rod")
add_item("fly fishing rod", 5, tool="fly")
add_item("harpoon", 5, tool="harpoon")
add_item("stake", 1)
add_item("chef's hat", 1, equip={"slot": "head"})

# --- Metal equipment (bronze -> rune) -------------------------------------
# (name, level requirement, tier index)
METALS = [("bronze", 1, 0), ("iron", 1, 1), ("steel", 5, 2), ("black", 10, 3),
          ("mithril", 20, 4), ("adamant", 30, 5), ("rune", 40, 6)]
TIER_VALUE = [1, 2, 4, 7, 12, 25, 60]

for mname, req, t in METALS:
    v = TIER_VALUE[t]
    add_item(f"{mname} sword", 30 * v,
             equip={"slot": "weapon", "att": 4 + t * 4, "str": 3 + t * 3,
                    "req": {"attack": req}})
    add_item(f"{mname} scimitar", 40 * v,
             equip={"slot": "weapon", "att": 5 + t * 5, "str": 5 + t * 4,
                    "req": {"attack": req}})
    add_item(f"{mname} platebody", 100 * v,
             equip={"slot": "body", "def": 10 + t * 6, "req": {"defence": req}})
    add_item(f"{mname} platelegs", 70 * v,
             equip={"slot": "legs", "def": 6 + t * 4, "req": {"defence": req}})
    add_item(f"{mname} kiteshield", 60 * v,
             equip={"slot": "shield", "def": 5 + t * 4, "req": {"defence": req}})
    add_item(f"{mname} full helm", 35 * v,
             equip={"slot": "head", "def": 3 + t * 2, "req": {"defence": req}})
    # tools share the metal tiers (no black tools, as in OSRS)
    if mname != "black":
        add_item(f"{mname} pickaxe", 20 * v,
                 tool="pickaxe", tier=t, equip={"slot": "weapon", "att": 2 + t,
                 "str": 2 + t, "req": {"attack": req}})
        add_item(f"{mname} axe", 16 * v, tool="axe", tier=t)

# --- Daggers (stab weapons; real OSRS per-type bonuses) -------------------
# Smith menu lists "dagger"; these make it real and give an early stab option.
_DAGGER_STATS = {"bronze": (4, 2, 3), "iron": (5, 3, 4), "steel": (8, 4, 7),
                 "black": (10, 5, 7), "mithril": (11, 5, 10),
                 "adamant": (15, 8, 14), "rune": (25, 12, 24)}
for mname, req, t in METALS:
    astab, aslash, strb = _DAGGER_STATS[mname]
    add_item(f"{mname} dagger", 10 * TIER_VALUE[t],
             equip={"slot": "weapon", "astab": astab, "aslash": aslash,
                    "acrush": -4, "str": strb, "req": {"attack": req}})

# --- Ranged gear ----------------------------------------------------------
add_item("shortbow", 20, equip={"slot": "weapon", "ranged": 8, "req": {"ranged": 1}})
add_item("oak shortbow", 40, equip={"slot": "weapon", "ranged": 14, "req": {"ranged": 5}})
add_item("willow shortbow", 70, equip={"slot": "weapon", "ranged": 20, "req": {"ranged": 20}})
for arrow, t in [("bronze arrow", 0), ("iron arrow", 1), ("steel arrow", 2),
                 ("mithril arrow", 4), ("adamant arrow", 5), ("rune arrow", 6)]:
    add_item(arrow, 2 + t * 3, equip={"slot": "ammo", "ranged": 7 + t * 4})
add_item("leather body", 30, equip={"slot": "body", "def": 8, "ranged": 8,
         "req": {"defence": 1}})

# --- Magic gear -----------------------------------------------------------
for st in ["air", "water", "earth", "fire"]:
    add_item(f"staff of {st}", 1500, provides=f"{st} rune",
             equip={"slot": "weapon", "magic": 10, "att": 5, "str": 5,
                    "req": {"attack": 1}})
add_item("wizard hat", 20, equip={"slot": "head", "magic": 2})
add_item("wizard robe", 20, equip={"slot": "body", "magic": 3})

# --- Amulets, capes, gloves, boots, rings (extra equipment slots) ---------
add_item("amulet of accuracy", 500, equip={"slot": "amulet", "att": 4})
add_item("amulet of defence", 600, equip={"slot": "amulet", "def": 4})
add_item("amulet of magic", 1000, equip={"slot": "amulet", "magic": 10})
add_item("amulet of power", 1500, equip={"slot": "amulet", "att": 6, "str": 6,
         "def": 6, "ranged": 6})
add_item("amulet of strength", 1800, equip={"slot": "amulet", "str": 10})
add_item("holy symbol", 800, equip={"slot": "amulet", "prayer": 8})
for col in ["blue", "black", "red", "green", "yellow", "purple"]:
    add_item(f"{col} cape", 20, equip={"slot": "cape", "def": 1})
add_item("team cape", 50, equip={"slot": "cape", "def": 2})
add_item("cape of legends", 1200, members=True,
         equip={"slot": "cape", "def": 4, "str": 1})
add_item("leather gloves", 12, equip={"slot": "gloves", "def": 1})
add_item("hardleather gloves", 30, equip={"slot": "gloves", "def": 2})
add_item("leather boots", 12, equip={"slot": "boots", "def": 1})
add_item("climbing boots", 120, members=True,
         equip={"slot": "boots", "def": 2, "str": 2})
add_item("gold ring", 350, equip={"slot": "ring"})
add_item("ring of recoil", 500, members=True, equip={"slot": "ring", "def": 1})

# --- Uncut gems (crafting / drops) ----------------------------------------
for gem, val in [("uncut sapphire", 100), ("uncut emerald", 200),
                 ("uncut ruby", 600), ("uncut diamond", 1200),
                 ("sapphire", 250), ("emerald", 400), ("ruby", 1000),
                 ("diamond", 2000)]:
    add_item(gem, val)

# --- Misc / quest / drop items --------------------------------------------
add_item("raw rat meat", 1)
add_item("cooked rat meat", 3, heal=3)
add_item("ashes", 1)
add_item("red bead", 2)
add_item("yellow bead", 2)
add_item("black bead", 2)
add_item("white bead", 2)
add_item("ranarr seed", 1500, members=True)
add_item("ghost's skull", 1)
add_item("air talisman", 50)
add_item("oil can", 1)
add_item("pressure gauge", 1)
add_item("rubber tube", 1)
add_item("dragon med helm", 60000, members=True,
         equip={"slot": "head", "def": 30, "req": {"defence": 60}})
add_item("dragon dagger", 30000, members=True,
         equip={"slot": "weapon", "att": 40, "str": 40, "req": {"attack": 60}})
RAW_TO_COOKED["raw rat meat"] = ("cooked rat meat", "burnt meat", 1)
COOK_XP["raw rat meat"] = 30


# ===========================================================================
#  SPELLS  (standard spellbook)
# ===========================================================================
# combat spells: max_hit + rune cost + magic level + xp
SPELLS = {
    "wind strike":  {"type": "combat", "max": 2, "lvl": 1,  "xp": 5.5,
                     "runes": {"air rune": 1, "mind rune": 1}},
    "water strike": {"type": "combat", "max": 4, "lvl": 5,  "xp": 7.5,
                     "runes": {"water rune": 1, "air rune": 1, "mind rune": 1}},
    "earth strike": {"type": "combat", "max": 6, "lvl": 9,  "xp": 9.5,
                     "runes": {"earth rune": 2, "air rune": 1, "mind rune": 1}},
    "fire strike":  {"type": "combat", "max": 8, "lvl": 13, "xp": 11.5,
                     "runes": {"fire rune": 3, "air rune": 2, "mind rune": 1}},
    "wind bolt":    {"type": "combat", "max": 9, "lvl": 17, "xp": 13.5,
                     "runes": {"air rune": 2, "chaos rune": 1}},
    "water bolt":   {"type": "combat", "max": 10, "lvl": 23, "xp": 16.5,
                     "runes": {"water rune": 2, "air rune": 2, "chaos rune": 1}},
    "earth bolt":   {"type": "combat", "max": 11, "lvl": 29, "xp": 19.5,
                     "runes": {"earth rune": 3, "air rune": 2, "chaos rune": 1}},
    "fire bolt":    {"type": "combat", "max": 12, "lvl": 35, "xp": 22.5,
                     "runes": {"fire rune": 4, "air rune": 3, "chaos rune": 1}},
    # utility
    "low alchemy":  {"type": "alch", "ratio": 0.4, "lvl": 21, "xp": 31,
                     "runes": {"fire rune": 3, "nature rune": 1}},
    "high alchemy": {"type": "alch", "ratio": 0.6, "lvl": 55, "xp": 65,
                     "runes": {"fire rune": 5, "nature rune": 1}},
    "lumbridge teleport": {"type": "tele", "dest": "lumbridge_castle", "lvl": 31,
                           "xp": 41, "runes": {"earth rune": 1, "air rune": 3, "law rune": 1}},
    "varrock teleport":   {"type": "tele", "dest": "varrock_square", "lvl": 25,
                           "xp": 35, "runes": {"fire rune": 1, "air rune": 3, "law rune": 1}},
    "falador teleport":   {"type": "tele", "dest": "falador_square", "lvl": 37,
                           "xp": 48, "runes": {"water rune": 1, "air rune": 3, "law rune": 1}},
}


# ===========================================================================
#  GATHERING TABLES
# ===========================================================================
# tree: (product, level, xp)
TREES = {
    "tree":   ("logs", 1, 25),
    "oak":    ("oak logs", 15, 37),
    "willow": ("willow logs", 30, 67),
}
# rock: (product, level, xp)
ROCKS = {
    "copper": ("copper ore", 1, 17), "tin": ("tin ore", 1, 17),
    "clay": ("clay", 1, 5), "iron": ("iron ore", 15, 35),
    "silver": ("silver ore", 20, 40), "coal": ("coal", 30, 50),
    "gold": ("gold ore", 40, 65), "mithril": ("mithril ore", 55, 80),
    "adamantite": ("adamantite ore", 70, 95),
    "rune essence": ("rune essence", 1, 5),
}
# fishing spot tool -> [(product, level, xp), ...]
FISH = {
    "net": [("raw shrimp", 1, 10), ("raw anchovies", 15, 40)],
    "rod": [("raw sardine", 5, 20), ("raw herring", 10, 30), ("raw pike", 25, 60)],
    "fly": [("raw trout", 20, 50), ("raw salmon", 30, 70)],
}
# smelting: bar -> ({ores}, level, xp)
SMELT = {
    "bronze bar": ({"copper ore": 1, "tin ore": 1}, 1, 6),
    "iron bar": ({"iron ore": 1}, 15, 12),
    "silver bar": ({"silver ore": 1}, 20, 14),
    "steel bar": ({"iron ore": 1, "coal": 2}, 30, 17),
    "gold bar": ({"gold ore": 1}, 40, 22),
    "mithril bar": ({"mithril ore": 1, "coal": 4}, 50, 30),
    "adamant bar": ({"adamantite ore": 1, "coal": 6}, 70, 37),
}
# smithable item -> (bar type, bar count, smithing level)
SMITH_BARS = {"dagger": 1, "sword": 1, "scimitar": 2, "full helm": 2,
              "kiteshield": 3, "platelegs": 3, "platebody": 5}
SMITH_METAL_LVL = {"bronze": 1, "iron": 15, "steel": 30, "mithril": 50, "adamant": 70}
# runecrafting: rune -> (level, xp)
RUNECRAFT = {"air rune": (1, 5), "mind rune": (2, 5.5), "water rune": (5, 6),
             "earth rune": (9, 6.5), "fire rune": (14, 7), "body rune": (20, 7.5)}

# Firemaking: the level each log needs (Old School's)
FIRE_LEVELS = {"oak logs": 15, "willow logs": 30, "teak logs": 35, "maple logs": 45,
               "mahogany logs": 50, "yew logs": 60, "magic logs": 75}

# Prayers: name -> (level, drain_per_round, {boost pct}, protect_style)
# boosts are fractional bonuses to effective combat levels while active.
PRAYERS = {
    "thick skin":          (1,  0.15, {"defence": 0.05}, None),
    "burst of strength":   (4,  0.15, {"strength": 0.05}, None),
    "clarity of thought":  (7,  0.15, {"attack": 0.05}, None),
    "rock skin":           (10, 0.30, {"defence": 0.10}, None),
    "superhuman strength": (13, 0.30, {"strength": 0.10}, None),
    "improved reflexes":   (16, 0.30, {"attack": 0.10}, None),
    "steel skin":          (28, 0.60, {"defence": 0.15}, None),
    "ultimate strength":   (31, 0.60, {"strength": 0.15}, None),
    "incredible reflexes": (34, 0.60, {"attack": 0.15}, None),
    "protect from magic":  (37, 0.60, {}, "magic"),
    "protect from missiles": (40, 0.60, {}, "ranged"),
    "protect from melee":  (43, 0.60, {}, "melee"),
}

# Thieving pickpocket targets: name -> (level, xp, max_coins, fail_damage)
PICKPOCKET = {
    "man": (1, 8, 12, 1), "woman": (1, 8, 12, 1),
    "farmer": (10, 15, 30, 2), "guard": (40, 47, 60, 3),
}
# Agility: course-name -> (level, xp, fail_damage)
AGILITY_COURSE = (1, 8, 2)  # (min level, xp per lap, fall damage)

# Monsters a Slayer Master may assign (all reachable). Slayer xp per kill = hp.
SLAYER_TARGETS = ["goblin", "cow", "giant rat", "scorpion", "skeleton",
                  "zombie", "giant spider", "minotaur", "flesh crawler",
                  "barbarian", "hobgoblin", "guard", "hill giant"]
SLAYER_POINTS = {"easy": 3, "medium": 5, "hard": 8, "elite": 12}


# ===========================================================================
#  MONSTERS
# ===========================================================================
def mob(hp, attack, defence, max_hit, drops, weak=None, members=False, boss=False):
    return {"hp": hp, "attack": attack, "defence": defence,
            "max_hit": max_hit, "drops": drops, "weak": weak,
            "members": members, "boss": boss}


# drops: list of (item, min, max, chance)
MONSTERS = {
    "chicken": mob(3, 1, 1, 1, [("bones", 1, 1, 1.0), ("feather", 5, 15, 1.0),
                                ("raw chicken", 1, 1, 1.0)]),
    "cow": mob(8, 1, 1, 1, [("bones", 1, 1, 1.0), ("cowhide", 1, 1, 1.0),
                            ("raw beef", 1, 1, 1.0)]),
    "goblin": mob(5, 1, 1, 2, [("bones", 1, 1, 1.0), ("coins", 1, 12, 0.7)]),
    "giant rat": mob(5, 1, 1, 1, [("bones", 1, 1, 1.0), ("raw beef", 1, 1, 0.5)]),
    "barbarian": mob(18, 7, 5, 3, [("bones", 1, 1, 1.0), ("coins", 5, 30, 0.8),
                                   ("bronze sword", 1, 1, 0.1)]),
    "guard": mob(22, 9, 8, 3, [("bones", 1, 1, 1.0), ("coins", 10, 40, 0.9)]),
    "scorpion": mob(10, 4, 3, 2, [("bones", 1, 1, 0.0)]),
    "skeleton": mob(16, 7, 5, 3, [("bones", 1, 1, 1.0), ("coins", 5, 25, 0.6)]),
    "zombie": mob(16, 7, 5, 3, [("bones", 1, 1, 1.0), ("coins", 5, 30, 0.6)]),
    "dark wizard": mob(14, 7, 5, 4, [("bones", 1, 1, 1.0), ("mind rune", 1, 5, 0.5),
                                     ("chaos rune", 1, 2, 0.2)]),
    "hobgoblin": mob(28, 14, 10, 4, [("bones", 1, 1, 1.0), ("coins", 10, 50, 0.8),
                                     ("iron arrow", 5, 10, 0.2)]),
    "hill giant": mob(35, 18, 14, 5, [("big bones", 1, 1, 1.0), ("coins", 20, 80, 0.9),
                                      ("steel platelegs", 1, 1, 0.05),
                                      ("limpwurt root", 1, 1, 0.12),
                                      ("grimy ranarr", 1, 1, 0.06),
                                      ("giant key", 1, 1, 0.05),
                                      ("law rune", 1, 3, 0.1)]),
    "count draynor": mob(30, 12, 8, 4, [("bones", 1, 1, 1.0)], weak="stake"),
    # --- additional monsters ---
    "giant spider": mob(16, 8, 5, 2, [("bones", 1, 1, 1.0), ("coins", 1, 15, 0.5)]),
    "dwarf": mob(14, 8, 6, 2, [("bones", 1, 1, 1.0), ("coins", 3, 25, 0.9)]),
    "minotaur": mob(18, 10, 7, 3, [("bones", 1, 1, 1.0), ("coins", 5, 30, 0.9),
                                   ("iron arrow", 5, 15, 0.4)]),
    "flesh crawler": mob(22, 11, 7, 2, [("bones", 1, 1, 1.0), ("coins", 10, 45, 0.9),
                                        ("mind rune", 2, 6, 0.3)]),
    "thug": mob(20, 12, 6, 3, [("bones", 1, 1, 1.0), ("coins", 8, 40, 0.8)]),
    "dark warrior": mob(28, 16, 12, 4, [("bones", 1, 1, 1.0), ("coins", 15, 60, 0.9)]),
    "imp": mob(6, 3, 2, 1, [("bones", 1, 1, 0.0), ("red bead", 1, 1, 0.25),
                            ("yellow bead", 1, 1, 0.25), ("black bead", 1, 1, 0.25),
                            ("white bead", 1, 1, 0.25), ("coins", 1, 8, 0.4)]),
    "man": mob(7, 1, 1, 1, [("bones", 1, 1, 1.0), ("coins", 1, 12, 0.8)]),
    "chicken farmer": mob(7, 1, 1, 1, [("bones", 1, 1, 1.0), ("coins", 1, 10, 0.7)]),
    "zombie rat": mob(6, 2, 1, 1, [("bones", 1, 1, 1.0)]),
    # --- members monsters (gated behind membership) ---
    "moss giant": mob(60, 24, 18, 6, [("big bones", 1, 1, 1.0), ("coins", 20, 120, 0.9),
                                      ("mithril sword", 1, 1, 0.06),
                                      ("grimy harralander", 1, 1, 0.12),
                                      ("grimy ranarr", 1, 1, 0.08),
                                      ("nature rune", 2, 6, 0.2)], members=True),
    "ice giant": mob(70, 28, 22, 8, [("big bones", 1, 1, 1.0), ("coins", 30, 150, 0.9),
                                     ("adamant arrow", 5, 15, 0.2)], members=True),
    "lesser demon": mob(79, 32, 24, 8, [("ashes", 1, 1, 1.0), ("coins", 30, 180, 0.9),
                                        ("rune full helm", 1, 1, 0.03),
                                        ("law rune", 2, 8, 0.2)], members=True),
    "greater demon": mob(87, 36, 26, 9, [("ashes", 1, 1, 1.0), ("coins", 40, 220, 0.9),
                                         ("rune kiteshield", 1, 1, 0.02)], members=True),
    "king black dragon": mob(240, 60, 40, 25, [("big bones", 1, 1, 1.0),
                             ("coins", 500, 3000, 1.0), ("rune platebody", 1, 1, 0.15),
                             ("dragon med helm", 1, 1, 0.05),
                             ("ranarr seed", 1, 3, 0.3)], members=True, boss=True),
    "obor": mob(120, 30, 22, 12, [("big bones", 1, 1, 1.0),
                ("coins", 200, 1200, 1.0), ("hill giant club", 1, 1, 0.10),
                ("grimy ranarr", 2, 4, 0.6), ("limpwurt root", 2, 5, 0.6),
                ("law rune", 3, 8, 0.4)], boss=True),
}

# Difficulty rank per monster (drives auto-kill caps). Bosses set below.
MONSTER_RANK = {
    # easy
    "chicken": "easy", "cow": "easy", "goblin": "easy", "giant rat": "easy",
    "man": "easy", "zombie rat": "easy", "imp": "easy",
    # medium
    "scorpion": "medium", "giant spider": "medium", "dwarf": "medium",
    "minotaur": "medium", "barbarian": "medium", "thug": "medium",
    "skeleton": "medium", "zombie": "medium", "dark wizard": "medium",
    "flesh crawler": "medium",
    # hard
    "guard": "hard", "hobgoblin": "hard", "dark warrior": "hard",
    "hill giant": "hard",
    # elite
    "moss giant": "elite", "ice giant": "elite", "lesser demon": "elite",
    "greater demon": "elite",
}
_BOSSES = {"king black dragon", "count draynor", "obor"}
for _name, _m in MONSTERS.items():
    _m["rank"] = "boss" if _name in _BOSSES else MONSTER_RANK.get(_name, "medium")
    if _name in _BOSSES:
        _m["boss"] = True

BOSS_AUTO_KILLS = 10      # kills of one boss that unlock auto-fighting it
RANK_COLOR = {"easy": "bgreen", "medium": "byellow", "hard": "orange",
              "elite": "bred", "boss": "bmagenta"}


# ===========================================================================
#  WORLD MAP
# ===========================================================================
# Each room: name, desc, exits{dir:roomkey}, plus optional service flags:
#   bank, range, furnace, anvil, ge, spinning_wheel, altar(rune name)
#   trees[], rocks[], fish_tools[], monsters[], shop, npc(quest key)
ROOMS = {
    # ---- Lumbridge -------------------------------------------------------
    "lumbridge_castle": dict(
        name="Lumbridge Castle",
        desc="The home of Duke Horacio. A cooking range warms the kitchen, a "
             "bank sits upstairs, and a spinning wheel hums in the hall. The "
             "Cook frets by the ovens.",
        exits={"north": "general_store", "east": "river_lum", "south": "swamp",
               "west": "cow_field", "church": "lumbridge_church"},
        bank=True, range=True, spinning_wheel=True, npc="cooks_assistant"),
    "general_store": dict(
        name="Lumbridge General Store",
        desc="A well-stocked shop selling adventuring basics.",
        exits={"south": "lumbridge_castle", "north": "lumbridge_forest",
               "east": "lumbridge_farm"},
        shop="general"),
    "lumbridge_forest": dict(
        name="Lumbridge Forest",
        desc="Trees crowd the road north to Varrock. Goblins grunt in the brush.",
        exits={"south": "general_store", "north": "varrock_gate"},
        trees=["tree", "oak"], monsters=["goblin"]),
    "lumbridge_farm": dict(
        name="Lumbridge Farm",
        desc="Chickens, a cow, a wheat field and sheep. Farmer Fred is here.",
        exits={"west": "general_store", "north": "windmill"},
        monsters=["chicken"], npc="sheep_shearer", pickpocket=["farmer"]),
    "windmill": dict(
        name="Lumbridge Windmill",
        desc="Grain becomes flour here if you have an empty pot.",
        exits={"south": "lumbridge_farm"}),
    "river_lum": dict(
        name="River Lum",
        desc="A fishing spot teeming with shrimp. A toll bridge leads east to "
             "Al Kharid.",
        exits={"west": "lumbridge_castle", "east": "al_kharid_gate"},
        fish_tools=["net"]),
    "swamp": dict(
        name="Lumbridge Swamp",
        desc="Copper and tin rocks dot the misty ground.",
        exits={"north": "lumbridge_castle"}, rocks=["copper", "tin", "clay"]),
    "cow_field": dict(
        name="Lumbridge Cow Field",
        desc="A fenced field full of cows and sheep. Good for combat, hides, "
             "and wool.",
        exits={"east": "lumbridge_castle", "west": "draynor_path"},
        monsters=["cow"]),
    # ---- Al Kharid -------------------------------------------------------
    "al_kharid_gate": dict(
        name="Al Kharid Toll Gate",
        desc="A gate guard demands 10 coins to pass east into Al Kharid.",
        exits={"west": "river_lum", "east": "al_kharid_square"}, toll=10),
    "al_kharid_square": dict(
        name="Al Kharid",
        desc="A desert city with a bank, furnace, range, a scimitar shop and a "
             "tanner. Scorpions skitter at the edges.",
        exits={"west": "al_kharid_gate", "north": "al_kharid_mine",
               "east": "al_kharid_palace"},
        bank=True, furnace=True, range=True, tanner=True, shop="scimitar",
        monsters=["scorpion"], pickpocket=["man"]),
    "al_kharid_mine": dict(
        name="Al Kharid Mine",
        desc="A rich mine: iron, silver, coal, gold, mithril and adamantite.",
        exits={"south": "al_kharid_square"},
        rocks=["iron", "silver", "coal", "gold", "mithril", "adamantite"]),
    "al_kharid_palace": dict(
        name="Al Kharid Palace",
        desc="The palace of Emir. Guards watch the gleaming halls.",
        exits={"west": "al_kharid_square"}),
    # ---- Draynor ---------------------------------------------------------
    "draynor_path": dict(
        name="Draynor Path",
        desc="A path winding west to Draynor Village.",
        exits={"east": "cow_field", "west": "draynor_village"}),
    "draynor_village": dict(
        name="Draynor Village",
        desc="A run-down village with a bank, willow trees by the river, a "
             "wheat field, and Morgan, who looks terrified.",
        exits={"east": "draynor_path", "north": "draynor_manor",
               "south": "wizard_tower"},
        bank=True, trees=["willow"], npc=["vampyre_slayer", "witch_potion"]),
    "draynor_manor": dict(
        name="Draynor Manor",
        desc="A gloomy manor. Skeletons and zombies roam, and Count Draynor "
             "lurks within.",
        exits={"south": "draynor_village"},
        monsters=["skeleton", "zombie"], npc="ernest_chicken"),
    # ---- Varrock ---------------------------------------------------------
    "varrock_gate": dict(
        name="Varrock South Gate",
        desc="The southern entrance to Varrock, capital of Misthalin. The "
             "Champions' Guild stands to the south-west ('guild').",
        exits={"south": "lumbridge_forest", "north": "varrock_square"}),
    "varrock_square": dict(
        name="Varrock Square",
        desc="A bustling plaza with a fountain. Romeo paces, lovesick, and "
             "townsfolk mill about.",
        exits={"south": "varrock_gate", "west": "varrock_west_bank",
               "east": "varrock_east_bank", "north": "varrock_palace"},
        npc="romeo_juliet", pickpocket=["man", "woman"]),
    "varrock_west_bank": dict(
        name="West Varrock",
        desc="A bank, the sword shop, an anvil for smithing, and Aubury's rune "
             "shop with a portal to the rune essence mine.",
        exits={"east": "varrock_square", "west": "barbarian_village",
               "essence": "essence_mine"},
        bank=True, anvil=True, shop="rune"),
    "varrock_east_bank": dict(
        name="East Varrock",
        desc="A bank near the road north to the Grand Exchange.",
        exits={"west": "varrock_square", "north": "grand_exchange"}, bank=True),
    "grand_exchange": dict(
        name="Grand Exchange",
        desc="Traders from across Gielinor buy and sell here. A bank is on site.",
        exits={"south": "varrock_east_bank"}, bank=True, ge=True),
    "varrock_palace": dict(
        name="Varrock Palace",
        desc="King Roald's palace, patrolled by guards.",
        exits={"south": "varrock_square", "down": "varrock_sewers"},
        monsters=["guard"], pickpocket=["guard"]),
    "essence_mine": dict(
        name="Rune Essence Mine",
        desc="A mystical cavern of pure rune essence. A portal leads back out.",
        exits={"out": "varrock_west_bank"}, rocks=["rune essence"]),
    # ---- Barbarian Village / Edgeville / Wilderness ----------------------
    "barbarian_village": dict(
        name="Barbarian Village",
        desc="Rowdy barbarians, a mine, and a river for fly fishing trout and "
             "salmon.",
        exits={"east": "varrock_west_bank", "west": "falador_east",
               "north": "edgeville", "down": "stronghold_security",
               "agility": "agility_course"},
        rocks=["copper", "tin", "iron", "coal"], fish_tools=["fly"],
        monsters=["barbarian"]),
    "edgeville": dict(
        name="Edgeville",
        desc="A frontier town with a bank and furnace. Vannaka the Slayer "
             "Master is here, and Oziach the armourer keeps a hut by the "
             "river ('hut'). A dungeon lies below, and the Wilderness ditch "
             "is to the north.",
        exits={"south": "barbarian_village", "north": "wilderness_edge",
               "down": "edgeville_dungeon"},
        bank=True, furnace=True, npc="slayer_master", shop="herblore"),
    "edgeville_dungeon": dict(
        name="Edgeville Dungeon",
        desc="A dank dungeon. Hobgoblins and hill giants prowl the dark. A "
             "huge locked door bars the way to a giant's lair — a giant key "
             "would open it.",
        exits={"up": "edgeville", "deeper": "members_dungeon",
               "giant": "giant_lair"},
        monsters=["hobgoblin", "hill giant", "giant spider"]),
    "giant_lair": dict(
        name="Obor's Lair",
        desc="A cavernous vault littered with shattered bones. Obor, the Hill "
             "Giant boss, looms in the gloom.",
        exits={"out": "edgeville_dungeon"},
        monsters=["obor"], key="giant key"),
    "wilderness_edge": dict(
        name="Edge of the Wilderness",
        desc="Past this ditch lies the lawless Wilderness. Dark wizards and "
             "skeletons haunt the wastes. Tread carefully.",
        exits={"south": "edgeville", "deep": "kbd_lair"},
        monsters=["dark wizard", "skeleton", "dark warrior"]),
    # ---- Falador / Dwarven Mine ------------------------------------------
    "falador_east": dict(
        name="East Falador",
        desc="The eastern gate of Falador, with a bank.",
        exits={"east": "barbarian_village", "west": "falador_square"},
        bank=True),
    "falador_square": dict(
        name="Falador",
        desc="The white-walled city of Asgarnia. Doric the dwarf works nearby, "
             "and a mine lies south.",
        exits={"east": "falador_east", "west": "falador_west",
               "south": "dwarven_mine"},
        npc="dorics_quest"),
    "falador_west": dict(
        name="West Falador",
        desc="A bank and the road south toward Rimmington.",
        exits={"east": "falador_square", "south": "rimmington",
               "altar": "air_altar"}, bank=True),
    "dwarven_mine": dict(
        name="Dwarven Mine",
        desc="A deep mine of coal, iron, mithril and gold. Scorpions lurk.",
        exits={"north": "falador_square"},
        rocks=["iron", "coal", "gold", "mithril"], monsters=["scorpion", "dwarf"]),
    # ---- Rimmington / Port Sarim / Karamja -------------------------------
    "rimmington": dict(
        name="Rimmington",
        desc="A small mining village with Doric's anvil. Copper, tin, iron and "
             "clay rocks are here. To the north loom the ruins of Melzar's "
             "Maze ('maze').",
        exits={"north": "falador_west", "east": "port_sarim"},
        rocks=["copper", "tin", "iron", "clay"], anvil=True),
    "port_sarim": dict(
        name="Port Sarim",
        desc="A busy port with a fishing shop and a food shop. Boats sail south "
             "to Karamja, and Klarense tends his ship, the Lady Lumbridge, at "
             "the dock.",
        exits={"west": "rimmington", "south": "karamja_port"},
        shop="fishing"),
    "karamja_port": dict(
        name="Karamja (Musa Point)",
        desc="A tropical island port. Fishing spots line the docks; a volcano "
             "smokes in the distance.",
        exits={"north": "port_sarim"}, fish_tools=["net", "rod"]),
    # ---- New areas ---------------------------------------------------
    "lumbridge_church": dict(
        name="Lumbridge Church",
        desc="A quiet stone church with a graveyard out back. Father Aereck "
             "tends the altar, and prayers can be restored here.",
        exits={"out": "lumbridge_castle"},
        prayer_altar=True, npc="restless_ghost"),
    "varrock_sewers": dict(
        name="Varrock Sewers",
        desc="A reeking warren beneath the palace, crawling with rats, zombies "
             "and giant spiders.",
        exits={"up": "varrock_palace"},
        monsters=["giant rat", "zombie", "giant spider"]),
    "wizard_tower": dict(
        name="Wizard's Tower",
        desc="A tower of mages south of Draynor. Sedridor studies runes in the "
             "basement, and mischievous imps flit about.",
        exits={"north": "draynor_village"},
        monsters=["imp"], npc=["rune_mysteries", "imp_catcher"]),
    "stronghold_security": dict(
        name="Stronghold of Security",
        desc="A monster-filled dungeon beneath Barbarian Village. Minotaurs and "
             "flesh crawlers roam its halls — and treasure awaits the brave.",
        exits={"up": "barbarian_village"},
        monsters=["minotaur", "flesh crawler", "zombie rat"], stronghold=True),
    "air_altar": dict(
        name="Air Altar",
        desc="A mystical altar humming with air magic. Bind rune essence into "
             "air runes here.",
        exits={"out": "falador_west"}, altar="air"),
    # ---- Members areas (require membership) -------------------------------
    "members_dungeon": dict(
        name="Deep Dungeon",
        desc="A forbidding cavern far below Edgeville. Moss giants and demons "
             "lurk in the gloom. (members)",
        exits={"up": "edgeville_dungeon"},
        monsters=["moss giant", "ice giant", "lesser demon", "greater demon"],
        members=True),
    "kbd_lair": dict(
        name="Lair of the King Black Dragon",
        desc="A scorched lair deep in the Wilderness. The King Black Dragon "
             "broods over a hoard of treasure. (members)",
        exits={"out": "wilderness_edge"},
        monsters=["king black dragon"], members=True),
    "agility_course": dict(
        name="Barbarian Agility Course",
        desc="A rickety obstacle course of ropes, beams and ledges. Run laps to "
             "train agility. (members)",
        exits={"out": "barbarian_village"}, members=True, agility_course=True),
}


# ===========================================================================
#  SHOPS
# ===========================================================================
SHOPS = {
    "general": {"bread": 12, "pot": 1, "bucket": 2, "tinderbox": 1, "hammer": 1,
                "shears": 1, "chisel": 1, "needle": 1, "thread": 5},
    "scimitar": {"bronze scimitar": 32, "iron scimitar": 112, "steel scimitar": 400,
                 "mithril scimitar": 1300},
    "rune": {"air rune": 4, "water rune": 4, "earth rune": 4, "fire rune": 4,
             "mind rune": 3, "body rune": 3, "chaos rune": 90, "nature rune": 180,
             "law rune": 240},
    "fishing": {"small fishing net": 5, "fishing rod": 5, "fly fishing rod": 5,
                "harpoon": 5, "feather": 2},
    "herblore": {"vial of water": 2, "eye of newt": 3, "limpwurt root": 25,
                 "snape grass": 30, "unicorn horn dust": 20, "chocolate dust": 8,
                 "white berries": 40, "grimy guam": 8, "grimy marrentill": 10,
                 "grimy tarromin": 14},
}


# ===========================================================================
#  PLAYER
# ===========================================================================
EQUIP_SLOTS = ["weapon", "shield", "head", "body", "legs", "ammo",
               "cape", "amulet", "gloves", "boots", "ring"]


# ===========================================================================
#  OSRS-ACCURATE COMBAT DATA  (per-type attack / defence)
# ===========================================================================
# Real OSRS equipment bonuses (from gear_osrs_full.csv) and monster stats
# (from the OSRS monster data), applied to the ITEMS / MONSTERS tables so
# combat uses stab / slash / crush / magic / ranged like the real game.
# Attack keys: astab aslash acrush amagic arange | str rstr mdmg | prayer
# Defence keys: dstab dslash dcrush dmagic drange

ATK_TYPES = ["stab", "slash", "crush", "magic", "ranged"]
AKEY = {"stab": "astab", "slash": "aslash", "crush": "acrush",
        "magic": "amagic", "ranged": "arange"}
DKEY = {"stab": "dstab", "slash": "dslash", "crush": "dcrush",
        "magic": "dmagic", "ranged": "drange"}

GEAR_BONUSES = {
    'adamant arrow': {"rstr":31},
    'adamant full helm': {"amagic":-6,"arange":-3,"dcrush":16,"dmagic":-1,"drange":19,"dslash":21,"dstab":19},
    'adamant kiteshield': {"amagic":-8,"arange":-3,"dcrush":29,"dmagic":-1,"drange":29,"dslash":31,"dstab":27},
    'adamant pickaxe': {"acrush":15,"aslash":-2,"astab":17,"dslash":1,"speed":5,"str":19},
    'adamant platebody': {"amagic":-30,"arange":-15,"dcrush":55,"dmagic":-6,"drange":63,"dslash":63,"dstab":65},
    'adamant platelegs': {"amagic":-21,"arange":-11,"dcrush":29,"dmagic":-4,"drange":31,"dslash":31,"dstab":33},
    'adamant scimitar': {"acrush":-2,"aslash":29,"astab":6,"dslash":1,"speed":4,"str":28},
    'adamant sword': {"acrush":-2,"aslash":18,"astab":23,"dcrush":1,"dslash":2,"speed":4,"str":24},
    'amulet of accuracy': {"acrush":4,"amagic":4,"arange":4,"aslash":4,"astab":4},
    'amulet of defence': {"dcrush":7,"dmagic":7,"drange":7,"dslash":7,"dstab":7},
    'amulet of magic': {"amagic":10},
    'amulet of power': {"acrush":6,"amagic":6,"arange":6,"aslash":6,"astab":6,"dcrush":6,"dmagic":6,"drange":6,"dslash":6,"dstab":6,"prayer":1,"str":6},
    'amulet of strength': {"str":10},
    'black cape': {"dcrush":1,"drange":2,"dslash":1},
    'black full helm': {"amagic":-6,"arange":-3,"dcrush":10,"dmagic":-1,"drange":12,"dslash":13,"dstab":12},
    'black kiteshield': {"amagic":-8,"arange":-3,"dcrush":18,"dmagic":-1,"drange":18,"dslash":19,"dstab":17},
    'black platebody': {"amagic":-30,"arange":-15,"dcrush":30,"dmagic":-6,"drange":40,"dslash":40,"dstab":41},
    'black platelegs': {"amagic":-21,"arange":-11,"dcrush":19,"dmagic":-4,"drange":20,"dslash":20,"dstab":21},
    'black scimitar': {"acrush":-2,"aslash":19,"astab":4,"dslash":1,"speed":4,"str":14},
    'black sword': {"acrush":-2,"aslash":10,"astab":14,"dcrush":1,"dslash":2,"speed":4,"str":12},
    'blue cape': {"dcrush":1,"drange":2,"dslash":1},
    'bronze arrow': {"rstr":7},
    'bronze full helm': {"amagic":-6,"arange":-3,"dcrush":3,"dmagic":-1,"drange":4,"dslash":5,"dstab":4},
    'bronze kiteshield': {"amagic":-8,"arange":-3,"dcrush":6,"dmagic":-1,"drange":6,"dslash":7,"dstab":5},
    'bronze pickaxe': {"acrush":2,"aslash":-2,"astab":4,"dslash":1,"speed":5,"str":5},
    'bronze platebody': {"amagic":-30,"arange":-15,"dcrush":9,"dmagic":-6,"drange":14,"dslash":14,"dstab":15},
    'bronze platelegs': {"amagic":-21,"arange":-11,"dcrush":6,"dmagic":-4,"drange":7,"dslash":7,"dstab":8},
    'bronze scimitar': {"acrush":-2,"aslash":7,"astab":1,"dslash":1,"speed":4,"str":6},
    'bronze sword': {"acrush":-2,"aslash":3,"astab":4,"dcrush":1,"dslash":2,"speed":4,"str":5},
    'cape of legends': {"dcrush":7,"dmagic":7,"drange":7,"dslash":7,"dstab":7},
    "chef's hat": {},
    'climbing boots': {"dcrush":2,"dslash":2,"str":2},
    'dragon dagger': {"acrush":-4,"amagic":1,"aslash":25,"astab":40,"dmagic":1,"speed":4,"str":40},
    'dragon med helm': {"amagic":-3,"dcrush":32,"dmagic":-1,"drange":34,"dslash":35,"dstab":33},
    'gold ring': {},
    'green cape': {"dcrush":1,"drange":2,"dslash":1},
    'hardleather gloves': {"acrush":1,"amagic":1,"arange":1,"aslash":1,"astab":1,"dcrush":1,"dmagic":1,"drange":1,"dslash":1,"dstab":1,"str":1},
    'hill giant club': {"acrush":65,"amagic":-4,"aslash":50,"astab":-4,"drange":-1,"speed":7,"str":70},
    'holy symbol': {"dcrush":2,"dmagic":2,"drange":2,"dslash":2,"dstab":2,"prayer":8},
    'iron arrow': {"rstr":10},
    'iron full helm': {"amagic":-6,"arange":-3,"dcrush":5,"dmagic":-1,"drange":6,"dslash":7,"dstab":6},
    'iron kiteshield': {"amagic":-8,"arange":-3,"dcrush":9,"dmagic":-1,"drange":9,"dslash":10,"dstab":8},
    'iron pickaxe': {"acrush":3,"aslash":-2,"astab":5,"dslash":1,"speed":5,"str":7},
    'iron platebody': {"amagic":-30,"arange":-15,"dcrush":12,"dmagic":-6,"drange":20,"dslash":20,"dstab":21},
    'iron platelegs': {"amagic":-21,"arange":-11,"dcrush":10,"dmagic":-4,"drange":10,"dslash":10,"dstab":11},
    'iron scimitar': {"acrush":-2,"aslash":10,"astab":2,"dslash":1,"speed":4,"str":9},
    'iron sword': {"acrush":-2,"aslash":4,"astab":6,"dcrush":1,"dslash":2,"speed":4,"str":7},
    'leather body': {"amagic":-2,"arange":2,"dcrush":10,"dmagic":4,"drange":9,"dslash":9,"dstab":8},
    'leather boots': {"dcrush":1,"dslash":1},
    'leather gloves': {"dcrush":2,"dslash":1},
    'mithril arrow': {"rstr":22},
    'mithril full helm': {"amagic":-6,"arange":-3,"dcrush":11,"dmagic":-1,"drange":13,"dslash":14,"dstab":13},
    'mithril kiteshield': {"amagic":-8,"arange":-3,"dcrush":20,"dmagic":-1,"drange":20,"dslash":22,"dstab":18},
    'mithril pickaxe': {"acrush":10,"aslash":-2,"astab":12,"dslash":1,"speed":5,"str":13},
    'mithril platebody': {"amagic":-30,"arange":-15,"dcrush":38,"dmagic":-6,"drange":44,"dslash":44,"dstab":46},
    'mithril platelegs': {"amagic":-21,"arange":-11,"dcrush":20,"dmagic":-4,"drange":22,"dslash":22,"dstab":24},
    'mithril scimitar': {"acrush":-2,"aslash":21,"astab":5,"dslash":1,"speed":4,"str":20},
    'mithril sword': {"acrush":-2,"aslash":11,"astab":16,"dcrush":1,"dslash":2,"speed":4,"str":17},
    'oak shortbow': {"arange":14,"speed":4},
    'purple cape': {"dcrush":1,"drange":2,"dslash":1},
    'red cape': {"dcrush":1,"drange":2,"dslash":1},
    'ring of recoil': {},
    'rune arrow': {"rstr":49},
    'rune full helm': {"amagic":-6,"arange":-3,"dcrush":27,"dmagic":-1,"drange":30,"dslash":32,"dstab":30},
    'rune kiteshield': {"amagic":-8,"arange":-3,"dcrush":46,"dmagic":-1,"drange":46,"dslash":48,"dstab":44},
    'rune pickaxe': {"acrush":24,"aslash":-2,"astab":26,"dslash":1,"speed":5,"str":29},
    'rune platebody': {"amagic":-30,"arange":-15,"dcrush":72,"dmagic":-6,"drange":80,"dslash":80,"dstab":82},
    'rune platelegs': {"amagic":-21,"arange":-11,"dcrush":47,"dmagic":-4,"drange":49,"dslash":49,"dstab":51},
    'rune scimitar': {"acrush":-2,"aslash":45,"astab":7,"dslash":1,"speed":4,"str":44},
    'rune sword': {"acrush":-2,"aslash":26,"astab":38,"dcrush":1,"dslash":2,"speed":4,"str":39},
    'shortbow': {"arange":8,"speed":4},
    'staff of air': {"acrush":7,"amagic":10,"aslash":-1,"dcrush":1,"dmagic":10,"dslash":3,"dstab":2,"speed":5,"str":3},
    'staff of earth': {"acrush":9,"amagic":10,"aslash":-1,"astab":1,"dcrush":1,"dmagic":10,"dslash":3,"dstab":2,"speed":5,"str":5},
    'staff of fire': {"acrush":9,"amagic":10,"aslash":-1,"astab":3,"dcrush":1,"dmagic":10,"dslash":3,"dstab":2,"speed":5,"str":6},
    'staff of water': {"acrush":7,"amagic":10,"aslash":-1,"dcrush":1,"dmagic":10,"dslash":3,"dstab":2,"speed":5,"str":3},
    'steel arrow': {"rstr":16},
    'steel full helm': {"amagic":-6,"arange":-3,"dcrush":7,"dmagic":-1,"drange":9,"dslash":10,"dstab":9},
    'steel kiteshield': {"amagic":-8,"arange":-3,"dcrush":14,"dmagic":-1,"drange":14,"dslash":15,"dstab":13},
    'steel pickaxe': {"acrush":6,"aslash":-2,"astab":8,"dslash":1,"speed":5,"str":9},
    'steel platebody': {"amagic":-30,"arange":-15,"dcrush":24,"dmagic":-6,"drange":31,"dslash":31,"dstab":32},
    'steel platelegs': {"amagic":-21,"arange":-11,"dcrush":15,"dmagic":-4,"drange":16,"dslash":16,"dstab":17},
    'steel scimitar': {"acrush":-2,"aslash":15,"astab":3,"dslash":1,"speed":4,"str":14},
    'steel sword': {"acrush":-2,"aslash":8,"astab":11,"dcrush":1,"dslash":2,"speed":4,"str":12},
    'team cape': {},
    'willow shortbow': {"arange":20,"speed":4},
    'wizard hat': {"amagic":2,"dmagic":2},
    'wizard robe': {"amagic":3,"dmagic":3},
    'yellow cape': {"dcrush":1,"drange":2,"dslash":1},
}

MONSTER_STATS = {
    'barbarian': {"abonus":8,"atktype":["stab"],"att":6,"cb":8,"dcrush":0,"def":5,"dmagic":0,"drange":0,"dslash":1,"dstab":1,"hp":14,"mage":1,"maxhit":2,"range":1,"sbonus":10,"str":5,"weak":"crush"},
    'chicken': {"abonus":-47,"atktype":["stab"],"att":1,"cb":1,"dcrush":-42,"def":1,"dmagic":-42,"drange":-42,"dslash":-42,"dstab":-42,"hp":3,"mage":1,"maxhit":0,"range":1,"sbonus":-42,"str":1,"weak":"stab"},
    'chicken farmer': {"abonus":0,"atktype":["crush"],"att":1,"cb":2,"dcrush":0,"def":1,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":7,"mage":1,"maxhit":1,"range":1,"sbonus":0,"str":1,"weak":"slash"},
    'count draynor': {"abonus":0,"atktype":["crush"],"att":30,"cb":34,"dcrush":3,"def":30,"dmagic":0,"drange":0,"dslash":1,"dstab":2,"hp":35,"mage":1,"maxhit":3,"range":1,"sbonus":0,"str":25,"weak":"magic"},
    'cow': {"abonus":-15,"atktype":["crush"],"att":1,"cb":2,"dcrush":-21,"def":1,"dmagic":-21,"drange":-21,"dslash":-21,"dstab":-21,"hp":8,"mage":1,"maxhit":1,"range":1,"sbonus":-15,"str":1,"weak":"stab"},
    'dark warrior': {"abonus":20,"atktype":["slash"],"att":5,"cb":8,"dcrush":59,"def":5,"dmagic":0,"drange":0,"dslash":79,"dstab":96,"hp":17,"mage":1,"maxhit":2,"range":1,"sbonus":16,"str":5,"weak":"magic"},
    'dark wizard': {"abonus":0,"atktype":["magic"],"att":5,"cb":7,"dcrush":0,"def":5,"dmagic":3,"drange":0,"dslash":0,"dstab":0,"hp":12,"mage":6,"maxhit":6,"range":1,"sbonus":0,"str":2,"weak":"stab"},
    'dwarf': {"abonus":5,"atktype":["crush"],"att":6,"cb":7,"dcrush":0,"def":6,"dmagic":5,"drange":10,"dslash":0,"dstab":0,"hp":10,"mage":1,"maxhit":2,"range":1,"sbonus":7,"str":6,"weak":"stab"},
    'flesh crawler': {"abonus":0,"atktype":["slash"],"att":60,"cb":28,"dcrush":15,"def":10,"dmagic":15,"drange":15,"dslash":15,"dstab":15,"hp":25,"mage":1,"maxhit":1,"range":1,"sbonus":0,"str":2,"weak":"stab"},
    'giant rat': {"abonus":0,"atktype":["stab"],"att":1,"cb":3,"dcrush":-100,"def":1,"dmagic":0,"drange":-100,"dslash":-100,"dstab":-100,"hp":3,"mage":1,"maxhit":1,"range":1,"sbonus":0,"str":1,"weak":"stab"},
    'giant spider': {"abonus":-10,"atktype":["stab"],"att":1,"cb":2,"dcrush":-10,"def":1,"dmagic":-10,"drange":-10,"dslash":-10,"dstab":-10,"hp":5,"mage":1,"maxhit":1,"range":1,"sbonus":-10,"str":1,"weak":"stab"},
    'goblin': {"abonus":-21,"atktype":["crush"],"att":1,"cb":2,"dcrush":-15,"def":1,"dmagic":-15,"drange":-15,"dslash":-15,"dstab":-15,"hp":5,"mage":1,"maxhit":1,"range":1,"sbonus":-15,"str":1,"weak":"stab"},
    'greater demon': {"abonus":0,"atktype":["slash"],"att":76,"cb":92,"dcrush":0,"def":81,"dmagic":-10,"drange":0,"dslash":0,"dstab":0,"hp":87,"mage":1,"maxhit":9,"range":1,"sbonus":0,"str":78,"weak":"magic"},
    'guard': {"abonus":5,"atktype":["stab"],"att":8,"cb":10,"dcrush":4,"def":9,"dmagic":2,"drange":3,"dslash":4,"dstab":3,"hp":16,"mage":1,"maxhit":2,"range":1,"sbonus":7,"str":6,"weak":"magic"},
    'hill giant': {"abonus":18,"atktype":["crush"],"att":18,"cb":28,"dcrush":0,"def":26,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":35,"mage":1,"maxhit":4,"range":1,"sbonus":16,"str":22,"weak":"stab"},
    'hobgoblin': {"abonus":0,"atktype":["crush"],"att":22,"cb":28,"dcrush":0,"def":24,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":29,"mage":1,"maxhit":3,"range":1,"sbonus":0,"str":24,"weak":"stab"},
    'ice giant': {"abonus":29,"atktype":["slash"],"att":40,"cb":53,"dcrush":2,"def":40,"dmagic":0,"drange":0,"dslash":3,"dstab":0,"hp":70,"mage":1,"maxhit":7,"range":1,"sbonus":31,"str":40,"weak":"stab"},
    'imp': {"abonus":-42,"atktype":["stab"],"att":1,"cb":2,"dcrush":-42,"def":1,"dmagic":-42,"drange":-42,"dslash":-42,"dstab":-42,"hp":8,"mage":1,"maxhit":0,"range":1,"sbonus":-37,"str":1,"weak":"stab"},
    'king black dragon': {"abonus":0,"atktype":["stab","dragonfire"],"att":240,"cb":276,"dcrush":90,"def":240,"dmagic":80,"drange":70,"dslash":90,"dstab":70,"hp":240,"mage":240,"maxhit":25,"range":1,"sbonus":0,"str":240,"weak":"stab"},
    'lesser demon': {"abonus":0,"atktype":["slash"],"att":68,"cb":82,"dcrush":0,"def":71,"dmagic":-10,"drange":0,"dslash":0,"dstab":0,"hp":79,"mage":1,"maxhit":8,"range":1,"sbonus":0,"str":70,"weak":"magic"},
    'man': {"abonus":0,"atktype":["crush"],"att":1,"cb":2,"dcrush":-21,"def":1,"dmagic":-21,"drange":-21,"dslash":-21,"dstab":-21,"hp":7,"mage":1,"maxhit":1,"range":1,"sbonus":0,"str":1,"weak":"stab"},
    'minotaur': {"abonus":0,"atktype":["crush"],"att":12,"cb":12,"dcrush":-21,"def":10,"dmagic":-21,"drange":-21,"dslash":-21,"dstab":-21,"hp":10,"mage":1,"maxhit":2,"range":1,"sbonus":0,"str":10,"weak":"stab"},
    'moss giant': {"abonus":33,"atktype":["crush"],"att":30,"cb":42,"dcrush":0,"def":30,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":60,"mage":1,"maxhit":6,"range":1,"sbonus":31,"str":30,"weak":"stab"},
    'obor': {"abonus":100,"atktype":["crush","ranged"],"att":90,"cb":106,"dcrush":45,"def":60,"dmagic":20,"drange":20,"dslash":40,"dstab":35,"hp":120,"mage":1,"maxhit":22,"range":120,"sbonus":68,"str":100,"weak":"magic"},
    'scorpion': {"abonus":0,"atktype":["stab"],"att":11,"cb":14,"dcrush":15,"def":11,"dmagic":0,"drange":5,"dslash":15,"dstab":5,"hp":17,"mage":1,"maxhit":2,"range":1,"sbonus":0,"str":12,"weak":"magic"},
    'skeleton': {"abonus":0,"atktype":["melee","crush"],"att":10,"cb":13,"dcrush":-5,"def":7,"dmagic":0,"drange":5,"dslash":5,"dstab":5,"hp":18,"mage":0,"maxhit":2,"range":0,"sbonus":0,"str":11,"weak":"crush"},
    'thug': {"abonus":5,"atktype":["stab"],"att":7,"cb":10,"dcrush":3,"def":9,"dmagic":0,"drange":0,"dslash":3,"dstab":2,"hp":18,"mage":1,"maxhit":2,"range":1,"sbonus":5,"str":5,"weak":"magic"},
    'zombie': {"abonus":5,"atktype":["slash"],"att":8,"cb":13,"dcrush":0,"def":10,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":22,"mage":1,"maxhit":2,"range":1,"sbonus":0,"str":9,"weak":"stab"},
    'zombie rat': {"abonus":0,"atktype":["stab"],"att":2,"cb":3,"dcrush":0,"def":2,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":5,"mage":1,"maxhit":1,"range":1,"sbonus":0,"str":3,"weak":"stab"},
}


def _apply_osrs_gear():
    """Replace simplified item bonuses with real OSRS per-type bonuses."""
    for name, b in GEAR_BONUSES.items():
        it = ITEMS.get(name)
        if not it or not it.get("equip"):
            continue
        eq = it["equip"]
        for old in ("att", "def", "ranged", "magic"):
            eq.pop(old, None)
        eq.update(b)


def _apply_osrs_monsters():
    """Give monsters real OSRS levels, max hits and per-type defences."""
    for name, s in MONSTER_STATS.items():
        m = MONSTERS.get(name)
        if not m:
            continue
        m["hp"] = s["hp"]
        m["attack"] = s["att"]
        m["defence"] = s["def"]
        m["max_hit"] = s["maxhit"]
        m["level"] = s.get("cb")
        m["abonus"] = s.get("abonus", 0)
        m["atktype"] = s.get("atktype") or ["crush"]
        m["weakness"] = s.get("weak", "crush")
        m["dbonus"] = {"stab": s["dstab"], "slash": s["dslash"],
                       "crush": s["dcrush"], "magic": s["dmagic"],
                       "ranged": s["drange"]}


_apply_osrs_gear()
_apply_osrs_monsters()


# --- ammunition: what each launcher fires, and the level it takes -----------
# As in Old School RuneScape, arrows go in bows and bolts in crossbows, and a
# launcher only takes ammo up to its own level.
AMMO = {"bronze arrow": ("arrow", 1), "iron arrow": ("arrow", 1),
        "steel arrow": ("arrow", 5), "mithril arrow": ("arrow", 20),
        "adamant arrow": ("arrow", 30), "rune arrow": ("arrow", 40),
        "adamant bolts": ("bolt", 46), "runite bolts": ("bolt", 61),
        "dragon bolts": ("bolt", 64)}


def _launcher(weapon):
    """'arrow', 'bolt', 'self' (needs no ammo), or None for other weapons."""
    eq = ITEMS.get(weapon or "", {}).get("equip", {})
    if "arange" not in eq or eq.get("slot") != "weapon":
        return None
    return "self" if eq.get("self_ammo") else \
        "bolt" if "crossbow" in weapon else "arrow"


def _fits(weapon, ammo):
    kind, level = AMMO.get(ammo, (None, 0))
    return kind is not None and _launcher(weapon) == kind and \
        ITEMS[weapon]["equip"].get("req", {}).get("ranged", 1) >= level


def _ammo_need(weapon):
    names = [a for a in AMMO if _fits(weapon, a)]
    return "It fires " + ", ".join(
        a if a.endswith("s") else a + "s" for a in names) + "."


def _best_ammo(p, weapon):
    """The strongest ammo carried (or worn) that this weapon can fire."""
    have = [a for a in AMMO if _fits(weapon, a)
            and (p.has(a) or p.equipment.get("ammo") == a)
            and p.lvl("ranged") >= ITEMS[a]["equip"].get("req", {}).get("ranged", 1)]
    return max(have, key=lambda a: ITEMS[a]["equip"]["rstr"], default=None)


def _ranged_value(weapon, ammo):
    """How good a launcher is with this ammo: accuracy times strength."""
    eq = ITEMS[weapon]["equip"]
    rstr = eq.get("rstr", 0) + (ITEMS[ammo]["equip"]["rstr"] if ammo else 0)
    return (eq["arange"] + 64) * (rstr + 64)


class Player:
    def __init__(self, name="Guest"):
        self.name = name
        self.location = "lumbridge_castle"
        self.skills = {s: 0 for s in SKILLS}
        self.skills["hitpoints"] = _XP_TABLE[10]  # HP starts at level 10
        self.hp = 10
        self.inventory = {}
        self.bank = {}
        self.owned = set()        # every item you have ever had
        self.equipment = {slot: None for slot in EQUIP_SLOTS}
        self.style = "melee"      # melee / ranged / magic
        self.spellbook = "standard"   # standard / ancient (Desert Treasure)
        self.train = "shared"     # melee xp focus: attack/strength/defence/shared
        self.attack_type = "slash"  # melee sub-type: stab / slash / crush
        self.autocast = "wind strike"
        self.quests = {}          # quest_key -> stage string
        self.automap = "compass"  # off / compass / full — mini-map on each move
        self.members = False      # unlocks members areas / skills
        self.prayer_points = 1    # current prayer points (max = prayer level)
        self.active_prayers = []  # names of currently-active prayers
        self.combat = None        # interactive-combat state (None = not fighting)
        self.run_energy = 100     # 0-100; spent travelling, regained by acting
        self.spec_energy = 100    # 0-100; spent on special attacks
        self.cave_wave = 0        # Fight Caves progress (0 = no active run)
        self.inferno_wave = 0     # Inferno progress (0 = no active run)
        self.barrows = []         # brothers slain this Barrows run
        self.barrows_loots = 0    # chests looted lifetime
        self.actions = 0          # lifetime action clock (crops grow on it)
        self.farm = {}            # patch id -> {"seed": name, "at": actions}
        self.crops = 0            # crops harvested lifetime
        self.house = []           # furniture built in your player-owned house
        self.traps = {}           # hunter traps: slot -> {"creature", "at"}
        self.gwd_kc = {}          # God Wars kill count per god
        self.task_streak = 0      # consecutive slayer tasks completed
        self.slayer_task = None   # {"monster","amount","remaining"} or None
        self.slayer_points = 0
        self.poison = 0           # remaining poison ticks (transient combat fx)
        self.frozen = False       # next attack fails (ice breath)
        self.stat_drain = {}      # skill -> levels drained (shock breath)
        self.stat_boost = {}      # skill -> levels boosted (potions; transient)
        self.achievements = []    # unlocked achievement keys
        self.kills = 0            # total monsters defeated
        self.kill_log = {}        # monster name -> kill count (bestiary)
        self.bosses = []          # boss names defeated
        self.potions_made = 0     # potions brewed (for the Herbalist achievement)
        self.tips_seen = []       # one-time tips already shown (e.g. backup nudge)
        self.seen = {self.location}   # rooms discovered ('goto' walks these)
        self.autoeat = True       # reflex-eat when badly hurt in combat
        self.last_cmd = ""        # empty Enter repeats this (not saved)
        # starter kit — now includes basic armour so new adventurers aren't
        # one-shot fodder (combat felt punishing with just a sword + 10 HP).
        for it, q in [("bronze sword", 1), ("bronze full helm", 1),
                      ("bronze platebody", 1), ("bronze platelegs", 1),
                      ("bronze kiteshield", 1), ("leather gloves", 1),
                      ("leather boots", 1), ("bronze pickaxe", 1),
                      ("bronze axe", 1), ("small fishing net", 1),
                      ("tinderbox", 1), ("hammer", 1), ("shears", 1),
                      ("bread", 3), ("coins", 25)]:
            self.add(it, q)
        for it in ("bronze sword", "bronze full helm", "bronze platebody",
                   "bronze platelegs", "bronze kiteshield", "leather gloves",
                   "leather boots"):
            self.equip_item(it, silent=True)

    # --- skills ---------------------------------------------------------
    def lvl(self, skill):
        base = level_from_xp(self.skills[skill])
        base -= getattr(self, "stat_drain", {}).get(skill, 0)
        base += getattr(self, "stat_boost", {}).get(skill, 0)
        return max(1, base)

    def base_lvl(self, skill):
        """Unboosted/undrained level (for requirements that ignore potions)."""
        return level_from_xp(self.skills[skill])

    @property
    def max_hp(self):
        fire = getattr(self, "bonfire", None)
        return self.lvl("hitpoints") + (fire["hp"] if fire else 0)

    def combat_level(self):
        base = 0.25 * (self.lvl("defence") + self.lvl("hitpoints")
                       + self.lvl("prayer") // 2)
        melee = 0.325 * (self.lvl("attack") + self.lvl("strength"))
        rng = 0.325 * (self.lvl("ranged") * 3 // 2)
        mag = 0.325 * (self.lvl("magic") * 3 // 2)
        return int(base + max(melee, rng, mag))

    # --- prayer ---------------------------------------------------------
    def prayer_max(self):
        return self.lvl("prayer")

    def prayer_mult(self, kind):
        """Effective-level multiplier for attack/strength/defence from prayers."""
        boost = 0.0                     # the best one counts: they do not add up
        for name in self.active_prayers:
            b = PRAYERS.get(name, (0, 0, {}, None))[2].get(kind, 0.0)
            if b and name.startswith("leech"):
                b += getattr(self, "leeched", 0)
            boost = max(boost, b)
        return 1.0 + boost

    def prayer_protects(self, style):
        for name in self.active_prayers:
            if PRAYERS.get(name, (0, 0, {}, None))[3] == style:
                return True
        return False

    def prayer_drain(self):
        base = sum(PRAYERS.get(n, (0, 0, {}, None))[1] for n in self.active_prayers)
        # prayer bonus from gear (e.g. holy symbol) slows the drain
        return base * getattr(self, "drain_mult", 1) \
            * (0.75 if getattr(self, "blessed", 0) > 0 else 1) \
            * (0.9 if _cape(self, "prayer") else 1) \
            / (1 + self.equip_bonus("prayer") / 30)

    def gain_xp(self, skill, amount):
        amount = int(amount * XP_RATE * (
            1.05 if _has_upgrade(self, "hall of mastery") else 1))
        before = self.lvl(skill)
        self.skills[skill] += amount
        if not _QUIET:                        # batches summarise xp at the end
            print(paint(f"  +{amount} {skill} xp", "bcyan"))
        after = self.lvl(skill)
        if after > before:
            animate([_tint(ART_LEVELUP, "byellow"), _tint(ART_LEVELUP, "bwhite"),
                     _tint(ART_LEVELUP, "gold"),
                     _tint(ART_LEVELUP, "byellow", "bold")],
                    delay=0.11, center=True)
            banner(f"LEVEL UP!  Your {skill} is now level {after}.",
                   color="byellow", line_color="gold")
            _, _, _, to_next = xp_progress(self.skills[skill])
            if after >= 99:
                say(f"  You have mastered {skill} — level 99!", "gold", "bold")
            else:
                say(f"  {to_next:,} xp to level {after + 1}.", "grey")
            if skill == "hitpoints":
                self.hp = self.max_hp

    # --- inventory ------------------------------------------------------
    def add(self, item, qty=1):
        self.owned.add(item)      # the Grand Exchange sells you only these
        self.inventory[item] = self.inventory.get(item, 0) + qty

    def take(self, item, qty=1):
        if self.inventory.get(item, 0) < qty:
            return False
        self.inventory[item] -= qty
        if self.inventory[item] <= 0:
            del self.inventory[item]
        return True

    def has(self, item, qty=1):
        return self.inventory.get(item, 0) >= qty

    def count(self, item):
        return self.inventory.get(item, 0)

    @property
    def coins(self):
        return self.inventory.get("coins", 0)

    def find_tool(self, kind):
        """Return an equipped/inventory tool name of the given kind, or None."""
        # check inventory and equipped weapon
        for item in list(self.inventory):
            if ITEMS.get(item, {}).get("tool") == kind:
                return item
        w = self.equipment["weapon"]
        if w and ITEMS.get(w, {}).get("tool") == kind:
            return w
        return None

    # --- equipment ------------------------------------------------------
    def equip_bonus(self, field):
        total = 0
        for slot, item in self.equipment.items():
            if item and (slot != "ammo" or _fits(self.equipment.get("weapon"), item)):
                total += ITEMS[item].get("equip", {}).get(field, 0)
                if item == "fused ring":
                    total += sum(ITEMS[i].get("equip", {}).get(field, 0)
                                 for i in _home(self)["fused"])
        return total

    def equip_item(self, item, silent=False):
        info = ITEMS.get(item, {})
        eq = info.get("equip")
        if not eq:
            if not silent:
                say(f"You can't equip {item}.")
            return False
        if info.get("members") and not getattr(self, "members", False):
            say(f"{item} is members-only. Type 'membership' to unlock it.")
            return False
        for skill, req in eq.get("req", {}).items():
            if self.lvl(skill) < req:
                say(f"You need {skill} level {req} to wield {item}.")
                return False
        qreq = eq.get("quest")
        if qreq and self.quests.get(qreq) != "complete":
            say(f"Only those who complete '{ALL_QUESTS.get(qreq, qreq)}' may "
                f"wear the {item}.", "byellow")
            return False
        if not self.has(item):
            say(f"You don't have {item}.")
            return False
        slot = eq["slot"]
        # two-handed weapons need both hands; shields evict them right back
        if slot == "weapon" and eq.get("two_handed") and self.equipment.get("shield"):
            shield = self.equipment["shield"]
            self.add(shield)
            self.equipment["shield"] = None
            if not silent:
                say(f"You sling the {shield} on your back — the {item} "
                    "needs both hands.", "grey")
        if slot == "shield":
            w = self.equipment.get("weapon")
            if w and ITEMS.get(w, {}).get("equip", {}).get("two_handed"):
                self.add(w)
                self.equipment["weapon"] = None
                if not silent:
                    say(f"You put away the {w} to raise a shield.", "grey")
        if self.equipment[slot]:
            self.add(self.equipment[slot])
        self.take(item)
        self.equipment[slot] = item
        if slot == "weapon":            # default to the weapon's best melee type
            self.attack_type = _best_attack_type(item)
        if not silent:
            say(f"You equip the {item}.")
            w = self.equipment.get("weapon")
            if slot == "ammo" and _launcher(w) and not _fits(w, item):
                say(f"  Your {w} can't fire them. {_ammo_need(w)}", "byellow")
        return True

    def unequip(self, slot):
        if self.equipment.get(slot):
            self.add(self.equipment[slot])
            say(f"You unequip the {self.equipment[slot]}.")
            self.equipment[slot] = None
        else:
            say(f"Nothing equipped in {slot}.")


# ===========================================================================
#  COMBAT
# ===========================================================================
def _accuracy(att_roll, def_roll):
    # clamp rolls so heavy off-style gear (very negative bonuses) can't push the
    # probability below 0 / above 1 — keeps the result a sane [0,1] chance.
    att_roll = max(0, att_roll)
    def_roll = max(0, def_roll)
    if att_roll > def_roll:
        return 1 - (def_roll + 2) / (2 * (att_roll + 1))
    return att_roll / (2 * (def_roll + 1))


def _style_atk_bonus(p):
    """The player's offensive accuracy bonus for their current combat style."""
    if p.style == "ranged":
        return p.equip_bonus("arange")
    if p.style == "magic":
        return p.equip_bonus("amagic")
    atype = getattr(p, "attack_type", "slash")
    return p.equip_bonus(AKEY.get(atype, "aslash"))


def _best_attack_type(item):
    """The melee attack type (stab/slash/crush) a weapon hits best with."""
    eq = ITEMS.get(item, {}).get("equip", {})
    vals = {t: eq.get(AKEY[t], 0) for t in ("stab", "slash", "crush")}
    return max(vals, key=vals.get) if any(v > 0 for v in vals.values()) else "slash"


_LAST_SPELL = [None]        # spell cast this attack (for on-hit effects)


def _player_attack(p, m):
    """Return (kind, atype, att_roll, max_hit) for one player attack, or None."""
    if p.style == "ranged":
        bow = p.equipment["weapon"]
        ammo = p.equipment["ammo"]
        if not bow or "arange" not in ITEMS[bow].get("equip", {}):
            say("You need a bow equipped to use ranged.")
            return None
        self_ammo = ITEMS[bow].get("equip", {}).get("self_ammo")
        if not self_ammo and not _fits(bow, ammo):    # empty, or the wrong kind
            ammo = _best_ammo(p, bow)
            if not ammo:
                say(f"You have nothing your {bow} can fire. {_ammo_need(bow)}",
                    "byellow")
                return None
            p.equip_item(ammo, silent=True)
            say(f"You load your {bow} with {ammo}.", "grey")
        acc = p.equip_bonus("arange")
        rstr = p.equip_bonus("rstr")
        eff = p.lvl("ranged") + 9
        att_roll = int(eff * p.prayer_mult("ranged")) * (acc + 64)
        max_hit = int(0.5 + int(eff * max(p.prayer_mult("ranged"), p.prayer_mult("rstr")))
                      * (rstr + 64) / 640)
        if not self_ammo:               # the blowpipe feeds itself
            keep = ITEMS.get(p.equipment.get("cape"), {}).get(
                "equip", {}).get("ammo_save", 0)      # Ava's devices
            if _cape(p, "ranged"):
                keep = max(keep, ITEMS["ava's accumulator"]["equip"]["ammo_save"])
            if keep and random.random() < keep:
                pass
            elif p.has(ammo):
                p.take(ammo)  # consume one arrow
            else:
                p.equipment["ammo"] = None    # that was the last one
        return ("ranged", "ranged", att_roll, max_hit)
    if p.style == "magic":
        wpn = p.equipment.get("weapon")
        powered = ITEMS.get(wpn, {}).get("equip", {}).get("powered") \
            if wpn else None
        if powered:                     # trident-class: casts its own magic
            att_roll = (int(p.lvl("magic") * p.prayer_mult("magic")) + 9) \
                * (p.equip_bonus("amagic") + 64)
            max_hit = int(powered * (p.equip_bonus("mdmg") / 100 + p.prayer_mult("mdmg")))
            return ("magic", "magic", att_roll, max_hit)
        spell = SPELLS.get(p.autocast)
        if not spell or spell["type"] != "combat":
            say("Set a combat spell with 'autocast <spell>'.")
            return None
        if spell.get("book", "standard") != getattr(p, "spellbook",
                                                    "standard"):
            say(f"{p.autocast.title()} belongs to the "
                f"{spell.get('book', 'standard')} spellbook — swap books "
                "at its altar.")
            return None
        if p.lvl("magic") < spell["lvl"]:
            say(f"You need magic level {spell['lvl']} to cast {p.autocast}.")
            return None
        if not _consume_runes(p, spell["runes"]):
            say(f"You don't have the runes for {p.autocast}.")
            return None
        p.gain_xp("magic", max(1, spell["xp"] // 2))   # xp per cast, OSRS-style
        _LAST_SPELL[0] = p.autocast
        att_roll = (int(p.lvl("magic") * p.prayer_mult("magic")) + 9) \
                * (p.equip_bonus("amagic") + 64)
        # magic-damage gear (ahrim's, nightmare staff) raises the spell cap
        max_hit = int(spell["max"] * (p.equip_bonus("mdmg") / 100 + p.prayer_mult("mdmg")))
        return ("magic", "magic", att_roll, max_hit)
    # melee: accuracy uses the chosen attack type; damage uses strength bonus
    atype = getattr(p, "attack_type", "slash")
    if atype not in ("stab", "slash", "crush"):
        atype = "slash"
    atk_bonus = p.equip_bonus(AKEY[atype])
    str_bonus = p.equip_bonus("str")
    att_lvl = int(p.lvl("attack") * p.prayer_mult("attack"))
    str_lvl = int(p.lvl("strength") * p.prayer_mult("strength"))
    att_roll = (att_lvl + 9) * (atk_bonus + 64)
    max_hit = int(0.5 + (str_lvl + 9) * (str_bonus + 64) / 640) + _cape(p, "strength")
    return ("melee", atype, att_roll, max_hit)


STYLE_COLOR = {"melee": "bred", "ranged": "bgreen", "magic": "bblue"}


def _new_monster(mname):
    m = dict(MONSTERS[mname])
    m["cur"] = m["hp"]
    m["name"] = mname
    return m


VERB = {"stab": "stab", "slash": "slash", "crush": "crush",
        "ranged": "shoot", "magic": "blast"}


def _attack_mods(p, m, kind, att_roll, max_hit):
    """Gear and task bonuses that depend on who you are fighting."""
    if _barrows_set(p) == "dharok" and p.max_hp:      # the lower your hp, the harder you hit
        max_hit = int(max_hit * (1 + (1 - p.hp / p.max_hp)))
    task = getattr(p, "slayer_task", None)    # slayer helm/black mask ferocity
    if task and task.get("remaining", 0) > 0 and m["name"] == task.get("monster") \
            and p.equipment.get("head") in ("slayer helmet", "black mask"):
        att_roll = int(att_roll * 1.15)
        max_hit = max(1, int(max_hit * 1.15))
    wpn = p.equipment.get("weapon")            # dragon-hunter gear vs dragons
    if m.get("dragon") and ITEMS.get(wpn, {}).get("equip", {}).get("dragon_bane"):
        att_roll = int(att_roll * 1.2)
        max_hit = max(1, int(max_hit * 1.25))
    if m.get("flying") and kind == "melee":   # airborne foes shrug off melee
        max_hit = max(1, max_hit // 2)
    return att_roll, max_hit


def _resolve_player_hit(p, m, acc_mult=1.0, dmg_mult=1.0):
    """One player swing at m. Prints. Returns 'won', 'noattack', or None.
    acc_mult/dmg_mult let special attacks boost the roll (default: normal)."""
    atk = _player_attack(p, m)
    if atk is None:
        return "noattack"
    kind, atype, att_roll, max_hit = atk
    if acc_mult != 1.0:
        att_roll = int(att_roll * acc_mult)
    if dmg_mult != 1.0:
        max_hit = max(1, int(max_hit * dmg_mult))
    barrows = _barrows_set(p)
    att_roll, max_hit = _attack_mods(p, m, kind, att_roll, max_hit)
    def_bonus = m.get("dbonus", {}).get(atype, 0)     # monster's defence vs this type
    def_roll = (m["defence"] + 9) * (def_bonus + 64)
    hit = random.random() < _accuracy(att_roll, def_roll)
    if not hit and barrows == "verac" and random.random() < 0.25:
        hit = True
        print("  " + paint("Verac's aura pierces its guard!", "bmagenta"))
    if hit:
        dmg = random.randint(0, max_hit)
        if dmg and _trophy(p, m):            # +3% on average
            dmg += int(dmg * 0.03 + random.random())
        m["cur"] -= dmg
        if m.get("carapace") and not m.get("phase2") and atype != "crush" \
                and dmg > 1:
            dmg = max(1, dmg // 2)
            m["cur"] += dmg              # give back the halved portion
            print("  " + paint("Her carapace turns the blow — only CRUSH "
                               "bites deep!", "byellow"))
        if m.get("corporeal") and dmg > 1 \
                and "spear" not in (p.equipment.get("weapon") or ""):
            m["cur"] += dmg - max(1, dmg // 2)
            dmg = max(1, dmg // 2)
            print("  " + paint("Its hide swallows the blow — only SPEARS "
                               "pierce the Corporeal Beast!", "byellow"))
        if m.get("pick_only") and dmg > 1 and not p.find_tool("pickaxe"):
            m["cur"] += dmg - max(1, dmg // 2)
            dmg = max(1, dmg // 2)
            print("  " + paint("Stone shrugs off steel — bring a PICKAXE "
                               "to crack Zalcano!", "byellow"))
        if m.get("needs_water") and dmg > 1 and not p.has("bucket of water"):
            m["cur"] += dmg - max(1, dmg // 2)
            dmg = max(1, dmg // 2)
            print("  " + paint("His heat softens your blade mid-swing — a "
                               "BUCKET OF WATER would keep it cool!",
                               "orange"))
        if m.get("mage_only") and kind != "magic" and dmg > 0:
            m["cur"] += dmg
            dmg = 0
            print("  " + paint("Kolodion swats it aside: \"MAGIC, in MY "
                               "arena!\"", "bmagenta"))
        if m["cur"] <= 0 and m.get("transform") and not m.get("phase2"):
            m["phase2"] = True
            m["cur"] = m["hp"]
            if m.get("transform_flies"):
                m["flying"] = True
            say(m.get("transform_msg",
                      "The carapace SPLITS — the Kalphite Queen sheds her "
                      "shell and takes wing, reborn!"), "bmagenta", "bold")
        if m["cur"] <= 0 and m.get("finisher") and not p.has(m["finisher"]):
            m["cur"] = max(1, int(m["hp"] * 0.3))
            print("  " + paint(f"The {m['name']} starts to crumble \u2014 "
                               f"then its stone knits back together! "
                               f"(finish it with a {m['finisher']})",
                               "byellow"))
        if dmg > 0 and kind == "magic" and m["cur"] > 0 and _LAST_SPELL[0]:
            _sp = SPELLS.get(_LAST_SPELL[0])
            if _sp and _sp.get("effect"):
                _sp["effect"](p, m, dmg)   # ancient magicks bite twice
        if dmg > 0 and barrows and m["cur"] > 0:
            _barrows_set_proc(p, m, barrows, kind, dmg)
        bar = bar_meter(max(m["cur"], 0), m["hp"], 18, fill_color="bred")
        if dmg == 0:
            print("  " + paint(f"Your {VERB[atype]} glances off the "
                               f"{m['name']}. (0)", "grey") + "  " + bar)
        elif max_hit and dmg >= max_hit:
            print("  " + paint(f"★ MAX HIT! You {VERB[atype]} the {m['name']} "
                               f"for {dmg}!", "byellow", "bold") + "  " + bar)
        else:
            print("  " + paint(f"You {VERB[atype]} the {m['name']} for {dmg}!",
                               "bgreen") + "  " + bar)
        if dmg > 0 and m.get("recoil"):        # spiky hide bites back (never lethal)
            hurt = min(m["recoil"], p.hp - 1)
            if hurt > 0:
                p.hp -= hurt
                print("  " + paint(f"Its spiked hide recoils — you take {hurt}!",
                                   "orange"))
    else:
        miss = "splash on" if kind == "magic" else "fail to hit"
        print("  " + paint(f"You {miss} the {m['name']}.", "grey"))
    return "won" if m["cur"] <= 0 else None


# --- Weapon special attacks (OSRS-style) -----------------------------------
# weapon -> its special: energy cost (%), number of hits, accuracy/damage
# multipliers, and an optional extra effect.
SPECIAL_ATTACKS = {
    "dragon dagger": {"name": "Puncture", "cost": 25, "hits": 2,
                      "acc": 1.15, "dmg": 1.15,
                      "desc": "two lightning-fast stabs, +15% accuracy & damage"},
    "dragon mace": {"name": "Shatter", "cost": 25, "hits": 1,
                    "acc": 1.25, "dmg": 1.5,
                    "desc": "a colossal blow, +25% accuracy, +50% max hit"},
    "dragon longsword": {"name": "Cleave", "cost": 25, "hits": 1,
                         "acc": 1.0, "dmg": 1.25,
                         "desc": "a mighty cleave, +25% max hit"},
    "dragon scimitar": {"name": "Sever", "cost": 55, "hits": 1,
                        "acc": 1.25, "dmg": 1.1,
                        "desc": "a vicious slice, +25% accuracy, +10% max hit"},
    "granite maul": {"name": "Quick Smash", "cost": 50, "hits": 2,
                     "acc": 1.0, "dmg": 1.0,
                     "desc": "an instant second smash — two full hits"},
    "abyssal whip": {"name": "Energy Drain", "cost": 50, "hits": 1,
                     "acc": 1.25, "dmg": 1.0, "energy": 25,
                     "desc": "an accurate lash that restores 25 run energy"},
    "magic shortbow": {"name": "Snapshot", "cost": 55, "hits": 2,
                       "acc": 0.9, "dmg": 1.0,
                       "desc": "two arrows loosed at once, -10% accuracy"},
    "hill giant club": {"name": "Bone Crunch", "cost": 50, "hits": 1,
                        "acc": 1.1, "dmg": 1.4,
                        "desc": "a skull-rattling crunch, +10% accuracy, "
                                "+40% max hit"},
}


def _spec_cost(p, sp):
    return round(sp["cost"] * (0.9 if _cape(p, "attack") else 1))


def cmd_spec(p, _a):
    """Show your weapon's special attack + energy (use 'spec' in combat)."""
    w = p.equipment.get("weapon")
    sp = SPECIAL_ATTACKS.get(w)
    e = int(getattr(p, "spec_energy", 100))
    print("  " + paint("Special energy: ", "white")
          + bar_meter(e, 100, 20, fill_color="teal") + paint(f" {e}%", "teal"))
    if sp:
        say(f"  {w} — {sp['name']} ({_spec_cost(p, sp)}%): {sp['desc']}", "bcyan")
        say("  Use 'spec' during combat to unleash it.", "grey")
    elif w:
        say(f"  Your {w} has no special attack.", "grey")
    else:
        say("  You have no weapon equipped.", "grey")
        say("  Weapons with specials: " + ", ".join(sorted(SPECIAL_ATTACKS)),
            "grey")


def _do_special(p, m):
    """Unleash the equipped weapon's special attack. Returns like an attack:
    'won', 'noattack' (turn not spent), or None."""
    w = p.equipment.get("weapon")
    sp = SPECIAL_ATTACKS.get(w)
    if not sp:
        say("Your weapon has no special attack. ('spec' lists them.)", "grey")
        return "noattack"
    if getattr(p, "spec_energy", 100) < _spec_cost(p, sp):
        say(f"Not enough special energy ({int(p.spec_energy)}%, need "
            f"{_spec_cost(p, sp)}%). It recharges out of combat.", "byellow")
        return "noattack"
    p.spec_energy -= _spec_cost(p, sp)
    say(f"⚡ SPECIAL — {sp['name'].upper()}! "
        + paint(f"(-{_spec_cost(p, sp)}% energy)", "grey"), "teal", "bold")
    result = None
    for _ in range(sp["hits"]):
        r = _resolve_player_hit(p, m, sp.get("acc", 1.0), sp.get("dmg", 1.0))
        if r == "noattack":               # e.g. out of ammo: refund, no turn
            p.spec_energy += _spec_cost(p, sp)
            return "noattack"
        if r == "won":
            result = "won"
            break
    if sp.get("energy") and getattr(p, "run_energy", 100) < 100:
        gain = min(100 - p.run_energy, sp["energy"])
        p.run_energy += gain
        print("  " + paint(f"You feel invigorated! (+{int(gain)} run energy)",
                           "lime"))
    if result != "won" and sp.get("after"):     # godsword-style side effects
        sp["after"](p, m)
    return result


def _clear_status(p):
    """Drop transient combat status effects (when a fight ends)."""
    p.poison = 0
    p.frozen = False
    p.stat_drain = {}
    p.stat_boost = {}


def _tick_poison(p):
    """Apply one tick of poison at the start of the player's turn."""
    if _potion_on(p, "poison"):
        p.poison = 0
    if getattr(p, "poison", 0) <= 0:
        return
    if p.equipment.get("head") == "serpentine helm":
        p.poison = 0
        print("  " + paint("Your serpentine helm drinks the venom "
                           "harmlessly.", "green"))
        return
    dmg = 3
    p.poison -= 1
    p.hp -= dmg
    print("  " + paint(f"Poison courses through you for {dmg}.", "bgreen")
          + "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18))


def _apply_kbd_effect(p, key):
    """The lingering effect of a KBD breath that lands on you."""
    if key == "poison":
        p.poison = 4
        print("  " + paint("The poison takes hold — it will sear you each turn!",
                           "bgreen"))
    elif key == "ice":
        p.frozen = True
        print("  " + paint("You are frozen solid — your next strike will fail!",
                           "bcyan"))
    elif key == "shock":
        for s in ("attack", "strength", "defence", "ranged", "magic"):
            p.stat_drain[s] = p.stat_drain.get(s, 0) + 2
        print("  " + paint("Crackling energy saps your stats! (-2 combat levels)",
                           "bblue"))


def _dragonfire_adjust(p, dmg):
    """Dragonfire burns through armour — unless a dragon shield soaks it."""
    shield = p.equipment.get("shield")
    shielded = shield in ("anti-dragon shield", "dragonfire ward")
    if _potion_on(p, "superfire") or (shielded and _potion_on(p, "fire")):
        print("  " + paint("The flames roll off you.", "bcyan"))
        return 0
    if _potion_on(p, "fire"):
        print("  " + paint("Your antifire takes the worst of the flames.", "bcyan"))
        return dmg // 3
    if shielded:
        print("  " + paint(f"Your {shield} deflects the worst of the "
                           "flames!", "bcyan"))
        return dmg // 3
    print("  " + paint("The dragonfire sears you — an anti-dragon shield "
                       "would protect you!", "orange"))
    return int(dmg * 1.5)


def _kbd_take_turn(p, m):
    """The King Black Dragon's turn: pick one of its varied attacks."""
    atk = random.choices(KBD_ATTACKS, weights=[a["w"] for a in KBD_ATTACKS])[0]
    animate(atk["builder"](), delay=0.1, center=True)
    say(f"The King Black Dragon {atk['verb']} {atk['label']}!", *atk["color"])
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    dtype = "crush" if atk["key"] == "melee" else "magic"   # breaths are magical
    p_def_roll = _player_def_roll(p, dtype)
    if random.random() < _accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, max(1, int(m["max_hit"] * atk["mult"])))
        if atk["key"] != "melee":                     # every breath is dragonfire
            dmg = _dragonfire_adjust(p, dmg)
        prot = "melee" if atk["key"] == "melee" else "magic"  # prayer mitigates
        _note_threat(m, prot, atk["mult"])
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print("  " + paint(f"It strikes you for {dmg}.", "bred")
              + "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18))
        if p.hp > 0:
            _apply_kbd_effect(p, atk["key"])
    else:
        print("  " + paint("You weather the assault.", "grey"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer points).",
                               "bmagenta"))
    return "died" if p.hp <= 0 else None


def _boss_take_turn(p, m, attacks):
    """Generic varied-moveset turn: pick a weighted attack, animate, hit, apply
    its effect. Used by bosses other than the KBD (which has bespoke logic)."""
    atk = random.choices(attacks, weights=[a["w"] for a in attacks])[0]
    animate(atk["builder"](), delay=0.12, center=True)
    say(f"{m['name'].title()} {atk['verb']} {atk['label']}!", *atk["color"])
    atype = atk.get("atype", "crush")
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = _player_def_roll(p, atype)
    if random.random() < _accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, max(1, int(m["max_hit"] * atk["mult"])))
        if atk.get("dragonfire"):
            dmg = _dragonfire_adjust(p, dmg)
        prot = "magic" if atype == "magic" else \
            ("ranged" if atype == "ranged" else "melee")
        _note_threat(m, prot, atk["mult"])
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        hpbar = "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18)
        if dmg == 0:
            print("  " + paint("Its blow grazes you. (0)", "grey") + hpbar)
        else:
            print("  " + paint(f"It hits you for {dmg}.", "bred") + hpbar)
            if p.hp > 0:
                _player_recoil(p, m, dmg)
                if getattr(p, "venge", False) and m["cur"] > 0:
                    p.venge = False          # Vengeance works on bosses too
                    vd = max(1, int(dmg * 0.75))
                    m["cur"] -= vd
                    print("  " + paint(f"\"Taste vengeance!\" — {vd} damage "
                                       "rebounds!", "bmagenta", "bold"))
                if atk.get("effect"):
                    atk["effect"](p, m, dmg)
    else:
        print("  " + paint("You weather the blow.", "grey"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer points).",
                               "bmagenta"))
    return "died" if p.hp <= 0 else None


def _obor_take_turn(p, m):
    return _boss_take_turn(p, m, OBOR_ATTACKS)


def _count_take_turn(p, m):
    return _boss_take_turn(p, m, COUNT_ATTACKS)


# Bosses with bespoke, varied turns (else the generic swing below is used).
BOSS_TURN = {"king black dragon": _kbd_take_turn,
             "obor": _obor_take_turn,
             "count draynor": _count_take_turn}


def _monster_atk_type(m):
    """The damage type a monster attacks with (stab/slash/crush/magic/ranged)."""
    for t in (m.get("atktype") or []):
        if t in DKEY:
            return t
    return "crush"                       # 'melee'/'dragonfire'/unknown -> crush


def _player_def_roll(p, atype):
    """Player's defence roll against an incoming attack of the given type."""
    def_lvl = int(p.lvl("defence") * p.prayer_mult("defence"))
    return (def_lvl + 9) * (p.equip_bonus(DKEY[atype]) + 64)


# monsters with a signature move register it here: name -> fn(p, m, dmg),
# fired after the monster lands a successful hit (dmg may be 0)
MONSTER_EFFECTS = {}


def _player_recoil(p, m, dmg):
    """Ring of recoil: bite back 1 damage when you take a hit (can't kill)."""
    if dmg > 0 and _ring(p, "ring of recoil") and m["cur"] > 1:
        m["cur"] -= 1
        print("  " + paint("Your ring of recoil bites back for 1.", "teal"))


def _ring_of_life(p):
    """At a tenth of your health, a ring of life whisks you to safety."""
    cape = _cape(p, "defence")
    if not cape and not _ring(p, "ring of life"):
        return False
    if p.hp <= 0 or p.hp > max(1, p.max_hp // 10):
        return False
    if not cape:
        _spend_ring(p, "ring of life")
    p.combat = None
    _clear_status(p)
    banner("RING OF LIFE", color="bgreen", line_color="green")
    say(("Your defence cape" if cape else "The ring flares, crumbles to dust — and")
        + " whisks you to Lumbridge, "
        "alive.", "bgreen", "bold")
    p.location = "lumbridge_castle"
    return True


def _resolve_monster_hit(p, m):
    """Monster swings at the player. Prints, drains prayer. Returns 'died' or None."""
    if m.pop("stunned", None):           # dazed by Torag's hammers etc.
        print("  " + paint(f"The {m['name']} reels, dazed — it misses its "
                           "turn!", "teal"))
        return None
    if m.get("boss"):
        handler = BOSS_TURN.get(m["name"])
        if handler:
            return handler(p, m)        # varied boss attacks (e.g. KBD breaths)
    if m.get("dragonfire") and random.random() < 0.30:
        say(f"The {m['name']} rears back and BREATHES FIRE!", "orange", "bold")
        dmg = _dragonfire_adjust(p, random.randint(5, 18))
        p.hp -= dmg
        print("  " + paint(f"The flames wash over you for {dmg}.", "bred")
              + "  " + paint("HP ", "white")
              + bar_meter(max(p.hp, 0), p.max_hp, 18))
        return "died" if p.hp <= 0 else None
    atype = _monster_atk_type(m)
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = _player_def_roll(p, atype)
    if random.random() < _accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        prot = "magic" if atype == "magic" else \
            ("ranged" if atype == "ranged" else "melee")
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        hpbar = "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18)
        if dmg == 0:
            print("  " + paint(f"The {m['name']}'s blow grazes you. (0)", "grey")
                  + hpbar)
        else:
            print("  " + paint(f"The {m['name']} hits you for {dmg}.", "bred")
                  + hpbar)
        if p.hp > 0:
            _player_recoil(p, m, dmg)
            if dmg > 0 and getattr(p, "venge", False) and m["cur"] > 0:
                p.venge = False              # Vengeance: one rebound per cast
                vd = max(1, int(dmg * 0.75))
                m["cur"] -= vd
                print("  " + paint(f"\"Taste vengeance!\" — {vd} damage "
                                   "rebounds!", "bmagenta", "bold"))
            eff = MONSTER_EFFECTS.get(m["name"])
            if eff:
                eff(p, m, dmg)
    else:
        print("  " + paint(f"You block the {m['name']}.", "grey"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer points).",
                               "bmagenta"))
    return "died" if p.hp <= 0 else None


def _victory(p, m):
    if m.get("boss"):
        play_boss_death(m["name"])
    else:
        show_art(ART_VICTORY, "gold", center=True)
    say(f"You have defeated the {m['name']}!", "bgreen", "bold")
    p.kills = getattr(p, "kills", 0) + 1
    log = getattr(p, "kill_log", None)
    if log is None:
        log = p.kill_log = {}
    log[m["name"]] = log.get(m["name"], 0) + 1
    if log[m["name"]] in (10, 50, 100, 500, 1000):
        say(f"  Bestiary: {log[m['name']]} {m['name']} kills!", "bcyan")
    if m.get("boss"):
        bs = getattr(p, "bosses", [])
        if m["name"] not in bs:
            bs.append(m["name"])
        p.bosses = bs
        if log[m["name"]] == BOSS_AUTO_KILLS:
            say(f"  You know its ways now: the {m['name']} can be auto-fought"
                + ("!" if _owns(p, "auto boss") else
                   " once you have the 'auto boss' slayer unlock."),
                "bmagenta", "bold")
    _award_combat_xp(p, m["hp"])
    _potions_wear_off(p)
    _bonfire_burns(p)
    if getattr(p, "blessed", 0) > 0:         # the restoration pool wears off
        p.blessed -= 1
    _roll_drops(p, m)
    if p.hp < p.max_hp:          # a kill restores some HP (scales with level)
        heal = max(1, p.max_hp // 12) * (2 if _cape(p, "hitpoints") else 1)
        p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
        print("  " + paint(f"You recover {heal} HP from the victory.", "grey"))


def fight_auto(p, mname, ate=None):
    """_fight_auto, with the auto-fight prayer rules around it: bosses drain
    prayer faster, and your own choice of prayers comes back afterwards."""
    prayers = list(p.active_prayers)
    if MONSTERS[mname].get("boss"):
        p.drain_mult = AUTO_BOSS_DRAIN
    try:
        return _fight_auto(p, mname, ate)
    finally:
        p.drain_mult = 1
        if _auto_on(p, "auto prayer"):
            p.active_prayers = prayers if p.prayer_points > 0 else []


def _fight_auto(p, mname, ate=None):
    """Auto-resolve a whole fight, eating when badly hurt unless autoeat is
    off, and praying or drinking if those unlocks are on. Food eaten is counted in `ate`, if given.
    Bosses poison and freeze you here just as they do in a manual fight.

    Returns 'won', 'died', 'noattack', 'fled' or 'nofood'."""
    m = _new_monster(mname)
    if mname in MONSTER_ART:
        show_art(MONSTER_ART[mname], "bred")
    else:
        fam = _fallback_art(mname)
        show_art(fam or ART_SWORDS, "bred" if fam else "grey")
    lvl = m.get("level")
    lbl = f"{mname.upper()}" + (f"  (lvl {lvl})" if lvl else "") + "  (auto)"
    banner(lbl, color="bred", line_color="red")
    print("  " + paint(f"{mname}: ", "white")
          + bar_meter(m["cur"], m["hp"], 18, fill_color="bred"))
    boss = m.get("boss")
    if boss:
        p.poison, p.frozen = 0, False
    _auto_boost(p, m)
    _auto_pray(p, m)
    sp = SPECIAL_ATTACKS.get(p.equipment.get("weapon"))
    if sp and getattr(p, "spec_energy", 100) >= _spec_cost(p, sp):
        r = _do_special(p, m)               # open with your special, like a pro
        if r == "won":
            if boss:
                _clear_status(p)
            _victory(p, m)
            return "won"
    rounds = 0
    while m["cur"] > 0 and p.hp > 0:
        rounds += 1
        if rounds > 3000:                 # neither side can finish this
            print("You can't seem to finish it off.")
            return "noattack"
        r = None
        _auto_pray(p, m)
        if boss and getattr(p, "poison", 0) > 0:
            _tick_poison(p)
            if p.hp <= 0:
                return "died"
        if boss and getattr(p, "frozen", False):
            p.frozen = False              # one wasted attack, then you thaw
        elif ate and p.hp <= p.max_hp * 0.4 and not _foods(p):
            # out of food and badly hurt: run, with the odds of a manual 'flee'
            if random.random() < 0.55:
                if boss:
                    _clear_status(p)
                return "nofood"
        elif getattr(p, "autoeat", True) and p.hp <= p.max_hp * 0.4 \
                and (food := _autoeat_bite(p)):         # so does a meal
            if ate is not None:
                ate[food] = ate.get(food, 0) + 1
        elif not _auto_sip(p, m):         # a drink takes the turn
            r = _resolve_player_hit(p, m)
        if r == "noattack":
            return "noattack"
        if r == "won":
            break
        if _resolve_monster_hit(p, m) == "died":
            return "died"
        if _ring_of_life(p):
            return "fled"
    if p.hp <= 0:
        return "died"
    if boss:
        _clear_status(p)
    p.stat_drain = {}               # drained stats recover after a kill, as they
    _victory(p, m)                  # do in a manual fight
    return "won"


# ---- interactive (turn-based) combat -------------------------------------
def _combat_prompt(p):
    m = p.combat
    print()
    print("  " + paint(f"{m['name']}: ", "white")
          + bar_meter(max(m["cur"], 0), m["hp"], 18, fill_color="bred")
          + paint("    You: ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 14)
          + paint(f"  Pray {int(p.prayer_points)}/{int(p.prayer_max())}",
                  "bmagenta"))
    status = []
    if getattr(p, "poison", 0) > 0:
        status.append(paint(f"poisoned ({p.poison})", "bgreen"))
    if getattr(p, "frozen", False):
        status.append(paint("frozen", "bcyan"))
    if getattr(p, "stat_drain", None):
        status.append(paint(f"-{max(p.stat_drain.values())} stats", "bblue"))
    for k, n in (getattr(p, "potion_kills", None) or {}).items():
        status.append(paint({"poison": "no poison"}.get(k, "antifire") + f" ({n})", "orange"))
    if getattr(p, "stat_boost", None):
        status.append(paint(f"+{max(p.stat_boost.values())} boost", "lime"))
    if status:
        print("  " + paint("Status: ", "grey") + ", ".join(status))
    foods = _foods(p)
    pots = [i for i in [_handy_potion(p, m)] if i]
    if p.max_hp and p.hp / p.max_hp <= 0.30 and p.hp > 0:
        warn = "⚠ Low HP! "
        warn += "Eat to heal, or flee!" if foods else "No food left — flee!"
        print("  " + paint(warn, "bred", "bold"))
    food_hint = f" ({foods[0]})" if foods else ""
    drink_hint = f" ({pots[0]})" if pots else ""
    pray_hint = f" [{', '.join(p.active_prayers)}]" if p.active_prayers else ""
    sp = SPECIAL_ATTACKS.get(p.equipment.get("weapon"))
    spec_hint = ""
    if sp:
        e = int(getattr(p, "spec_energy", 100))
        spec_hint = f" · spec {sp['name']} ({e}%/{_spec_cost(p, sp)}%)"
    print("  " + paint("Your move: ", "bcyan")
          + paint(f"attack{spec_hint} · eat{food_hint} · drink{drink_hint}"
                  f" · pray{pray_hint} · flee", "grey"))


def _start_combat(p, mname):
    p.combat = _new_monster(mname)
    _auto_kit(p, p.combat)
    if p.combat.get("boss"):
        play_boss_intro(mname)
    elif mname in MONSTER_ART:
        show_art(MONSTER_ART[mname], "bred")
    else:
        fam = _fallback_art(mname)      # family silhouette beats bare swords
        show_art(fam or ART_SWORDS, "bred" if fam else "grey")
    lvl = p.combat.get("level")
    title = f"{mname.upper()}" + (f"  (lvl {lvl})" if lvl else "")
    banner(title, color="bred", line_color="red")
    weak = p.combat.get("weakness")
    if weak:
        hint = "" if p.style != "melee" else \
            paint(f"  (try 'style {weak}')" if weak in ("stab", "slash", "crush")
                  else "", "grey")
        print("  " + paint(f"Weakness: {weak}", "byellow") + hint)
    print("  " + paint("Style: ", "grey")
          + paint(p.style, STYLE_COLOR.get(p.style, "white"), "bold")
          + paint(f" / {getattr(p, 'attack_type', 'slash')}", "grey")
          + paint("   ('auto' fights with 'fight <foe> auto')", "grey"))
    if _style_atk_bonus(p) < 0:        # off-style gear sabotages accuracy
        print("  " + paint(f"⚠ Your gear has poor {p.style} attack — expect "
                           f"misses. Wear {p.style} gear (see 'equipment').",
                           "byellow"))
    _combat_prompt(p)


def _end_combat_victory(p):
    m = p.combat
    p.combat = None
    _clear_status(p)
    _victory(p, m)
    _quest_on_kill(p, m["name"])


def combat_action(p, raw):
    """Handle one command while the player is in interactive combat."""
    m = p.combat
    parts = raw.strip().split(maxsplit=1)
    verb = parts[0].lower() if parts else ""
    arg = parts[1] if len(parts) > 1 else ""
    verb = {"1": "attack", "2": "eat", "3": "pray", "4": "flee",
            "5": "spec",
            "a": "attack", "hit": "attack", "run": "flee", "escape": "flee",
            "special": "spec", "": "attack"}.get(verb, verb)

    # free, no-cost actions while fighting
    if verb == "style":                 # switching stance is free, as in OSRS
        return cmd_style(p, arg)
    if verb == "autocast":
        return cmd_autocast(p, arg)
    if verb in ("gear", "loadout", "outfit"):   # the OSRS mid-fight swap
        return cmd_gear(p, arg)
    if verb == "autoeat":
        return cmd_autoeat(p, arg)
    if verb == "quests":
        return cmd_quests(p, "")
    if verb in ("goal", "goals"):
        return cmd_goal(p, "")
    if verb == "task":
        return cmd_task(p, "")
    if verb in ("stats", "skills"):
        return cmd_stats(p, "")
    if verb in ("inventory", "inv", "i"):
        return cmd_inventory(p, arg)
    if verb in ("equipment", "worn"):
        return cmd_equipment(p, "")
    if verb == "examine":
        return cmd_examine(p, arg)
    if verb in ("look", "l"):
        return _combat_prompt(p)
    if verb in ("help", "?", "commands"):
        return say("In combat: attack · spec · eat [food] · pray [name] · "
                   "flee. (style/gear/stats/inventory are free to check "
                   "or switch.)", "grey")
    if verb == "pray" and not arg:
        return cmd_pray(p, "")          # checking prayers is free

    # status effects tick at the start of a turn-consuming action
    if verb in ("attack", "spec", "eat", "pray", "flee") and getattr(p, "poison", 0) > 0:
        _tick_poison(p)
        if p.hp <= 0:
            p.combat = None
            _clear_status(p)
            return _handle_death(p)

    # actions that take your turn (monster then retaliates)
    if verb == "attack":
        if getattr(p, "frozen", False):
            p.frozen = False            # one wasted attack, then you thaw
            say("You are frozen solid — your strike fails! You shatter the ice.",
                "bcyan")
        else:
            r = _resolve_player_hit(p, m)
            if r == "noattack":
                return                  # couldn't attack (no ammo/runes)
            if r == "won":
                return _end_combat_victory(p)
    elif verb == "spec":
        if getattr(p, "duel", None) and p.duel["rule"] == "no specials":
            return say("Duel rules: NO SPECIALS. Win with plain steel.",
                       "bred")
        if getattr(p, "frozen", False):
            p.frozen = False            # one wasted attack, then you thaw
            say("You are frozen solid — your special fails! You shatter the "
                "ice.", "bcyan")
        else:
            r = _do_special(p, m)
            if r == "noattack":
                return                  # no spec / no energy: turn not spent
            if r == "won":
                return _end_combat_victory(p)
    elif verb == "eat":
        if getattr(p, "duel", None) and p.duel["rule"] == "no food":
            return say("Duel rules: NO FOOD. The crowd would riot.", "bred")
        foods = _foods(p)
        food = arg or (foods[0] if foods else "")
        if food and not p.has(food):
            near = [f for f in foods if food in f]   # 'eat trout' finds cooked trout
            food = near[0] if near else food
        if not food or not p.has(food):
            return say("You have no food to eat!", "grey")
        if p.hp >= _heal_top(p, food):
            return say("You're already at full health — save the food.",
                       "grey")
        cmd_eat(p, food)
    elif verb == "drink":
        pots = [i for i in p.inventory if ITEMS.get(i, {}).get("potion")]
        if not (arg or pots):
            return say("You have no potions to drink!", "grey")
        held = dict(p.inventory)
        cmd_drink(p, arg)
        if p.inventory == held:
            return                      # nothing drunk: no turn lost
    elif verb == "pray":
        if getattr(p, "duel", None) and p.duel["rule"] == "no prayer":
            return say("Duel rules: NO PRAYER. The gods are not invited.",
                       "bred")
        before = list(p.active_prayers)
        cmd_pray(p, arg)
        if list(p.active_prayers) == before and arg not in PRAYERS:
            return                      # invalid prayer name: no turn lost
    elif verb == "flee":
        if getattr(p, "frozen", False):
            say("You can't flee — you're frozen solid!", "bcyan")
        elif random.random() < 0.55:
            p.combat = None
            _clear_status(p)
            if getattr(p, "duel", None):
                say("You yield the duel!", "byellow")
                return _duel_loss(p)
            return say("You break off and flee the battle!", "byellow")
        else:
            say("You fail to escape!", "grey")
    else:
        return say("You're locked in combat! Use: attack, spec, eat, pray, "
                   "or flee.", "bred")

    # monster's turn
    if _resolve_monster_hit(p, m) == "died":
        p.combat = None
        if getattr(p, "duel", None):
            return _duel_loss(p)
        return _handle_death(p)
    if getattr(p, "autoeat", True) and p.hp <= p.max_hp * 0.4:
        # the reflex takes a turn, like eating by hand
        if _autoeat_bite(p) and _resolve_monster_hit(p, m) == "died":
            p.combat = None
            _clear_status(p)
            if getattr(p, "duel", None):
                return _duel_loss(p)
            return _handle_death(p)
    if _ring_of_life(p):                  # emergency escape at low hp
        return
    _combat_prompt(p)


def _award_combat_xp(p, mhp):
    cxp = mhp * 4
    if p.style == "melee":
        focus = getattr(p, "train", "shared")
        if focus in ("attack", "strength", "defence"):
            p.gain_xp(focus, cxp)          # aimed training
        else:
            for s in ("attack", "strength", "defence"):
                p.gain_xp(s, cxp / 3)
    elif p.style == "ranged":
        p.gain_xp("ranged", cxp)
    elif p.style == "magic":
        spell = SPELLS.get(p.autocast)
        if spell:
            p.gain_xp("magic", spell["xp"] * 2)
    p.gain_xp("hitpoints", cxp / 3)


def _roll_drops(p, m):
    got = False
    total = 0
    for item, lo, hi, chance in m["drops"]:
        if random.random() < chance:
            qty = random.randint(lo, hi)
            if item == "coins" and _ring(p, "ring of wealth"):
                qty = int(qty * 1.25)     # the rich get richer
            if qty > 0:
                p.add(item, qty)
                _log_loot(p, item, qty, m.get("name", ""))
                value = ITEMS.get(item, {}).get("value", 0) * qty
                total += value
                if item != "coins" and value >= 5000:   # rare/valuable highlight
                    print("  " + paint(f"✦ Valuable drop: {item} x{qty}!",
                                       "gold", "bold"))
                else:
                    tint = "gold" if item == "coins" else "byellow"
                    print("  " + paint(f"Loot: {item} x{qty}", tint))
                got = True
    if not got:
        say("  No loot this time.", "grey")
    elif total > 0:
        print("  " + paint(f"Loot value: {total:,} gp", "grey"))


def _consume_runes(p, runes):
    # staves provide unlimited runes of their element
    provided = set()
    for slot, item in p.equipment.items():
        if item and "provides" in ITEMS.get(item, {}):
            provided.add(ITEMS[item]["provides"])
    needed = {r: q for r, q in runes.items() if r not in provided}
    for r, q in needed.items():
        if not p.has(r, q):
            return False
    if needed and _cape(p, "magic") and random.random() < 0.10:
        return True
    for r, q in needed.items():
        p.take(r, q)
    return True


# helper bound to Player (ammo count)
def _count_ammo(self):
    a = self.equipment["ammo"]
    return self.count(a) + 1 if a else 0     # one is on the string


Player.count_ammo = _count_ammo


# ===========================================================================
#  COMMAND HANDLERS
# ===========================================================================
def gather_chance(level, req):
    return clamp(0.45 + (level - req) * 0.03, 0.45, 0.95)


# ===========================================================================
#  WORLD MAP
# ===========================================================================
# Each room belongs to a region; the region map highlights where you are.
REGIONS = {
    "lumbridge_castle": "Lumbridge", "general_store": "Lumbridge",
    "lumbridge_forest": "Lumbridge", "lumbridge_farm": "Lumbridge",
    "windmill": "Lumbridge", "river_lum": "Lumbridge", "swamp": "Lumbridge",
    "cow_field": "Lumbridge",
    "al_kharid_gate": "AlKharid", "al_kharid_square": "AlKharid",
    "al_kharid_mine": "AlKharid", "al_kharid_palace": "AlKharid",
    "draynor_path": "Draynor", "draynor_village": "Draynor",
    "draynor_manor": "Draynor",
    "varrock_gate": "Varrock", "varrock_square": "Varrock",
    "varrock_west_bank": "Varrock", "varrock_east_bank": "Varrock",
    "grand_exchange": "Grand Exchange", "varrock_palace": "Varrock",
    "essence_mine": "Varrock",
    "barbarian_village": "Barbarian",
    "edgeville": "Edgeville", "edgeville_dungeon": "Edgeville",
    "wilderness_edge": "Wilderness",
    "falador_east": "Falador", "falador_square": "Falador",
    "falador_west": "Falador", "dwarven_mine": "Falador",
    "rimmington": "Rimmington", "port_sarim": "PortSarim",
    "karamja_port": "Karamja",
    "lumbridge_church": "Lumbridge", "varrock_sewers": "Varrock",
    "wizard_tower": "Draynor", "stronghold_security": "Barbarian",
    "air_altar": "Falador", "members_dungeon": "Edgeville",
    "kbd_lair": "Wilderness", "agility_course": "Barbarian",
}

REGION_MAP = r"""
                   [Wilderness]  [Grand Exch]
                        |              |
    [Edgeville]----[Barbarian]----[Varrock]
         |              |              |
    [Falador]----------/          [Lumbridge]----[AlKharid]
         |                          /       \
    [Rimmington]               [Draynor]   (desert)
         |
    [PortSarim]----[Karamja]
"""

# token in REGION_MAP for each region (for highlighting current location)
_REGION_TOKEN = {
    "Wilderness": "[Wilderness]", "Edgeville": "[Edgeville]",
    "Barbarian": "[Barbarian]", "Varrock": "[Varrock]",
    "Falador": "[Falador]", "Lumbridge": "[Lumbridge]",
    "AlKharid": "[AlKharid]", "Rimmington": "[Rimmington]",
    "Draynor": "[Draynor]", "PortSarim": "[PortSarim]", "Karamja": "[Karamja]",
    "Grand Exchange": "[Grand Exch]",
}


def render_region_map(current_region):
    m = REGION_MAP
    tok = _REGION_TOKEN.get(current_region)
    if tok and tok in m:
        m = m.replace(tok, paint(tok, "byellow", "bold"), 1)
    # tint the remaining brackets faintly
    return m


def local_compass(p):
    """A compact compass of the immediate exits — the always-on mini-map."""
    ex = ROOMS[p.location]["exits"]

    def nm(d):
        return ROOMS[ex[d]]["name"]
    out = []
    if "north" in ex:
        out.append("          " + paint("N ↑ ", "bcyan") + nm("north"))
    left = (paint("W ← ", "bcyan") + nm("west") + "   ") if "west" in ex else ""
    here = paint(f"[ {ROOMS[p.location]['name']} ]", "byellow", "bold")
    right = ("   " + paint("→ E ", "bcyan") + nm("east")) if "east" in ex else ""
    out.append("  " + left + here + right)
    if "south" in ex:
        out.append("          " + paint("S ↓ ", "bcyan") + nm("south"))
    others = [d for d in ex if d not in ("north", "south", "east", "west")]
    if others:
        out.append("  " + paint("also: ", "grey")
                   + paint(", ".join(others), "bcyan"))
    return "\n".join(out)


def _show_automap(p):
    mode = getattr(p, "automap", "compass")
    if mode == "compass":
        print(local_compass(p))
    elif mode == "full":
        print(render_region_map(REGIONS.get(p.location, "")))
        print(local_compass(p))


def cmd_map(p, arg):
    arg = arg.strip().lower()
    if arg in ("off", "compass", "full", "local", "on"):
        p.automap = {"on": "compass", "local": "compass"}.get(arg, arg)
        say(f"Auto-map is now: {p.automap}", "bgreen")
        return
    region = REGIONS.get(p.location, "")
    banner("World Map of Gielinor", color="bcyan", line_color="teal")
    print(render_region_map(region))
    print("  " + paint("You are in: ", "grey")
          + paint(region or "the unknown", "byellow", "bold")
          + paint(f"  ·  {ROOMS[p.location]['name']}", "white"))
    print()
    print(local_compass(p))
    say("\n  tip: 'map off|compass|full' sets the mini-map shown on each move.",
        "grey")


def cmd_automap(p, arg):
    if not arg.strip():
        say(f"Mini-map mode: {getattr(p, 'automap', 'compass')}  "
            f"(use 'automap off|compass|full')", "grey")
        return
    cmd_map(p, arg)


def cmd_membership(p, arg):
    arg = arg.strip().lower()
    if arg in ("off", "cancel"):
        p.members = False
        say("Membership disabled. Members areas are locked again.", "grey")
        return
    if p.members:
        say("You are already a member! Members areas and skills are unlocked.",
            "bmagenta")
        return
    p.members = True
    banner("MEMBERSHIP UNLOCKED", color="bmagenta", line_color="magenta")
    say("Welcome, member! You can now reach members areas (Deep Dungeon, the "
        "King Black Dragon's lair) and train members skills (thieving, "
        "agility). This tribute game grants it free.", "bmagenta")
    say("(Type 'membership off' to disable members content.)", "grey")


def cmd_pray(p, arg):
    arg = arg.strip().lower()
    mx = p.prayer_max()
    if p.prayer_points > mx:
        p.prayer_points = mx
    if arg in ("recharge", "altar", "restore"):
        if ROOMS[p.location].get("prayer_altar") or _house_perk(p, "chapel altar"):
            p.prayer_points = mx
            say(f"You pray at the altar. Prayer points restored to {int(mx)}.",
                "bmagenta")
            if p.location == "nardah":
                _nardah_blessing(p)
                say("The fountain's blessing washes over you \u2014 wounds, "
                    "poison and weariness, all gone.", "bcyan")
            if p.location == "jaldraocht":
                _jaldraocht_altar(p)
            if p.location == "lunar_isle":
                _astral_altar(p)
        else:
            say("You need a prayer altar (e.g. Lumbridge Church) to recharge.")
        return
    if arg in ("curses", "ancient curses", "normal", "regular"):
        return _swap_prayer_book(p, "curses" if "curses" in arg else "normal")
    if arg in ("off", "none", "clear"):
        p.active_prayers = []
        say("You close your mind and deactivate all prayers.", "grey")
        return
    # players say 'ranged'; the old gods say 'missiles'
    arg = arg.replace("protect from ranged", "protect from missiles") \
             .replace("protect from range", "protect from missiles") \
             .replace("deflect ranged", "deflect missiles")
    if not arg:
        banner("Prayer", color="bmagenta", line_color="magenta")
        print("  " + paint(f"Prayer level {p.lvl('prayer')}", "bmagenta")
              + paint(f"   Points: {int(p.prayer_points)}/{mx}", "white"))
        if p.active_prayers:
            print("  " + paint("Active: " + ", ".join(p.active_prayers),
                               "bmagenta", "bold"))
        say()
        any_avail = False
        for name, (lvl, drain, boost, prot) in PRAYERS.items():
            if p.lvl("prayer") >= lvl and _in_book(p, name):
                any_avail = True
                mark = "x" if name in p.active_prayers else " "
                desc = _prayer_words(name)
                print(f"  [{mark}] {name:20} (lvl {lvl:2})  {desc}")
        if not any_avail:
            say("  You haven't unlocked any prayers yet (bury bones to train).",
                "grey")
        say("\n  'pray <name>' to toggle · 'pray off' · 'pray recharge' at an altar.",
            "grey")
        return
    if arg not in PRAYERS:
        say(f"There's no prayer called '{arg}'. Type 'pray' to list them.")
        return
    lvl, drain, boost, prot = PRAYERS[arg]
    if p.lvl("prayer") < lvl:
        say(f"You need prayer level {lvl} to use {arg}.")
        return
    if not _in_book(p, arg):
        say(f"{arg.title()} is in your other prayer book. ("
            + ("'pray normal'" if _prayer_book(p) == "curses" else "'pray curses'")
            + " at the altar of Senntisten or your chapel altar)", "byellow")
        return
    if arg in p.active_prayers:
        p.active_prayers.remove(arg)
        say(f"You deactivate {arg}.", "grey")
        return
    if p.prayer_points <= 0:
        say("You have no prayer points left. Recharge at an altar.", "bmagenta")
        return
    out = [n for n in p.active_prayers if _prayers_clash(n, arg)]
    p.active_prayers = [n for n in p.active_prayers if n not in out] + [arg]
    say(f"You activate {arg}." + (f" ({', '.join(out)} off)" if out else ""),
        "bmagenta", "bold")


def cmd_pickpocket(p, arg):
    if not getattr(p, "members", False):
        say("Thieving is a members skill. Type 'membership' to unlock it.",
            "bmagenta")
        return
    targets = ROOMS[p.location].get("pickpocket", [])
    if not targets:
        say("There's no one here worth pickpocketing.")
        return
    target = arg.strip().lower() or targets[0]
    if target not in targets:
        say(f"You can't pickpocket a {target} here. Targets: {', '.join(targets)}")
        return
    lvl, xp, maxc, dmg = PICKPOCKET[target]
    if p.lvl("thieving") < lvl:
        say(f"You need thieving level {lvl} to pickpocket the {target}.")
        return
    chance = clamp(0.5 + (p.lvl("thieving") - lvl) * 0.02, 0.4, 0.95) \
        * (1.1 if _cape(p, "thieving") else 1)
    if random.random() < chance:
        coins = random.randint(1, maxc)
        p.add("coins", coins)
        say(f"You slip a hand into the {target}'s pocket and lift {coins} coins.",
            "bgreen")
        p.gain_xp("thieving", xp)
        return True
    else:
        p.hp = max(0, p.hp - dmg)
        say(f"The {target} catches you! You're stunned for {dmg} damage. "
            f"(HP: {max(p.hp,0)}/{p.max_hp})", "bred")
        if p.hp <= 0:
            _handle_death(p)
        return False


def cmd_agility(p, arg):
    if not getattr(p, "members", False):
        say("Agility is a members skill. Type 'membership' to unlock it.",
            "bmagenta")
        return
    course = ROOMS[p.location].get("agility_course")
    if not course:
        say("You need an agility course (the one at Barbarian Village).")
        return
    lvl, xp, dmg, *more = AGILITY_COURSE if course is True else course
    laps = more[0] if more else 1           # obstacles in a lap
    if p.lvl("agility") < lvl:
        say(f"You need agility level {lvl} for this course.", "byellow")
        return
    at = getattr(p, "lap", None) or (p.location, 0)
    n = at[1] + 1 if at[0] == p.location else 1
    p.lap = (p.location, n % laps)
    where = f"obstacle {n} of {laps}" if laps > 1 else "the course"
    if laps > 1:
        _STEP_NOTE[0] = "lap done" if n == laps else f"{n}/{laps}"
    if random.random() < clamp(0.6 + p.lvl("agility") * 0.01, 0.6, 0.97):
        say(f"You clear {where}" + (" and finish a clean lap!" if n == laps else "."),
            "bgreen")
        p.gain_xp("agility", xp)
        return True
    p.hp = max(0, p.hp - dmg)
    say(f"You slip on {where} and take {dmg} damage, but pick yourself up. "
        f"(HP: {max(p.hp,0)}/{p.max_hp})", "bred")
    p.gain_xp("agility", xp / 2)
    if p.hp <= 0:
        _handle_death(p)
    return True          # a lap, even if a poor one


# ===========================================================================
#  TRAVEL & RUN ENERGY
# ===========================================================================
TRAVEL_HUBS = {
    "lumbridge": "lumbridge_castle", "varrock": "varrock_square",
    "falador": "falador_square", "al kharid": "al_kharid_square",
    "alkharid": "al_kharid_square", "draynor": "draynor_village",
    "edgeville": "edgeville", "barbarian village": "barbarian_village",
    "barbarian": "barbarian_village", "port sarim": "port_sarim",
    "portsarim": "port_sarim", "rimmington": "rimmington",
    "karamja": "karamja_port",
}
TRAVEL_NAMES = ["Lumbridge", "Varrock", "Falador", "Al Kharid", "Draynor",
                "Edgeville", "Barbarian Village", "Port Sarim", "Rimmington",
                "Karamja"]

def _teleport_for(dest_room):
    for name, s in SPELLS.items():
        if s.get("type") == "tele" and s.get("dest") == dest_room:
            return name
    return None


def _regen_energy(p):
    p.actions = getattr(p, "actions", 0) + 1     # the world's clock ticks
    _bank_work(p)
    if getattr(p, "run_energy", 100) < 100:
        p.run_energy = min(100, p.run_energy + _energy_regen(p))
    # special energy and hitpoints recover slowly, out of combat only
    # (but nothing recovers under the desert sun)
    in_desert = ROOMS.get(p.location, {}).get("desert")
    if getattr(p, "combat", None) is None:
        if getattr(p, "spec_energy", 100) < 100:
            p.spec_energy = min(100, p.spec_energy + 10)
        if 0 < p.hp < p.max_hp and not in_desert:
            p.hp += 1
    if in_desert:                                   # the sun is a monster too
        p.heat = getattr(p, "heat", 0) + 1
        if p.heat >= 8:
            p.heat = 0
            if p.has("waterskin"):
                p.take("waterskin")
                say("You take a pull from a waterskin against the heat. "
                    f"({p.count('waterskin')} left)", "bcyan")
            else:
                dmg = min(random.randint(2, 4), max(0, p.hp - 1))
                if dmg > 0:
                    p.hp -= dmg
                    print("  " + paint(f"The desert sun sears you for {dmg}! "
                                       "(carry waterskins — Shantay sells "
                                       "them)", "orange"))
    f = getattr(p, "fire", None)         # campfires burn down over time
    if f:
        f["left"] -= 1
        if f["left"] <= 0:
            p.fire = None
            if p.location == f["room"]:
                say("Your fire burns down to embers.", "grey")


def cmd_travel(p, arg):
    dest = arg.strip().lower()
    if not dest:
        say("Travel to which city? " + ", ".join(TRAVEL_NAMES), "bcyan")
        say(f"Run energy: {int(getattr(p,'run_energy',100))}/100. Each room "
            f"you run costs {_step_energy(p):.1f}; without energy you walk. A "
            "teleport is instant.", "grey")
        return
    room = TRAVEL_HUBS.get(dest)
    if not room:
        close = difflib.get_close_matches(dest, list(TRAVEL_HUBS), 1, 0.6)
        hint = f" Did you mean '{close[0]}'?" if close else ""
        say(f"You don't know the way to '{arg}'.{hint} Cities: "
            + ", ".join(TRAVEL_NAMES))
        return
    if ROOMS[room].get("members") and not getattr(p, "members", False):
        say(f"{ROOMS[room]['name']} is in members' lands — you can't travel "
            "there yet. Type 'membership' to unlock it.", "bmagenta")
        return
    ql = ROOMS[room].get("qlock")
    if ql and _q(p, ql[0]) not in ql[1]:
        say(ql[2], "byellow")
        return
    if p.location == room:
        say(f"You're already in {ROOMS[room]['name']}.")
        return
    if _free_travel(p):
        say(f"The jewellery box takes you to {ROOMS[room]['name']}.", "bgreen")
        _arrive(p, room)
        return
    tp = _teleport_for(room)        # a teleport you can pay for saves the walk
    if tp and p.lvl("magic") >= SPELLS[tp]["lvl"] \
            and _consume_runes(p, SPELLS[tp]["runes"]):
        _leave_runs(p)
        p.gain_xp("magic", SPELLS[tp]["xp"])
        say(f"You cast {tp} and vanish in a flash of light!", "bblue")
        _arrive(p, room)
        return
    _start_journey(p, hub=room)


def cmd_rest(p, _a):
    in_bed = _house_perk(p, "oak bed")
    if p.location not in set(TRAVEL_HUBS.values()) and not in_bed:
        say("You can only rest in a major city — or your own bed at home.",
            "grey")
        return
    if getattr(p, "run_energy", 100) >= 100 and p.hp >= p.max_hp and \
            getattr(p, "spec_energy", 100) >= 100 and \
            (not in_bed or p.prayer_points >= p.prayer_max()):
        say("You're already fully rested.", "grey")
        return
    p.spec_energy = 100
    p.hp = p.max_hp
    if in_bed:
        p.run_energy = 100
        p.prayer_points = p.prayer_max()
        say("You sleep soundly in your own bed — everything restored, even "
            "your prayers.", "bgreen")
    else:
        say("You rest a while in the city — hitpoints and special energy "
            "restored. Your breath comes back more slowly.", "bgreen")
        if getattr(p, "run_energy", 100) < 100:
            _steady_run(p, {"rest": True})


def cmd_look(p, _a):
    r = ROOMS[p.location]
    banner(r["name"], color="bcyan", line_color="teal")
    say(r["desc"], "white")
    services = []
    for flag, label in [("bank", "bank"), ("range", "cooking range"),
                        ("furnace", "furnace"), ("anvil", "anvil"),
                        ("ge", "Grand Exchange"), ("spinning_wheel", "spinning wheel"),
                        ("tanner", "tanner")]:
        if r.get(flag):
            services.append(paint(label, "bmagenta"))
    if r.get("shop"):
        services.append(paint("shop", "bmagenta"))
    if r.get("trees"):
        services.append(paint("trees: " + ", ".join(r["trees"]), "bgreen"))
    if r.get("rocks"):
        services.append(paint("rocks: " + ", ".join(r["rocks"]), "brown"))
    if r.get("fish_tools"):
        services.append(paint("fishing spot", "bblue"))
    if r.get("stalls"):
        services.append(paint("stalls to 'steal' from: "
                              + ", ".join(r["stalls"]), "purple"))
    if r.get("pick"):
        services.append(paint("'pick': " + ", ".join(r["pick"]), "lime"))
    if p.location == "your_house":
        built = getattr(p, "house", [])
        services.append(paint("furniture: " + (", ".join(built) if built
                              else "none yet — 'build'"), "brown"))
    if r.get("gwd"):
        kc = getattr(p, "gwd_kc", {})
        kcs = ", ".join(f"{g} {n}" for g, n in sorted(kc.items()) if n)
        services.append(paint("kill count: " + (kcs or "none — slay "
                              "followers (10 opens a god's door)"),
                              "bmagenta"))
    for ptype in r.get("patches", []):
        crop = getattr(p, "farm", {}).get(f"{p.location}:{ptype}")
        if crop:
            ready, left = _patch_state(p, crop)
            services.append(paint(
                f"{ptype} patch: {crop['seed'].replace(' seed', '')}"
                + (" — READY ('harvest')" if ready
                   else f" (~{left} actions; 'farm {ptype}' waters it)"), "green"))
        else:
            services.append(paint(f"{ptype} patch: empty — 'farm <seed>'",
                                  "green"))
    mons = _room_monsters(p)
    if mons:
        services.append(paint("monsters: " + ", ".join(mons), "bred"))
    if r.get("npc"):
        services.append(paint("someone to 'talk' to", "byellow"))
    if services:
        print(paint("\n  Here: ", "grey") + "; ".join(services))
    print(paint("  Exits: ", "grey")
          + paint(", ".join(r["exits"].keys()), "bcyan"))
    _show_automap(p)


def cmd_go(p, arg):
    r = ROOMS[p.location]
    d = arg.strip().lower()
    if d not in r["exits"]:
        d = DIRECTIONS.get(d, d)            # 'go n' means 'go north'
    if d not in r["exits"]:
        # a compass direction that simply isn't an exit stays a refusal;
        # anything else may be a place: 'go bank', 'go cow field'
        if d not in DIRECTIONS.values() and cmd_goto(p, d, quiet_fail=True):
            return
        say("You can't go that way.")
        return
    dest = r["exits"][d]
    if ROOMS[dest].get("members") and not getattr(p, "members", False):
        say("A magical barrier blocks the way — that area is members-only.",
            "bmagenta")
        say("(Type 'membership' to unlock members content in this tribute game.)",
            "grey")
        return
    ql = ROOMS[dest].get("qlock")   # some places are locked behind a quest
    if ql and _q(p, ql[0]) not in ql[1]:
        say(ql[2], "byellow")
        return
    sl = ROOMS[dest].get("stat_lock")   # guild doors weigh your levels
    if sl:
        skills, need, msg = sl
        have = sum(p.lvl(s) for s in skills)
        if have < need:
            say(msg, "byellow")
            say(f"  ({' + '.join(skills)} = {have}, needs {need}.)", "grey")
            return
    gl = ROOMS[dest].get("gear_lock")   # some doors demand a disguise
    if gl:
        worn = set(filter(None, p.equipment.values()))
        # each entry may offer alternatives: "fire cape|infernal cape"
        if any(not any(alt in worn for alt in i.split("|")) for i in gl[0]):
            say(gl[1], "byellow")
            say("  (You must be wearing: "
                + ", ".join(i.replace("|", " or ") for i in gl[0]) + ".)",
                "grey")
            return
    kcl = ROOMS[dest].get("kc_lock")    # god doors drink kill count
    if kcl:
        god, need = kcl
        have = getattr(p, "gwd_kc", {}).get(god, 0)
        if have < need:
            say(f"The great door of {god.title()} is sealed. Slay {god}'s "
                f"followers in this dungeon to earn entry "
                f"({have}/{need} kill count).", "byellow")
            return
        p.gwd_kc[god] = have - need
        say(f"The door drinks your kill count (-{need}) and grinds open...",
            "bmagenta")
    key = ROOMS[dest].get("key")        # some doors need (and consume) a key
    if key and p.location != dest:
        if not p.has(key):
            say(f"The way is locked. You need a {key} to enter.", "byellow")
            return
        p.take(key)
        say(f"You unlock the door with the {key}.", "bgreen")
    fee = ROOMS[dest].get("fee")        # some doors charge admission
    if fee:
        cost, msg = fee
        if not p.has("coins", cost):
            say(msg, "byellow")
            say(f"  (Entry costs {cost} coins — you can't pay.)", "grey")
            return
        p.take("coins", cost)
        say(f"You pay the {cost} coin entry fee.", "grey")
    if p.location == "fight_caves" and getattr(p, "cave_wave", 0):
        p.cave_wave = 0             # walking out abandons the run
        say("You leave the Fight Caves — your run is abandoned.", "byellow")
    if ROOMS[p.location].get("inferno") and getattr(p, "inferno_wave", 0):
        p.inferno_wave = 0
        say("You leave the Inferno — your run is abandoned.", "byellow")
    if p.location == "plunder_pyramid" and getattr(p, "plunder_tier", 0):
        p.plunder_tier = 0          # daylight resets the pyramid's depths
    if ROOMS[p.location].get("toll") and dest == "al_kharid_square":
        if _q(p, "prince_ali") == "complete":       # Prince Ali Rescue reward
            say("The gate guards recognise the prince's rescuer and wave you "
                "through for free.", "bgreen")
        else:
            toll = ROOMS[p.location]["toll"]
            if not p.has("coins", toll):
                say(f"The gate guard demands {toll} coins. You can't afford it.")
                return
            p.take("coins", toll)
            say(f"You pay the {toll} coin toll.")
    p.location = dest
    getattr(p, "seen", set()).add(dest)
    cmd_look(p, "")
    _ambient(p)
    _maybe_ambush(p)


# --- goto: auto-walk anywhere you've already discovered --------------------
def _bfs_path(p, is_target):
    """Shortest walk from here to a target, through discovered rooms only.
    Returns a list of exit directions, or None. You can only auto-walk
    roads you've walked before — exploring stays a hands-on affair."""
    seen = (getattr(p, "seen", None) or set()) | {p.location}
    if is_target(p.location):
        return []
    came = {p.location: None}           # room -> (previous room, direction)
    queue = [p.location]
    i = 0
    while i < len(queue):
        cur = queue[i]
        i += 1
        for d, nxt in ROOMS[cur]["exits"].items():
            if nxt in came or nxt not in seen:
                continue
            came[nxt] = (cur, d)
            if is_target(nxt):
                path = []
                node = nxt
                while came[node]:
                    node, step = came[node]
                    path.append(step)
                return path[::-1]
            queue.append(nxt)
    return None


def _walk_path(p, path):
    """Follow a list of exit directions, stopping honestly at trouble."""
    _start_journey(p, path=path)
    return True


# 'goto <service>' finds the nearest discovered room offering it
_GOTO_SERVICES = {"bank": "bank", "ge": "ge", "grand exchange": "ge",
                  "anvil": "anvil", "furnace": "furnace", "range": "range",
                  "kitchen": "range", "altar": "prayer_altar", "shop": "shop",
                  "spinning wheel": "spinning_wheel", "tanner": "tanner"}


def cmd_goto(p, arg, quiet_fail=False):
    """Auto-walk to any place you've discovered: 'goto draynor village',
    'goto bank'. Stops at locked doors and ambushes, like honest feet."""
    want = arg.strip().lower().replace("_", " ")
    if getattr(p, "combat", None) is not None:
        say("Not while something is trying to kill you!", "bred")
        return True
    if not want:
        say("Go where? 'goto <place>' walks you anywhere you've explored — "
            "try 'goto bank' or 'goto cow field'.", "grey")
        return True
    svc = _GOTO_SERVICES.get(want)
    if svc:
        path = _bfs_path(p, lambda room: ROOMS[room].get(svc))
        if path is None:
            say(f"You don't know anywhere around here with a {want}. "
                "Explore, or 'travel' to a city.", "grey")
        elif not path:
            say(f"There's a {want} right here.", "grey")
        else:
            _walk_path(p, path)
        return True
    seen = (getattr(p, "seen", None) or set()) | {p.location}

    def label(k):
        return ROOMS[k]["name"].lower()
    hits = [k for k in seen if k.replace("_", " ") == want or label(k) == want]
    if not hits:
        hits = [k for k in seen
                if want in k.replace("_", " ") or want in label(k)]
    if not hits:
        # a city you've never walked to? take the road — that's what feet
        # would do ('goto varrock' on a fresh character just travels)
        hub = want if want in TRAVEL_HUBS else \
            next((c for c in TRAVEL_HUBS if want in c), None)
        if hub:
            say(f"You don't know the streets yet — you take the road to "
                f"{hub.title()} instead.", "grey")
            cmd_travel(p, hub)
            return True
        anywhere = [k for k in ROOMS if want in k.replace("_", " ")
                    or want in label(k)]
        if quiet_fail and not anywhere:
            return False                    # let 'go' print its own refusal
        if anywhere:
            say(f"You haven't found the way to {ROOMS[anywhere[0]]['name']} "
                "yet — explore, or 'travel' to a city and walk from there.",
                "grey")
        else:
            close = difflib.get_close_matches(
                want, [label(k) for k in seen], 1, 0.6)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            say(f"You don't know a place called '{arg.strip()}'.{hint}",
                "grey")
        return True
    targets = set(hits)
    if targets == {p.location}:
        say("You're already there.", "grey")
        return True
    targets.discard(p.location)
    path = _bfs_path(p, lambda room: room in targets)
    if path is None:                        # discovered, but across the sea
        hub = next((c for c, r in TRAVEL_HUBS.items() if r in targets), None)
        if hub:
            say("No walking route that you know — you take the road.",
                "grey")
            cmd_travel(p, hub)
        else:
            say("No walking route that you know — 'travel' to a nearby "
                "city and walk from there.", "grey")
        return True
    _walk_path(p, path)
    return True


# skill -> theme colour for the stats screen
SKILL_COLOR = {
    "attack": "bred", "strength": "bred", "defence": "bred",
    "hitpoints": "bred", "ranged": "bgreen", "prayer": "bwhite",
    "magic": "bblue", "cooking": "orange", "woodcutting": "bgreen",
    "fishing": "bcyan", "firemaking": "orange", "crafting": "brown",
    "smithing": "grey", "mining": "brown", "runecrafting": "bmagenta",
    "thieving": "purple", "agility": "lime", "slayer": "teal",
    "herblore": "lime", "fletching": "bcyan", "farming": "green",
    "construction": "brown", "hunter": "orange",
}


def _resolve_skill(name):
    """Match a (possibly abbreviated) skill name; return the skill or None."""
    name = (name or "").strip().lower()
    if name in SKILLS:
        return name
    matches = [s for s in SKILLS if s.startswith(name)]
    return matches[0] if len(matches) == 1 else None


def _show_skill_detail(p, skill):
    xp = p.skills[skill]
    lvl, into, span, to_next = xp_progress(xp)
    color = SKILL_COLOR.get(skill, "white")
    banner(f"{skill.title()} — level {p.lvl(skill)}", color=color)
    print("  " + paint(f"Total XP: {xp:,}", "white")
          + (paint("   (members skill)", "bmagenta")
             if skill in MEMBERS_SKILLS else ""))
    if lvl >= 99:
        say("  Mastered — level 99!", "gold", "bold")
    else:
        print("  " + paint(f"L{lvl} ", "grey")
              + bar_meter(into, span, 24, fill_color=color)
              + paint(f" L{lvl + 1}", "grey"))
        say(f"  {to_next:,} xp to level {lvl + 1}.", "bcyan")
    boost = getattr(p, "stat_boost", {}).get(skill, 0)
    drain = getattr(p, "stat_drain", {}).get(skill, 0)
    if boost:
        say(f"  Temporarily boosted +{boost}.", "lime")
    if drain:
        say(f"  Temporarily drained -{drain}.", "bblue")


def cmd_stats(p, arg=""):
    skill = _resolve_skill(arg)
    if (arg or "").strip():
        if skill:
            return _show_skill_detail(p, skill)
        return say("No such skill. Type 'stats' for the overview, or "
                   "'stats <skill>' for detail.", "grey")
    banner(f"{p.name} — Combat level {p.combat_level()}", color="gold")
    print("  " + paint("Hitpoints ", "white")
          + bar_meter(p.hp, p.max_hp, 22)
          + paint(f"   Coins: {p.coins:,}", "gold"))
    style_str = paint(p.style, STYLE_COLOR.get(p.style, "white"), "bold")
    if p.style == "magic":
        style_str += paint(f" ({p.autocast})", "grey")
    print("  " + paint("Style: ", "white") + style_str
          + paint("    Run energy ", "white")
          + bar_meter(int(getattr(p, "run_energy", 100)), 100, 16, fill_color="lime")
          + (paint("   [member]", "bmagenta") if p.members else ""))
    say()
    total = 0
    total_xp = 0
    cols = []
    for s in SKILLS:
        total += p.lvl(s)
        total_xp += p.skills[s]
        label = paint(f"{s:12}", SKILL_COLOR.get(s, "white"))
        cols.append(f"{label}{paint(f'{p.lvl(s):2}', 'bwhite', 'bold')}")
    for i in range(0, len(cols), 3):
        print("  " + "   ".join(cols[i:i + 3]))
    print("\n  " + paint(f"Total level: {total}", "gold", "bold")
          + paint(f"    Total XP: {total_xp:,}", "white"))
    print("  " + paint("Tip: 'stats <skill>' shows xp and progress to the "
                       "next level.", "grey"))


def cmd_inventory(p, arg):
    banner("Inventory", color="bgreen")
    if not p.inventory:
        say("Empty.")
        return
    want = arg.strip().lower()          # 'inventory bar' lists matching items
    items = sorted((i, q) for i, q in p.inventory.items()
                   if all(w in i for w in want.split()))
    if want and not items:
        say(f"Nothing you carry matches '{want}'.", "grey")
        return
    if want:
        total = sum(ITEMS.get(i, {}).get("value", 0) * q for i, q in items)
        print(paint(f"  {len(items)} item type(s) matching '{want}'  ·  "
                    f"{total:,} gp in total", "grey"))
    else:
        print(paint(f"  {len(items)} item type(s)  ·  {p.coins:,} coins",
                    "grey"))
    for item, q in items:
        qty = f" x{q}" if q > 1 else ""
        worth = ITEMS.get(item, {}).get("value", 0) * q
        print("  " + paint(item, item_rarity_color(item))
              + paint(qty, "grey")
              + paint(f"   ({worth:,} gp)" if worth >= 50 else "", "grey"))


def cmd_equipment(p, _a):
    banner("Worn Equipment")
    for slot in EQUIP_SLOTS:
        say(f"  {slot:7}: {p.equipment[slot] or '(empty)'}")
    eb = p.equip_bonus
    say("")
    print("  " + paint("Attack ", "white")
          + paint(f"stab {eb('astab'):+d}  slash {eb('aslash'):+d}  "
                  f"crush {eb('acrush'):+d}  magic {eb('amagic'):+d}  "
                  f"ranged {eb('arange'):+d}", "bcyan"))
    print("  " + paint("Defence", "white")
          + paint(f" stab {eb('dstab'):+d}  slash {eb('dslash'):+d}  "
                  f"crush {eb('dcrush'):+d}  magic {eb('dmagic'):+d}  "
                  f"ranged {eb('drange'):+d}", "byellow"))
    print("  " + paint("Other  ", "white")
          + paint(f" melee-str {eb('str'):+d}  ranged-str {eb('rstr'):+d}  "
                  f"magic-dmg {eb('mdmg'):+d}%  prayer {eb('prayer'):+d}", "grey"))
    print("  " + paint(f"Melee stance: {getattr(p, 'attack_type', 'slash')}  "
                       f"(change with 'style stab|slash|crush')", "grey"))


def cmd_equip(p, arg):
    item = arg.strip().lower()
    if not item:
        say("Equip what?")
        return
    if item not in p.inventory:         # 'equip scim' finds rune scimitar
        wearable = [i for i in p.inventory if ITEMS.get(i, {}).get("equip")]
        found = _resolve_named(item, wearable)
        if found is _ASKED:
            return
        if found:
            item = found
    p.equip_item(item)


def cmd_unequip(p, arg):
    slot = arg.strip().lower()
    if slot not in EQUIP_SLOTS:
        # accept the worn item's name too: 'unequip scimitar'
        worn = {v: k for k, v in p.equipment.items() if v}
        found = _resolve_named(slot, worn)
        if found is _ASKED:
            return
        if found:
            slot = worn[found]
        else:
            say(f"Slots: {', '.join(EQUIP_SLOTS)} — or name the worn item.")
            return
    p.unequip(slot)


def cmd_style(p, arg):
    s = arg.strip().lower()
    if s in ("stab", "slash", "crush"):       # melee attack stance
        p.attack_type = s
        p.style = "melee"
        wpn = p.equipment.get("weapon")
        bonus = ITEMS.get(wpn, {}).get("equip", {}).get(AKEY[s], 0) if wpn else 0
        note = "" if bonus > 0 else paint("  (your weapon isn't suited to that — "
                                          "accuracy will suffer)", "grey")
        say(f"You switch to a {s}bing stance." if s == "stab"
            else f"You switch to a {s}ing stance.", "bcyan")
        if note:
            print(note)
        return
    if s in ("melee", "ranged", "magic"):
        p.style = s
        extra = ""
        if s == "melee":
            extra = f" (attack type: {getattr(p, 'attack_type', 'slash')})"
        say(f"Combat style set to {s}.{extra}")
        if s == "magic":
            # auto-pick the strongest spell you can cast, unless the player
            # has deliberately chosen something beyond the starter spell
            book = getattr(p, "spellbook", "standard")
            castable = [n for n, d in SPELLS.items() if d["type"] == "combat"
                        and d.get("book", "standard") == book
                        and p.lvl("magic") >= d["lvl"]]
            cur = SPELLS.get(p.autocast)
            if castable and (not cur or p.autocast == "wind strike"):
                p.autocast = max(castable, key=lambda n: SPELLS[n]["max"])
                say(f"  (Autocasting {p.autocast} — 'autocast <spell>' to "
                    "change.)", "grey")
        return
    say(f"Current style: {p.style} "
        f"(melee type: {getattr(p, 'attack_type', 'slash')}).", "bcyan")
    say("Choose a style: melee, ranged, magic — or a melee stance: "
        "stab, slash, crush.", "grey")


def cmd_autocast(p, arg):
    spell = arg.strip().lower()
    book = getattr(p, "spellbook", "standard")
    if spell not in SPELLS or SPELLS[spell]["type"] != "combat":
        combat_spells = [s for s in SPELLS if SPELLS[s]["type"] == "combat"
                         and SPELLS[s].get("book", "standard") == book]
        say(f"Combat spells ({book} book): " + ", ".join(combat_spells))
        return
    if SPELLS[spell].get("book", "standard") != book:
        say(f"{spell.title()} belongs to the "
            f"{SPELLS[spell].get('book', 'standard')} spellbook — swap "
            "books at its altar.", "byellow")
        return
    if p.lvl("magic") < SPELLS[spell]["lvl"]:
        can = [s for s in SPELLS if SPELLS[s]["type"] == "combat"
               and SPELLS[s].get("book", "standard") == book
               and p.lvl("magic") >= SPELLS[s]["lvl"]]
        say(f"You need magic level {SPELLS[spell]['lvl']} to cast {spell}."
            + (f" You can cast: {', '.join(can)}." if can else ""), "byellow")
        return
    p.autocast = spell
    p.style = "magic"
    say(f"You will autocast {spell}. Style set to magic.")


# --- gathering ------------------------------------------------------------
def cmd_chop(p, arg):
    a = arg.strip().lower()
    if a and _gem_uncut(a):             # 'cut sapphire' = gem cutting
        return cmd_cutgem(p, a)
    r = ROOMS[p.location]
    trees = r.get("trees", [])
    if not trees:
        say("No trees here.")
        return
    tree = arg.strip().lower()
    if not tree:            # bare 'chop': best tree you can actually cut here
        can = [t for t in trees if p.lvl("woodcutting") >= TREES[t][1]]
        tree = max(can, key=lambda t: TREES[t][1]) if can else trees[0]
    if tree not in trees:
        say(f"No {tree} tree here. Available: {', '.join(trees)}")
        return
    if not p.find_tool("axe"):
        say("You need an axe.")
        return
    product, req, xp = TREES[tree]
    if p.lvl("woodcutting") < req:
        say(f"You need woodcutting level {req} to chop {tree}.")
        can = [t for t in trees if p.lvl("woodcutting") >= TREES[t][1]]
        if can:
            say("  (Here you can chop: " + ", ".join(can) + ".)", "grey")
        return
    say(f"You swing your axe at the {tree}...")
    eff = p.lvl("woodcutting")
    if _best_tool(p, "axe") == "dragon axe":
        eff += 3                        # the dragon axe bites deeper
    if random.random() < gather_chance(eff, req):
        p.add(product)
        say(f"You get some {product}.")
        p.gain_xp("woodcutting", xp)
        if random.random() < 1 / 32:
            _birds_nest(p)
        return True
    say("You fail to get any logs this time.")
    return False


def cmd_mine(p, arg):
    r = ROOMS[p.location]
    rocks = r.get("rocks", [])
    if not rocks:
        say("No rocks here.")
        return
    rock = arg.strip().lower()
    if not rock:            # bare 'mine': best rock you can actually mine here
        can = [x for x in rocks if p.lvl("mining") >= ROCKS[x][1]]
        rock = max(can, key=lambda x: ROCKS[x][1]) if can else rocks[0]
    if rock not in rocks:
        say(f"No {rock} here. Available: {', '.join(rocks)}")
        return
    if rock != "rune essence" and not p.find_tool("pickaxe"):
        say("You need a pickaxe.")
        return
    product, req, xp = ROCKS[rock]
    if p.lvl("mining") < req:
        say(f"You need mining level {req} to mine {rock}.")
        can = [r2 for r2 in rocks if p.lvl("mining") >= ROCKS[r2][1]]
        if can:
            say("  (Here you can mine: " + ", ".join(can) + ".)", "grey")
        return
    say(f"You swing your pickaxe at the {rock} rock...")
    eff = p.lvl("mining")
    if _best_tool(p, "pickaxe") == "dragon pickaxe":
        eff += 3                        # the dragon pickaxe bites deeper
    if random.random() < gather_chance(eff, req) * ROCK_CHANCE.get(rock, 1):
        if rock == "gem rock":              # Shilo's mine: every strike a gem
            product = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
        n = p.lvl("mining") // 10 + 1 if rock == "rune essence" else 1
        p.add(product, n)
        say(f"You manage to mine {f'{n} ' if n > 1 else 'some '}{product}.")
        p.gain_xp("mining", xp)
        if rock != "rune essence" and random.random() < 0.025:
            gem = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
            p.add(gem)
            say(f"Your pickaxe strikes something hard — an {gem}!", "bcyan")
        return True
    say("You only chip the rock.")
    return False


# --- processing -----------------------------------------------------------
def _has_fire(p):
    f = getattr(p, "fire", None)
    return bool(f and f["room"] == p.location and f["left"] > 0)


def _house_perk(p, furniture):
    """True when standing in your house with that furniture built."""
    return p.location == "your_house" and furniture in getattr(p, "house", [])


def cmd_cook(p, arg):
    r = ROOMS[p.location]
    if not (r.get("range") or r.get("fire") or _has_fire(p)
            or _house_perk(p, "kitchen range")):
        say("You need a cooking range or a fire ('light logs' with a "
            "tinderbox — or 'goto range' finds a kitchen).")
        return
    raw = arg.strip().lower()
    cookable = [i for i in p.inventory if i in RAW_TO_COOKED]
    if not raw:
        if not cookable:
            say("You have nothing to cook.")
            return
        raw = cookable[0]
    if raw not in RAW_TO_COOKED:
        say(f"You can't cook {raw}.")
        return
    if not p.has(raw):
        say(f"You have no {raw}.")
        return
    cooked, burnt, req = RAW_TO_COOKED[raw]
    p.take(raw)
    if p.lvl("cooking") < req:
        say(f"You need cooking level {req} for that.")
        p.add(raw)
        return
    burn_chance = clamp(0.55 - (p.lvl("cooking") - req) * 0.03, 0.02, 0.55)
    if p.equipment.get("gloves") == "cooking gauntlets":
        burn_chance = max(0.02, burn_chance - 0.15)   # steady, heatproof hands
    if _cape(p, "cooking") or random.random() > burn_chance:
        p.add(cooked)
        say(f"You cook the {raw} into {cooked}.")
        p.gain_xp("cooking", COOK_XP[raw])
        return True
    p.add(burnt)
    say(f"Oops! You burn the {raw}.")
    return False


def cmd_light(p, arg):
    if not p.find_tool("tinderbox"):
        say("You need a tinderbox.")
        return
    logs = arg.strip().lower() or "logs"
    if logs not in ITEMS or "log_fm_xp" not in ITEMS[logs]:
        say("You can't light that.")
        return
    if not p.has(logs):
        say(f"You have no {logs}.")
        return
    if p.lvl("firemaking") < FIRE_LEVELS.get(logs, 1):
        say(f"You need firemaking level {FIRE_LEVELS[logs]} to light {logs}.", "byellow")
        return
    p.take(logs)
    p.fire = {"room": p.location, "left": 25}
    say(f"You light the {logs}. A fire crackles to life — you can 'cook' "
        "over it here while it burns.")
    p.gain_xp("firemaking", ITEMS[logs]["log_fm_xp"]
              * (1.25 if _house_perk(p, "fire pit") else 1))
    return True


def cmd_bury(p, arg):
    bone = arg.strip().lower() or "bones"
    if bone not in ITEMS or "bury" not in ITEMS[bone]:
        # bury any bones
        bone = "big bones" if p.has("big bones") else "bones"
    if not p.has(bone):
        say("You have no bones to bury.")
        return
    p.take(bone)
    skill, xp = ITEMS[bone]["bury"]
    say(f"You dig a hole and bury the {bone}.")
    if ROOMS[p.location].get("chaos_altar"):
        xp = int(xp * 1.5)
        say("The chaos altar drinks the offering greedily. (+50% xp)",
            "purple")
    p.gain_xp(skill, xp)
    return True


def _smelt_needs(p, bar):
    """The ores for a bar: half the coal with the smithing cape's perk."""
    return {o: (q + 1) // 2 if o == "coal" and _cape(p, "smithing") else q
            for o, q in SMELT[bar][0].items()}


def cmd_smelt(p, arg):
    r = _room_view(p)
    if not r.get("furnace"):
        say("You need a furnace. ('goto furnace' knows the way.)")
        return
    bar = arg.strip().lower()
    if not bar.endswith("bar"):
        bar = bar + " bar" if bar else ""
    if bar not in SMELT:
        say("Smeltable bars: " + ", ".join(SMELT))
        return
    ores, req, xp = _smelt_needs(p, bar), *SMELT[bar][1:]
    if p.lvl("smithing") < req:
        say(f"You need smithing level {req} to smelt {bar}.")
        return
    for ore, q in ores.items():
        if not p.has(ore, q):
            say(f"You need {q}x {ore}.")
            return
    for ore, q in ores.items():
        p.take(ore, q)
    # iron has a 50% chance to fail (a ring of forging never fails)
    if bar == "iron bar" and not _ring(p, "ring of forging") \
            and random.random() < 0.5:
        say("The iron ore is too impure — the bar is ruined.")
        p.gain_xp("smithing", xp // 4)
        return False
    p.add(bar)
    say(f"You smelt a {bar}.")
    if _house_perk(p, "forge") and random.random() < 0.10:
        p.add(bar)
        say("The forge gives you a second one.", "bgreen")
    p.gain_xp("smithing", xp)
    return True


def cmd_smith(p, arg):
    r = ROOMS[p.location]
    if not (r.get("anvil") or _house_perk(p, "workbench")):
        say("You need an anvil. ('goto anvil' knows the way.)")
        return
    if not p.find_tool("hammer"):
        say("You need a hammer.")
        return
    arg = arg.strip().lower()
    if "godsword" in arg:
        return _smith_godsword(p, arg)
    parts = arg.split()
    if len(parts) < 2:
        say("Smith what? e.g. 'smith iron platebody'. Items: "
            + ", ".join(SMITH_BARS))
        return
    metal = parts[0]
    item_type = " ".join(parts[1:])
    if metal not in SMITH_METAL_LVL or item_type not in SMITH_BARS:
        say(f"Metals: {', '.join(SMITH_METAL_LVL)}. Items: {', '.join(SMITH_BARS)}")
        return
    nbars = SMITH_BARS[item_type]
    bar = f"{metal} bar"
    base_lvl = SMITH_METAL_LVL[metal]
    req = _smith_level(metal, item_type)
    if p.lvl("smithing") < req:
        say(f"You need smithing level {req} to smith a {metal} {item_type}.")
        return
    if not p.has(bar, nbars):
        say(f"You need {nbars}x {bar}.")
        return
    result = f"{metal} {item_type}"
    if result not in ITEMS:
        say(f"You don't know how to smith a {result}.")
        return
    p.take(bar, nbars)
    if _house_perk(p, "forge") and random.random() < 0.10:
        p.add(bar)
        say("The forge saves you a bar.", "bgreen")
    p.add(result)
    say(f"You hammer out a {result}.")
    p.gain_xp("smithing", nbars * (12 + base_lvl // 3))
    return True


def cmd_spin(p, arg):
    r = ROOMS[p.location]
    if not r.get("spinning_wheel"):
        say("You need a spinning wheel (Lumbridge Castle, Crafting Guild).")
        return
    want = arg.strip().lower()
    # flax -> bow string (Crafting); wool -> ball of wool
    if (want in ("flax", "bow string", "bowstring")) or (not want and p.has("flax")
                                                         and not p.has("wool")):
        if not p.has("flax"):
            say("You have no flax to spin.")
            return
        p.take("flax")
        p.add("bow string")
        say("You spin the flax into a bow string.", "bcyan")
        p.gain_xp("crafting", 15)
        return True
    if not p.has("wool"):
        say("You have no wool (or flax) to spin.")
        return
    p.take("wool")
    p.add("ball of wool")
    say("You spin the wool into a ball of wool.")
    p.gain_xp("crafting", 2.5)
    return True


# hide -> (leather product, coin fee per hide). Extended by later content.
TAN_HIDES = {"cowhide": ("leather", 1)}


def cmd_tan(p, arg):
    r = ROOMS[p.location]
    if not r.get("tanner"):
        say("You need a tanner (Al Kharid, Crafting Guild).")
        return
    want = arg.strip().lower()
    hide = want if want in TAN_HIDES else next((h for h in TAN_HIDES if p.has(h)), None)
    if not hide or not p.has(hide):
        say("You have no hide to tan. Tannable: " + ", ".join(TAN_HIDES))
        return
    leather, fee = TAN_HIDES[hide]
    if not p.has("coins", fee):
        say(f"The tanner charges {fee} coin(s) per {hide}.")
        return
    p.take(hide)
    p.take("coins", fee)
    p.add(leather)
    say(f"The tanner turns your {hide} into {leather}.")
    return True


# product -> (material, qty, crafting level, xp).  Needs a needle + thread.
CRAFT_RECIPES = {
    "leather body": ("leather", 1, 1, 25),
}


def cmd_craft(p, arg):
    name = arg.strip().lower()
    name = {"body": "leather body", "leather": "leather body"}.get(name, name)
    if "trident" in name:  # magic fang + trident of the seas
        if not (p.has("magic fang") and p.has("trident of the seas")):
            say("The swamp trident takes a magic fang AND a trident of "
                "the seas.")
            return
        if p.lvl("crafting") < 59:
            say("You need crafting level 59 to set the fang.")
            return
        p.take("magic fang")
        p.take("trident of the seas")
        p.add("trident of the swamp")
        p.gain_xp("crafting", 300)
        say("You seat the magic fang in the trident's head — TRIDENT OF "
            "THE SWAMP.", "bgreen", "bold")
        return True
    if name in JEWELLERY:
        return _craft_jewellery(p, name)
    rec = CRAFT_RECIPES.get(name)
    if not rec:
        say("You can craft: " + ", ".join(CRAFT_RECIPES)
            + ". (Also 'spin' wool/flax, 'tan' hides.)")
        say("At a furnace, with a gold bar: " + ", ".join(JEWELLERY)
            + " ('cut' uncut gems with a chisel first).", "grey")
        return
    mat, qty, lvl, xp = rec
    if p.lvl("crafting") < lvl:
        say(f"You need crafting level {lvl} to make {name}.")
        return
    if not p.find_tool("needle"):
        say("You need a needle.")
        return
    if not p.has("thread"):
        say("You need thread.")
        return
    if not p.has(mat, qty):
        say(f"You need {qty}x {mat}.")
        return
    p.take(mat, qty)
    p.take("thread")
    p.add(name)
    say(f"You stitch together {name}.")
    p.gain_xp("crafting", xp)
    return True


def cmd_craftrune(p, _a):
    r = _room_view(p)
    altar = r.get("altar")
    if _house_perk(p, "rune altar"):        # any rune you know; best by default
        want = (_a or "").strip().lower()
        known = [x for x in RUNECRAFT if p.lvl("runecrafting") >= RUNECRAFT[x][0]
                 and want in x]
        if not known:
            say("You can't craft that rune yet. You know: " + ", ".join(
                x for x in RUNECRAFT if p.lvl("runecrafting") >= RUNECRAFT[x][0])
                + ".", "byellow")
            return
        altar = max(known, key=lambda x: RUNECRAFT[x][0])[:-5]
    if not altar:
        say("You need a runecrafting altar.")
        return
    rune = altar + " rune"
    if rune not in RUNECRAFT:
        say("You can't craft that rune here.")
        return
    if not p.has("rune essence"):
        say("You need rune essence.")
        return
    req, xp = RUNECRAFT[rune]
    if p.lvl("runecrafting") < req:
        say(f"You need runecrafting level {req}.")
        return
    n = min(28, p.count("rune essence"))        # an inventory at a time
    p.take("rune essence", n)
    mult = 1 + min(2, max(0, (p.lvl("runecrafting") - req) // 11))
    p.add(rune, mult * n)
    say(f"You bind {n} essence into {mult * n}x {rune}."
        + (f" (Your mastery draws x{mult} runes from each essence!)"
           if mult > 1 else ""))
    p.gain_xp("runecrafting", xp * n)
    return True


# --- eating, magic utility ------------------------------------------------
def _foods(p):
    """Every food in the pack, the one that heals most first."""
    return sorted((i for i in p.inventory if "heal" in ITEMS.get(i, {})),
                  key=lambda i: -ITEMS[i]["heal"])


def cmd_eat(p, arg):
    item = arg.strip().lower()
    foods = _foods(p)
    if not item:
        if not foods:
            say("You have no food.")
            return
        item = foods[0]
    if "heal" not in ITEMS.get(item, {}):
        # 'eat trout' should find your cooked trout
        near = [f for f in foods if item in f]
        if near:
            item = near[0]
        else:
            say(f"You can't eat {item}.")
            return
    if p.hp >= _heal_top(p, item):
        say("You're already at full health — save the food.", "grey")
        return
    if not p.has(item):
        say(f"You have no {item}.")
        return
    _swallow(p, item)
    say(f"You eat the {item}. (HP: {p.hp}/{p.max_hp})")


def _autoeat_bite(p):
    """Reflex-eat when badly hurt in interactive combat ('autoeat' toggles)."""
    if getattr(p, "duel", None) and p.duel["rule"] == "no food":
        return
    food = next(iter(_foods(p)), None)
    if not food:
        return
    _swallow(p, food)
    note = ""
    seen = getattr(p, "tips_seen", None)
    if seen is None:
        seen = p.tips_seen = []
    if "autoeat" not in seen:
        seen.append("autoeat")
        note = " 'autoeat off' to disable."
    print("  " + paint(f"(autoeat: you wolf down a {food} — "
                       f"hp {p.hp}/{p.max_hp}.{note})", "lime"))
    return food


def cmd_autoeat(p, arg):
    a = arg.strip().lower()
    if a in ("on", "off"):
        p.autoeat = (a == "on")
    elif a:
        say("'autoeat on' or 'autoeat off'.", "grey")
        return
    else:
        p.autoeat = not getattr(p, "autoeat", True)
    say("Autoeat is " + ("ON — you'll reflexively eat when badly hurt in "
                         "combat." if p.autoeat
                         else "OFF — you eat only when you say so."), "bcyan")


# --- Herblore: clean grimy herbs, brew potions, drink them -----------------
def _herblore_gate(p):
    if not getattr(p, "members", False):
        say("Herblore is members-only. Type 'membership' to unlock it.", "bmagenta")
        return False
    return True


def cmd_clean(p, arg):
    if not _herblore_gate(p):
        return
    name = arg.strip().lower()
    grimies = [g for g in HERBS if p.has(g)]
    if not name:
        if not grimies:
            say("You have no grimy herbs to clean. Buy some in Edgeville, or "
                "get them as monster drops.", "grey")
            return
        name = grimies[0]
    if name not in HERBS:                       # accept "clean guam" / "clean ranarr"
        match = [g for g in HERBS if name in g]
        if match:
            name = match[0]
    if name not in HERBS:
        say("That isn't a grimy herb.", "grey")
        return
    if not p.has(name):
        say(f"You have no {name}.", "grey")
        return
    clean, lvl, xp = HERBS[name]
    if p.lvl("herblore") < lvl:
        say(f"You need Herblore level {lvl} to clean {name}.", "byellow")
        return
    p.take(name)
    p.add(clean)
    say(f"You clean the {name} into a {clean}.", "lime")
    p.gain_xp("herblore", xp)
    return True


def cmd_brew(p, arg):
    if not _herblore_gate(p):
        return
    name = arg.strip().lower()
    if not name:
        say("Brew which potion? You know: " + ", ".join(POTIONS), "lime")
        say("Each needs a clean herb + a vial of water + a secondary ingredient.",
            "grey")
        return
    if name not in POTIONS:
        match = [pn for pn in POTIONS if pn.startswith(name)]
        if len(match) == 1:
            name = match[0]
    if name not in POTIONS:
        say("You don't know how to brew that.", "grey")
        return
    rec = POTIONS[name]
    if p.lvl("herblore") < rec["lvl"]:
        say(f"You need Herblore level {rec['lvl']} to brew {name}.", "byellow")
        return
    need = _brew_needs(name)
    missing = [i for i, q in need.items() if not p.has(i, q)]
    if missing:
        say("You still need: " + ", ".join(missing), "byellow")
        return
    for i, q in need.items():
        p.take(i, q)
    p.add(name, rec.get("makes", 1))
    if _house_perk(p, "brewing bench") and random.random() < 0.10:
        p.add(name)
        say("There is enough left for a second bottle.", "bgreen")
    p.potions_made = getattr(p, "potions_made", 0) + 1
    article = "an" if name[:1] in "aeiou" else "a"
    say(f"You mix {rec['makes']} {name}s." if rec.get("makes") else
        f"You mix {article} {name}.", "lime", "bold")
    p.gain_xp("herblore", rec["xp"])
    return True


def _boost_amount(p, skill, tier):
    base = p.base_lvl(skill)
    if skill in ("ranged", "magic"):
        return 4 + int(base * 0.10)
    return (5 + int(base * 0.15)) if tier >= 1 else (3 + int(base * 0.10))


def cmd_drink(p, arg):
    name = arg.strip().lower()
    pots = [i for i in p.inventory if ITEMS.get(i, {}).get("potion")]
    if not name:
        if not pots:
            say("You have no potions to drink. Brew some with Herblore.", "grey")
            return
        name = pots[0]
    if name not in POTIONS:
        match = [pn for pn in pots if pn.startswith(name)]
        if len(match) == 1:
            name = match[0]
    if not ITEMS.get(name, {}).get("potion") or not p.has(name):
        say(f"You have no {name} to drink.", "grey")
        return
    kind, target, tier = POTIONS[name]["effect"]
    p.take(name)
    if kind in ("fire", "brew") or target in ("stats", "all") or \
            (kind == "cure" and tier):
        if not _drink_effect(p, name, kind, target, tier):
            p.add(name)
    elif kind == "boost" and isinstance(target, tuple):
        for s in target:
            p.stat_boost[s] = max(p.stat_boost.get(s, 0), _boost_amount(p, s, tier))
        say(f"You drink the {name}. Boosted: " + ", ".join(
            f"{s} +{p.stat_boost[s]}" for s in target) + ".", "lime", "bold")
    elif kind == "boost":
        amt = _boost_amount(p, target, tier)
        p.stat_boost[target] = max(p.stat_boost.get(target, 0), amt)
        say(f"You drink the {name}. Your {target} is boosted by {amt}!",
            "lime", "bold")
    elif kind == "restore" and target == "prayer":
        amt = int(p.prayer_max() * 0.3) + 7
        p.prayer_points = min(p.prayer_max(), p.prayer_points + amt)
        say(f"You drink the {name}. Prayer points: {p.prayer_points}/{p.prayer_max()}.",
            "bwhite", "bold")
    elif kind == "restore" and target == "energy":
        p.run_energy = min(100, getattr(p, "run_energy", 100)
                           + (80 if tier else 40))
        say(f"You drink the {name}. Run energy: {int(p.run_energy)}/100.", "lime")
    elif kind == "cure" and target == "poison":
        p.poison = 0
        say(f"You drink the {name}. The poison is neutralised.", "bgreen")


def cmd_cast(p, arg):
    spell = arg.strip().lower()
    if spell not in SPELLS:
        say("Known spells: " + ", ".join(SPELLS))
        return
    s = SPELLS[spell]
    if s.get("book", "standard") != getattr(p, "spellbook", "standard"):
        say(f"{spell.title()} belongs to the {s.get('book')} spellbook — "
            "swap books at its altar.", "byellow")
        return
    if p.lvl("magic") < s["lvl"]:
        say(f"You need magic level {s['lvl']} to cast {spell}.")
        return
    if s["type"] == "lunar":            # moonclan utility magic
        if not _consume_runes(p, s["runes"]):
            say("You don't have the runes.")
            return
        s["effect"](p)
        p.gain_xp("magic", s["xp"])
        return
    if s["type"] == "combat":
        cmd_autocast(p, spell)
        return
    if s["type"] == "tele":
        if ROOMS[s["dest"]].get("members") and not getattr(p, "members", False):
            say(f"{ROOMS[s['dest']]['name']} is in members' lands.", "bmagenta")
            return
        if s["dest"] == "trollheim" and "trollheim" not in p.seen:
            say("You have to climb Trollheim once before you can teleport there.",
                "byellow")
            return
        if not _consume_runes(p, s["runes"]):
            say("You don't have the runes.")
            return
        p.location = s["dest"]
        p.gain_xp("magic", s["xp"])
        say(f"You teleport in a flash of light.")
        cmd_look(p, "")
        return
    if s["type"] == "alch":
        say(f"Cast it on what? For example 'cast {spell} steel bar'. It never picks an "
            "item for you.", "byellow")


def cmd_alch(p, arg):
    """'alch <item>': high alchemy if you can cast it, else low. A first word of
    'high' or 'low' picks the spell."""
    words = arg.strip().lower().split()
    spells = ["high alchemy", "low alchemy"]
    if words and words[0] in ("high", "low"):
        spells = [words.pop(0) + " alchemy"]
    item = " ".join(words)
    if getattr(p, "spellbook", "standard") != "standard":
        say("Alchemy belongs to the standard spellbook. Swap books at your altar.", "byellow")
        return
    spell = next((n for n in spells if p.lvl("magic") >= SPELLS[n]["lvl"]), None)
    if not spell:
        say(f"You need magic level {SPELLS[spells[-1]]['lvl']} to cast {spells[-1]}.")
        return
    if not item:
        say(f"Cast it on what? For example 'cast {spell} steel bar'. It never picks an "
            "item for you.", "byellow")
        return
    if item not in p.inventory:
        found = _resolve_named(item, p.inventory)
        if found is _ASKED:
            return
        if not found:
            say(f"You don't have any {item}.")
            return
        item = found
    if item == "coins" or not ITEMS.get(item, {}).get("value"):
        say(f"Alchemy does nothing to {item}.", "byellow")
        return
    s = SPELLS[spell]
    spare = p.count(item) - s["runes"].get(item, 0)
    if spare < 1 or not _consume_runes(p, s["runes"]):
        say(f"You don't have the runes for {spell}.")
        return
    gold = max(1, int(ITEMS[item]["value"] * s["ratio"]))
    p.take(item)
    p.add("coins", gold)
    say(f"You turn the {item} into {gold:,} coins.")
    p.gain_xp("magic", s["xp"])
    return True


# --- banking, shops, GE ---------------------------------------------------
def cmd_bank(p, arg=""):
    if not _room_view(p).get("bank"):
        say("There's no bank here. ('goto bank' knows the way.)")
        return
    total = sum(ITEMS.get(i, {}).get("value", 0) * q for i, q in p.bank.items())
    banner(f"Bank of Gielinor — {len(p.bank)} stack(s), worth ~{total:,} gp")
    _gardener_haul(p)
    if not p.bank:
        say("Your bank is empty.")
    else:
        flt = (arg or "").strip().lower()
        items = sorted(p.bank.items(),
                       key=lambda kv: -ITEMS.get(kv[0], {}).get("value", 0)
                       * kv[1])
        shown = [(i, q) for i, q in items if flt in i] if flt else items
        if flt and not shown:
            say(f"  Nothing in the bank matches '{flt}'.", "grey")
        for item, q in shown[:40]:
            worth = ITEMS.get(item, {}).get("value", 0) * q
            print("  " + paint(f"{item} x{q}", item_rarity_color(item))
                  + paint(f"   ({worth:,} gp)" if worth else "", "grey"))
        if len(shown) > 40:
            say(f"  ...and {len(shown) - 40} more — narrow it down with "
                "'bank <name>'.", "grey")
    say("\nUse: deposit <item> [n|all] | withdraw <item> [n|all] | "
        "deposit all | bank <filter>")


def cmd_deposit(p, arg):
    if not _room_view(p).get("bank"):
        say("There's no bank here. ('goto bank' knows the way.)")
        return
    arg = arg.strip().lower()
    if arg in ("all", ""):
        moved = 0
        for item in list(p.inventory):
            q = p.inventory[item]
            p.bank[item] = p.bank.get(item, 0) + q
            del p.inventory[item]
            moved += 1
        say(f"You deposit everything ({moved} stacks).")
        return
    if arg in ("seeds", "seeds all"):
        seeds = {i: q for i, q in p.inventory.items() if i in SEEDS}
        for i, q in seeds.items():
            p.take(i, q)
            p.bank[i] = p.bank.get(i, 0) + q
        say("Deposited " + ", ".join(f"{q:,} {i}" for i, q in seeds.items()) + "."
            if seeds else "You carry no seeds.")
        return
    parts = arg.rsplit(" ", 1)
    if len(parts) == 2 and (parts[1].isdigit() or parts[1] == "all"):
        item, qarg = parts
    else:
        item, qarg = arg, "all"
    if not p.has(item):
        found = _resolve_named(item, p.inventory)   # 'deposit trout' works
        if found is _ASKED:
            return
        if not found:
            say(f"You have no {item}.")
            return
        item = found
    q = p.count(item) if qarg == "all" else min(int(qarg), p.count(item))
    p.take(item, q)
    p.bank[item] = p.bank.get(item, 0) + q
    say(f"Deposited {item} x{q}.")


def cmd_withdraw(p, arg):
    if not _room_view(p).get("bank"):
        say("There's no bank here. ('goto bank' knows the way.)")
        return
    arg = arg.strip().lower()
    parts = arg.rsplit(" ", 1)
    if len(parts) == 2 and (parts[1].isdigit() or parts[1] == "all"):
        item, qarg = parts
    else:
        item, qarg = arg, "1"
    if p.bank.get(item, 0) <= 0:
        found = _resolve_named(item, p.bank)    # 'withdraw trout' works
        if found is _ASKED:
            return
        if not found:
            say(f"You have no {item} in the bank.")
            return
        item = found
    q = p.bank[item] if qarg == "all" else min(int(qarg), p.bank[item])
    p.bank[item] -= q
    if p.bank[item] <= 0:
        del p.bank[item]
    p.add(item, q)
    say(f"Withdrew {item} x{q}.")


def cmd_shop(p, _a):
    shop = ROOMS[p.location].get("shop")
    if not shop:
        say("There's no shop here. ('goto shop' finds the nearest.)")
        return
    banner(f"Shop — {shop}")
    print("  " + paint(f"Your coins: {p.coins:,}", "gold")
          + paint("   (shops pay 40% of value when you sell)", "grey"))
    for item, price in SHOPS[shop].items():
        affordable = "bwhite" if p.coins >= price else "grey"
        print("  " + paint(f"{item:22}", affordable)
              + paint(f"{price:,} coins", "gold" if p.coins >= price
                      else "grey"))
    say("\nUse: buy <item> [n] | sell <item> [n]")


def _parse_item_qty(arg):
    parts = arg.strip().lower().rsplit(" ", 1)
    if len(parts) == 2 and parts[1].isdigit():
        return parts[0], int(parts[1])
    return arg.strip().lower(), 1


_ASKED = object()       # sentinel: _resolve_named already asked "which one?"


def _resolve_named(name, pool):
    """Resolve a (possibly partial) item name against a pool of names, the
    way 'eat trout' finds cooked trout. Returns the resolved name, None
    (nothing close — the caller prints its own refusal), or _ASKED (it was
    ambiguous and we listed the choices, so the caller should just stop)."""
    if not name or name in pool:
        return name if name in pool else None
    near = sorted(i for i in pool if name in i)
    if len(near) == 1:
        return near[0]
    if near:
        say("Which one? " + ", ".join(near[:8])
            + (" …" if len(near) > 8 else ""), "grey")
        return _ASKED
    return None


def cmd_drop(p, arg):
    a = arg.strip().lower()
    if not a:
        say("Drop what? ('drop <item> [n|all]')")
        return
    parts = a.rsplit(" ", 1)
    if len(parts) == 2 and (parts[1].isdigit() or parts[1] == "all"):
        item, qarg = parts
    else:
        item, qarg = a, "1"
    if not p.has(item):
        found = _resolve_named(item, p.inventory)   # 'drop beef' works
        if found is _ASKED:
            return
        if not found:
            say(f"You have no {item}.")
            return
        item = found
    q = p.count(item) if qarg == "all" else min(int(qarg), p.count(item))
    p.take(item, q)
    say(f"You drop {item} x{q}." + (" A seagull swoops in to inspect it."
        if "karamja" in p.location or "sarim" in p.location else ""))


def cmd_buy(p, arg):
    shop = ROOMS[p.location].get("shop")
    if not shop:
        say("There's no shop here. ('goto shop' finds the nearest.)")
        return
    item, qty = _parse_item_qty(arg)
    if item not in SHOPS[shop]:
        found = _resolve_named(item, SHOPS[shop])   # 'buy scim' works
        if found is _ASKED:
            return
        if not found:
            say("The shopkeeper doesn't sell that. ('shop' lists the stock.)")
            return
        item = found
    cost = SHOPS[shop][item] * qty
    if not p.has("coins", cost):
        say(f"That costs {cost:,} coins; you can't afford it. "
            f"(You have {p.coins:,}.)")
        return
    p.take("coins", cost)
    p.add(item, qty)
    say(f"You buy {item} x{qty} for {cost:,} coins.")


def _resale(item):
    """What a shop or the Grand Exchange pays for one."""
    return max(1, int(ITEMS.get(item, {}).get("value", 1) * 0.4))


def cmd_sell(p, arg):
    shop = ROOMS[p.location].get("shop")
    if not shop:
        say("There's no shop here. ('goto shop' finds the nearest.)")
        return
    item, qty = _parse_item_qty(arg)
    if item not in p.inventory:
        found = _resolve_named(item, p.inventory)   # 'sell beef' works
        if found is _ASKED:
            return
        if found:
            item = found
    if not p.has(item, qty):
        say(f"You don't have {qty}x {item}.")
        return
    price = _resale(item) * qty
    p.take(item, qty)
    p.add("coins", price)
    say(f"You sell {item} x{qty} for {price:,} coins.")


def cmd_ge(p, arg):
    if not _room_view(p).get("ge"):
        say("You must be at the Grand Exchange. ('goto ge' knows the way; "
            "it's north of Varrock.)")
        return
    arg = arg.strip().lower()
    if not arg:
        banner("Grand Exchange")
        say("Buy anything you have had before, at full value. Sell anything for 40%.")
        say("Use: ge buy <item> [n]  |  ge sell <item> [n|all]")
        return
    action, rest = (arg.split(" ", 1) + [""])[:2]
    # 'ge sell bronze bar all' / 'ge sell all bronze bar': the whole stack
    words = rest.split()
    sell_all = action == "sell" and "all" in (words[:1] + words[-1:])
    if sell_all:
        rest = " ".join(words[1:] if words[0] == "all" else words[:-1])
        if not rest:
            say("Sell all of which item? e.g. 'ge sell bronze bar all'")
            return
    item, qty = _parse_item_qty(rest)
    if item not in ITEMS:
        # selling matches what you carry first; buying matches the catalogue
        pool = p.inventory if action == "sell" else ITEMS
        found = _resolve_named(item, pool)
        if found is _ASKED:
            return
        if not found:
            close = difflib.get_close_matches(item, list(ITEMS), 1, 0.75)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            say(f"No such item: {item}.{hint}")
            return
        item = found
    if sell_all:
        qty = p.count(item)
        if not qty:
            say(f"You don't have any {item}.")
            return
    price = ITEMS[item]["value"] * qty if action == "buy" else _resale(item) * qty
    if action == "buy":
        if ITEMS[item].get("no_ge"):
            say(f"Nobody sells {item}. You have to earn it.", "byellow")
            return
        if item not in p.owned:
            say(f"You have never had {item}. Get the first one yourself, and then you "
                f"can buy more here. ('examine {item}' says where)", "byellow")
            return
        if not p.has("coins", price):
            say(f"That costs {price:,} coins; you can't afford it. "
                f"(You have {p.coins:,}.)")
            return
        p.take("coins", price)
        p.add(item, qty)
        say(f"Bought {item} x{qty} for {price:,} coins.")
    elif action == "sell":
        if not p.has(item, qty):
            say(f"You don't have {qty}x {item}.")
            return
        p.take(item, qty)
        p.add("coins", price)
        say(f"Sold {item} x{qty} for {price:,} coins.")
    else:
        say("Use: ge buy <item> [n] | ge sell <item> [n|all]")


# --- combat & farm actions ------------------------------------------------
def _handle_death(p):
    if getattr(p, "god", False):        # [dev] god mode refuses death
        p.hp = p.max_hp
        say("[dev] God mode shrugs off the killing blow.", "bmagenta",
            "bold")
        return
    _clear_status(p)
    show_art(ART_DEATH, "bred")
    banner("YOU HAVE DIED", color="bred", line_color="red")
    say("You wake in Lumbridge, your wounds bound. Your items are safe.", "grey")
    if getattr(p, "cave_wave", 0):
        p.cave_wave = 0
        say("Your Fight Caves run is over.", "byellow")
    if getattr(p, "inferno_wave", 0):
        p.inferno_wave = 0
        say("Your Inferno run ends in the flames.", "byellow")
    p.hp = p.max_hp
    p.location = "lumbridge_castle"


def _start_auto(p, target, count, barrows=False):
    """Engage the autopilot: the game fights for you, one kill at a time.
    In the browser each kill lands on a timer; in a terminal it's paced
    with real seconds. Any command breaks it off."""
    rank = MONSTERS[target].get("rank", "medium")
    p.auto = {"target": target, "count": count, "done": 0,
              "xp": {}, "loot": {}, "barrows": barrows}
    name = "Barrows brothers" if barrows else target
    banner(f"Auto-fight: {name}" + (f" \u00d7{count}" if count else ""), color="gold", line_color="brown")
    print("  " + paint(f"rank: {rank}", RANK_COLOR.get(rank, "white"))
          + paint("   (the game fights for you \u2014 'stop' breaks it "
                  "off)", "grey"))
    if WEB:
        _auto_step(p)          # first kill now; the browser paces the rest
        return
    try:                       # terminal: live pacing with real seconds
        while getattr(p, "auto", None):
            _auto_step(p)
            if getattr(p, "auto", None) and sys.stdout.isatty():
                time.sleep(REPEAT_SECONDS)
            elif count is None and p.auto and p.auto["done"] >= 1000:
                _auto_finish(p, "stopped")      # nobody is there to stop it
    except KeyboardInterrupt:
        p.auto = None
        say("\n  You break off the auto-fight.", "byellow")


def _eat_up(p):
    """Between actions: eat from the pack until well again."""
    ate = {}
    while p.hp < p.max_hp * 0.7:
        food = next(iter(_foods(p)), None)
        if not food:
            break
        _swallow(p, food)
        ate[food] = ate.get(food, 0) + 1
    if ate:
        menu = ", ".join(f"{n}x {f}" for f, n in ate.items())
        print("  " + paint(f"(You pause to eat {menu} — "
                           f"hp {p.hp}/{p.max_hp}.)", "lime"))


def _auto_step(p):
    """One autopilot kill, or one action of a repeated skilling command.
    Clears p.auto when the run ends."""
    a = getattr(p, "auto", None)
    if not a:
        return
    if a.get("steady"):
        _steady_step(p)
        return
    if a.get("repeat"):
        _repeat_step(p)
        return
    target, count = a["target"], a["count"]
    if a.get("barrows"):
        left = _brothers_left(p)
        if not left or p.location != "barrows_mounds":
            _auto_finish(p, "stopped")
            return
        target = a["target"] = left[0]
    elif a["done"] and MONSTERS[target].get("boss") \
            and target not in _room_monsters(p):    # a one-time quest foe
        _auto_finish(p, "stopped")
        return
    if p.hp <= p.max_hp * 0.4:
        _eat_up(p)      # retreat only when the pack is empty
    if p.hp <= p.max_hp * 0.4 and a["done"] > 0:
        _auto_finish(p, "retreat")
        return
    _auto_kit(p, _new_monster(target))
    task, points = getattr(p, "slayer_task", None), p.slayer_points
    p.auto_drank, p.log_news = {}, []
    before_xp = {s: p.skills[s] for s in SKILLS}
    before_inv = {i: q for i, q in p.inventory.items()}
    before_lvls = {s: p.lvl(s) for s in SKILLS}
    buf = io.StringIO()
    ate = {}                        # eaten during this fight
    with contextlib.redirect_stdout(buf):
        res = fight_auto(p, target, ate)
        if res == "won":
            _quest_on_kill(p, target)
    if res == "died":
        _auto_finish(p, "died")
        return
    if res == "nofood":
        _auto_finish(p, "nofood")
        return
    if res in ("noattack", "fled"):
        print(buf.getvalue().strip()[-200:] if res == "noattack" else "",
              end="")
        _auto_finish(p, "stopped")
        return
    a["done"] += 1
    n = a["done"]
    gained = {s: p.skills[s] - before_xp[s] for s in SKILLS}
    gx = int(sum(gained.values()))
    ups = [s for s in SKILLS if p.lvl(s) > before_lvls[s]]
    loot = {i: p.count(i) - before_inv.get(i, 0) for i in p.inventory
            if p.count(i) - before_inv.get(i, 0) > 0}
    for s, v in gained.items():
        if v:
            a["xp"][s] = a["xp"].get(s, 0) + v
    for i, v in loot.items():
        a["loot"][i] = a["loot"].get(i, 0) + v
    loot_str = ", ".join(f"{i} x{v}" for i, v in loot.items()) or "no loot"
    hp_col = "bgreen" if p.hp > p.max_hp * 0.5 else \
        ("byellow" if p.hp > p.max_hp * 0.3 else "bred")
    print(f"  [{n}{f'/{count}' if count else ''}] slew the {target}  "
          + paint(f"+{gx} xp", "bcyan") + "  " + paint(loot_str, "byellow")
          + "  " + paint(f"HP {max(p.hp,0)}/{p.max_hp}", hp_col)
          + (paint(f"  ({count - n:,} left)", "grey") if count else ""))
    if ate:
        left = sum(p.count(f) for f in _foods(p))
        print("       " + paint("ate " + ", ".join(f"{n}x {f}" for f, n in ate.items())
                                + f" \u2014 {left} food left", "lime"))
    if p.auto_drank:
        print("       " + paint("drank " + ", ".join(
            f"{n}x {f} ({p.count(f)} left)" for f, n in p.auto_drank.items()), "lime"))
    for text, color in p.log_news:
        print("       " + paint(text.strip(), color, "bold"))
    if task and p.slayer_task is None:
        print("       " + paint(f"SLAYER TASK COMPLETE: +{p.slayer_points - points}"
                                f" points (total {p.slayer_points})", "teal", "bold"))
    if ups:
        print("       " + paint("LEVEL UP: "
              + ", ".join(f"{s} {p.lvl(s)}" for s in ups), "byellow", "bold"))
    if count and n >= count:
        _auto_finish(p, "done")
    elif ate and not _foods(p):     # this foe needs food, and there is none left
        _auto_finish(p, "nofood")
    elif p.hp <= p.max_hp * 0.3:
        _auto_finish(p, "retreat")


def _auto_finish(p, outcome):
    """Close out an autopilot run with the totals."""
    a = getattr(p, "auto", None)
    p.auto = None
    if not a:
        return
    print()
    foes = "Barrows brother" if a.get("barrows") else a["target"]
    print(paint(f"  Defeated {a['done']} {foes}(s).", "bgreen", "bold")
          + paint(f"    HP {max(p.hp,0)}/{p.max_hp}", "white"))
    if a["xp"]:
        print("  " + paint("Total XP: ", "bcyan")
              + ", ".join(f"{s} +{int(v)}" for s, v in a["xp"].items()))
    if a["loot"]:
        print("  " + paint("Total loot: ", "byellow")
              + ", ".join(f"{i} x{v}" for i, v in sorted(a["loot"].items())))
    if a.get("barrows") and outcome != "died":
        left = len(_brothers_left(p))
        say(f"  {left} still to go." if left else
            "  All six are at rest \u2014 'loot' the chest!", "bmagenta")
    if outcome == "retreat":
        say("  You break off, badly wounded \u2014 rest or heal before "
            "continuing.", "byellow")
    elif outcome == "nofood":
        say("  You break off \u2014 you are out of food.", "byellow")
    elif outcome == "stopped":
        say("  The auto-fight stopped.", "grey")
    elif outcome == "died":
        say(f"  You were slain after {a['done']} kill(s).", "bred")
        _handle_death(p)


def _boss_kills(p, name):
    return (getattr(p, "kill_log", None) or {}).get(name, 0)


def cmd_fight(p, arg):
    monsters = _room_monsters(p)
    if not monsters:
        say("The brothers lie under the mounds: 'dig' fights the next one, "
            "'dig auto' fights them all." if ROOMS[p.location].get("barrows")
            else "There's nothing to fight here.")
        return
    # 'auto', a number or 'all' starts an auto-fight; the rest is the name.
    # Without a number it goes on until something stops it (count None).
    count = None
    auto = False
    words = []
    for t in arg.strip().lower().split():
        if t == "auto":
            auto = True
        elif t == "all":
            auto = True
        elif t.isdigit():
            auto = True
            count = max(1, int(t))
        else:
            words.append(t)
    if words == ["task"]:               # 'fight task all'
        task = getattr(p, "slayer_task", None)
        if not task or task["remaining"] <= 0:
            say("You have no slayer task.", "byellow")
            return
        words = [task["monster"]]
    target = " ".join(words) or monsters[0]
    if target not in monsters:
        # 'fight rex' should find dagannoth rex — unique substring match
        near = [m for m in monsters if target in m]
        if len(near) == 1:
            target = near[0]
        elif len(near) > 1:
            say(f"Which one? {', '.join(near)}")
            return
        else:
            say(f"No {target} here. Monsters: {', '.join(monsters)}")
            return
    sreq = MONSTERS[target].get("slayer_req", 0)
    if sreq and p.lvl("slayer") < sreq:
        say(f"You need slayer level {sreq} to know how to harm a {target}.",
            "byellow")
        return

    if MONSTERS[target].get("boss"):
        why = _boss_auto_block(p, target)
        if auto and why:
            say(f"The {target} is a BOSS — {why}. Face it yourself!",
                "bmagenta")
            auto = False

    if not auto:
        return _start_combat(p, target)       # interactive turn-based

    task = getattr(p, "slayer_task", None)
    if count is None and task and task["monster"] == target:
        count = task["remaining"] or None       # on task: to the end of the task
    _start_auto(p, target, count)


def cmd_collect(p, _a):
    if p.location != "lumbridge_farm":
        say("There are no eggs here.")
        return
    p.add("egg")
    say("You take a fresh egg from the chicken coop.")


def cmd_milk(p, _a):
    if p.location not in ("lumbridge_farm",):
        say("There's no cow to milk here.")
        return
    if not p.has("bucket"):
        say("You need an empty bucket.")
        return
    p.take("bucket")
    p.add("bucket of milk")
    say("You milk the cow, filling your bucket.")


def cmd_pick(p, arg):
    picks = ROOMS[p.location].get("pick", [])
    if not picks:
        say("There's nothing to pick here.")
        return
    want = arg.strip().lower()
    item = next((i for i in picks if want and want in i), None if want else
                picks[0])
    if not item:
        say(f"No {want} to pick here. You can pick: {', '.join(picks)}")
        return
    p.add(item)
    say("You pick some wheat, gathering grain." if item == "grain"
        else f"You pick some {item}.")
    return True


def cmd_mill(p, _a):
    if p.location != "windmill":
        say("You need a windmill.")
        return
    if not p.has("grain"):
        say("You have no grain.")
        return
    if not p.has("pot"):
        say("You need an empty pot to catch the flour.")
        return
    p.take("grain")
    p.take("pot")
    p.add("pot of flour")
    say("You grind the grain into a pot of flour.")


def cmd_shear(p, _a):
    if p.location not in ("lumbridge_farm", "cow_field"):
        say("There are no sheep here.")
        return
    if not p.find_tool("shears"):
        say("You need shears.")
        return
    p.add("wool")
    say("You shear a sheep and collect some wool.")


# ===========================================================================
#  QUESTS
# ===========================================================================
# npc key -> the name players see (and can 'talk <name>' to)
NPC_NAMES = {
    "cooks_assistant": "the Cook", "sheep_shearer": "Farmer Fred",
    "dorics_quest": "Doric", "romeo_juliet": "Romeo",
    "vampyre_slayer": "Morgan", "restless_ghost": "Father Aereck",
    "rune_mysteries": "Sedridor", "imp_catcher": "Wizard Mizgog",
    "witch_potion": "Aggie", "ernest_chicken": "Professor Oddenstein",
    "slayer_master": "Vannaka", "dragon_slayer": "the Guildmaster",
    "oziach": "Oziach", "klarense": "Klarense",
    "knights_sword": "the squire", "thurgo": "Thurgo",
    "prince_ali": "Osman", "black_knights": "Sir Amik Varze",
}


def cmd_talk(p, arg=""):
    npc = ROOMS[p.location].get("npc")
    if not npc:
        say("There's no one here to talk to.")
        return
    npcs = npc if isinstance(npc, list) else [npc]
    want = (arg or "").strip().lower()
    if want:                       # 'talk <name>' picks a specific person
        picks = [k for k in npcs if want in NPC_NAMES.get(k, k).lower()]
        if not picks:
            say("No one by that name here. You can talk to: "
                + ", ".join(NPC_NAMES.get(k, k) for k in npcs) + ".")
            return
        target = picks[0]
    else:
        # talk to whoever still has an unfinished quest; else the last NPC
        target = next((k for k in npcs if _q(p, k) != "complete"), npcs[-1])
        if len(npcs) > 1:
            say("(Here: " + ", ".join(NPC_NAMES.get(k, k) for k in npcs)
                + " — 'talk <name>' to pick.)", "grey")
    QUEST_TALK[target](p)


def _q(p, key):
    return p.quests.get(key, "not_started")


def talk_cook(p):
    stage = _q(p, "cooks_assistant")
    if stage == "not_started":
        banner("Quest Start: Cook's Assistant", color="purple", line_color="bmagenta")
        say("\"It's the Duke's birthday and I've ruined the cake! Fetch me an "
            "EGG, a BUCKET OF MILK and a POT OF FLOUR. The farm is past "
            "the general store — north, then east!\"")
        say("He hands you an empty bucket and pot.")
        p.add("bucket")
        p.add("pot")
        p.quests["cooks_assistant"] = "started"
    elif stage == "started":
        need = ["egg", "bucket of milk", "pot of flour"]
        missing = [i for i in need if not p.has(i)]
        if missing:
            say("\"Still missing: " + ", ".join(missing) + "!\"")
        else:
            for i in need:
                p.take(i)
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Cook's Assistant", color="byellow", line_color="gold")
            say("\"The cake is saved!\" 300 cooking xp and 200 coins.")
            p.add("coins", 200)
            p.gain_xp("cooking", 300)
            p.quests["cooks_assistant"] = "complete"
    else:
        say("\"Thanks again for saving the cake!\"")


def talk_farmer(p):
    stage = _q(p, "sheep_shearer")
    if stage == "not_started":
        banner("Quest Start: Sheep Shearer", color="purple", line_color="bmagenta")
        say("Farmer Fred: \"Shear my sheep and spin the wool — bring me 6 balls "
            "of wool and I'll reward you.\" ('shear' sheep, then 'spin' wool at "
            "Lumbridge Castle.)")
        p.quests["sheep_shearer"] = "started"
    elif stage == "started":
        if p.count("ball of wool") >= 6:
            p.take("ball of wool", 6)
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Sheep Shearer", color="byellow", line_color="gold")
            say("Farmer Fred pays you 60 coins and 150 crafting xp.")
            p.add("coins", 60)
            p.gain_xp("crafting", 150)
            p.quests["sheep_shearer"] = "complete"
        else:
            say(f"\"You've got {p.count('ball of wool')}/6 balls of wool.\"")
    else:
        say("Farmer Fred: \"Fine work, shepherd.\"")


def talk_doric(p):
    stage = _q(p, "dorics_quest")
    if stage == "not_started":
        banner("Quest Start: Doric's Quest", color="purple", line_color="bmagenta")
        say("Doric: \"Use my anvils? First fetch me 6 CLAY, 4 COPPER ORE and 2 "
            "IRON ORE for my work.\"")
        p.quests["dorics_quest"] = "started"
    elif stage == "started":
        need = {"clay": 6, "copper ore": 4, "iron ore": 2}
        missing = [f"{q}x {i}" for i, q in need.items() if not p.has(i, q)]
        if missing:
            say("\"Still need: " + ", ".join(missing) + "\"")
        else:
            for i, q in need.items():
                p.take(i, q)
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Doric's Quest", color="byellow", line_color="gold")
            say("Doric gives you 180 mining xp and 200 coins.")
            p.gain_xp("mining", 180)
            p.add("coins", 200)
            p.quests["dorics_quest"] = "complete"
    else:
        say("Doric: \"Use the anvils any time!\"")


def talk_romeo(p):
    stage = _q(p, "romeo_juliet")
    if stage == "not_started":
        banner("Quest Start: Romeo & Juliet", color="purple", line_color="bmagenta")
        say("Romeo: \"Find my Juliet and bring me a MESSAGE of her love! She's "
            "in the house west of here.\" (He gives you a token to find her.)")
        p.add("message")
        ITEMS.setdefault("message", {"value": 1})
        p.quests["romeo_juliet"] = "started"
    elif stage == "started":
        if p.has("message"):
            p.take("message")
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Romeo & Juliet", color="byellow", line_color="gold")
            say("Romeo weeps with joy. 5 quest points... and 150 coins.")
            p.add("coins", 150)
            p.quests["romeo_juliet"] = "complete"
        else:
            say("Romeo: \"Where is her message?!\"")
    else:
        say("Romeo: \"My thanks, friend!\"")


def talk_morgan(p):
    stage = _q(p, "vampyre_slayer")
    if stage == "not_started":
        banner("Quest Start: Vampyre Slayer", color="purple", line_color="bmagenta")
        say("Morgan: \"Count Draynor, a vampyre, terrorises us! Take this STAKE "
            "and a HAMMER, and slay him in the manor to the north!\"")
        p.add("stake")
        p.quests["vampyre_slayer"] = "started"   # the count now stalks the manor
    elif stage == "complete":
        say("Morgan: \"You saved us all!\"")
    else:
        say("Morgan: \"The Count still lives! Slay him in the manor!\"")


def _need_msg(npc, missing):
    say(f"{npc}: \"You still need: " + ", ".join(missing) + ".\"")


def _complete_banner(title):
    show_art(ART_QUEST, "gold", center=True)
    banner(f"QUEST COMPLETE: {title}", color="byellow", line_color="gold")


def talk_aereck(p):
    stage = _q(p, "restless_ghost")
    if stage == "not_started":
        banner("Quest Start: The Restless Ghost", color="purple", line_color="bmagenta")
        say("Father Aereck: \"A ghost haunts my graveyard! He lost his SKULL — "
            "it's down in the Varrock sewers. 'search' there, fetch it, and lay "
            "him to rest.\"")
        p.quests["restless_ghost"] = "started"
    elif stage == "started":
        if p.has("ghost's skull"):
            p.take("ghost's skull")
            _complete_banner("The Restless Ghost")
            say("You return the skull and the ghost fades away in peace. "
                "1125 prayer xp awarded!")
            p.gain_xp("prayer", 1125)
            p.quests["restless_ghost"] = "complete"
        else:
            say("Father Aereck: \"The skull is in the Varrock sewers — 'search' "
                "the muck down there.\"")
    else:
        say("Father Aereck: \"Bless you for freeing that poor soul.\"")


def talk_sedridor(p):
    stage = _q(p, "rune_mysteries")
    if stage == "not_started":
        banner("Quest Start: Rune Mysteries", color="purple", line_color="bmagenta")
        say("Sedridor: \"Take this AIR TALISMAN, study it, and bring it back — "
            "and I'll teach you the secret of runecrafting.\"")
        p.add("air talisman")
        p.quests["rune_mysteries"] = "started"
    elif stage == "started":
        if p.has("air talisman"):
            p.take("air talisman")
            _complete_banner("Rune Mysteries")
            say("Sedridor teaches you the basics of runecrafting! "
                "100 runecrafting and 100 magic xp awarded.")
            p.gain_xp("runecrafting", 100)
            p.gain_xp("magic", 100)
            p.quests["rune_mysteries"] = "complete"
        else:
            say("Sedridor: \"Hmm, where did that talisman go? Come back with it.\"")
    else:
        say("Sedridor: \"The runes reveal themselves to you now.\"")


def talk_mizgog(p):
    stage = _q(p, "imp_catcher")
    beads = ["red bead", "yellow bead", "black bead", "white bead"]
    if stage == "not_started":
        banner("Quest Start: Imp Catcher", color="purple", line_color="bmagenta")
        say("Wizard Mizgog: \"Those imps stole my magic beads! Bring me a RED, "
            "YELLOW, BLACK and WHITE bead — slay the imps here to get them.\"")
        p.quests["imp_catcher"] = "started"
    elif stage == "started":
        missing = [b for b in beads if not p.has(b)]
        if missing:
            _need_msg("Mizgog", missing)
        else:
            for b in beads:
                p.take(b)
            _complete_banner("Imp Catcher")
            say("Mizgog cheers and rewards you with 875 magic xp!")
            p.gain_xp("magic", 875)
            p.quests["imp_catcher"] = "complete"
    else:
        say("Mizgog: \"My beads are safe, thank you!\"")


def talk_aggie(p):
    stage = _q(p, "witch_potion")
    need = ["raw rat meat", "bucket of milk", "egg"]
    if stage == "not_started":
        banner("Quest Start: Witch's Potion", color="purple", line_color="bmagenta")
        say("Aggie: \"Brew my potion and I'll boost your magic. Bring me RAW RAT "
            "MEAT, a BUCKET OF MILK and an EGG.\"")
        p.quests["witch_potion"] = "started"
    elif stage == "started":
        missing = [i for i in need if not p.has(i)]
        if missing:
            _need_msg("Aggie", missing)
        else:
            for i in need:
                p.take(i)
            _complete_banner("Witch's Potion")
            say("Aggie brews a bubbling potion. 325 magic xp awarded!")
            p.gain_xp("magic", 325)
            p.quests["witch_potion"] = "complete"
    else:
        say("Aggie: \"That potion did you good, didn't it?\"")


def talk_oddenstein(p):
    stage = _q(p, "ernest_chicken")
    parts = ["oil can", "pressure gauge", "rubber tube"]
    if stage == "not_started":
        banner("Quest Start: Ernest the Chicken", color="purple", line_color="bmagenta")
        say("Professor Oddenstein: \"My machine turned Ernest into a chicken! "
            "To fix it, 'search' the manor for an OIL CAN, a PRESSURE GAUGE and "
            "a RUBBER TUBE.\"")
        p.quests["ernest_chicken"] = "started"
    elif stage == "started":
        missing = [i for i in parts if not p.has(i)]
        if missing:
            _need_msg("Oddenstein", missing)
        else:
            for i in parts:
                p.take(i)
            _complete_banner("Ernest the Chicken")
            say("The machine whirs and Ernest is restored! 300 coins awarded.")
            p.add("coins", 300)
            p.quests["ernest_chicken"] = "complete"
    else:
        say("Oddenstein: \"Ernest is most grateful to you!\"")


def talk_slayer_master(p):
    if not getattr(p, "members", False):
        say("Vannaka: \"Slayer is a members art, friend. Get membership and "
            "I'll set you a task.\"", "bmagenta")
        return
    task = p.slayer_task
    if task and task["remaining"] > 0:
        say(f"Vannaka: \"You're still on the hunt — {task['remaining']} of "
            f"{task['amount']} {task['monster']}s to go. Get to it!\"", "teal")
        return
    mon = random.choice(SLAYER_TARGETS)
    amt = random.randint(10, 25)
    p.slayer_task = {"monster": mon, "amount": amt, "remaining": amt}
    banner("Slayer Assignment", color="teal", line_color="teal")
    say(f"Vannaka: \"Your task: slay {amt} {mon}s.\"", "teal")
    locs = sorted({ROOMS[k]["name"] for k, r in ROOMS.items()
                   if mon in r.get("monsters", [])})
    if locs:
        say("  Find them at: " + ", ".join(locs[:4]), "grey")
    say("  (Check progress with 'task'; spend points with 'slayerbuy'.)",
        "grey")


QUEST_TALK = {
    "cooks_assistant": talk_cook,
    "sheep_shearer": talk_farmer,
    "dorics_quest": talk_doric,
    "romeo_juliet": talk_romeo,
    "vampyre_slayer": talk_morgan,
    "restless_ghost": talk_aereck,
    "rune_mysteries": talk_sedridor,
    "imp_catcher": talk_mizgog,
    "witch_potion": talk_aggie,
    "ernest_chicken": talk_oddenstein,
    "slayer_master": talk_slayer_master,
}


# Quest-story monsters exist FOR YOU, derived from your quest state — the
# shared world map is never mutated per player. This keeps saves honest (no
# respawn-on-load bookkeeping) and the engine ready for many players in one
# world. Entries: (room, monster, alive(p)). Content blocks append to it.
QUEST_SPAWNS = [
    ("draynor_manor", "count draynor",
     lambda p: _q(p, "vampyre_slayer") == "started"),
    ("paterdomus", "temple guardian",
     lambda p: _q(p, "priest_in_peril") == "guardian"),
    ("rock_crab_coast", "the draugen",
     lambda p: _q(p, "fremennik_trials") == "hunt"),
    ("fenkenstrain_castle", "the experiment",
     lambda p: _q(p, "fenkenstrain") == "creature"),
]


def _room_monsters(p, room=None):
    """The monsters THIS player finds in a room: the room's own list plus
    any quest-story spawns their journal conjures. Always read monsters
    through here — never ROOMS[...]["monsters"] directly."""
    room = room or p.location
    base = ROOMS[room].get("monsters", [])
    extra = [m for rm, m, alive in QUEST_SPAWNS
             if rm == room and m not in base and alive(p)]
    if room == "your_house" and _has_upgrade(p, "dungeon"):
        extra = extra + _home(p)["monsters"]
    return base + extra if extra else base


def _quest_on_kill(p, target):
    if target == "count draynor" and _q(p, "vampyre_slayer") == "started":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Vampyre Slayer", color="byellow", line_color="gold")
        say("With the stake through its heart, Count Draynor crumbles to dust! "
            "4825 attack xp awarded.")
        p.gain_xp("attack", 4825)
        p.quests["vampyre_slayer"] = "complete"
    if target == "goblin" and _q(p, "dragon_slayer") == "maps" \
            and not p.has("wormbrain's map piece"):
        p.add("wormbrain's map piece")
        say("This goblin was Wormbrain — the wretch had swallowed a scrap of "
            "parchment. WORMBRAIN'S MAP PIECE is yours!", "bgreen")
    if target == "elvarg" and _q(p, "dragon_slayer") == "sail":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Dragon Slayer", color="byellow", line_color="gold")
        say("Elvarg is slain and Crandor is avenged! Word of your deed spreads "
            "across Gielinor. 18,650 strength and defence xp awarded — and you "
            "have earned the right to wear the RUNE PLATEBODY and GREEN D'HIDE "
            "BODY. (Oziach sells both.)")
        p.gain_xp("strength", 18650)
        p.gain_xp("defence", 18650)
        p.quests["dragon_slayer"] = "complete"
    if target == "temple guardian" and _q(p, "priest_in_peril") == "guardian":
        p.quests["priest_in_peril"] = "cleansed"
        say("The guardian collapses into grave-dust. Tell Drezel the crypt "
            "is safe!", "bgreen")
    if target == "the draugen" and _q(p, "fremennik_trials") == "hunt":
        p.quests["fremennik_trials"] = "hunted"
        say("The Draugen unravels into cold sea-mist. Brundt will want to "
            "hear of this!", "bgreen")
    if target == "dad" and _q(p, "troll_stronghold") == "started":
        p.quests["troll_stronghold"] = "dad"
        say("DAD crashes down and the gate-hall stands open. Somewhere "
            "deeper, chains rattle — find Godric! ('talk godric')",
            "bgreen")
    if _q(p, "desert_treasure") == "diamonds" and \
            target in _DT_GUARDIANS:
        gem, _room, _s = _DT_GUARDIANS[target]
        if not p.has(gem):
            p.add(gem)
            say(f"From the guardian's ashes you take the {gem.upper()}!",
                "bmagenta", "bold")
    if target == "the experiment" and _q(p, "fenkenstrain") == "creature":
        p.quests["fenkenstrain"] = "loose"
        say("The creature slumps, contained at last. The doctor will want "
            "a word.", "bgreen")
    if target == "cyclops":
        found = getattr(p, "log_first", None) or {}
        nxt = next((i for i, d in enumerate(DEFENDER_ORDER) if d not in found),
                   _best_defender(p) + 1)       # in order; none is ever skipped
        if nxt < len(DEFENDER_ORDER) and random.random() < (
                DRAGON_DEFENDER_CHANCE if DEFENDER_ORDER[nxt] == "dragon defender"
                else 0.20):
            p.add(DEFENDER_ORDER[nxt])
            _log_loot(p, DEFENDER_ORDER[nxt], 1, "cyclops")
            say(f"The cyclops was guarding a {DEFENDER_ORDER[nxt].upper()}!",
                "gold", "bold")
    _cave_on_kill(p, target)            # Fight Caves wave progression
    _inferno_on_kill(p, target)         # Inferno wave progression
    _barrows_on_kill(p, target)         # Barrows brothers put to rest
    duel = getattr(p, "duel", None)
    if duel and target == "arena duelist":
        winnings = duel["stake"] * 2
        p.add("coins", winnings)
        p.duel = None
        banner("DUEL WON", color="gold", line_color="gold")
        say(f"The crowd roars! The Duelmaster pays out {winnings:,} coins.",
            "gold", "bold")
    god = GWD_FOLLOWERS.get(target)     # god followers grant kill count
    if god and ROOMS[p.location].get("gwd"):
        kc = getattr(p, "gwd_kc", {})
        kc[god] = kc.get(god, 0) + 1
        p.gwd_kc = kc
        print("  " + paint(f"{god.title()} kill count: {kc[god]}", "bmagenta"))
    # slayer task progress
    task = getattr(p, "slayer_task", None)
    if task and target == task["monster"] and task["remaining"] > 0:
        p.gain_xp("slayer", MONSTERS[target]["hp"])
        task["remaining"] -= 1
        if task["remaining"] <= 0:
            pts = SLAYER_POINTS.get(MONSTERS[target].get("rank", "medium"), 5)
            p.task_streak = getattr(p, "task_streak", 0) + 1
            mult = 5 if p.task_streak % 10 == 0 else \
                3 if p.task_streak % 5 == 0 else 1
            pts *= mult
            if _cape(p, "slayer"):
                pts += _some_more(pts)
            p.slayer_points += pts
            banner("SLAYER TASK COMPLETE", color="teal", line_color="teal")
            say(f"You finish your task of {task['amount']} {target}s! "
                f"+{pts} Slayer points (total {p.slayer_points}). See a Slayer "
                "Master for another.", "teal", "bold")
            if mult > 1:
                say(f"  \u2726 Task streak {p.task_streak} \u2014 "
                    f"\u00d7{mult} points!", "gold", "bold")
            else:
                say(f"  (Task streak: {p.task_streak} \u2014 bonuses at "
                    "every 5th and 10th.)", "grey")
            p.slayer_task = None
        else:
            print("  " + paint(f"Slayer: {task['remaining']} {target}s to go.",
                               "teal"))


ALL_QUESTS = {
    "cooks_assistant": "Cook's Assistant", "sheep_shearer": "Sheep Shearer",
    "dorics_quest": "Doric's Quest", "romeo_juliet": "Romeo & Juliet",
    "vampyre_slayer": "Vampyre Slayer", "restless_ghost": "The Restless Ghost",
    "rune_mysteries": "Rune Mysteries", "imp_catcher": "Imp Catcher",
    "witch_potion": "Witch's Potion", "ernest_chicken": "Ernest the Chicken",
}


def cmd_quests(p, _a):
    done = sum(1 for k in ALL_QUESTS if _q(p, k) == "complete")
    banner(f"Quest Journal  ({done}/{len(ALL_QUESTS)})", color="gold")
    print("  " + paint(f"Quest points: {quest_points(p)}", "byellow")
          + paint(f"   ({GUILD_QP} needed for the Champions' Guild)", "grey"))
    for key, title in ALL_QUESTS.items():
        raw = _q(p, key)
        st = raw if raw in ("not_started", "started", "complete") else "started"
        st = st.replace("_", " ")
        color = {"complete": "bgreen", "started": "byellow"}.get(st, "grey")
        print(f"  {title:20} " + paint(st, color)
              + paint(f"  ({QUEST_POINTS.get(key, 1)} qp)", "grey"))
        if raw == "not_started":                        # where it begins
            start = QUEST_STARTS.get(key)
            if start:
                print("    " + paint("start: " + start, "grey"))
        elif raw != "complete":                         # current objective
            hint = QUEST_HINTS.get(key, {}).get(raw)
            if hint:
                print("    " + paint("→ " + hint, "bcyan"))


# ===========================================================================
#  ACHIEVEMENTS
# ===========================================================================
ACHIEVEMENTS = {
    "first_blood":  ("First Blood", "Defeat your first monster."),
    "apprentice":   ("Apprentice", "Reach total level 100."),
    "adventurer":   ("Adventurer", "Reach total level 500."),
    "veteran":      ("Veteran", "Reach total level 1000."),
    "skill_master": ("Skill Master", "Reach level 99 in any skill."),
    "quester":      ("Quester", "Complete 3 quests."),
    "hero":         ("Hero of Gielinor", "Complete every quest."),
    "herbalist":    ("Herbalist", "Brew your first potion."),
    "dragonslayer": ("Dragonslayer", "Defeat the King Black Dragon."),
    "giant_slayer": ("Giant Slayer", "Defeat Obor, the Hill Giant boss."),
    "crandor_saved": ("Crandor's Saviour", "Complete the Dragon Slayer quest."),
    "fire_cape": ("JalYt Champion", "Conquer the Fight Caves and earn the "
                  "fire cape."),
    "grave_robber": ("Grave Robber", "Put all six Barrows brothers to rest "
                     "and loot the chest."),
    "whack_a_mole": ("Whack-a-Mole", "Defeat the Giant Mole beneath "
                     "Falador Park."),
    "green_thumb": ("Green Thumb", "Harvest 25 crops from your patches."),
    "god_slayer": ("God Slayer", "Defeat all four generals of the God Wars "
                   "Dungeon."),
    "taskmaster": ("Taskmaster", "Reach a 10-task slayer streak."),
    "hive_slayer": ("Hive Slayer", "Defeat both bodies of the Kalphite "
                    "Queen."),
    "king_slayer": ("Kingsbane", "Defeat all three Dagannoth Kings."),
    "infernal": ("The Infernal", "Defeat TzKal-Zuk at the bottom of the "
                 "Inferno."),
    "dreamless": ("Dreamless", "Wake Slepe: defeat the Nightmare."),
    "warlord": ("Lord of the Wastes", "Defeat Callisto, Venenatis, "
                "Vet'ion and the Corporeal Beast."),
    "apex_slayer": ("Apex Predator", "Defeat all five slayer "
                    "superbosses."),
    "snake_charmer": ("Snake Charmer", "Defeat Zulrah, the serpent of "
                      "Zul-Andra."),
    "dragonkin_bane": ("Dragonkin's Bane", "Complete Dragon Slayer II."),
    "vorkath":      ("Vorkath", "Slay Vorkath, the undead dragon of "
                     "Ungael."),
    "crystal_singer": ("Crystal Singer", "Complete Song of the Elves and "
                       "open Prifddinas."),
    "monkey_business": ("Monkey Business", "Complete Monkey Madness and "
                        "avenge the 10th squad."),
    "regent": ("Regent", "Be crowned regent of Miscellania."),
    "gloved": ("Gloved", "Defeat the Culinaromancer and claim the "
               "barrows gloves."),
    "dreamer": ("Dreamer", "Out-dream yourself and earn the lunar "
                "spellbook."),
    "gauntleted":   ("Gauntleted", "Defeat the Crystalline Hunllef."),
    "stonebreaker": ("Stonebreaker", "Crack Zalcano with a pickaxe."),
    "deaths_end":   ("Death's End", "Slay Nex, the Zarosian angel of "
                     "death."),
    "final_boss":   ("The Final Boss", "Defeat Verzik Vitur and claim the "
                     "scythe of vitur."),
    "rich":         ("Wealthy", "Hold 100,000 coins."),
}


def _earned_achievements(p):
    got = set()
    total = sum(p.base_lvl(s) for s in SKILLS)
    if getattr(p, "kills", 0) >= 1:
        got.add("first_blood")
    if total >= 100:
        got.add("apprentice")
    if total >= 500:
        got.add("adventurer")
    if total >= 1000:
        got.add("veteran")
    if any(p.base_lvl(s) >= 99 for s in SKILLS):
        got.add("skill_master")
    done = sum(1 for k in ALL_QUESTS if _q(p, k) == "complete")
    if done >= 3:
        got.add("quester")
    if done >= len(ALL_QUESTS):
        got.add("hero")
    if getattr(p, "potions_made", 0) >= 1:
        got.add("herbalist")
    bosses = getattr(p, "bosses", [])
    if "king black dragon" in bosses:
        got.add("dragonslayer")
    if "obor" in bosses:
        got.add("giant_slayer")
    if _q(p, "dragon_slayer") == "complete":
        got.add("crandor_saved")
    if "tztok-jad" in bosses:
        got.add("fire_cape")
    if getattr(p, "barrows_loots", 0) >= 1:
        got.add("grave_robber")
    if "giant mole" in bosses:
        got.add("whack_a_mole")
    if getattr(p, "crops", 0) >= 25:
        got.add("green_thumb")
    if all(g in bosses for g in ("general graardor", "kree'arra",
                                 "k'ril tsutsaroth", "commander zilyana")):
        got.add("god_slayer")
    if getattr(p, "task_streak", 0) >= 10:
        got.add("taskmaster")
    if "kalphite queen" in bosses:
        got.add("hive_slayer")
    if all(k in bosses for k in ("dagannoth rex", "dagannoth prime",
                                 "dagannoth supreme")):
        got.add("king_slayer")
    if "tzkal-zuk" in bosses:
        got.add("infernal")
    if "the nightmare" in bosses:
        got.add("dreamless")
    if all(w in bosses for w in ("callisto", "venenatis", "vet'ion",
                                 "corporeal beast")):
        got.add("warlord")
    if all(b in bosses for b in ("kraken", "cerberus", "abyssal sire",
                                 "grotesque guardians",
                                 "thermonuclear smoke devil")):
        got.add("apex_slayer")
    if "zulrah" in bosses:
        got.add("snake_charmer")
    if _q(p, "dragon_slayer_2") == "complete":
        got.add("dragonkin_bane")
    if "vorkath" in bosses:
        got.add("vorkath")
    if _q(p, "song_of_the_elves") == "complete":
        got.add("crystal_singer")
    if _q(p, "monkey_madness") == "complete":
        got.add("monkey_business")
    if _q(p, "throne_of_miscellania") == "complete":
        got.add("regent")
    if _q(p, "recipe_for_disaster") == "complete":
        got.add("gloved")
    if "nex" in bosses:
        got.add("deaths_end")
    if "verzik vitur" in bosses:
        got.add("final_boss")
    if _q(p, "lunar_diplomacy") == "complete":
        got.add("dreamer")
    if "crystalline hunllef" in bosses:
        got.add("gauntleted")
    if "zalcano" in bosses:
        got.add("stonebreaker")
    if p.coins >= 100000:
        got.add("rich")
    return got


def _check_achievements(p):
    """Unlock + announce any newly earned achievements."""
    have = getattr(p, "achievements", None)
    if have is None:
        p.achievements = have = []
    for key in _earned_achievements(p):
        if key not in have:
            have.append(key)
            title, desc = ACHIEVEMENTS[key]
            print()
            banner("ACHIEVEMENT UNLOCKED", color="gold", line_color="byellow")
            print("  " + paint("★ " + title, "byellow", "bold")
                  + paint("  —  " + desc, "grey"))


def cmd_achievements(p, _a):
    have = set(getattr(p, "achievements", []))
    banner(f"Achievements  ({len(have)}/{len(ACHIEVEMENTS)})", color="gold")
    for key, (title, desc) in ACHIEVEMENTS.items():
        if key in have:
            print("  " + paint("★ ", "byellow")
                  + paint(f"{title:18}", "byellow", "bold") + paint(desc, "grey"))
        else:
            print("  " + paint("☆ ", "grey")
                  + paint(f"{title:18}", "grey") + paint(desc, "grey"))


def cmd_task(p, _a):
    if not getattr(p, "members", False):
        say("Slayer is members-only. Type 'membership' to unlock it.", "bmagenta")
        return
    banner("Slayer", color="teal", line_color="teal")
    print("  " + paint(f"Slayer level {p.lvl('slayer')}", "teal")
          + paint(f"    Points: {p.slayer_points}", "white"))
    t = getattr(p, "slayer_task", None)
    if t and t["remaining"] > 0:
        print("  " + paint(f"Task: slay {t['remaining']}/{t['amount']} "
                           f"{t['monster']}s", "white"))
        locs = sorted({ROOMS[k]["name"] for k, r in ROOMS.items()
                       if t["monster"] in r.get("monsters", [])})
        if locs:
            print("  " + paint("Found at: " + ", ".join(locs[:4]), "grey"))
    else:
        print("  " + paint("No active task — see Vannaka, the Slayer Master in "
                           "Edgeville.", "grey"))
    print("  " + paint(f"Task streak: {getattr(p, 'task_streak', 0)} "
                       "(bonus points at every 5th and 10th)", "teal"))
    print("  " + paint("Spend points with 'slayerbuy' (helmet, gear, xp, "
                       "skips \u2014 skipping resets your streak).", "grey"))


def cmd_search(p, _a):
    loc = p.location
    if loc == "draynor_village" and _q(p, "romeo_juliet") == "started" \
            and not p.has("message"):
        p.add("message")
        say("You find Juliet here. She gives you a heartfelt message for Romeo. "
            "Take it back to Varrock Square!")
        return
    if loc == "varrock_sewers" and _q(p, "restless_ghost") == "started" \
            and not p.has("ghost's skull"):
        p.add("ghost's skull")
        say("Among the filth you spot a grinning skull — the ghost's! You pocket it.")
        return
    if loc == "draynor_manor" and _q(p, "ernest_chicken") == "started":
        for part in ["oil can", "pressure gauge", "rubber tube"]:
            if not p.has(part):
                p.add(part)
                say(f"You rummage through the manor and find a {part}.")
                return
    if _q(p, "dragon_slayer") == "maps":
        if loc == "melzars_maze" and not p.has("melzar's map piece"):
            p.add("melzar's map piece")
            say("Behind a crumbling wall you find Melzar's old strongbox — "
                "inside lies MELZAR'S MAP PIECE, one third of the route to "
                "Crandor!", "bgreen")
            return
        if loc == "draynor_manor" and not p.has("lozar's map piece"):
            p.add("lozar's map piece")
            say("In the manor's cellar a magic chest clicks open at your "
                "touch — LOZAR'S MAP PIECE is yours!", "bgreen")
            return
    if loc == "black_knights_fortress" and _q(p, "black_knights") == "infiltrate":
        if p.has("cabbage"):
            p.take("cabbage")
            p.quests["black_knights"] = "sabotaged"
            say("You creep to a listening-hole. Below, a witch stirs a vast "
                "cauldron — the invincibility potion! You drop your CABBAGE "
                "down the chimney. The brew hisses, turns pink, and curdles. "
                "Sabotage complete — report to Sir Amik Varze!", "bgreen")
        else:
            say("You find the chimney over the witch's cauldron. Something "
                "vile dropped in would ruin the potion forever... a CABBAGE, "
                "say. (The general store sells them.)", "byellow")
        return
    if loc == "draynor_jail" and _q(p, "prince_ali") == "rescue":
        p.take("blonde wig")
        p.take("bronze key")
        p.quests["prince_ali"] = "freed"
        say("You slip the bronze key into the lock while Lady Keli's back is "
            "turned. Prince Ali dons the wig and strolls out disguised — free! "
            "Return to Osman at the Al Kharid palace.", "bgreen")
        return
    if loc == "baxtorian_falls" and _q(p, "waterfall_quest") == "started":
        p.add("glarial's amulet")
        p.quests["waterfall_quest"] = "amulet"
        say("Beneath a moss-grown tombstone you find GLARIAL'S AMULET. The "
            "roar of the falls seems to open like a door — the cave behind "
            "the water will admit you now ('cave').", "bgreen")
        return
    if loc == "waterfall_cave" and _q(p, "waterfall_quest") == "amulet":
        _complete_banner("Waterfall Quest")
        say("Past the sleeping guardians you set Glarial's amulet on the "
            "altar of Baxtorian. The chalice fills with light — and with "
            "understanding. 13,750 attack AND strength xp awarded!",
            "gold", "bold")
        p.gain_xp("attack", 13750)
        p.gain_xp("strength", 13750)
        p.quests["waterfall_quest"] = "complete"
        return
    if loc == "camelot" and _q(p, "merlins_crystal") in ("excalibur",
                                                         "shatter"):
        if p.has("excalibur") or "excalibur" in p.equipment.values():
            _complete_banner("Merlin's Crystal")
            say("You climb the tower and strike the crystal with EXCALIBUR. "
                "It rings once, like a bell, and falls away in shards. "
                "Merlin steps out, brushing centuries off his robes: "
                "\"Took your time.\" King Arthur is overjoyed!",
                "gold", "bold")
            p.quests["merlins_crystal"] = "complete"
        else:
            say("The crystal atop the tower shrugs off everything you try. "
                "Only EXCALIBUR will crack it.", "byellow")
        return
    say("You find nothing of interest.")


# ===========================================================================
#  SAVE / LOAD
# ===========================================================================
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")


def serialize(p):
    """Return a plain-dict snapshot of a player (for file or browser saves)."""
    return {"v": 1,     # save-format version, for future migrations
            "name": p.name, "location": p.location, "skills": p.skills,
            "hp": p.hp, "inventory": p.inventory, "bank": p.bank,
            "equipment": p.equipment, "style": p.style,
            "train": getattr(p, "train", "shared"),
            "attack_type": getattr(p, "attack_type", "slash"), "autocast": p.autocast,
            "spellbook": getattr(p, "spellbook", "standard"),
            "prayer_book": getattr(p, "prayer_book", "normal"),
            "quests": p.quests, "members": p.members,
            "prayer_points": p.prayer_points, "equipped_prayers": p.active_prayers,
            "run_energy": p.run_energy, "spec_energy": getattr(p, "spec_energy", 100),
            "cave_wave": getattr(p, "cave_wave", 0),
            "inferno_wave": getattr(p, "inferno_wave", 0),
            "barrows": list(getattr(p, "barrows", [])),
            "barrows_loots": getattr(p, "barrows_loots", 0),
            "actions": getattr(p, "actions", 0),
            "farm": dict(getattr(p, "farm", {})),
            "gardeners": copy.deepcopy(getattr(p, "gardeners", None) or {}),
            "garden_haul": dict(getattr(p, "garden_haul", None) or {}),
            "crops": getattr(p, "crops", 0),
            "house": list(getattr(p, "house", [])),
            "carpentry": dict(_carpentry(p)),
            "home": copy.deepcopy(_home(p)), "blessed": getattr(p, "blessed", 0),
            "potion_kills": dict(getattr(p, "potion_kills", None) or {}),
            "pet": getattr(p, "pet", None),
            "bonfire": getattr(p, "bonfire", None),
            "traps": dict(getattr(p, "traps", {})),
            "gwd_kc": dict(getattr(p, "gwd_kc", {})),
            "task_streak": getattr(p, "task_streak", 0),
            "slayer_task": p.slayer_task,
            "slayer_points": p.slayer_points,
            "achievements": list(getattr(p, "achievements", [])),
            "kills": getattr(p, "kills", 0),
            "kill_log": dict(getattr(p, "kill_log", {})),
            "bosses": list(getattr(p, "bosses", [])),
            "potions_made": getattr(p, "potions_made", 0),
            "tips_seen": list(getattr(p, "tips_seen", [])),
            "seen": sorted(getattr(p, "seen", [])),
            "autoeat": getattr(p, "autoeat", True),
            "unlocks": list(getattr(p, "unlocks", None) or []),
            "auto_off": list(getattr(p, "auto_off", None) or []),
            "kit_base": getattr(p, "kit_base", None),
            "loot_log": dict(getattr(p, "loot_log", None) or {}),
            "log_first": {i: list(v) for i, v in
                          (getattr(p, "log_first", None) or {}).items()},
            "log_last": dict(getattr(p, "log_last", None) or {}),
            "macros": list(getattr(p, "macros", [])),
            "owned": sorted(getattr(p, "owned", ())),
            "kingdom": getattr(p, "kingdom", None)}


def clean_macros(raw):
    """The player's own buttons: [[name, [command, ...]], ...]
    A third item, True, means: carry on when a command fails."""
    out = []
    for m in raw if isinstance(raw, list) else []:
        if not (isinstance(m, (list, tuple)) and len(m) in (2, 3)
                and isinstance(m[1], (list, tuple))):
            continue
        steps = [" ".join(str(c).split())[:120] for c in m[1]]
        steps = [c for c in steps if c][:20]
        if steps:
            out.append([" ".join(str(m[0]).split())[:24] or steps[-1][:24],
                        steps] + ([True] if m[2:] and m[2] is True else []))
    return out[:40]


def deserialize(data):
    """Rebuild a Player from a snapshot dict."""
    p = Player(data["name"])
    p.location = data["location"]
    p.skills = {s: data["skills"].get(s, p.skills[s]) for s in SKILLS}
    p.hp = data["hp"]
    p.inventory = data["inventory"]
    p.bank = data.get("bank", {})
    eq = {slot: None for slot in EQUIP_SLOTS}
    eq.update(data.get("equipment", {}))
    p.equipment = eq
    p.style = data.get("style", "melee")
    p.train = data.get("train", "shared")
    p.attack_type = data.get("attack_type", "slash")
    p.autocast = data.get("autocast", "wind strike")
    p.quests = data.get("quests", {})
    p.members = data.get("members", False)
    p.prayer_points = data.get("prayer_points", 1)
    p.active_prayers = data.get("equipped_prayers", [])
    p.run_energy = data.get("run_energy", 100)
    p.spec_energy = data.get("spec_energy", 100)
    p.cave_wave = data.get("cave_wave", 0)
    p.inferno_wave = data.get("inferno_wave", 0)
    p.spellbook = data.get("spellbook", "standard")
    p.prayer_book = data.get("prayer_book", "normal")
    p.barrows = data.get("barrows", [])
    p.barrows_loots = data.get("barrows_loots", 0)
    p.actions = data.get("actions", 0)
    p.farm = data.get("farm", {})
    p.crops = data.get("crops", 0)
    p.gardeners = data.get("gardeners") or {}
    p.garden_haul = data.get("garden_haul") or {}
    p.house = data.get("house", [])
    p.carpentry = data.get("carpentry")
    p.home, p.blessed = data.get("home"), data.get("blessed", 0)
    p.potion_kills = data.get("potion_kills") or {}
    p.bonfire, p.pet = data.get("bonfire"), data.get("pet")
    p.traps = data.get("traps", {})
    p.gwd_kc = data.get("gwd_kc", {})
    p.task_streak = data.get("task_streak", 0)
    p.slayer_task = data.get("slayer_task", None)
    p.slayer_points = data.get("slayer_points", 0)
    p.achievements = data.get("achievements", [])
    p.kills = data.get("kills", 0)
    p.kill_log = data.get("kill_log", {})
    p.bosses = data.get("bosses", [])
    p.potions_made = data.get("potions_made", 0)
    p.tips_seen = data.get("tips_seen", [])
    p.seen = set(data.get("seen") or [])
    p.seen.add(p.location)
    if not data.get("seen"):
        # older save: seed the cities 'travel' already offers — they're one
        # command away regardless, so 'goto' knowing them spoils nothing
        for room in set(TRAVEL_HUBS.values()):
            r = ROOMS[room]
            if r.get("members") and not p.members:
                continue
            ql = r.get("qlock")
            if ql and p.quests.get(ql[0]) not in ql[1]:
                continue
            p.seen.add(room)
    p.autoeat = data.get("autoeat", True)
    p.kingdom = data.get("kingdom", None)
    p.unlocks = list(data.get("unlocks") or [])
    p.auto_off = list(data.get("auto_off") or [])
    p.kit_base = data.get("kit_base")
    p.macros = clean_macros(data.get("macros", []))
    p.loot_log, p.log_first, p.log_last = (
        dict(data.get(k) or {}) for k in ("loot_log", "log_first", "log_last"))
    for i in [i for i, v in p.log_first.items() if not v[0]]:
        del p.log_first[i]      # credit for owning it, from the log's first day
        p.loot_log.pop(i, None)
    p.owned = set(data.get("owned") or [])
    p.owned.update(p.inventory, p.bank, filter(None, p.equipment.values()), p.log_first)
    if "owned" not in data:         # an older save: quest rewards were yours too
        p.owned.update(i for q, gives in _QUEST_GIVES.items()
                       if p.quests.get(q) == "complete" for i in gives)
    # (quest-story monsters need no restoring: QUEST_SPAWNS derives them
    #  from quest state whenever a room is looked at)
    return p


def cmd_save(p, _a):
    with open(SAVE_PATH, "w") as f:
        json.dump(serialize(p), f, indent=2)
    say(f"Game saved to {os.path.basename(SAVE_PATH)}.", "bgreen")


def load_game():
    if not os.path.exists(SAVE_PATH):
        return None
    with open(SAVE_PATH) as f:
        return deserialize(json.load(f))


def cmd_load(p, _a):
    say("Use 'load' from the title screen. (Loading mid-game not supported here.)")


# ===========================================================================
#  HELP & DISPATCH
# ===========================================================================
def cmd_help(_p, _a):
    banner("Commands")
    groups = {
        "Move": "look (l), go <dir>, n/s/e/w, up/down, "
                "goto <place|bank|ge…> (auto-walk anywhere you've explored), "
                "exits — and Enter on an empty line repeats your last command",
        "Info": "me (character card), stats [skill], inventory (i) [filter], "
                "equipment, quests, examine <item|creature>, bestiary",
        "Combat": "fight [monster], spec (special attack), "
                  "train <attack|strength|defence|shared>, "
                  "style <melee|ranged|magic|stab|slash|crush>, "
                  "autocast <spell>, eat [food], drink [potion], "
                  "autoeat on/off (eat when badly hurt, in auto-fights too)",
        "Gear": "equip <item>, unequip <slot>, "
                "gear <melee|ranged|magic> (wear your best kit + switch "
                "style), drop <item> [n|all]",
        "Skilling": "chop [tree], mine [rock], fish, cook [food], light [logs], "
                    "bury [bones], smelt <bar>, smith <metal> <item>, spin, tan, "
                    "craft <item>, cut <gem>, fletch <bow>, craftrune, "
                    "skillcape <skill>, "
                    "farm <seed> (plant, water, pick), farm (your patches), gardeners, "
                    "saw <logs>, build (your house), home, "
                    "settrap <creature>, check (traps) — "
                    "add a count, or 'all' to go on until you stop: 'mine iron 10', 'cook all'",
        "Magic": "cast <spell> (teleports), alch <item> [n|all], autocast <combat spell>, "
                 "enchant <ring>",
        "Town": "bank, deposit/withdraw <item> [n], shop, buy/sell <item> [n], "
                "ge buy <item> [n], ge sell <item> [n|all]",
        "Quests": "talk, search",
        "System": "save, tutorial, feedback, help, quit",
    }
    for g, c in groups.items():
        say(f"\n{g}:")
        say("  " + c)


GITHUB_ISSUES = "https://github.com/johnhamilto/onlyrunes/issues"


def _intro_tips():
    """A concise getting-started guide for brand-new players."""
    banner("Getting Started", color="bgreen", line_color="green")
    for k, v in [
        ("Move", "type a direction (n/s/e/w) — or tap the arrow buttons. "
                 "'goto <place>' walks anywhere you've been."),
        ("Look", "'look' shows what's here, who's around, and your exits."),
        ("Fight", "'fight chicken' (or tap a creature). Win XP and loot."),
        ("Repeat", "Enter on an empty line repeats your last command — "
                   "great for grinding."),
        ("Progress", "'me' for your character card; 'stats', 'inventory', "
                     "'equipment' for detail."),
        ("Spend", "'bank' to store loot; 'shop' and 'ge' to buy & sell."),
        ("Help", "'help' lists every command; 'tutorial' shows this again."),
    ]:
        print("  " + paint(f"{k}: ", "byellow") + paint(v, "white"))
    print("  " + paint("First goal: ", "bcyan")
          + paint("head west to the cow field, win a few fights, then bank your "
                  "loot and cook the raw beef.", "white"))
    print("  " + paint("⚑ Heads up: ", "byellow")
          + paint("your progress saves in THIS browser only. Type ", "grey")
          + paint("save export", "byellow")
          + paint(" to back it up (vital before switching devices).", "grey"))


def cmd_tutorial(_p, _a):
    _intro_tips()


def cmd_feedback(_p, _a):
    banner("Feedback & Bug Reports", color="bcyan", line_color="teal")
    say("  Found a bug, got stuck, or have an idea? We'd love to hear it!", "white")
    print("  " + paint("Report it here: ", "white")
          + paint(GITHUB_ISSUES, "bcyan", "bold"))
    say("  Tip: include what you were doing and (if you can) your character name.",
        "grey")


def _drop_rarity(chance):
    """Bucket a drop chance into a coloured rarity label."""
    if chance >= 1.0:
        return ("always", "white")
    if chance >= 0.5:
        return ("common", "bgreen")
    if chance >= 0.15:
        return ("uncommon", "bcyan")
    if chance >= 0.04:
        return ("rare", "bmagenta")
    return ("very rare", "gold")


def _examine_monster(p, name):
    m = MONSTERS[name]
    log = getattr(p, "kill_log", {}) or {}
    killed = log.get(name, 0)
    title = name.title()
    if m.get("level"):
        title += f"  —  combat level {m['level']}"
    banner(title, color="bred", line_color="red")
    print("  " + paint(f"Hitpoints {m['hp']}", "bred")
          + paint(f"    Max hit {m['max_hit']}", "white")
          + paint(f"    Attacks with {'/'.join(m.get('atktype', ['crush']))}",
                  "grey"))
    weak = m.get("weakness") or m.get("weak")
    if weak:
        print("  " + paint(f"Weakness: {weak}", "byellow"))
    print("  " + paint(f"Slain: {killed}", "bcyan")
          + (paint("   [members]", "bmagenta") if m.get("members") else "")
          + (paint("   [BOSS]", "bred", "bold") if m.get("boss") else ""))
    page = next((n for n, pg in _log_pages().items() if name in pg["from"]), None)
    if page:
        got = _log_pages()[page]["items"]
        print("  " + paint(f"Collection log: {_log_count(p, got)}/{len(got)} "
                           f"('log {page}')", "bcyan"))
    say("  Drops:", "grey")
    for item, lo, hi, chance in sorted(m["drops"], key=lambda d: -d[3]):
        rlabel, rcolor = _drop_rarity(chance)
        qty = f"{lo}-{hi}" if hi > lo else f"{lo}"
        print("    " + paint(f"{item} ", item_rarity_color(item))
              + paint(f"x{qty}", "grey")
              + paint(f"  ({rlabel})", rcolor))


def cmd_examine(p, arg):
    name = arg.strip().lower()
    if not name:
        say("Examine what? (an item or a creature)")
        return
    if name not in MONSTERS and name not in ITEMS:
        # forgiving lookup: unique substring match (creatures first)
        hits = [m for m in MONSTERS if name in m] or \
               [i for i in ITEMS if name in i]
        if len(hits) == 1:
            name = hits[0]
        elif len(hits) > 1:
            say("Which one? " + ", ".join(sorted(hits)[:8]))
            return
    if name in MONSTERS:
        return _examine_monster(p, name)
    if name not in ITEMS:
        say("No such item or creature to examine.")
        return
    info = ITEMS[name]
    bits = [f"value {info['value']}"]
    if "heal" in info:
        bits.append(f"heals {info['heal']}")
    if "equip" in info:
        eq = info["equip"]
        bits.append("slot " + eq["slot"])
        if eq.get("two_handed"):
            bits.append("two-handed")
        labels = [("astab", "stab"), ("aslash", "slash"), ("acrush", "crush"),
                  ("amagic", "atk-mage"), ("arange", "atk-rng"),
                  ("str", "str"), ("rstr", "rng-str"), ("mdmg", "mage-dmg%"),
                  ("dstab", "def-stab"), ("dslash", "def-slash"),
                  ("dcrush", "def-crush"), ("dmagic", "def-mage"),
                  ("drange", "def-rng"), ("prayer", "prayer")]
        for f, lbl in labels:
            if eq.get(f):
                bits.append(f"{lbl} {eq[f]:+d}")
        for skill, req in eq.get("req", {}).items():
            bits.append(f"needs {skill} {req}")
        if eq.get("quest"):
            bits.append(f"quest-locked: {ALL_QUESTS.get(eq['quest'], eq['quest'])}")
    if info.get("members"):
        bits.append("members")
    say(f"{name}: " + ", ".join(bits))
    sp = SPECIAL_ATTACKS.get(name)
    if sp:
        say(f"  special: {sp['name']} ({sp['cost']}%) — {sp['desc']}", "teal")
    note = EFFECT_NOTES.get(name)
    if note:
        say(f"  effect: {note}", "bmagenta")
    if _log_note(p, name):
        say("  " + _log_note(p, name), "bcyan")
    if name != "coins":
        _say_guide(name)


def cmd_bestiary(p, _a):
    log = {k: v for k, v in (getattr(p, "kill_log", {}) or {}).items() if v > 0}
    total = getattr(p, "kills", 0)
    banner(f"Bestiary  —  {total:,} kills", color="bred", line_color="red")
    if not log:
        say("  You haven't slain anything yet. Go forth and fight!", "grey")
        return
    say(f"  {len(log)} unique creatures slain.", "grey")
    for name, n in sorted(log.items(), key=lambda kv: -kv[1]):
        is_boss = MONSTERS.get(name, {}).get("boss")
        mark = paint(" ☠", "bred") if is_boss else ""
        print("  " + paint(f"{name:22}", "white")
              + paint(f"x{n}", "bcyan") + mark)
    say("\n  Tip: 'examine <creature>' shows stats, weakness and drops.", "grey")


DIRECTIONS = {"n": "north", "s": "south", "e": "east", "w": "west",
              "u": "up", "d": "down"}

def _gear_score(eq, style):
    """How much an equip block helps a combat style (bigger = better)."""
    defsum = sum(eq.get(k, 0) for k in ("dstab", "dslash", "dcrush",
                                        "dmagic", "drange"))
    if style == "ranged":
        return eq.get("arange", 0) * 2 + eq.get("rstr", 0) * 3 + defsum * 0.05 \
            + eq.get("ammo_save", 0) * 10
    if style == "magic":
        return eq.get("amagic", 0) * 3 + eq.get("mdmg", 0) * 2 + defsum * 0.05
    best_atk = max(eq.get("astab", 0), eq.get("aslash", 0), eq.get("acrush", 0))
    return best_atk + eq.get("str", 0) * 2 + defsum * 0.05


def _best_gear_for_style(style):
    """Best-in-slot item per equipment slot for a combat style (ignores reqs)."""
    best, best_score = {}, {}
    for name, info in ITEMS.items():
        eq = info.get("equip")
        slot = eq.get("slot") if eq else None
        if not slot:
            continue
        sc = _gear_score(eq, style)
        if sc <= 0:                       # irrelevant to this style
            continue
        if slot not in best_score or sc > best_score[slot]:
            best_score[slot], best[slot] = sc, name
    if style == "ranged":           # weapon and ammo are chosen as a pair
        pairs = [(w, a) for w in ITEMS if _launcher(w) for a in
                 ([None] if _launcher(w) == "self" else AMMO) if a is None or _fits(w, a)]
        best["weapon"], ammo = max(pairs, key=lambda x: _ranged_value(*x))
        best.pop("ammo", None)
        if ammo:
            best["ammo"] = ammo
    # a two-handed weapon leaves no hand for a shield
    w = best.get("weapon")
    if w and ITEMS[w].get("equip", {}).get("two_handed"):
        best.pop("shield", None)
    return best


def cmd_gear(p, arg):
    """Equip the best kit you're carrying for a style, and switch to it:
    'gear magic'. The one-command loadout swap (free mid-fight, as in OSRS)."""
    want = arg.strip().lower()
    style = {"mage": "magic", "range": "ranged", "ranging": "ranged",
             "melee": "melee", "ranged": "ranged", "magic": "magic"}.get(want)
    if want and not style:
        say("'gear melee', 'gear ranged' or 'gear magic' — equips the best "
            "kit in your pack and switches style.", "grey")
        return
    style = style or p.style

    def wearable(item):
        info = ITEMS.get(item, {})
        eq = info.get("equip")
        if not eq:
            return None
        if info.get("members") and not getattr(p, "members", False):
            return None
        if any(p.lvl(sk) < req for sk, req in eq.get("req", {}).items()):
            return None
        q = eq.get("quest")
        if q and p.quests.get(q) != "complete":
            return None
        return eq
    pool = set(p.inventory) | set(filter(None, p.equipment.values()))
    best = {}
    for item in pool:
        eq = wearable(item)
        if not eq:
            continue
        sc = _gear_score(eq, style)
        if sc <= 0:
            continue
        slot = eq["slot"]
        if slot not in best or sc > best[slot][1]:
            best[slot] = (item, sc)
    if style == "ranged":           # weapon and ammo are chosen as a pair
        best.pop("ammo", None)
        bows = [w for w in pool if _launcher(w) and wearable(w)]
        pairs = [(w, _best_ammo(p, w)) for w in bows]
        pairs = [x for x in pairs if x[1] or _launcher(x[0]) == "self"] or pairs
        if pairs:
            w, ammo = max(pairs, key=lambda x: _ranged_value(*x))
            best["weapon"] = (w, 1)
            if ammo:
                best["ammo"] = (ammo, 1)
    if "weapon" in best and \
            ITEMS[best["weapon"][0]]["equip"].get("two_handed"):
        best.pop("shield", None)            # both hands on the big one
    changes = []
    for slot in EQUIP_SLOTS:                # weapon first: settles 2H/shield
        pick = best.get(slot)
        if not pick or p.equipment.get(slot) == pick[0]:
            continue
        if slot == "ring" and p.equipment.get(slot) == "fused ring":
            continue                        # worth more than any single ring
        if p.equip_item(pick[0], silent=True):
            changes.append(pick[0])
    if changes:
        say("You kit up: " + ", ".join(changes) + ".", "bcyan")
    else:
        say(f"You're already wearing your best {style} kit.", "grey")
    cmd_style(p, style)


def cmd_devmax(p, arg):
    """[beta only] Max all skills + equip best gear for the current style."""
    if not BETA:
        return say("You don't know how to do that. Type 'help'.")
    for s in SKILLS:
        p.skills[s] = _XP_TABLE[99]
    p.members = True
    p.quests = {k: "complete" for k in ALL_QUESTS}   # unlocks quest-gated gear
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    p.run_energy = 100
    # stock every rune so magic always works
    runes = set()
    for sp in SPELLS.values():
        runes.update(sp.get("runes", {}))
    for r in runes:
        if r in ITEMS:
            p.add(r, 100000)
    p.add("giant key")     # so you can reach Obor's lair to test bosses
    # wipe loadout, then equip best-in-slot for the active style
    for slot in list(p.equipment):
        p.equipment[slot] = None
    for slot, item in _best_gear_for_style(p.style).items():
        p.add(item)
        p.equip_item(item, silent=True)
    if p.style == "ranged" and p.equipment.get("ammo"):
        p.add(p.equipment["ammo"], 100000)          # a full quiver
    if p.style == "magic":
        book = getattr(p, "spellbook", "standard")
        combat = [s for s, d in SPELLS.items() if d.get("type") == "combat"
                  and d.get("book", "standard") == book]
        if combat:
            p.autocast = max(combat, key=lambda s: SPELLS[s]["max"])
    banner("DEV MODE", color="bmagenta", line_color="purple")
    say(f"All skills set to 99, members unlocked, all quests complete, best "
        f"{p.style} gear equipped.", "bmagenta", "bold")
    if p.style == "magic":
        say(f"Autocasting {p.autocast}; runes stocked.", "grey")
    elif p.style == "ranged":
        say("Quiver stocked with arrows.", "grey")
    say("Tip: change style with 'style', then run 'maxme' again to re-gear.",
        "grey")
    cmd_equipment(p, "")


def cmd_spawn(p, arg):
    """[beta only] Spawn any item: 'spawn <item> [qty]'."""
    if not BETA:
        return say("You don't know how to do that. Type 'help'.")
    words = arg.strip().lower().split()
    qty = 1
    if words and words[-1].isdigit():
        qty = max(1, int(words[-1]))
        words = words[:-1]
    name = " ".join(words)
    if not name:
        return say("Spawn what? 'spawn <item> [qty]' — any item in the "
                   "game.", "grey")
    if name not in ITEMS:
        near = [i for i in ITEMS if name in i][:6]
        if len(near) == 1:
            name = near[0]
        elif near:
            return say("Which one? " + ", ".join(near), "grey")
        else:
            return say(f"No item called '{name}'.", "grey")
    p.add(name, qty)
    say(f"[dev] Spawned {qty} x {name}.", "bmagenta", "bold")


def cmd_god(p, arg):
    """[beta only] Toggle god mode: hp pinned to full, death refused."""
    if not BETA:
        return say("You don't know how to do that. Type 'help'.")
    p.god = not getattr(p, "god", False)
    if p.god:
        p.hp = p.max_hp
        say("[dev] GOD MODE ON — your hp is pinned to full and death "
            "cannot take you.", "bmagenta", "bold")
    else:
        say("[dev] God mode off. Mortality restored.", "bmagenta")


HANDLERS = {
    "look": cmd_look, "l": cmd_look, "exits": cmd_look,
    "go": cmd_go, "goto": cmd_goto, "walk": cmd_goto,
    "stats": cmd_stats, "skills": cmd_stats,
    "inventory": cmd_inventory, "inv": cmd_inventory, "i": cmd_inventory,
    "equipment": cmd_equipment, "worn": cmd_equipment,
    "equip": cmd_equip, "wield": cmd_equip, "wear": cmd_equip,
    "unequip": cmd_unequip, "remove": cmd_unequip,
    "style": cmd_style, "autocast": cmd_autocast,
    "spec": cmd_spec, "special": cmd_spec,
    "drop": cmd_drop, "discard": cmd_drop,
    "chop": cmd_chop, "cut": cmd_chop,
    "mine": cmd_mine,
    
    "cook": cmd_cook,
    "light": cmd_light, "firemake": cmd_light,
    "bury": cmd_bury,
    "smelt": cmd_smelt, "smith": cmd_smith,
    "spin": cmd_spin, "tan": cmd_tan, "craft": cmd_craft, "craftrune": cmd_craftrune,
    "eat": cmd_eat, "autoeat": cmd_autoeat,
    "gear": cmd_gear, "loadout": cmd_gear, "outfit": cmd_gear,
    "clean": cmd_clean, "brew": cmd_brew, "mix": cmd_brew, "drink": cmd_drink,
    "cast": cmd_cast, "alch": cmd_alch,
    "bank": cmd_bank, "deposit": cmd_deposit, "withdraw": cmd_withdraw,
    "shop": cmd_shop, "store": cmd_shop, "buy": cmd_buy, "sell": cmd_sell,
    "ge": cmd_ge, "exchange": cmd_ge,
    "fight": cmd_fight, "attack": cmd_fight, "kill": cmd_fight,
    "talk": cmd_talk, "search": cmd_search,
    "collect": cmd_collect, "milk": cmd_milk, "pick": cmd_pick,
    "mill": cmd_mill, "shear": cmd_shear,
    "quests": cmd_quests, "quest": cmd_quests, "journal": cmd_quests,
    "achievements": cmd_achievements, "achievement": cmd_achievements,
    "diary": cmd_achievements,
    "examine": cmd_examine, "inspect": cmd_examine,
    "bestiary": cmd_bestiary, "kills": cmd_bestiary, "killlog": cmd_bestiary,
    "map": cmd_map, "automap": cmd_automap, "membership": cmd_membership,
    "pray": cmd_pray, "prayer": cmd_pray, "prayers": cmd_pray,
    "pickpocket": cmd_pickpocket, "thieve": cmd_pickpocket, "steal": cmd_pickpocket,
    "agility": cmd_agility, "lap": cmd_agility, "course": cmd_agility,
    "travel": cmd_travel, "rest": cmd_rest,
    "task": cmd_task, "slayer": cmd_task,
    "save": cmd_save, "load": cmd_load,
    "tutorial": cmd_tutorial, "guide": cmd_tutorial, "intro": cmd_tutorial,
    "feedback": cmd_feedback, "bug": cmd_feedback, "report": cmd_feedback,
    "help": cmd_help, "commands": cmd_help, "?": cmd_help,
    # dev/test only — no-op unless enable_beta() was called (beta/localhost).
    # Hidden from web autocomplete/help even on beta (see web_commands()).
    "maxme": cmd_devmax, "devmax": cmd_devmax, "dev": cmd_devmax,
    "spawn": cmd_spawn, "god": cmd_god, "godmode": cmd_god,
}

# verbs kept out of the web tab-completion list (dev tools; still runnable)
_HIDDEN_VERBS = {"maxme", "devmax", "dev", "spawn", "god", "godmode"}


def _backup_nudge(p):
    """One-time reminder to export a save once a player has some progress."""
    seen = getattr(p, "tips_seen", None)
    if seen is None:
        seen = p.tips_seen = []
    if "backup" in seen:
        return
    if p.combat_level() >= 10 or sum(p.lvl(s) for s in SKILLS) >= 60:
        seen.append("backup")
        print()
        print("  " + paint("⚑ Tip: ", "byellow")
              + paint("you're making progress! Your game saves in this browser "
                      "only — type ", "grey")
              + paint("save export", "byellow")
              + paint(" to back it up so you never lose your character.", "grey"))


# Skilling verbs that repeat: 'mine iron 10', 'cook all', 'bury 5'. The run
# goes on a timer: REPEAT_SECONDS an action, or the speed of your axe or pickaxe.
BATCHABLE = {"chop", "cut", "mine", "fish", "cook", "smelt", "smith", "bury",
             "clean", "tan", "spin", "worship", "alch", "craftrune", "pickpocket",
             "thieve", "agility", "lap", "course", "brew", "mix"}
INSTANT = {"saw", "tan"}    # paid services without XP: the whole order at once
REPEAT_SECONDS = 0.4

_STEP_NOTE = [""]    # a few words from a quiet action for the run's own line
_ATTEMPT = [False]  # did the last command get as far as trying something?


# Seconds per action by tool tier: bronze, iron, steel, (black), mithril,
# adamant, rune, dragon; and the level that lets you use the tool's full speed.
TOOL_SECONDS = (0.6, 0.55, 0.5, 0.5, 0.45, 0.4, 0.35, 0.3)
TOOL_LEVEL = (1, 1, 6, 11, 21, 31, 41, 61)
TOOL_SKILL = {"axe": "woodcutting", "pickaxe": "mining"}


def _best_tool(p, kind):
    """The fastest axe or pickaxe you carry or wield and have the level for."""
    own = [i for i in [*p.inventory, p.equipment.get("weapon")]
           if i and ITEMS.get(i, {}).get("tool") == kind
           and p.lvl(TOOL_SKILL[kind]) >= TOOL_LEVEL[ITEMS[i]["tier"]]]
    return max(own, key=lambda i: ITEMS[i]["tier"], default=None)


def _tool_kind(p, verb, arg):
    if verb == "mine":
        return "pickaxe"
    if verb in ("chop", "cut") and not (arg and _gem_uncut(arg)):
        return "axe"
    return None


def _beat(p):
    """Seconds until the next kill or action of the run in progress."""
    a = getattr(p, "auto", None) or {}
    if a.get("steady"):
        return _steady_beat(p)
    if a.get("repeat") == "fish":
        return _harpoon_seconds(p, a["arg"])
    kind = a.get("repeat") and _tool_kind(p, a["repeat"], a["arg"])
    if not kind:
        return REPEAT_SECONDS
    tool = _best_tool(p, kind)      # one that is above your level works as bronze
    return TOOL_SECONDS[ITEMS[tool]["tier"] if tool else 0]


def _split_count(arg):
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


def _quietly(p, handler, arg):
    """One action without its chatter: (result, what it used, what it made)."""
    global _QUIET
    before = dict(p.inventory)
    _QUIET = True
    try:
        r = handler(p, arg)
    finally:
        _QUIET = False
    return (r, *_changes(p, before))


def _changes(p, before):
    used = {i: q - p.count(i) for i, q in before.items() if p.count(i) < q}
    made = {i: q - before.get(i, 0) for i, q in p.inventory.items()
            if q > before.get(i, 0)}
    return used, made


def _tally(p, used, made, planned=None):
    """'9 left, 214 held': actions until the materials or the planned number
    run out, and how many of the product you own. '' when neither applies."""
    left = [p.count(i) // q for i, q in used.items()]
    if planned is not None:
        left.append(planned)
    out = [f"{min(left):,} left"] if left else []
    item = next((i for i in made if i != "coins"), next(iter(made), None))
    if item:
        banked = p.bank.get(item, 0)
        out.append(f"{p.count(item):,} held"
                   + (f" + {banked:,} banked" if banked else ""))
    return ", ".join(out)


def _summary(p, done, inv0, sk0):
    parts = []
    for item in sorted(set(p.inventory) | set(inv0)):
        d = p.inventory.get(item, 0) - inv0.get(item, 0)
        if d:
            parts.append(f"{'+' if d > 0 else ''}{d:,} {item}")
    for s in SKILLS:
        d = p.skills[s] - sk0.get(s, 0)
        if d:
            parts.append(f"+{int(d):,} {s} xp")
    say(f"({done:,} action{'s' if done != 1 else ''})  "
        + ("  ".join(parts) if parts else "nothing to show for it"), "bcyan")


def _run_instant(p, handler, arg, n):
    """A service that fills the whole order at once."""
    inv0, sk0, done = dict(p.inventory), dict(p.skills), 0
    while n is None or done < n:
        if _quietly(p, handler, arg)[0] is None:
            handler(p, arg)         # again, aloud, to say why it stopped
            break
        done += 1
    if done:
        _ATTEMPT[0] = True
        _summary(p, done, inv0, sk0)


def _start_repeat(p, verb, arg, n):
    p.auto = {"repeat": verb, "arg": arg, "count": n, "done": 0, "tries": 0,
              "used": {}, "hurt": False, "room": p.location,
              "inv": dict(p.inventory), "xp": dict(p.skills)}
    if WEB:
        _auto_step(p)               # the first now; the browser paces the rest
        return
    live = sys.stdout.isatty()
    try:
        while getattr(p, "auto", None):
            _auto_step(p)
            if getattr(p, "auto", None):
                _regen_energy(p)
                if live:
                    time.sleep(_beat(p))
                elif n is None and p.auto["tries"] >= 1000:
                    _repeat_finish(p)       # nobody is there to stop it
    except KeyboardInterrupt:
        _repeat_finish(p)


def _repeat_finish(p, why=""):
    a, p.auto = p.auto, None
    if a["tries"]:
        _summary(p, a["done"] or a["tries"], a["inv"], a["xp"])
    if why:
        say(why, "byellow")


def _repeat_step(p):
    """One action of a repeated skilling command. An action counts when it
    worked or used something up, so 'chop magic 10' ends with ten logs."""
    a = p.auto
    handler, arg = HANDLERS[a["repeat"]], a["arg"]
    if a["hurt"] and p.hp <= p.max_hp * 0.4:
        _eat_up(p)
        if p.hp <= p.max_hp * 0.4:
            _repeat_finish(p, "You stop: badly hurt, and out of food.")
            return
    hp, xp = p.hp, sum(p.skills.values())
    _STEP_NOTE[0] = ""
    r, used, made = _quietly(p, handler, arg)
    if r is None:                   # blocked: no materials, tool or level
        _repeat_finish(p)
        handler(p, arg)             # again, aloud, to say why
        return
    _ATTEMPT[0] = True
    kind = _tool_kind(p, a["repeat"], arg)
    if kind and not a["tries"]:
        print("  " + paint(f"({_best_tool(p, kind) or 'basic tool'}: "
                           f"{_beat(p):g}s an action)", "grey"))
    a["tries"] += 1
    a["used"] = used or a["used"]
    if r or used:
        a["done"] += 1
    planned = None if a["count"] is None else a["count"] - a["done"]
    gained = sum(p.skills.values()) - xp
    got = [_STEP_NOTE[0]] if _STEP_NOTE[0] else []
    got += [f"+{q:,} {i}" for i, q in made.items()]
    if gained:
        got.append(f"+{int(gained):,} xp")
    if p.hp < hp:
        a["hurt"] = True
        got.append(f"-{hp - p.hp} hp ({p.hp}/{p.max_hp})")
    tally = _tally(p, a["used"], made, planned)
    print("  " + paint("  ".join(got) or "no luck", "bcyan" if gained else "grey")
          + (paint(f"  ({tally})", "grey") if tally else ""))
    if planned == 0 or p.location != a["room"] \
            or getattr(p, "combat", None) is not None:
        _repeat_finish(p)


def dispatch(player, raw):
    """Execute a single command line. Returns False if the player quit."""
    raw = raw.strip()
    _ATTEMPT[0] = False
    if getattr(player, "god", False):   # [dev] god mode pins hp to full
        player.hp = player.max_hp
    if not hasattr(player, "seen"):     # you always know where you stand
        player.seen = set()
    player.seen.add(player.location)
    if getattr(player, "auto", None) is not None:
        if not raw or " ".join(raw.lower().split()) == player.auto.get("cmd"):
            if player.auto.get("steady"):
                return True             # walking and resting cannot be hurried
            _auto_step(player)          # Enter or the same again: hurry it along
            _regen_energy(player)
            _check_achievements(player)
            return True
        if player.auto.get("repeat") or player.auto.get("steady"):
            (_steady_stop if player.auto.get("steady") else _repeat_finish)(player)
            if raw.lower() == "stop":
                return True
    if getattr(player, "auto", None) is not None:
        player.auto = None
        say("(You break off the auto-fight.)", "byellow")
        if raw.lower() == "stop":       # just stand down
            return True
    # interactive combat captures every command (Enter = attack); quit still works
    if getattr(player, "combat", None) is not None:
        if raw.lower() in ("quit", "exit", "q"):
            say("Farewell, adventurer. May your bank be ever full.", "gold")
            return False
        combat_action(player, raw)
        _regen_energy(player)
        _check_achievements(player)
        _backup_nudge(player)
        return True
    if not raw:                         # empty Enter repeats your last command
        raw = getattr(player, "last_cmd", "")
        if not raw:
            return True
        say(f"(again: {raw})", "grey")
    parts = raw.split(maxsplit=1)
    verb = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""
    whole = " ".join(raw.lower().split())
    alch = re.match(r"(?:cast )?(high|low)(?: alch(?:emy)?)?(?: (.*))?$", whole)
    if alch and "alch" in whole and alch[2]:    # 'cast high alchemy steel bar all'
        verb, arg = "alch", f"{alch[1]} {alch[2]}"
    if " " in whole and whole in ROOMS[player.location]["exits"]:
        verb, arg = whole, ""           # an exit of two words: 'frozen door'
    if verb in ("quit", "exit", "q"):
        say("Farewell, adventurer. May your bank be ever full.", "gold")
        return False
    if verb in DIRECTIONS or verb in ROOMS[player.location]["exits"] \
            or verb in HANDLERS:
        player.last_cmd = raw           # something real: remember it for Enter
    if verb in DIRECTIONS:
        cmd_go(player, DIRECTIONS[verb])
    elif verb in ROOMS[player.location]["exits"]:
        cmd_go(player, verb)
    else:
        handler = HANDLERS.get(verb)
        if handler:
            if verb in BATCHABLE:
                barg, n = _split_count(arg)
                if n == 1:
                    before = dict(player.inventory)
                    done = handler(player, barg)
                    if done is False:
                        _ATTEMPT[0] = True      # tried, but out of luck
                    if done is not None and (verb != "build" or any(
                            barg in f for f in FURNITURE)):
                        tally = _tally(player, *_changes(player, before))
                        if tally:
                            print("  " + paint(f"({tally})", "grey"))
                elif verb in INSTANT:
                    _run_instant(player, handler, barg, n)
                else:
                    _start_repeat(player, verb, barg, n)
            else:
                handler(player, arg)
        else:
            close = difflib.get_close_matches(
                verb, list(HANDLERS) + list(ROOMS[player.location]["exits"]),
                n=1, cutoff=0.65)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            say(f"You don't know how to do that.{hint} Type 'help'.")
    if getattr(player, "auto", None) is not None:
        player.auto["cmd"] = " ".join(raw.lower().split())
    # every action slowly restores run energy
    if verb != "rest":
        _regen_energy(player)
    _check_achievements(player)
    _backup_nudge(player)
    return True


def run(player, greet=True):
    if greet:
        print(paint(f"\nWelcome to Gielinor, {player.name}! ", "bgreen", "bold")
              + paint("Type 'help' for commands.", "grey"))
        _intro_tips()
        print()
        cmd_look(player, "")
    while True:
        try:
            raw = input(paint("\n> ", "bgreen", "bold"))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not dispatch(player, raw):
            break


def main():
    show_art(LOGO, "gold")
    print(paint("        Adventures in Gielinor".center(78), "bgreen"))
    print(paint("   A love letter to Old School RuneScape".center(78),
                "grey"))
    rule("brown")
    player = None
    if os.path.exists(SAVE_PATH):
        choice = input(paint("\nA saved game exists. Load it? (y/n) ",
                             "byellow")).strip().lower()
        if choice.startswith("y"):
            player = load_game()
            _resume_summary(player)
            run(player, greet=False)
            return
    name = input(paint("\nWhat is your name, adventurer? ",
                       "bcyan")).strip() or "Guest"
    run(Player(name))


# ===========================================================================
#  JOURNEYS: walking takes time, and Agility is what shortens it
# ===========================================================================
# 'goto' and 'travel' move one room per beat. Running is quick but uses run
# energy; without energy you walk. Agility lowers what each room costs and
# speeds up recovery, so at 99 you never have to walk. Teleports are instant.
RUN_SECONDS = 0.25
WALK_SECONDS = 1.0
REST_PER_BEAT = 10


def _step_energy(p):
    """Run energy for one room: 8 at Agility 1, 3 at 99."""
    return (8 - 5 * (min(99, p.lvl("agility")) - 1) / 98) \
        * (0.75 if _has_upgrade(p, "practice beams") else 1) \
        * (0.75 if _cape(p, "agility") else 1) * (1 - _graceful(p))


def _energy_regen(p):
    """Run energy back per action: 1 at Agility 1, 3 at 99."""
    return (1 + 2 * (min(99, p.lvl("agility")) - 1) / 98) * (1 + _graceful(p))


def _free_travel(p):
    return _house_perk(p, "jewellery box")


def _can_run(p):
    return getattr(p, "run_energy", 100) >= _step_energy(p)


def _road_length(start, end):
    """Rooms between two places by the shortest road, locked or not."""
    dist, todo = {start: 0}, [start]
    for room in todo:
        for to in ROOMS[room]["exits"].values():
            if to in ROOMS and to not in dist:
                dist[to] = dist[room] + 1
                todo.append(to)
    return dist.get(end, 12)


def _leave_runs(p):
    """Walking away from a wave fight abandons it."""
    if p.location == "fight_caves" and getattr(p, "cave_wave", 0):
        p.cave_wave = 0
        say("You leave the Fight Caves — your run is abandoned.", "byellow")
    if ROOMS[p.location].get("inferno") and getattr(p, "inferno_wave", 0):
        p.inferno_wave = 0
        say("You leave the Inferno — your run is abandoned.", "byellow")


def _arrive(p, room):
    p.location = room
    cmd_look(p, "")
    _ambient(p)
    _maybe_ambush(p)


def _steady_run(p, job):
    """Start something that goes at its own pace: Enter does not hurry it."""
    p.auto = dict(job, steady=True)
    if WEB:
        _auto_step(p)
        return
    live = sys.stdout.isatty()
    try:
        while getattr(p, "auto", None):
            _auto_step(p)
            if getattr(p, "auto", None):
                _regen_energy(p)
                if live:
                    time.sleep(_beat(p))
    except KeyboardInterrupt:
        _steady_stop(p)


def _start_journey(p, path=None, hub=None):
    left = len(path) if path else _road_length(p.location, hub)
    end = hub
    if path:
        end = p.location
        for d in path:
            end = ROOMS[end]["exits"][d]
    if left > 1:
        runs = _can_run(p)
        say(f"You set off for {ROOMS[end]['name']}, {left} rooms away"
            + ("." if runs else ", on foot: you are out of breath."), "bgreen")
        tele = _teleport_for(end)
        if tele and path and p.lvl("magic") >= SPELLS[tele]["lvl"]:
            say(f"  ('cast {tele}' is instant)", "grey")
    _steady_run(p, {"journey": True, "path": list(path or []), "hub": hub,
                    "left": left, "crumbs": []})


def _journey_step(p):
    a = p.auto
    ran = _can_run(p)
    if ran:
        p.run_energy = max(0, getattr(p, "run_energy", 100) - _step_energy(p))
    a["left"] -= 1
    if a["hub"]:
        if a["left"] > 0:
            _journey_line(p, a, ran, "")
            return
        p.auto = None
        _leave_runs(p)
        _arrive(p, a["hub"])
        return
    d = a["path"].pop(0)
    before, coins = p.location, p.count("coins")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_go(p, d)
    if p.location == before:                # a locked or tolled door said no
        p.auto = None
        if a["crumbs"]:
            say("You walk: " + " → ".join(a["crumbs"]) + " …and stop short.", "bcyan")
        print(buf.getvalue(), end="")
        return
    a["crumbs"].append(d)
    fight = getattr(p, "combat", None) is not None
    if fight or p.count("coins") < coins:   # an ambush, or a door that took coins
        print(buf.getvalue(), end="")
    if fight:
        p.auto = None
    elif a["left"] > 0:
        _journey_line(p, a, ran, ROOMS[p.location]["name"])
    else:
        p.auto = None
        say("You walk: " + " → ".join(a["crumbs"]) + ".", "bcyan")
        cmd_look(p, "")


def _journey_line(p, a, ran, where):
    if WEB or sys.stdout.isatty():
        print("  " + paint(f"{'run' if ran else 'walk'}: {where + ', ' if where else ''}"
                           f"{a['left']} to go", "grey" if ran else "byellow")
              + paint(f"  ({int(p.run_energy)} energy)", "grey"))


def _rest_step(p):
    p.run_energy = min(100, getattr(p, "run_energy", 100) + REST_PER_BEAT * (1 + _graceful(p)))
    if p.run_energy >= 100:
        p.auto = None
        say("You are rested: run energy is back to 100.", "bgreen")


def _steady_step(p):
    (_journey_step if p.auto.get("journey") else _rest_step)(p)


def _steady_stop(p):
    a, p.auto = p.auto, None
    if a.get("journey") and a["hub"]:
        say(f"You turn back. You are still in {ROOMS[p.location]['name']}.", "byellow")
    elif a.get("journey"):
        say(f"You stop in {ROOMS[p.location]['name']}.", "byellow")
    else:
        say(f"You get up. Run energy: {int(p.run_energy)}/100.", "byellow")


def _steady_beat(p):
    if not p.auto.get("journey"):
        return REPEAT_SECONDS
    return RUN_SECONDS if _can_run(p) else WALK_SECONDS


# Old School's other city teleports, now that they save time.
SPELLS.update({
    "house teleport": {"type": "tele", "dest": "your_house", "lvl": 40, "xp": 30,
                       "runes": {"air rune": 1, "earth rune": 1, "law rune": 1}},
    "camelot teleport": {"type": "tele", "dest": "seers_village", "lvl": 45,
                         "xp": 55.5, "runes": {"air rune": 5, "law rune": 1}},
    "ardougne teleport": {"type": "tele", "dest": "ardougne", "lvl": 51, "xp": 61,
                          "runes": {"water rune": 2, "law rune": 2}},
    "watchtower teleport": {"type": "tele", "dest": "yanille", "lvl": 58, "xp": 68,
                            "runes": {"earth rune": 2, "law rune": 2}},
    "trollheim teleport": {"type": "tele", "dest": "trollheim", "lvl": 61, "xp": 68,
                           "runes": {"fire rune": 2, "law rune": 2}},
})
# ===========================================================================
#  WEB / BROWSER API  (driven by index.html via Pyodide)
# ===========================================================================
# These let JavaScript run the game one command at a time, capturing the
# coloured (ANSI) text output so xterm.js can render it in the browser.

def enable_web():
    """Force ANSI colour on (Pyodide stdout is not a TTY) + enable web anims."""
    global COLOR, WEB
    COLOR = True
    WEB = True


def enable_beta():
    """Unlock dev/test-only commands (the browser calls this on beta/localhost)."""
    global BETA
    BETA = True


def _capture(fn, *args, **kwargs):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args, **kwargs)
    return buf.getvalue()


def web_logo():
    """Splash logo + tagline for the title screen."""
    def _show():
        show_art(LOGO, "gold")
        print(paint("        Adventures in Gielinor".center(78), "bgreen"))
        print(paint("   A love letter to Old School RuneScape".center(78),
                    "grey"))
        rule("brown")
    return _capture(_show)


def web_welcome(player):
    """Welcome line + getting-started guide + room, for a brand-new session."""
    def _show():
        print(paint(f"\nWelcome to Gielinor, {player.name}! ", "bgreen", "bold")
              + paint("New here? This will get you going:", "grey"))
        _intro_tips()
        print()
        cmd_look(player, "")
    return _capture(_show)


def _next_goal(p):
    """The game's living compass: one suggestion matched to where you are.
    Ordered from first steps to the end of everything."""
    qp = quest_points(p)
    cb = p.combat_level()
    done = {k for k in ALL_QUESTS if _q(p, k) == "complete"}
    if getattr(p, "kills", 0) == 0:
        return ("Win your first fight — cows and chickens graze west of "
                "Lumbridge. ('fight cow')")
    if _q(p, "cooks_assistant") == "not_started":
        return ("Start your first quest: the Cook is fretting in Lumbridge "
                "Castle. ('talk')")
    if cb < 12:
        return ("Train your combat on the goblins in Lumbridge Forest — "
                "'fight goblin auto' handles a few at once.")
    if max(p.lvl(s) for s in ("woodcutting", "mining", "fishing")) < 15:
        return ("Pick up a trade: chop trees, mine rocks or fish — and "
                "repeat the work ('mine copper 10', 'fish all').")
    if len(done) < 3:
        return ("Work your quest journal — 'quests' shows where every story "
                "starts and what to do next.")
    if cb < 25:
        return ("The Stronghold of Security under Barbarian Village is "
                "made for your level — and Al Kharid's mine pays well.")
    if qp < 12:
        return (f"Earn 12 quest points ({qp} so far) — the Champions' Guild "
                "and the Black Knights' Fortress both demand a proven "
                "adventurer.")
    if _q(p, "dragon_slayer") != "complete":
        return ("DRAGON SLAYER awaits — speak to the Guildmaster at the "
                "Champions' Guild and earn the right to rune armour. "
                "('quests' tracks each step)")
    if not getattr(p, "members", False):
        return ("The members' world is open in this tribute — type "
                "'membership' and the map doubles.")
    if p.lvl("slayer") < 20:
        return ("Take a slayer task from Vannaka in Edgeville — focused "
                "kills, bonus xp, and points for the reward shop.")
    if cb < 70:
        return ("Push toward combat 70 — green dragons in the Wilderness "
                "and the Giant Mole under Falador Park are worthy prey.")
    if p.lvl("attack") + p.lvl("strength") >= 130 and \
            not any(p.has(d) or d in p.equipment.values()
                    or d in getattr(p, "bank", {}) for d in DEFENDER_ORDER):
        return ("The Warriors' Guild in Burthorpe will weigh your arm now "
                "— its cyclopes yield DEFENDERS, tier by tier up to rune.")
    if "obor" not in getattr(p, "bosses", []):
        return ("A giant key sometimes drops from hill giants — Obor waits "
                "behind the locked door in Edgeville Dungeon.")
    if _q(p, "priest_in_peril") != "complete":
        return ("King Roald in Varrock Palace has work east of the Salve — "
                "Morytania (and the Barrows) lie beyond.")
    if getattr(p, "barrows_loots", 0) == 0:
        return ("Six brothers stir beneath the Barrows mounds in Morytania. "
                "Bring a spade, food, and prayers.")
    if p.lvl("slayer") < 60:
        return ("The Slayer Tower rises over Canifis \u2014 three floors of "
                "horrors, and masters in Taverley, Edgeville and Brimhaven "
                "to send you up them.")
    if "tztok-jad" not in getattr(p, "bosses", []):
        return ("The Fight Caves smoulder in the Karamja volcano — seven "
                "waves, then TzTok-Jad, then the fire cape.")
    if not all(g in getattr(p, "bosses", []) for g in
               ("general graardor", "kree'arra", "k'ril tsutsaroth",
                "commander zilyana")):
        return ("The God Wars rage beneath the deep Wilderness ('chasm') — "
                "four generals, four godswords.")
    if "kalphite queen" not in getattr(p, "bosses", []):
        return ("Beneath the Kharidian sands the Kalphite Queen waits in "
                "two bodies \u2014 bring crush weapons, waterskins, and "
                "nerve ('south' from Al Kharid).")
    if not all(k in getattr(p, "bosses", []) for k in
               ("dagannoth rex", "dagannoth prime", "dagannoth supreme")):
        return ("Three Kings circle beneath Waterbirth Island \u2014 magic "
                "fells Rex, arrows fell Prime, steel fells Supreme, and "
                "their rings have no equal. (Fremennik Trials first \u2014 "
                "Rellekka, north of Seers')")
    if "the nightmare" not in getattr(p, "bosses", []):
        return ("Slepe has stopped waking \u2014 beneath its cathedral THE "
                "NIGHTMARE drinks the town's dreams. Crush weapons bite "
                "deepest. (east of Canifis, then south)")
    if not all(w in getattr(p, "bosses", []) for w in
               ("callisto", "venenatis", "vet'ion", "corporeal beast")):
        return ("The WARLORDS of the western Wilderness hold rings, wards "
                "and the dragon pickaxe \u2014 and the Corporeal Beast falls "
                "only to SPEARS. ('wastes' off the deep Wilderness)")
    if p.lvl("slayer") >= 87 and not all(
            b in getattr(p, "bosses", []) for b in
            ("kraken", "cerberus", "abyssal sire", "grotesque guardians",
             "thermonuclear smoke devil")):
        return ("Your slayer mastery opens five lairs \u2014 the Kraken's "
                "cove, Cerberus' gate, Pollnivneach's smoking well, the "
                "tower's rift and its roof. Trident, boots and the occult "
                "await.")
    if _q(p, "dragon_slayer_2") != "complete":
        return ("DRAGON SLAYER II calls \u2014 Dallas Jones digs at Fossil "
                "Island (sail from Port Phasmatys). Hunt the metal dragons "
                "of Lithkren, then face Galvek on the shore of Ungael.")
    if "vorkath" not in getattr(p, "bosses", []):
        return ("VORKATH, the undead dragon, waits in the crater on Ungael "
                "\u2014 a dragonfire ward and a dragon-hunter weapon turn the "
                "fight. Mind the zombified spawn.")
    if _q(p, "song_of_the_elves") != "complete":
        return ("SONG OF THE ELVES \u2014 brave the Underground Pass west of "
                "Ardougne ('pass'): Eluned waits in Isafdar, and the "
                "Fragment of Seren bars the crystal city.")
    if "crystalline hunllef" not in getattr(p, "bosses", []):
        return ("Prifddinas is open \u2014 descend into THE GAUNTLET and face "
                "the Crystalline Hunllef for the blade of saeldor. "
                "(Zalcano's mine pays miners too.)")
    if _q(p, "recipe_for_disaster") != "complete":
        return ("RECIPE FOR DISASTER \u2014 the Culinaromancer has frozen the "
                "Duke's banquet. Gypsy Aris waits at Lumbridge Castle "
                "(40 QP required); the BARROWS GLOVES wait at dessert.")
    if "tzkal-zuk" not in getattr(p, "bosses", []):
        return ("The INFERNO smoulders beneath Mor Ul Rek ('city' in the "
                "volcano) \u2014 wear your fire cape in, survive eight waves, "
                "and TzKal-Zuk guards the infernal cape at the bottom.")
    if "nex" not in getattr(p, "bosses", []):
        return ("NEX stirs in the frozen prison beneath the God Wars "
                "('prison') \u2014 slay 40 Ancient followers to open her "
                "door, then four phases for the Torva armour.")
    if _q(p, "theatre_of_blood") != "complete":
        return ("THE THEATRE OF BLOOD \u2014 Verzik Vitur runs three acts of "
                "blood magic at Ver Sinhaza (east of Port Phasmatys). The "
                "SCYTHE OF VITUR waits at the finale.")
    if not any(p.base_lvl(s) >= 99 for s in SKILLS):
        return ("Chase your first level 99 — the Wise Old Man in Draynor "
                "sells the cape to prove it.")
    mastered = sum(1 for s in SKILLS if p.base_lvl(s) >= 99)
    if mastered < len(SKILLS):
        return (f"{mastered}/{len(SKILLS)} skills mastered. The grind is "
                "the destination.")
    return ("You have conquered Gielinor — every god, every skill, every "
            "story. Thank you for playing.")


def cmd_goal(p, _a):
    banner("Next Up", color="bcyan", line_color="teal")
    say("  " + _next_goal(p), "bcyan")
    say("  ('quests', 'me' and 'stats' for the full picture)", "grey")


def cmd_stop(p, _a):
    say("Nothing left to stop.", "grey")


HANDLERS["stop"] = cmd_stop
HANDLERS["goal"] = cmd_goal
HANDLERS["goals"] = cmd_goal
HANDLERS["hint"] = cmd_goal


def _resume_summary(player):
    """Print a 'welcome back' status block + current room (shared web/CLI)."""
    done = sum(1 for s in player.quests.values() if s == "complete")
    total_lvl = sum(player.lvl(s) for s in SKILLS)
    banner(f"Welcome back, {player.name}!", color="gold")
    print("  " + paint("Combat level ", "white")
          + paint(str(player.combat_level()), "byellow", "bold")
          + paint("    Hitpoints ", "white")
          + bar_meter(player.hp, player.max_hp, 16)
          + paint(f"    Coins: {player.coins:,}", "gold"))
    print("  " + paint(f"Total level: {total_lvl}", "white")
          + paint(f"    Quests completed: {done}", "bmagenta")
          + paint(f"    Style: {player.style}", "grey"))
    print("  " + paint("You were last at: ", "grey")
          + paint(ROOMS[player.location]["name"], "bcyan", "bold"))
    print("  " + paint("Next up: ", "bcyan", "bold")
          + paint(_next_goal(player), "bcyan"))
    print()
    cmd_look(player, "")


def web_resume(player):
    """Status summary + location, shown when a saved game is loaded."""
    return _capture(_resume_summary, player)


def web_command(player, line):
    """Run one command; return JSON {text, alive, auto, failed} for the
    browser. 'failed' tells the command box to keep what was typed."""
    buf = io.StringIO()
    before, hp = _progress(player), player.hp
    fighting = getattr(player, "combat", None) is not None
    with contextlib.redirect_stdout(buf):
        alive = dispatch(player, line)
    failed = bool(alive) and _command_failed(
        player, line, before, hp, fighting, _ATTEMPT[0], buf.getvalue())
    return json.dumps({"text": buf.getvalue(), "alive": alive,
                       "auto": getattr(player, "auto", None) is not None,
                       "beat": int(_beat(player) * 1000),
                       "steady": bool((getattr(player, "auto", None) or {}).get("steady")), "failed": failed})


def web_autostep(player):
    """One autopilot kill or repeated action, browser-paced. Same shape as web_command."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _auto_step(player)
        _regen_energy(player)
        _check_achievements(player)
    return json.dumps({"text": buf.getvalue(), "alive": True,
                       "auto": getattr(player, "auto", None) is not None,
                       "beat": int(_beat(player) * 1000),
                       "steady": bool((getattr(player, "auto", None) or {}).get("steady"))})


def web_status(player):
    """Compact live status for the browser status bar (HUD)."""
    drain = getattr(player, "stat_drain", {}) or {}
    m = getattr(player, "combat", None)
    enemy = None
    if m:
        enemy = {"name": m["name"], "hp": max(0, m["cur"]), "max": m["hp"],
                 "level": m.get("level")}
    return json.dumps({
        "name": player.name,
        "combat": player.combat_level(),
        "hp": player.hp,
        "max_hp": player.max_hp,
        "coins": player.coins,
        "total": sum(player.lvl(s) for s in SKILLS),
        "location": ROOMS[player.location]["name"],
        "style": player.style,
        "stance": getattr(player, "attack_type", "slash"),
        "energy": int(getattr(player, "run_energy", 100)),
        "spec": int(getattr(player, "spec_energy", 100)),
        "members": bool(getattr(player, "members", False)),
        "prayer": int(getattr(player, "prayer_points", 0)),
        "prayer_max": player.prayer_max(),
        "in_combat": m is not None,
        "enemy": enemy,
        "poison": int(getattr(player, "poison", 0)),
        "frozen": bool(getattr(player, "frozen", False)),
        "drain": max(drain.values()) if drain else 0,
        "exits": _room_exits(player),
    })


def _room_exits(player):
    """Ordered list of the current room's exits, for clickable nav buttons."""
    ex = ROOMS[player.location].get("exits", {})
    order = ["north", "east", "south", "west", "up", "down"]
    return [d for d in order if d in ex] + [d for d in ex if d not in order]


def web_commands():
    """Sorted command verbs for the browser's tab-completion / history."""
    verbs = set(HANDLERS) | set(DIRECTIONS)
    # dev tools stay runnable on beta but are hidden from autocomplete/help
    verbs -= _HIDDEN_VERBS
    verbs.discard("?")
    return json.dumps(sorted(verbs))


def web_panel(player):
    """Live sidebar data: goal, slayer standing, farm patches, traps."""
    task = getattr(player, "slayer_task", None)
    patches = []
    for pid, crop in sorted(getattr(player, "farm", {}).items()):
        room, ptype = pid.split(":")
        ready, left = _patch_state(player, crop)
        patches.append({"place": ROOMS[room]["name"], "type": ptype,
                        "crop": _crop_name(crop["seed"]),
                        "ready": ready, "left": left})
    traps = []
    for slot in sorted(getattr(player, "traps", {}), key=int):
        info = player.traps[slot]
        trap, lvl, spring, xp, loot = HUNT[info["creature"]]
        elapsed = getattr(player, "actions", 0) - info["at"]
        traps.append({"creature": info["creature"],
                      "ready": elapsed >= spring,
                      "left": max(0, spring - elapsed)})
    return json.dumps({
        "goal": _next_goal(player),
        "task": ({"monster": task["monster"], "amount": task["amount"],
                  "remaining": task["remaining"]}
                 if task and task.get("remaining", 0) > 0 else None),
        "streak": getattr(player, "task_streak", 0),
        "points": getattr(player, "slayer_points", 0),
        "patches": patches,
        "traps": traps,
    })


def web_room_actions(player):
    """Interactable entities in the current room, for clickable UI chips."""
    # in interactive combat, show the combat moves instead of room entities
    if getattr(player, "combat", None) is not None:
        m = player.combat
        foods = _foods(player)
        pots = [i for i in [_handy_potion(player, m)] if i]
        acts = [{"label": "Attack", "cmd": "attack"}]
        sp = SPECIAL_ATTACKS.get(player.equipment.get("weapon"))
        if sp:
            e = int(getattr(player, "spec_energy", 100))
            acts.append({"label": f"⚡ {sp['name']} ({e}%)", "cmd": "spec"})
        if foods:
            acts.append({"label": "Eat " + foods[0].replace("saradomin ", ""), "cmd": f"eat {foods[0]}"})
        if pots:
            acts.append({"label": "Drink " + pots[0].replace(" potion", ""), "cmd": f"drink {pots[0]}"})
        acts.append({"label": "Pray", "cmd": "pray"})
        acts.append({"label": "Examine", "cmd": f"examine {m['name']}"})
        acts.append({"label": "Flee", "cmd": "flee"})
        return json.dumps([{"name": f"fighting {m['name']}", "kind": "monster",
                            "actions": acts}])
    r = _room_view(player)
    out = []
    for m in _room_monsters(player):
        boss = MONSTERS[m].get("boss")      # bosses: auto after enough kills
        out.append({"name": m, "kind": "monster", "actions": [
            {"label": "Attack", "cmd": f"fight {m}"}]
            + ([{"label": "Auto ×5", "cmd": f"fight {m} auto 5"}]
               if not boss or not _boss_auto_block(player, m) else [])
            + ([{"label": "Auto all", "cmd": f"fight {m} auto all"}]
               if not boss or not _boss_auto_block(player, m) else [])
            + [{"label": "Examine", "cmd": f"examine {m}"}]})
    for t in r.get("trees", []):
        label = "tree" if t == "tree" else f"{t} tree"
        out.append({"name": label, "kind": "tree",
                    "actions": [{"label": "Chop", "cmd": f"chop {t}"},
                                {"label": "All", "cmd": f"chop {t} all"}]})
    for rock in r.get("rocks", []):
        out.append({"name": f"{rock} rocks", "kind": "rock",
                    "actions": [{"label": "Mine", "cmd": f"mine {rock}"},
                                {"label": "All", "cmd": f"mine {rock} all"}]})
    if r.get("fish_tools"):
        out.append({"name": "fishing spot", "kind": "fish",
                    "actions": [{"label": "Fish", "cmd": "fish"},
                                {"label": "All", "cmd": "fish all"}]})
    npc = r.get("npc")
    if npc:
        keys = npc if isinstance(npc, list) else [npc]
        for k in keys:
            nm = NPC_NAMES.get(k, "someone to talk to")
            out.append({"name": nm, "kind": "npc", "actions": [
                {"label": "Talk", "cmd": f"talk {nm}" if len(keys) > 1
                 else "talk"}]})
    for tgt in r.get("pickpocket", []):
        out.append({"name": tgt, "kind": "npc",
                    "actions": [{"label": "Pickpocket", "cmd": f"pickpocket {tgt}"}]})
    for stall in r.get("stalls", []):
        out.append({"name": stall, "kind": "gather",
                    "actions": [{"label": "Steal", "cmd": f"steal {stall}"}]})
    for item in r.get("pick", []):
        out.append({"name": item, "kind": "gather",
                    "actions": [{"label": "Pick", "cmd": f"pick {item}"}]})
    out += _farm_actions(player)
    if r.get("agility_course"):
        out.append({"name": "obstacle course", "kind": "gather",
                    "actions": [{"label": "Run a lap", "cmd": "agility"}]})
    if r.get("fight_caves"):
        if getattr(player, "cave_wave", 0):
            out.append({"name": f"wave {player.cave_wave}", "kind": "monster",
                        "actions": [{"label": "Next wave", "cmd": "next"}]})
        else:
            out.append({"name": "the Fight Caves", "kind": "monster",
                        "actions": [{"label": "Challenge", "cmd": "challenge"}]})
    if r.get("inferno"):
        if getattr(player, "inferno_wave", 0):
            out.append({"name": f"wave {player.inferno_wave}",
                        "kind": "monster",
                        "actions": [{"label": "Next wave", "cmd": "next"}]})
        else:
            out.append({"name": "the Inferno", "kind": "monster",
                        "actions": [{"label": "Challenge", "cmd": "challenge"}]})
    if player.location == "edgeville" and getattr(player, "members", False):
        out.append({"name": "slayer rewards", "kind": "npc",
                    "actions": [{"label": "Browse", "cmd": "slayerbuy"}]})
    if r.get("barrows"):
        slain = set(getattr(player, "barrows", []))
        left = [b for b in BROTHERS if b not in slain]
        if left:
            nm = left[0].split(" ")[0]
            out.append({"name": f"burial mounds ({len(left)} left)",
                        "kind": "monster",
                        "actions": [{"label": f"Dig ({nm})", "cmd": "dig"}]
                        + ([{"label": "Auto", "cmd": "dig auto"}]
                           if not any(_boss_auto_block(player, b) for b in left)
                           else [])})
        else:
            out.append({"name": "the crypt chest", "kind": "gather",
                        "actions": [{"label": "Loot chest", "cmd": "loot"}]})
    # location-specific gathering
    specials = {
        "lumbridge_farm": [
            ("chicken coop", [("Collect egg", "collect")]),
            ("cow", [("Milk", "milk")]),
            ("wheat field", [("Pick", "pick")]),
            ("sheep", [("Shear", "shear")]),
        ],
        "cow_field": [("sheep", [("Shear", "shear")])],
        "windmill": [("hopper", [("Mill flour", "mill")])],
    }
    for name, acts in specials.get(player.location, []):
        out.append({"name": name, "kind": "gather",
                    "actions": [{"label": lbl, "cmd": cmd} for lbl, cmd in acts]})
    if getattr(player, "members", False):
        out += _carpentry_actions(player) + _ava_actions(player)
    # services
    svc = [("bank", "Bank", "bank"), ("shop", "Shop", "shop"),
           ("ge", "Grand Exchange", "ge"), ("range", "Cook", "cook"),
           ("furnace", "Smelt", "smelt"), ("anvil", "Smith", "smith"),
           ("spinning_wheel", "Spin", "spin"), ("tanner", "Tan", "tan")]
    for flag, label, cmd in svc:
        if r.get(flag):
            out.append({"name": label, "kind": "service",
                        "actions": [{"label": label, "cmd": cmd}]})
    if r.get("prayer_altar"):
        out.append({"name": "prayer altar", "kind": "service",
                    "actions": [{"label": "Recharge prayer", "cmd": "pray recharge"}]})
    if player.location in set(TRAVEL_HUBS.values()):
        out.append({"name": "rest spot", "kind": "service",
                    "actions": [{"label": "Rest (restore energy)", "cmd": "rest"}]})
    return json.dumps(out)


def _carpentry_actions(p):
    """Page buttons for the sawmill, your house and the contract offices."""
    out = []
    if p.location == "sawmill":
        out = [{"name": logs, "kind": "gather",
                "actions": [{"label": "Saw all", "cmd": f"saw {logs} all"}]}
               for logs in _SAW if p.has(logs)]
    elif p.location == "your_house":
        can = [(xp, n) for n, (lvl, mats, xp, _d) in FURNITURE.items()
               if p.lvl("construction") >= lvl
               and all(p.has(i, q) for i, q in mats.items())]
        out = [{"name": "your house", "kind": "service", "actions":
                [{"label": "Plans", "cmd": "build"}]
                + ([{"label": f"Build {max(can)[1]}s",
                     "cmd": f"build {max(can)[1]} all"}] if can else [])}] + _home_actions(p)
    elif p.location in CARPENTERS:
        job = _carpentry(p)["job"]
        act = ("New job", "contract new") if not job else \
            ("Fix", "contract fix") if job["town"] == p.location else \
            ("Go to job", "contract go")
        out = [{"name": CARPENTERS[p.location][1], "kind": "npc", "actions": [
            {"label": act[0], "cmd": act[1]},
            {"label": "Contracts", "cmd": "contract"}]}]
    return out


def player_to_json(player):
    return json.dumps(serialize(player))


def player_from_json(text):
    return deserialize(json.loads(text))


# ===========================================================================
#  WORLD EXPANSION  (Kandarin route, Karamja, guilds, wilderness, fishing)
# ===========================================================================
# --- Catherby fishing food (lobster / tuna / swordfish) -------------------
add_item("lobster pot", 20, tool="cage")
for _raw, _cooked, _heal, _val, _cxp, _clvl in [
        ("raw tuna", "tuna", 10, 60, 100, 30),
        ("raw lobster", "lobster", 12, 80, 120, 40),
        ("raw swordfish", "swordfish", 14, 100, 140, 50)]:
    add_item(_raw, _val // 2)
    add_item(_cooked, _val, heal=_heal)
    add_item("burnt " + _cooked, 1)
    RAW_TO_COOKED[_raw] = (_cooked, "burnt " + _cooked, _clvl)
    COOK_XP[_raw] = _cxp
FISH["harpoon"] = [("raw tuna", 35, 80), ("raw swordfish", 50, 100)]
FISH["cage"] = [("raw lobster", 40, 90)]
SHOPS["fishing"]["harpoon"] = 5
SHOPS["fishing"]["lobster pot"] = 20
SHOPS["crafting"] = {"needle": 1, "thread": 5, "chisel": 1, "ball of wool": 12,
                     "leather": 20}
PICKPOCKET["monk"] = (5, 12, 20, 2)


def _add_mob(name, s, drops, members=False, rank="hard"):
    m = mob(s["hp"], s["att"], s["def"], s["maxhit"], drops, members=members)
    m["rank"] = rank
    m["level"] = s.get("cb")
    m["abonus"] = s.get("abonus", 0)
    m["atktype"] = s.get("atktype", ["crush"])
    m["weakness"] = s.get("weak", "crush")
    m["dbonus"] = {"stab": s["dstab"], "slash": s["dslash"], "crush": s["dcrush"],
                   "magic": s["dmagic"], "ranged": s["drange"]}
    MONSTERS[name] = m


_add_mob("chaos druid", {"abonus":0,"atktype":["crush"],"att":8,"cb":13,"dcrush":0,"def":12,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":20,"maxhit":2,"str":8,"weak":"stab"}, [("bones", 1, 1, 1.0), ("coins", 1, 28, 0.7),
    ("grimy guam", 1, 2, 0.3), ("grimy marrentill", 1, 2, 0.25),
    ("grimy tarromin", 1, 1, 0.15), ("grimy ranarr", 1, 1, 0.05),
    ("law rune", 1, 3, 0.1)], members=True, rank="medium")
_add_mob("white wolf", {"abonus":0,"atktype":["stab"],"att":20,"cb":25,"dcrush":0,"def":22,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":34,"maxhit":3,"str":16,"weak":"stab"}, [("bones", 1, 1, 1.0), ("coins", 1, 20, 0.5)],
    members=True, rank="hard")
_add_mob("deadly red spider", {"abonus":0,"atktype":["stab"],"att":30,"cb":34,"dcrush":7,"def":30,"dmagic":12,"drange":16,"dslash":16,"dstab":15,"hp":35,"maxhit":3,"str":25,"weak":"crush"}, [("bones", 1, 1, 1.0), ("coins", 5, 40, 0.6),
    ("grimy harralander", 1, 2, 0.2), ("steel arrow", 5, 15, 0.3)],
    members=True, rank="hard")
_add_mob("jogre", {"abonus":22,"atktype":["crush"],"att":43,"cb":53,"dcrush":0,"def":43,"dmagic":0,"drange":0,"dslash":0,"dstab":0,"hp":60,"maxhit":7,"str":43,"weak":"stab"}, [("bones", 1, 1, 1.0), ("big bones", 1, 1, 0.3),
    ("coins", 10, 60, 0.8)], members=True, rank="elite")
_add_mob("paladin", {"abonus":0,"atktype":["slash"],"att":134,"cb":49,"dcrush":40,"def":28,"dmagic":30,"drange":20,"dslash":40,"dstab":20,"hp":55,"maxhit":6,"str":48,"weak":"stab"}, [("bones", 1, 1, 1.0), ("coins", 80, 220, 1.0),
    ("law rune", 1, 4, 0.2)], members=True, rank="elite")

# --- New rooms ------------------------------------------------------------
ROOMS.update({
    "mining_guild": dict(name="Mining Guild",
        desc="A bustling guild mine rich with coal, gold, mithril and "
             "adamantite ore.",
        exits={"out": "dwarven_mine"},
        rocks=["coal", "gold", "mithril", "adamantite"]),
    "crafting_guild": dict(name="Crafting Guild",
        desc="Master crafters work here. A tannery, a spinning wheel and a "
             "supply shop serve members of the guild.",
        exits={"out": "falador_west"},
        tanner=True, spinning_wheel=True, shop="crafting"),
    "monastery": dict(name="Edgeville Monastery",
        desc="A peaceful monastery. Monks tend an altar where prayer can be "
             "restored — and their pockets jingle with coin.",
        exits={"east": "edgeville"},
        prayer_altar=True, pickpocket=["monk"]),
    "deep_wilderness": dict(name="Deep Wilderness",
        desc="The lawless wastes stretch north. Dark warriors and giants roam, "
             "and the air hums with danger.",
        exits={"south": "wilderness_edge"},
        monsters=["dark warrior", "hill giant", "hobgoblin"]),
    # ---- Kandarin (members) via Taverley -----------------------------------
    "taverley": dict(name="Taverley",
        desc="A druidic village west of Falador, gateway to Kandarin. A bank "
             "stands by the road, and a dungeon yawns below. (members)",
        exits={"east": "falador_west", "down": "taverley_dungeon",
               "west": "white_wolf_mountain"},
        bank=True, members=True),
    "taverley_dungeon": dict(name="Taverley Dungeon",
        desc="A sprawling cavern. Chaos druids gather herbs while giants stomp "
             "in the dark. (members)",
        exits={"up": "taverley"},
        monsters=["chaos druid", "hill giant", "deadly red spider"], members=True),
    "white_wolf_mountain": dict(name="White Wolf Mountain",
        desc="A snow-capped pass between Taverley and Catherby, prowled by "
             "white wolves. (members)",
        exits={"east": "taverley", "west": "catherby"},
        monsters=["white wolf"], members=True),
    "catherby": dict(name="Catherby",
        desc="A seaside town with the finest fishing in Kandarin — tuna, "
             "swordfish and lobster. A bank sits by the shore. (members)",
        exits={"east": "white_wolf_mountain", "north": "seers_village"},
        bank=True, fish_tools=["net", "harpoon", "cage"], members=True),
    "seers_village": dict(name="Seers' Village",
        desc="A quiet village beside Camelot, with a bank and roads west to "
             "Ardougne. (members)",
        exits={"south": "catherby", "west": "ardougne"},
        bank=True, members=True),
    "ardougne": dict(name="Ardougne",
        desc="A grand split city. The market square bustles with stalls and "
             "pickpocketable crowds; paladins patrol the palace. (members)",
        exits={"east": "seers_village"},
        bank=True, pickpocket=["man", "woman"], monsters=["paladin"],
        members=True),
    # ---- Karamja extension (members) ---------------------------------------
    "brimhaven": dict(name="Brimhaven",
        desc="A tropical port on eastern Karamja. Jogres lumber through the "
             "jungle and a bank serves adventurers. (members)",
        exits={"west": "karamja_port"},
        bank=True, monsters=["jogre", "scorpion"], members=True),
    "karamja_volcano": dict(name="Karamja Volcano",
        desc="A smoking caldera riddled with lava tunnels and deadly red "
             "spiders. (members)",
        exits={"out": "karamja_port"},
        monsters=["deadly red spider"], members=True),
})

# --- Wire new exits into existing rooms -----------------------------------
ROOMS["dwarven_mine"]["exits"]["guild"] = "mining_guild"
ROOMS["falador_west"]["exits"]["guild"] = "crafting_guild"
ROOMS["falador_west"]["exits"]["west"] = "taverley"
ROOMS["edgeville"]["exits"]["west"] = "monastery"
ROOMS["wilderness_edge"]["exits"]["north"] = "deep_wilderness"
ROOMS["karamja_port"]["exits"]["east"] = "brimhaven"
ROOMS["karamja_port"]["exits"]["volcano"] = "karamja_volcano"

# --- New travel destinations ----------------------------------------------
TRAVEL_HUBS.update({"taverley": "taverley", "catherby": "catherby",
                    "seers village": "seers_village", "seers": "seers_village",
                    "ardougne": "ardougne", "brimhaven": "brimhaven"})
TRAVEL_NAMES.extend(["Taverley", "Catherby", "Seers' Village", "Ardougne",
                     "Brimhaven"])

# ===========================================================================
#  COMBAT-TRIANGLE GEAR EXPANSION  (real OSRS gear for all 3 styles)
# ===========================================================================
# Obtainable at the Grand Exchange ('ge buy <item>'); top-tier also drops.
add_item('dragon scimitar', 100000, equip={'astab': 8, 'aslash': 67, 'acrush': -2, 'dslash': 1, 'str': 66, 'slot': 'weapon', 'req': {'attack': 60}}, members=True)
add_item('abyssal whip', 120001, equip={'aslash': 82, 'str': 82, 'slot': 'weapon', 'req': {'attack': 70}}, members=True)
add_item('dragon mace', 50000, equip={'astab': 40, 'aslash': -2, 'acrush': 60, 'str': 55, 'prayer': 5, 'slot': 'weapon', 'req': {'attack': 60}}, members=True)
add_item('dragon longsword', 100000, equip={'astab': 58, 'aslash': 69, 'acrush': -2, 'dslash': 3, 'dcrush': 2, 'str': 71, 'slot': 'weapon', 'req': {'attack': 60}}, members=True)
add_item('granite maul', 50000, equip={'acrush': 81, 'str': 79, 'slot': 'weapon', 'req': {'attack': 50, 'strength': 50}}, members=True)
add_item('dragon platelegs', 270000, equip={'amagic': -21, 'arange': -11, 'dstab': 68, 'dslash': 66, 'dcrush': 63, 'dmagic': -4, 'drange': 65, 'slot': 'legs', 'req': {'defence': 60}}, members=True)
add_item('dragon chainbody', 250000, equip={'amagic': -15, 'dstab': 81, 'dslash': 93, 'dcrush': 98, 'dmagic': -3, 'drange': 82, 'slot': 'body', 'req': {'defence': 60}}, members=True)
add_item('dragon kiteshield', 1600000, equip={'amagic': -8, 'arange': -3, 'dstab': 56, 'dslash': 60, 'dcrush': 58, 'dmagic': -1, 'drange': 58, 'slot': 'shield', 'req': {'defence': 60}}, members=True)
add_item('dragon boots', 20000, equip={'amagic': -3, 'arange': -1, 'dstab': 16, 'dslash': 17, 'dcrush': 18, 'str': 4, 'slot': 'boots', 'req': {'defence': 60}}, members=True)
add_item('berserker helm', 60000, equip={'amagic': -5, 'arange': -5, 'dstab': 31, 'dslash': 29, 'dcrush': 33, 'drange': 30, 'str': 3, 'slot': 'head', 'req': {'defence': 45}}, members=True)
add_item('maple shortbow', 400, equip={'arange': 29, 'slot': 'weapon', 'req': {'ranged': 30}})
add_item('magic shortbow', 1600, equip={'arange': 69, 'slot': 'weapon', 'req': {'ranged': 50}}, members=True)
add_item('rune crossbow', 16200, equip={'arange': 90, 'slot': 'weapon', 'req': {'ranged': 61}}, members=True)
add_item('runite bolts', 110, equip={'rstr': 115, 'slot': 'ammo', 'req': {'ranged': 61}}, members=True)
add_item('adamant bolts', 58, equip={'rstr': 100, 'slot': 'ammo', 'req': {'ranged': 46}}, members=True)
add_item("green d'hide body", 7800, equip={'amagic': -15, 'arange': 15, 'dstab': 18, 'dslash': 27, 'dcrush': 24, 'dmagic': 20, 'drange': 35, 'slot': 'body', 'req': {'ranged': 40, 'defence': 40}})
add_item("green d'hide chaps", 3900, equip={'amagic': -10, 'arange': 8, 'dstab': 12, 'dslash': 15, 'dcrush': 18, 'dmagic': 8, 'drange': 17, 'slot': 'legs', 'req': {'ranged': 40}})
add_item("green d'hide vambraces", 2500, equip={'amagic': -10, 'arange': 8, 'dstab': 1, 'dslash': 2, 'dcrush': 2, 'dmagic': 2, 'slot': 'gloves', 'req': {'ranged': 40}})
add_item('coif', 200, equip={'amagic': -1, 'arange': 2, 'dstab': 4, 'dslash': 6, 'dcrush': 8, 'dmagic': 4, 'drange': 4, 'slot': 'head'})
add_item('snakeskin body', 1250, equip={'amagic': -5, 'arange': 12, 'dstab': 25, 'dslash': 28, 'dcrush': 32, 'dmagic': 15, 'drange': 35, 'slot': 'body', 'req': {'ranged': 30, 'defence': 30}}, members=True)
add_item('mystic hat', 15000, equip={'amagic': 4, 'dmagic': 4, 'slot': 'head', 'req': {'magic': 40, 'defence': 20}}, members=True)
add_item('mystic robe top', 120000, equip={'amagic': 20, 'dmagic': 20, 'slot': 'body', 'req': {'magic': 40, 'defence': 20}}, members=True)
add_item('mystic robe bottom', 80000, equip={'amagic': 15, 'dmagic': 15, 'slot': 'legs', 'req': {'magic': 40, 'defence': 20}}, members=True)
add_item('mystic gloves', 10000, equip={'amagic': 3, 'dmagic': 3, 'slot': 'gloves', 'req': {'magic': 40, 'defence': 20}}, members=True)
add_item('mystic boots', 10000, equip={'amagic': 3, 'dmagic': 3, 'slot': 'boots', 'req': {'magic': 40, 'defence': 20}}, members=True)
add_item('amulet of glory', 17625, equip={'astab': 10, 'aslash': 10, 'acrush': 10, 'amagic': 10, 'arange': 10, 'dstab': 3, 'dslash': 3, 'dcrush': 3, 'dmagic': 3, 'drange': 3, 'str': 6, 'prayer': 3, 'slot': 'amulet'}, members=True)

SPELLS.update({
    "wind blast":  {"type":"combat","max":13,"lvl":41,"xp":25.5,"runes":{"air rune":3,"death rune":1}},
    "water blast": {"type":"combat","max":14,"lvl":47,"xp":28.5,"runes":{"water rune":3,"air rune":3,"death rune":1}},
    "earth blast": {"type":"combat","max":15,"lvl":53,"xp":31.5,"runes":{"earth rune":4,"air rune":3,"death rune":1}},
    "fire blast":  {"type":"combat","max":16,"lvl":59,"xp":34.5,"runes":{"fire rune":5,"air rune":4,"death rune":1}},
})

MONSTERS["king black dragon"]["drops"].append(("dragon platelegs", 1, 1, 0.03))
MONSTERS["obor"]["drops"].append(("dragon mace", 1, 1, 0.06))
# (the abyssal whip is earned from abyssal demons in the Slayer Tower)



# ===========================================================================
#  MONSTER SPRITES  (art shown at the start of a fight)
# ===========================================================================
MONSTER_ART.update({
    'man': '\n       o\n      /|\\    a man\n      / \\\n',
    'chicken farmer': '\n      _o_\n      /|\\    a chicken farmer\n      / \\\n',
    'imp': "\n     ,vv,\n     (oo)   an imp\n     /''\\\n",
    'dwarf': '\n      ___\n     (o o)   a dwarf\n     )WWW(\n',
    'minotaur': '\n     \\(oo)/   a minotaur\n      /||\\\n     _/  \\_\n',
    'thug': '\n      [--]\n     ([oo])   a thug\n      /||\\\n',
    'dark warrior': '\n      .--.\n     |x  x|   a dark warrior\n     /|##|\\\n',
    'giant spider': '\n    /\\(oo)/\\   a giant spider\n    \\/_/\\_\\/\n',
    'deadly red spider': '\n    /\\(xx)/\\   a deadly red spider\n    \\/>><<\\/\n',
    'flesh crawler': '\n    (((o)))   a flesh crawler\n     >====<\n     ^^^^^^\n',
    'zombie rat': '\n     (\\_/)\n    =(x.x)=   a zombie rat\n     (")(")\n',
    'moss giant': '\n     #####\n    ( o  o )   a moss giant\n    /|####|\\\n',
    'ice giant': '\n     *****\n    ( o  o )   an ice giant\n    /|::::|\\\n',
    'lesser demon': '\n     \\(oo)/   a lesser demon\n      )##(\n      /VV\\\n',
    'greater demon': '\n    \\\\(@@)//   a GREATER demon\n      )###(\n     /|VVV|\\\n',
    'chaos druid': '\n      ,-.\n     (o o)   a chaos druid\n     )~~~(\n',
    'jogre': '\n      ____\n    ( o  o )   a jogre\n    |  ==  |\n    /|    |\\\n',
    'paladin': '\n      .+.\n     [o o]   a paladin\n     /|+|\\\n',
    'white wolf': '\n     /\\_/\\\n    ( o o )   a white wolf\n     >\\^/<\n',
})


# ===========================================================================
#  FLETCHING  (members skill: carve logs into bows, string them with flax)
# ===========================================================================
add_item("knife", 6, tool="knife")
add_item("flax", 4)
add_item("bow string", 12)
add_item("maple logs", 64, log_fm_xp=135)
add_item("longbow", 80, equip={"slot": "weapon", "arange": 8, "req": {"ranged": 1}})
add_item("oak longbow", 160, equip={"slot": "weapon", "arange": 14, "req": {"ranged": 5}})
add_item("willow longbow", 320, members=True,
         equip={"slot": "weapon", "arange": 20, "req": {"ranged": 20}})
add_item("maple longbow", 640, members=True,
         equip={"slot": "weapon", "arange": 29, "req": {"ranged": 30}})
for _u in ["shortbow (u)", "longbow (u)", "oak shortbow (u)", "oak longbow (u)",
           "willow shortbow (u)", "willow longbow (u)", "maple shortbow (u)",
           "maple longbow (u)"]:
    add_item(_u, 8)

FLETCH_CUT = {
    # a plain shortbow is the level-1 entry point (like arrow shafts in OSRS) —
    # without it Fletching would be unstartable, no xp source below level 5
    "logs": [("shortbow (u)", 1, 5), ("longbow (u)", 10, 10)],
    "oak logs": [("oak shortbow (u)", 20, 16), ("oak longbow (u)", 25, 25)],
    "willow logs": [("willow shortbow (u)", 35, 33), ("willow longbow (u)", 40, 42)],
    "maple logs": [("maple shortbow (u)", 50, 50), ("maple longbow (u)", 55, 58)],
}
FLETCH_STRING = {
    "shortbow (u)": ("shortbow", 1, 5), "longbow (u)": ("longbow", 10, 10),
    "oak shortbow (u)": ("oak shortbow", 20, 16), "oak longbow (u)": ("oak longbow", 25, 25),
    "willow shortbow (u)": ("willow shortbow", 35, 33),
    "willow longbow (u)": ("willow longbow", 40, 42),
    "maple shortbow (u)": ("maple shortbow", 50, 50),
    "maple longbow (u)": ("maple longbow", 55, 58),
}


def cmd_fletch(p, arg):
    if not getattr(p, "members", False):
        say("Fletching is members-only. Type 'membership' to unlock it.", "bmagenta")
        return
    name = arg.strip().lower()
    cut = {u: (log, lvl, xp) for log, opts in FLETCH_CUT.items()
           for u, lvl, xp in opts}
    if not name:
        opts = []
        if p.has("knife"):
            for u, (log, lvl, xp) in cut.items():
                if p.has(log) and p.lvl("fletching") >= lvl:
                    opts.append(u)
        for u, (bow, lvl, xp) in FLETCH_STRING.items():
            if p.has(u) and p.has("bow string") and p.lvl("fletching") >= lvl:
                opts.append(bow)
        say("Fletch what? You can make: " + (", ".join(opts) if opts else
            "(need a knife + logs, or an unstrung bow + a bow string)"), "bcyan")
        return
    for u, (bow, lvl, xp) in FLETCH_STRING.items():
        if name == bow:
            if not p.has(u):
                say(f"You need a {u} first - fletch one from logs.", "byellow")
                return
            if not p.has("bow string"):
                say("You need a bow string (spin flax on a spinning wheel).", "byellow")
                return
            if p.lvl("fletching") < lvl:
                say(f"You need Fletching level {lvl} to make a {bow}.", "byellow")
                return
            p.take(u); p.take("bow string"); p.add(bow)
            say(f"You string the {u} into a {bow}.", "bcyan")
            p.gain_xp("fletching", xp)
            return True
    if name in cut:
        log, lvl, xp = cut[name]
        if not p.has("knife"):
            say("You need a knife to fletch.", "byellow")
            return
        if not p.has(log):
            say(f"You need {log} to fletch a {name}.", "byellow")
            return
        if p.lvl("fletching") < lvl:
            say(f"You need Fletching level {lvl} to fletch a {name}.", "byellow")
            return
        p.take(log); p.add(name)
        say(f"You carve the {log} into a {name}.", "bcyan")
        p.gain_xp("fletching", xp)
        return True
    say("You can't fletch that. Type 'fletch' to see options.", "grey")


HANDLERS["fletch"] = cmd_fletch
HANDLERS["string"] = cmd_fletch
BATCHABLE.add("fletch")     # 'fletch willow shortbow (u) 10' cuts a batch
BATCHABLE.add("string")     # 'string maple longbow 10' strings a batch

# Sources in Kandarin + supply shops
TREES["maple"] = ("maple logs", 45, 100)
ROOMS["seers_village"]["trees"] = ["maple"]
ROOMS["seers_village"]["spinning_wheel"] = True
ROOMS["catherby"]["trees"] = ["tree", "oak", "willow"]
SHOPS["general"]["knife"] = 6
SHOPS["crafting"]["knife"] = 6
SHOPS["crafting"]["flax"] = 4
SHOPS["crafting"]["bow string"] = 12


# ===========================================================================
#  CRANDOR & ELVARG  (dragons — a Dragon-Slayer-flavoured expansion)
# ===========================================================================
# New loot loop: green dragons & Elvarg drop dragon bones (bury -> big prayer
# xp) and green dragonhide (tan -> craft the green d'hide armour that already
# exists in the gear tables).

add_item("dragon bones", 90, bury=("prayer", 72))
add_item("green dragonhide", 1500)
add_item("green dragon leather", 1700)

TAN_HIDES["green dragonhide"] = ("green dragon leather", 20)
CRAFT_RECIPES.update({
    "green d'hide vambraces": ("green dragon leather", 1, 57, 62),
    "green d'hide chaps": ("green dragon leather", 2, 60, 124),
    "green d'hide body": ("green dragon leather", 3, 63, 186),
})

# --- Elvarg the dragon: art + a dragonfire moveset -------------------------
_ELVARG_BRAILLE = '''
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⠤⣲⠟⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡠⠖⠋⢀⠞⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⠜⡇
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡰⠊⠀⠀⡠⠋⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⠊⡰⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡼⠁⠀⠀⡜⠁⠀⠀⠀⠀⠀⠀⠀⠀⣀⠤⠚⠁⡜⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡇⠀⠀⢸⠀⠀⠀⠀⢀⣀⣀⠤⠖⠈⠀⠀⢀⡜⠀⡀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⠔⠓⠲⢤⣸⠒⣊⣭⠛⠉⠀⠀⠀⠀⠀⢀⣠⢿⡶⠛⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⠇⠀⠀⠀⠀⣹⠎⠀⠀⠑⡄⠀⢀⡠⠔⢊⡥⢺⠋
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⠎⠀⠀⠀⣠⠞⠁⠀⠀⠀⢀⣾⠋⠁⣠⠞⠁⠀⢸⡀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢰⠃⠀⡠⠊⡜⠁⠀⠀⠀⢀⡊⠁⠁⠀⢊⡀⠀⠀⠀⣀⣉⣓⣦⡤⠤
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠘⡤⠊⠁⠸⠀⠀⠀⡠⡖⡝⠀⠀⠀⠀⠀⠈⢉⡩⠭⠒⢋⡟⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡸⠁⠀⠀⠀⠑⠒⠛⠒⠋⠁⠀⠀⠀⠀⠀⠀⠘⠤⣀⡀⠈⣇
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⠜⠁⠀⠀⠀⠀⠀⠀⢀⣀⠤⠄⠀⠀⠀⡰⠚⢧⠉⠒⠒⠮⠽⣾⣦⣀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⠋⠁⡠⣖⠂⠀⠀⠀⡠⠋⠉⠀⡀⠀⠀⢀⡴⠁⠀⠸⡄⠀⠀⠀⠀⡇⠙⢌⠉
⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⠀⠘⠐⠁⣀⡠⠔⠋⣀⣀⡴⠚⠓⡶⣞⣉⣀⣀⡠⢤⠇⠀⠀⠀⢰⣃⡀⠈⢳⡀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⢧⣀⣠⡊⠁⡀⣠⠞⠁⠀⠀⠀⡜⠁⠀⠀⠀⠀⠀⡜⠀⠀⠀⠀⣿⠀⠈⠑⢄⢳
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠰⣽⢻⡏⠁⠀⠀⠀⢀⠞⠑⠦⠤⠤⠤⠄⡸⠁⠀⠀⠀⢸⠉⣆⠀⠀⠘⡾
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠹⠀⠃⠀⠀⠀⢀⢏⠀⠀⠀⠀⠀⠀⡰⠁⠀⠀⠀⠀⢸⠀⠘⡄⠀⠀⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⠀⠑⠦⠤⠤⠄⢲⠁⠀⠀⠀⠀⠀⠘⣆⣀⣹
'''
# blank braille (U+2800) -> real space so the negative space is empty, not a
# filled block; the dot glyphs remain to draw the dragon.
ELVARG_CALM = _ELVARG_BRAILLE.replace("⠀", " ")
ELVARG_FIRE = ELVARG_CALM
ELVARG_DIE = ELVARG_CALM


def _elvarg_intro(name):
    return [_tint(ELVARG_CALM, "green"), _tint(ELVARG_CALM, "bgreen", "bold"),
            _tint(ELVARG_FIRE, "orange", "bold"), _tint(ELVARG_FIRE, "byellow", "bold"),
            _tint(ELVARG_CALM, "bgreen", "bold")]


def _elvarg_death(name):
    return [_tint(ELVARG_CALM, "bred"), _tint(ELVARG_CALM, "grey"),
            _tint(ELVARG_DIE, "grey", "dim")]


def _elvarg_fire(_=None):
    return [_tint(ELVARG_FIRE, "orange", "bold"), _tint(ELVARG_FIRE, "byellow", "bold"),
            _tint(ELVARG_FIRE, "bred", "bold")]


def _elvarg_bite(_=None):
    return [_tint(ELVARG_CALM, "bgreen", "bold"), _tint(ELVARG_FIRE, "bred", "bold")]


ELVARG_ATTACKS = [
    {"label": "a searing blast of dragonfire", "verb": "breathes",
     "color": ("orange", "bold"), "builder": _elvarg_fire, "mult": 1.5, "w": 3,
     "atype": "magic", "dragonfire": True},
    {"label": "her great fangs", "verb": "snaps with", "color": ("bgreen", "bold"),
     "builder": _elvarg_bite, "mult": 1.0, "w": 3, "atype": "stab"},
    {"label": "a lashing tail swipe", "verb": "strikes with",
     "color": ("green", "bold"), "builder": _elvarg_bite, "mult": 1.1, "w": 2,
     "atype": "crush"},
]

BOSS_INTRO["elvarg"] = _elvarg_intro
BOSS_DEATH["elvarg"] = _elvarg_death
BOSS_TURN["elvarg"] = lambda p, m: _boss_take_turn(p, m, ELVARG_ATTACKS)
MONSTER_ART["elvarg"] = ELVARG_CALM

# --- Dragons (green dragon is farmable; Elvarg is the boss) ----------------
_add_mob("green dragon",
    {"abonus": 0, "atktype": ["slash", "dragonfire"], "att": 68, "cb": 79,
     "dstab": 20, "dslash": 20, "dcrush": 20, "dmagic": -20, "drange": 10,
     "def": 68, "hp": 75, "maxhit": 8, "str": 68, "weak": "ranged"},
    [("dragon bones", 1, 1, 1.0), ("green dragonhide", 1, 1, 1.0),
     ("coins", 30, 120, 0.8)], rank="hard")

_add_mob("elvarg",
    {"abonus": 0, "atktype": ["slash", "dragonfire"], "att": 120, "cb": 83,
     "dstab": 10, "dslash": 45, "dcrush": 45, "dmagic": 25, "drange": 30,
     "def": 75, "hp": 120, "maxhit": 10, "str": 120, "weak": "stab"},
    [("dragon bones", 1, 1, 1.0), ("green dragonhide", 2, 3, 1.0),
     ("coins", 1000, 3000, 1.0), ("dragon med helm", 1, 1, 0.04)])
MONSTERS["elvarg"]["boss"] = True
MONSTERS["elvarg"]["rank"] = "boss"
_BOSSES.add("elvarg")

# --- Crandor: a volcanic dragon isle reached by sailing from Karamja -------
ROOMS.update({
    "crandor": dict(name="Crandor",
        desc="A volcanic island long shunned by sailors. Black sand, the bones "
             "of failed adventurers, and green dragons basking in the heat. A "
             "dragon's roar rolls down from the caldera.",
        exits={"sail": "karamja_port", "caldera": "elvarg_lair"},
        monsters=["skeleton", "green dragon"]),
    "elvarg_lair": dict(name="Elvarg's Lair",
        desc="The molten heart of Crandor. Elvarg, the dread green dragon, "
             "coils atop a hoard of charred bones and gold.",
        exits={"out": "crandor"},
        monsters=["elvarg"]),
})
ROOMS["karamja_port"]["exits"]["sail"] = "crandor"

TRAVEL_HUBS["crandor"] = "crandor"
TRAVEL_NAMES.append("Crandor")


# ===========================================================================
#  DRAGON SLAYER  (the capstone quest)
# ===========================================================================
# Earn 12 quest points, talk to the Guildmaster at the Champions' Guild, then
# Oziach west of Edgeville. Gather the three map pieces, buy and repair the
# Lady Lumbridge at Port Sarim, and slay Elvarg. Rewards: 18,650 strength and
# defence xp and the right to wear the rune platebody / green d'hide body.

QUEST_POINTS = {
    "cooks_assistant": 1, "sheep_shearer": 1, "dorics_quest": 1,
    "romeo_juliet": 5, "vampyre_slayer": 3, "restless_ghost": 1,
    "rune_mysteries": 1, "imp_catcher": 1, "witch_potion": 1,
    "ernest_chicken": 4, "dragon_slayer": 2,
}
GUILD_QP = 12      # quest points needed to enter the Champions' Guild


def quest_points(p):
    return sum(QUEST_POINTS.get(k, 1) for k in ALL_QUESTS
               if _q(p, k) == "complete")


ALL_QUESTS["dragon_slayer"] = "Dragon Slayer"

MAP_PIECES = ["melzar's map piece", "wormbrain's map piece", "lozar's map piece"]
for _piece in MAP_PIECES:
    add_item(_piece, 1)
add_item("anti-dragon shield", 40, equip={
    "amagic": -8, "arange": -2, "dstab": 7, "dslash": 9, "dcrush": 8,
    "dmagic": 1, "drange": 9, "slot": "shield"})

# the classic rewards are locked behind the quest
ITEMS["rune platebody"]["equip"]["quest"] = "dragon_slayer"
ITEMS["green d'hide body"]["equip"]["quest"] = "dragon_slayer"

SHOPS["oziach"] = {"anti-dragon shield": 40, "rune platebody": 65000,
                   "green d'hide body": 7800}

ROOMS.update({
    "champions_guild": dict(name="Champions' Guild",
        desc="A proud hall south-west of Varrock where only proven "
             "adventurers may enter. The Guildmaster sizes you up from his "
             "chair by the fire.",
        exits={"east": "varrock_gate"}, npc="dragon_slayer"),
    "oziach_hut": dict(name="Oziach's Hut",
        desc="A shabby hut by the river west of Edgeville. Oziach, a "
             "wild-eyed armourer, mutters about dragons as he works.",
        exits={"east": "edgeville"}, npc="oziach", shop="oziach"),
    "melzars_maze": dict(name="Melzar's Maze",
        desc="A decaying stronghold north of Rimmington, sealed since Crandor "
             "fell. The shambling dead wander halls that still reek of ash.",
        exits={"out": "rimmington"},
        monsters=["zombie", "skeleton", "giant rat"]),
})
ROOMS["varrock_gate"]["exits"]["guild"] = "champions_guild"
ROOMS["edgeville"]["exits"]["hut"] = "oziach_hut"
ROOMS["rimmington"]["exits"]["maze"] = "melzars_maze"
ROOMS["port_sarim"]["exits"]["crandor"] = "crandor"
ROOMS["port_sarim"]["npc"] = "klarense"

REGIONS.update({"champions_guild": "Varrock", "oziach_hut": "Edgeville",
                "melzars_maze": "Rimmington"})

# Crandor is unreachable until the Lady Lumbridge is seaworthy
ROOMS["crandor"]["qlock"] = (
    "dragon_slayer", ("sail", "complete"),
    "The reefs around Crandor have sunk every ship that dared approach. You "
    "need a seaworthy ship and a route through the reef. (Quest: Dragon Slayer)")


def talk_guildmaster(p):
    stage = _q(p, "dragon_slayer")
    if stage == "not_started":
        qp = quest_points(p)
        if qp < GUILD_QP:
            say("Guildmaster: \"Champions only! Prove yourself on Gielinor's "
                f"quests and return with {GUILD_QP} quest points. You have "
                f"{qp}.\"", "byellow")
            say("  (Check your progress with 'quests'.)", "grey")
            return
        banner("Quest Start: Dragon Slayer", color="purple", line_color="bmagenta")
        say("Guildmaster: \"So you seek the right to wear rune armour? Then "
            "hear this: ELVARG, the dragon of Crandor, burned that isle to "
            "cinders and has never been slain. Speak to OZIACH, the armourer "
            "in a hut west of Edgeville — only he can grant you the honour.\"")
        p.quests["dragon_slayer"] = "started"
    elif stage == "complete":
        say("Guildmaster: \"The slayer of Elvarg! Drinks are on the guild, "
            "champion.\"")
    else:
        say("Guildmaster: \"Oziach's hut is west of Edgeville ('hut'). Elvarg "
            "awaits.\"")


def talk_oziach(p):
    stage = _q(p, "dragon_slayer")
    if stage == "started":
        banner("Dragon Slayer", color="purple", line_color="bmagenta")
        say("Oziach: \"Rune armour, is it? Slay ELVARG of Crandor and you've "
            "earned it. But no ship's route to Crandor survives whole — the "
            "map was torn in three:\"")
        say("  • MELZAR'S piece — search Melzar's Maze, north of Rimmington", "bcyan")
        say("  • WORMBRAIN'S piece — a goblin of Lumbridge Forest swallowed it", "bcyan")
        say("  • LOZAR'S piece — locked in a magic chest in Draynor Manor", "bcyan")
        say("Oziach: \"Take this as well — no shield, no dragon-slaying.\"")
        p.add("anti-dragon shield")
        say("(He hands you an ANTI-DRAGON SHIELD — equip it before facing "
            "dragonfire!)", "bgreen")
        say("\"With all three pieces, buy a ship from KLARENSE at Port Sarim.\"")
        p.quests["dragon_slayer"] = "maps"
    elif stage == "maps":
        missing = [i for i in MAP_PIECES if not p.has(i)]
        if missing:
            _need_msg("Oziach", missing)
        else:
            say("Oziach: \"The whole map! Now buy that ship off KLARENSE at "
                "Port Sarim and sail.\"")
    elif stage == "sail":
        say("Oziach: \"The Lady Lumbridge is ready — sail from Port Sarim "
            "('go crandor') and end Elvarg!\"")
    elif stage == "complete":
        say("Oziach: \"Dragon Slayer! My rune platebodies are yours to buy — "
            "and at last to wear. ('shop')\"")
    else:
        say("Oziach: \"I only deal with champions. See the Guildmaster at the "
            "Champions' Guild, south-west of Varrock.\"")


def talk_klarense(p):
    stage = _q(p, "dragon_slayer")
    if stage in ("sail", "complete"):
        say("Klarense: \"She's your ship now. Fair winds to Crandor! "
            "('go crandor')\"")
        return
    if stage != "maps":
        say("Klarense: \"Fine ship, the Lady Lumbridge. Not for sale, mind... "
            "unless a dragon-slaying came into it.\"")
        return
    missing = [i for i in MAP_PIECES if not p.has(i)]
    if missing:
        _need_msg("Klarense", missing)
        return
    needs = []
    if not p.has("coins", 2000):
        needs.append("2,000 coins")
    if not p.has("steel bar", 2):
        needs.append("2 steel bars (to patch the hull)")
    if not p.has("hammer"):
        needs.append("a hammer")
    if needs:
        say("Klarense: \"The Lady Lumbridge is yours for 2,000 coins — but "
            "her hull needs work. Bring " + ", ".join(needs) + ".\"", "byellow")
        return
    p.take("coins", 2000)
    p.take("steel bar", 2)
    for i in MAP_PIECES:
        p.take(i)
    banner("The Lady Lumbridge is seaworthy!", color="bcyan", line_color="bcyan")
    say("You hammer steel plate over her hull and chart the reef from the "
        "three map pieces. Klarense signs her over. Crandor lies dead ahead — "
        "'go crandor'. Bring your anti-dragon shield!", "bgreen")
    p.quests["dragon_slayer"] = "sail"


QUEST_TALK["dragon_slayer"] = talk_guildmaster
QUEST_TALK["oziach"] = talk_oziach
QUEST_TALK["klarense"] = talk_klarense


# ===========================================================================
#  THE KNIGHT'S SWORD  &  PRINCE ALI RESCUE
# ===========================================================================
# Two more classics. The Knight's Sword: help a Falador squire replace Sir
# Vyvin's lost blade — find Thurgo the Imcando dwarf (he loves redberry pie),
# mine blurite, and reforge it for a huge slug of smithing xp. Prince Ali
# Rescue: spring the prince from Draynor jail with a disguise; the grateful
# emirate makes the Al Kharid toll gate free forever.

add_item("redberry pie", 12, heal=5)
SHOPS["general"]["redberry pie"] = 12
add_item("blurite ore", 60)
ROCKS["blurite"] = ("blurite ore", 10, 18)
add_item("knight's sword", 100, equip={
    "astab": 6, "aslash": 9, "acrush": -2, "str": 8, "slot": "weapon",
    "req": {"attack": 5}})
add_item("blonde wig", 2)
add_item("bronze key", 1)

ROOMS.update({
    "white_knights_castle": dict(name="White Knights' Castle",
        desc="The great white keep of Falador. Knights drill in the courtyard "
             "while a young squire paces, looking close to tears.",
        exits={"south": "falador_square"}, npc="knights_sword"),
    "mudskipper_point": dict(name="Mudskipper Point",
        desc="A windswept spit south of Port Sarim. Thurgo, last of the "
             "Imcando dwarves, tends a forge by his hut. An icy cave mouth "
             "yawns nearby ('cave').",
        exits={"north": "port_sarim", "cave": "icy_cavern"},
        npc="thurgo", anvil=True),
    "icy_cavern": dict(name="Icy Cavern",
        desc="A frozen cavern beneath Asgarnia. Rare blurite veins glitter "
             "blue in the walls, guarded by hulking ice giants.",
        exits={"out": "mudskipper_point"},
        rocks=["blurite"], monsters=["ice giant"]),
    "draynor_jail": dict(name="Draynor Jail",
        desc="A squat stone jail on the village edge. Lady Keli holds court "
             "over her toughs while a hooded prisoner waits in the cell.",
        exits={"out": "draynor_village"}),
})
ROOMS["falador_square"]["exits"]["castle"] = "white_knights_castle"
ROOMS["port_sarim"]["exits"]["point"] = "mudskipper_point"
ROOMS["draynor_village"]["exits"]["jail"] = "draynor_jail"
ROOMS["al_kharid_palace"]["npc"] = "prince_ali"
ROOMS["falador_square"]["desc"] += " The White Knights' Castle rises north ('castle')."
ROOMS["port_sarim"]["desc"] += " Mudskipper Point lies south ('point')."
ROOMS["draynor_village"]["desc"] += " A squat jail stands at the edge of town ('jail')."
ROOMS["al_kharid_palace"]["desc"] += " Osman, the Emir's chancellor, beckons you over."

REGIONS.update({"white_knights_castle": "Falador",
                "mudskipper_point": "PortSarim", "icy_cavern": "PortSarim",
                "draynor_jail": "Draynor"})

ALL_QUESTS.update({"knights_sword": "The Knight's Sword",
                   "prince_ali": "Prince Ali Rescue"})
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS.update({"knights_sword": 1, "prince_ali": 3})


def talk_squire(p):
    stage = _q(p, "knights_sword")
    if stage == "not_started":
        banner("Quest Start: The Knight's Sword", color="purple",
               line_color="bmagenta")
        say("Squire: \"I've lost Sir Vyvin's family sword — I'm ruined! Only "
            "an IMCANDO DWARF could reforge such a blade. THURGO, the last of "
            "them, lives at Mudskipper Point south of Port Sarim ('point'). "
            "One thing: Imcando dwarves are mad for REDBERRY PIE...\"")
        p.quests["knights_sword"] = "started"
    elif stage == "sword":
        has = p.has("knight's sword")
        if not has and p.equipment.get("weapon") == "knight's sword":
            p.equipment["weapon"] = None            # hand it over off your back
            has = True
        elif has:
            p.take("knight's sword")
        if has:
            _complete_banner("The Knight's Sword")
            say("The squire nearly faints with relief. \"Sir Vyvin will never "
                "know!\" Watching Thurgo work has taught you much: 12,725 "
                "smithing xp awarded!")
            p.gain_xp("smithing", 12725)
            p.quests["knights_sword"] = "complete"
        else:
            say("Squire: \"Where is the sword?! Thurgo was our only hope!\"")
    elif stage == "complete":
        say("Squire: \"Sir Vyvin suspects nothing. Thank you, friend.\"")
    else:
        say("Squire: \"Thurgo's at Mudskipper Point, south of Port Sarim. "
            "Take him a redberry pie!\"")


def talk_thurgo(p):
    stage = _q(p, "knights_sword")
    if stage == "started":
        if p.has("redberry pie"):
            p.take("redberry pie")
            say("Thurgo devours the pie in two bites. \"Ahh! Fine, I'll forge "
                "your sword. Bring me 2 IRON BARS and 1 BLURITE ORE — there's "
                "a vein in the icy cavern ('cave'), if you can mine it (level "
                "10) and slip past the ice giants.\"", "bcyan")
            p.quests["knights_sword"] = "forge"
        else:
            say("Thurgo: \"Can't help you. ...Unless you happened to have a "
                "REDBERRY PIE? The general store in Lumbridge bakes them.\"")
    elif stage == "forge":
        needs = []
        if not p.has("iron bar", 2):
            needs.append("2 iron bars")
        if not p.has("blurite ore"):
            needs.append("1 blurite ore")
        if needs:
            _need_msg("Thurgo", needs)
        else:
            p.take("iron bar", 2)
            p.take("blurite ore")
            p.add("knight's sword")
            banner("Thurgo forges the blade!", color="bcyan", line_color="bcyan")
            say("Sparks fly from the Imcando forge. Thurgo hands you a perfect "
                "KNIGHT'S SWORD — take it to the squire in Falador!", "bgreen")
            p.quests["knights_sword"] = "sword"
    elif stage == "sword":
        say("Thurgo: \"Get that sword to your squire before I eat it too.\"")
    elif stage == "complete":
        say("Thurgo: \"Come by any time... especially with pie.\"")
    else:
        say("Thurgo: \"Mmm. I do love a good redberry pie.\"")


def talk_osman(p):
    stage = _q(p, "prince_ali")
    if stage == "not_started":
        banner("Quest Start: Prince Ali Rescue", color="purple",
               line_color="bmagenta")
        say("Osman: \"Prince Ali is held in DRAYNOR's jail by the bandit Lady "
            "Keli! We must smuggle him out in disguise. Bring me 3 BALLS OF "
            "WOOL for a wig, 2 CLAY for a key mould, and a BRONZE BAR to "
            "forge the key.\"")
        p.quests["prince_ali"] = "started"
    elif stage == "started":
        needs = []
        if not p.has("ball of wool", 3):
            needs.append("3 balls of wool")
        if not p.has("clay", 2):
            needs.append("2 clay")
        if not p.has("bronze bar"):
            needs.append("a bronze bar")
        if needs:
            _need_msg("Osman", needs)
        else:
            p.take("ball of wool", 3)
            p.take("clay", 2)
            p.take("bronze bar")
            p.add("blonde wig")
            p.add("bronze key")
            say("Osman works quickly: a BLONDE WIG and a forged BRONZE KEY. "
                "\"Go to the jail in Draynor ('jail') and 'search' for a way "
                "to free the prince!\"", "bgreen")
            p.quests["prince_ali"] = "rescue"
    elif stage == "rescue":
        say("Osman: \"The prince still rots in Draynor's jail — go, 'search' "
            "for his cell!\"")
    elif stage == "freed":
        _complete_banner("Prince Ali Rescue")
        say("Prince Ali embraces his family. Osman presses 700 coins into "
            "your hand — and the Al Kharid gate is forever free to you.")
        p.add("coins", 700)
        p.quests["prince_ali"] = "complete"
    else:
        say("Osman: \"Al Kharid remembers its friends. The gate is always "
            "open to you.\"")


QUEST_TALK["knights_sword"] = talk_squire
QUEST_TALK["thurgo"] = talk_thurgo
QUEST_TALK["prince_ali"] = talk_osman

# journal objective hints (quest -> stage -> what to do next)
QUEST_HINTS = {
    "cooks_assistant": {"started":
        "bring the Cook an egg, a bucket of milk and a pot of flour"},
    "sheep_shearer": {"started":
        "bring Fred 6 balls of wool ('shear' sheep, then 'spin' at Lumbridge)"},
    "dorics_quest": {"started":
        "bring Doric 6 clay, 4 copper ore and 2 iron ore"},
    "romeo_juliet": {"started":
        "'search' Draynor Village for Juliet, take her message to Romeo"},
    "vampyre_slayer": {"started":
        "slay Count Draynor in Draynor Manor (keep Morgan's stake!)"},
    "restless_ghost": {"started":
        "'search' the Varrock sewers for the skull, return to Father Aereck"},
    "rune_mysteries": {"started":
        "study the air talisman, then return it to Sedridor"},
    "imp_catcher": {"started":
        "slay imps at the Wizard's Tower for red, yellow, black & white beads"},
    "witch_potion": {"started":
        "bring Aggie raw rat meat, a bucket of milk and an egg"},
    "ernest_chicken": {"started":
        "'search' Draynor Manor for the oil can, pressure gauge & rubber tube"},
    "knights_sword": {
        "started": "find Thurgo at Mudskipper Point ('point' from Port Sarim) "
                   "— bring a redberry pie (Lumbridge general store)",
        "forge": "bring Thurgo 2 iron bars + 1 blurite ore (mine it in the "
                 "icy cavern)",
        "sword": "return the knight's sword to the squire in Falador"},
    "prince_ali": {
        "started": "bring Osman 3 balls of wool, 2 clay and a bronze bar",
        "rescue": "'search' the Draynor jail ('jail' from Draynor Village)",
        "freed": "return to Osman at the Al Kharid palace"},
    "dragon_slayer": {
        "started": "speak to Oziach in his hut west of Edgeville ('hut')",
        "maps": "search Melzar's Maze, slay goblins in Lumbridge Forest, and "
                "search Draynor Manor for the three map pieces",
        "sail": "see Klarense at Port Sarim, then 'go crandor' — bring your "
                "anti-dragon shield!"},
}


# ===========================================================================
#  BLACK KNIGHTS' FORTRESS
# ===========================================================================
# The other 12-QP quest. Sir Amik Varze of the White Knights sends you to
# infiltrate the Black Knights' fortress on Ice Mountain disguised in a
# bronze med helm + iron chainbody (Wayne's Chainmail Shop, East Falador),
# and ruin their invincibility potion with a well-placed cabbage.

# chainbodies + med helms (real OSRS-ish per-type defences, bronze -> rune)
for _mname, _req, _t in METALS:
    _v = TIER_VALUE[_t]
    add_item(f"{_mname} chainbody", 75 * _v, equip={
        "dstab": 7 + _t * 5, "dslash": 11 + _t * 7, "dcrush": 13 + _t * 8,
        "dmagic": 0, "drange": 7 + _t * 5, "slot": "body",
        "req": {"defence": _req}})
    add_item(f"{_mname} med helm", 18 * _v, equip={
        "dstab": 3 + _t * 2, "dslash": 4 + _t * 2, "dcrush": 3 + _t * 2,
        "dmagic": -1, "drange": 3 + _t * 2, "slot": "head",
        "req": {"defence": _req}})

SHOPS["chainmail"] = {"bronze chainbody": 60, "iron chainbody": 210,
                      "steel chainbody": 750, "bronze med helm": 24,
                      "iron med helm": 84, "steel med helm": 300}
ROOMS["falador_east"]["shop"] = "chainmail"
ROOMS["falador_east"]["desc"] += " Wayne's Chainmail Shop stands by the gate."

add_item("cabbage", 1, heal=2)
SHOPS["general"]["cabbage"] = 1

_add_mob("black knight",
    {"abonus": 10, "atktype": ["slash"], "att": 25, "cb": 33, "dstab": 15,
     "dslash": 17, "dcrush": 10, "dmagic": 5, "drange": 15, "def": 25,
     "hp": 42, "maxhit": 5, "str": 25, "weak": "crush"},
    [("bones", 1, 1, 1.0), ("coins", 5, 60, 0.8),
     ("black dagger", 1, 1, 0.04), ("black kiteshield", 1, 1, 0.02)],
    rank="medium")

ROOMS.update({
    "black_knights_fortress": dict(name="Black Knights' Fortress",
        desc="A grim fortress atop Ice Mountain. Black Knights drill in the "
             "yard, and somewhere below, a cauldron bubbles.",
        exits={"out": "monastery"},
        monsters=["black knight"],
        gear_lock=(["bronze med helm", "iron chainbody"],
                   "The gate guard bars your way: \"No entry to outsiders!\" "
                   "You'll need to look like one of them to get inside.")),
})
ROOMS["monastery"]["exits"]["fortress"] = "black_knights_fortress"
ROOMS["monastery"]["desc"] += (" To the north, the Black Knights' Fortress "
                               "glowers atop Ice Mountain ('fortress').")
REGIONS["black_knights_fortress"] = "Edgeville"

ALL_QUESTS["black_knights"] = "Black Knights' Fortress"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["black_knights"] = 3


def talk_amik(p):
    stage = _q(p, "black_knights")
    if stage == "not_started":
        qp = quest_points(p)
        if qp < GUILD_QP:
            say("Sir Amik Varze: \"This mission needs a proven adventurer — "
                f"return when you hold {GUILD_QP} quest points. You have "
                f"{qp}.\"", "byellow")
            return
        banner("Quest Start: Black Knights' Fortress", color="purple",
               line_color="bmagenta")
        say("Sir Amik Varze: \"The Black Knights are brewing an INVINCIBILITY "
            "POTION in their fortress on Ice Mountain, near the Edgeville "
            "monastery. Infiltrate it disguised as one of them — a BRONZE MED "
            "HELM and an IRON CHAINBODY should fool the guards (Wayne sells "
            "chainmail in East Falador). Then 'search' for their cauldron and "
            "ruin the brew. They say a CABBAGE would do horrid things to it.\"")
        p.quests["black_knights"] = "infiltrate"
    elif stage == "infiltrate":
        say("Sir Amik Varze: \"The potion still brews! Wear the bronze med "
            "helm and iron chainbody, slip into the fortress ('fortress' from "
            "the monastery), and 'search' — with a cabbage to hand.\"")
    elif stage == "sabotaged":
        _complete_banner("Black Knights' Fortress")
        say("Sir Amik Varze: \"The potion, ruined by a vegetable! Magnificent "
            "work.\" He counts out 2,500 coins.")
        p.add("coins", 2500)
        p.quests["black_knights"] = "complete"
    else:
        say("Sir Amik Varze: \"Falador sleeps easier thanks to you.\"")


QUEST_TALK["black_knights"] = talk_amik
ROOMS["white_knights_castle"]["npc"] = ["knights_sword", "black_knights"]
ROOMS["white_knights_castle"]["desc"] += (" Sir Amik Varze, captain of the "
                                          "White Knights, studies a map.")

QUEST_HINTS["black_knights"] = {
    "infiltrate": "wear a bronze med helm + iron chainbody (Wayne's, East "
                  "Falador), take a cabbage, and 'search' the fortress "
                  "('fortress' from the monastery)",
    "sabotaged": "report back to Sir Amik Varze at the White Knights' Castle",
}

# where every quest begins ('quests' shows this for unstarted ones)
QUEST_STARTS = {
    "cooks_assistant": "the Cook, Lumbridge Castle",
    "sheep_shearer": "Farmer Fred, Lumbridge Farm",
    "dorics_quest": "Doric, Falador",
    "romeo_juliet": "Romeo, Varrock Square",
    "vampyre_slayer": "Morgan, Draynor Village",
    "restless_ghost": "Father Aereck, Lumbridge Church",
    "rune_mysteries": "Sedridor, Wizard's Tower",
    "imp_catcher": "Wizard Mizgog, Wizard's Tower",
    "witch_potion": "Aggie, Draynor Village",
    "ernest_chicken": "Professor Oddenstein, Draynor Manor",
    "knights_sword": "the squire, White Knights' Castle",
    "prince_ali": "Osman, Al Kharid Palace",
    "black_knights": "Sir Amik Varze, White Knights' Castle (12 qp)",
    "priest_in_peril": "King Roald, Varrock Palace",
    "dragon_slayer": "the Guildmaster, Champions' Guild (12 qp)",
}


# ===========================================================================
#  THE FIGHT CAVES  (wave minigame -> TzTok-Jad -> fire cape)
# ===========================================================================
# 'challenge' in the Fight Caves starts a run: seven waves of TzHaar-kin,
# 'next' between waves (heal up first!), leaving or dying abandons the run.
# Each TzHaar has its OSRS signature: Tz-Kih drains prayer, Tz-Kek's spikes
# recoil, Tok-Xil shoots, Yt-MejKot heals itself, Ket-Zek blasts magic. The
# final wave is TzTok-Jad, who telegraphs every attack — switch to the right
# protection prayer or be flattened. Reward: the fire cape (and tokkul).

add_item("tokkul", 1)     # the obsidian currency of the TzHaar

_add_mob("tz-kih",
    {"abonus": 0, "atktype": ["crush"], "att": 32, "cb": 22, "dstab": 0,
     "dslash": 0, "dcrush": 0, "dmagic": 0, "drange": 0, "def": 12,
     "hp": 10, "maxhit": 4, "str": 30, "weak": "crush"},
    [("tokkul", 3, 9, 1.0)], members=True, rank="easy")

_add_mob("tz-kek",
    {"abonus": 0, "atktype": ["crush"], "att": 40, "cb": 45, "dstab": 5,
     "dslash": 5, "dcrush": 5, "dmagic": 5, "drange": 5, "def": 28,
     "hp": 20, "maxhit": 7, "str": 40, "weak": "slash"},
    [("tokkul", 6, 15, 1.0)], members=True, rank="medium")
MONSTERS["tz-kek"]["recoil"] = 1        # spiked hide: melee hits bite back

_add_mob("tok-xil",
    {"abonus": 20, "atktype": ["ranged"], "att": 65, "cb": 90, "dstab": 20,
     "dslash": 20, "dcrush": 20, "dmagic": 10, "drange": 25, "def": 45,
     "hp": 40, "maxhit": 13, "str": 60, "weak": "stab"},
    [("tokkul", 15, 40, 1.0)], members=True, rank="hard")

_add_mob("yt-mejkot",
    {"abonus": 10, "atktype": ["slash"], "att": 90, "cb": 180, "dstab": 40,
     "dslash": 45, "dcrush": 40, "dmagic": 30, "drange": 40, "def": 65,
     "hp": 80, "maxhit": 20, "str": 95, "weak": "stab"},
    [("tokkul", 30, 90, 1.0)], members=True, rank="elite")

_add_mob("ket-zek",
    {"abonus": 40, "atktype": ["magic"], "att": 130, "cb": 360, "dstab": 45,
     "dslash": 60, "dcrush": 60, "dmagic": 70, "drange": 60, "def": 80,
     "hp": 160, "maxhit": 22, "str": 120, "weak": "stab"},
    [("tokkul", 90, 270, 1.0)], members=True, rank="elite")

MONSTER_ART["tz-kih"] = r'''
      /\  ~  /\
     ( o \_/ o )
      \|/ ' \|/
'''
MONSTER_ART["tz-kek"] = r'''
      /\/\/\/\/\
     <  o    o  >
     <    __    >
      \/\/\/\/\/
'''
MONSTER_ART["tok-xil"] = r'''
       |\   /|
      ( >o.o< )    }---->
       /|| ||\
'''
MONSTER_ART["yt-mejkot"] = r'''
       _/=====\_
      (  o _ o  )
      /|   W   |\
      \|_______|/
        |     |
'''
MONSTER_ART["ket-zek"] = r'''
      \ /       \ /
     --#---------#--
      ( ((o) (o)) )
       \   ___   /
       /|_______|\
      /_/       \_\
'''


def _kih_drain(p, m, dmg):
    if p.prayer_points > 0:
        drain = dmg + 2
        p.prayer_points = max(0, p.prayer_points - drain)
        print("  " + paint(f"The Tz-Kih latches on and drains {drain} prayer "
                           f"points!", "bmagenta"))


def _mejkot_heal(p, m, dmg):
    if m["cur"] < m["hp"]:
        heal = random.randint(3, 8)
        m["cur"] = min(m["hp"], m["cur"] + heal)
        print("  " + paint(f"The Yt-MejKot knits its obsidian flesh back "
                           f"together. (+{heal})", "lime"))


MONSTER_EFFECTS["tz-kih"] = _kih_drain
MONSTER_EFFECTS["yt-mejkot"] = _mejkot_heal

CAVE_WAVES = ["tz-kih", "tz-kek", "tok-xil", "yt-mejkot", "ket-zek",
              "ket-zek", "tztok-jad"]

add_item("fire cape", 50000, members=True, equip={
    "astab": 1, "aslash": 1, "acrush": 1, "amagic": 1, "arange": 1,
    "dstab": 11, "dslash": 11, "dcrush": 11, "dmagic": 11, "drange": 11,
    "str": 4, "prayer": 2, "slot": "cape"})

JAD_ART = r'''
        \ /             \ /
      ---#---------------#---
        /_\ ___________ /_\
       /   (  (o)  (o)  )   \
      |     \____ _____/     |
       \     /VVVVVVVVV\    /
        \___|           |__/
        /   \___________/   \
       /_/|  |    |    |  |\_\
          |__|    |____|__|
'''


def _jad_intro(name):
    return [_tint(JAD_ART, "brown"), _tint(JAD_ART, "orange", "bold"),
            _tint(JAD_ART, "bred", "bold"), _tint(JAD_ART, "orange", "bold")]


def _jad_death(name):
    return [_tint(JAD_ART, "orange"), _tint(JAD_ART, "grey"),
            _tint(JAD_ART, "grey", "dim")]


_add_mob("tztok-jad",
    {"abonus": 0, "atktype": ["crush", "magic", "ranged"], "att": 160,
     "cb": 702, "dstab": 0, "dslash": 0, "dcrush": 0, "dmagic": 0,
     "drange": 0, "def": 100, "hp": 250, "maxhit": 25, "str": 160,
     "weak": "ranged"},
    [("coins", 5000, 20000, 1.0), ("tokkul", 1000, 3000, 1.0)], members=True)
MONSTERS["tztok-jad"]["boss"] = True
MONSTERS["tztok-jad"]["rank"] = "boss"
_BOSSES.add("tztok-jad")
BOSS_INTRO["tztok-jad"] = _jad_intro
BOSS_DEATH["tztok-jad"] = _jad_death
MONSTER_ART["tztok-jad"] = JAD_ART

JAD_CUES = {
    "magic": "TzTok-Jad rears back, flame gathering between his horns — "
             "MAGIC is coming! (pray 'protect from magic')",
    "ranged": "TzTok-Jad slams his forelegs into the rock — a boulder "
              "barrage is coming! (pray 'protect from missiles')",
    "melee": "TzTok-Jad crouches low, jaws gaping wide — a MELEE bite is "
             "coming! (pray 'protect from melee')",
}


def _jad_take_turn(p, m):
    """Jad telegraphs each attack a turn ahead: pray right or be flattened."""
    style = m.get("jad_next")
    if style:
        animate([_tint(JAD_ART, "orange", "bold"), _tint(JAD_ART, "bred", "bold")],
                delay=0.12, center=True)
        say(f"{m['name'].title()} unleashes his {style} attack!",
            "orange", "bold")
        if p.prayer_protects(style):
            print("  " + paint("Your prayer holds — the attack breaks "
                               "harmlessly over you!", "bcyan"))
        else:
            dmg = random.randint(8, m["max_hit"])
            p.hp -= dmg
            print("  " + paint(f"It smashes into you for a devastating {dmg}!",
                               "bred") + "  " + paint("HP ", "white")
                  + bar_meter(max(p.hp, 0), p.max_hp, 18))
    else:
        say(f"{m['name'].title()} sizes you up, embers dripping from his "
            "jaws...", "orange")
    nxt = random.choice(["magic", "ranged", "melee"])
    m["jad_next"] = nxt
    print("  " + paint(JAD_CUES[nxt], "byellow"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer points).",
                               "bmagenta"))
    return "died" if p.hp <= 0 else None


BOSS_TURN["tztok-jad"] = _jad_take_turn

ROOMS.update({
    "fight_caves": dict(name="The Fight Caves",
        desc="A scorched arena deep in the volcano. TzHaar-Mej-Jal guards "
             "the entrance, sizing up challengers. Seven waves await the "
             "brave — and TzTok-Jad awaits the foolish. (members)",
        exits={"out": "karamja_volcano"},
        npc="tzhaar", fight_caves=True, members=True),
})
ROOMS["karamja_volcano"]["exits"]["caves"] = "fight_caves"
ROOMS["karamja_volcano"]["desc"] += " A heat-shimmering tunnel leads to the Fight Caves ('caves')."
REGIONS["fight_caves"] = "Karamja"
NPC_NAMES["tzhaar"] = "TzHaar-Mej-Jal"


def talk_tzhaar(p):
    wave = getattr(p, "cave_wave", 0)
    if wave:
        say(f"TzHaar-Mej-Jal: \"You fight good so far, JalYt — wave {wave} of "
            f"{len(CAVE_WAVES)}. Type 'next' when ready. Leave, and you start "
            "over.\"", "orange")
        return
    if p.has("fire cape") or "tztok-jad" in getattr(p, "bosses", []):
        say("TzHaar-Mej-Jal: \"The JalYt who slew TzTok-Jad! You fight again "
            "any time — 'challenge'.\"", "orange")
        return
    say("TzHaar-Mej-Jal: \"You want good fight, JalYt? Seven waves of my "
        "kin, no mercy, no leaving. TZ-KIH drinks your prayers. TZ-KEK's "
        "spikes bite back. TOK-XIL shoots true. YT-MEJKOT mends its own "
        "flesh. KET-ZEK burns with sorcery — twice. Survive them all and "
        "face TZTOK-JAD: watch his moves and pray right, or die fast. Beat "
        "him and the FIRE CAPE is yours. Bring food, prayer potions, your "
        "best gear. Type 'challenge' to begin.\"", "orange")


QUEST_TALK["tzhaar"] = talk_tzhaar


def _cave_start_wave(p):
    mon = CAVE_WAVES[p.cave_wave - 1]
    say(f"— Wave {p.cave_wave} of {len(CAVE_WAVES)} —", "byellow", "bold")
    _start_combat(p, mon)


def cmd_challenge(p, _a):
    if ROOMS[p.location].get("inferno"):
        return _inferno_challenge(p)
    if p.location != "fight_caves":
        say("There's nothing to challenge here.", "grey")
        return
    if getattr(p, "cave_wave", 0):
        say(f"You're mid-run — wave {p.cave_wave}/{len(CAVE_WAVES)}. "
            "Type 'next' to continue.", "byellow")
        return
    banner("THE FIGHT CAVES", color="orange", line_color="red")
    say("TzHaar-Mej-Jal: \"Seven waves. No mercy. Fight good, JalYt!\"",
        "orange", "bold")
    p.cave_wave = 1
    _cave_start_wave(p)


def cmd_next(p, _a):
    if ROOMS[p.location].get("inferno") and getattr(p, "inferno_wave", 0):
        return _inferno_start_wave(p)
    if p.location != "fight_caves" or not getattr(p, "cave_wave", 0):
        say("Nothing to continue. (In the Fight Caves, 'challenge' starts "
            "a run.)", "grey")
        return
    _cave_start_wave(p)


HANDLERS["challenge"] = cmd_challenge
HANDLERS["next"] = cmd_next
HANDLERS["wave"] = cmd_next


# ===========================================================================
#  SKILLING EXPANSION  (gems & jewellery, runecrafting altars, yew/magic
#  trees + high fletching, skill capes)
# ===========================================================================

# --- Gem cutting (mining rocks can strike gems; cut them with a chisel) -----
# uncut gem -> (cut gem, crafting level, xp). Order matters: mining strike
# weights (8/5/2/1) follow this order, common -> rare.
GEM_CUT = {
    "uncut sapphire": ("sapphire", 20, 50),
    "uncut emerald": ("emerald", 27, 67),
    "uncut ruby": ("ruby", 34, 85),
    "uncut diamond": ("diamond", 43, 107),
}


def _gem_uncut(name):
    if name in GEM_CUT:
        return name
    if "uncut " + name in GEM_CUT:
        return "uncut " + name
    return None


def cmd_cutgem(p, arg):
    name = arg.strip().lower()
    uncut = _gem_uncut(name) if name else \
        next((g for g in GEM_CUT if p.has(g)), None)
    if not uncut:
        say("Cut what? You have no uncut gems. (Mining sometimes strikes "
            "them.)", "grey")
        return
    if not p.has(uncut):
        say(f"You have no {uncut}.")
        return
    if not p.find_tool("chisel"):
        say("You need a chisel (general or crafting shop).")
        return
    cut, lvl, xp = GEM_CUT[uncut]
    if p.lvl("crafting") < lvl:
        say(f"You need crafting level {lvl} to cut a {uncut}.")
        return
    p.take(uncut)
    p.add(cut)
    say(f"You carefully chisel the {uncut} into a sparkling {cut}.", "bcyan")
    p.gain_xp("crafting", xp)
    return True


# --- Jewellery (furnace + gold bar [+ gem] -> rings and amulets) ------------
# product -> (gem or None, crafting level, xp)
JEWELLERY = {
    "gold ring": (None, 5, 15),
    "sapphire ring": ("sapphire", 20, 40),
    "emerald ring": ("emerald", 27, 55),
    "ruby ring": ("ruby", 34, 70),
    "diamond ring": ("diamond", 43, 85),
    "gold amulet": (None, 8, 30),
    "sapphire amulet": ("sapphire", 24, 65),
    "emerald amulet": ("emerald", 31, 70),
    "ruby amulet": ("ruby", 50, 85),
    "diamond amulet": ("diamond", 70, 100),
}

add_item("gold ring", 315, equip={"slot": "ring"})
add_item("sapphire ring", 900, equip={"slot": "ring"})
add_item("emerald ring", 1275, equip={"slot": "ring"})
add_item("ruby ring", 2025, equip={"slot": "ring"})
add_item("diamond ring", 3525, equip={"slot": "ring"})
add_item("gold amulet", 350, equip={"slot": "amulet"})
add_item("sapphire amulet", 900, equip={
    "amagic": 2, "dmagic": 2, "slot": "amulet"})
add_item("emerald amulet", 1250, equip={
    "arange": 3, "drange": 2, "slot": "amulet"})
add_item("ruby amulet", 2000, equip={
    "astab": 4, "aslash": 4, "acrush": 4, "str": 2, "slot": "amulet"})
add_item("diamond amulet", 3500, equip={
    "astab": 6, "aslash": 6, "acrush": 6, "amagic": 3, "arange": 3,
    "str": 3, "slot": "amulet"})


def _craft_jewellery(p, name):
    gem, lvl, xp = JEWELLERY[name]
    if not _room_view(p).get("furnace"):
        say("You need a furnace to work gold (Lumbridge, Falador, Al Kharid, "
            "Edgeville).")
        return
    if p.lvl("crafting") < lvl:
        say(f"You need crafting level {lvl} to make a {name}.")
        return
    if not p.has("gold bar"):
        say("You need a gold bar (smelt gold ore).")
        return
    if gem and not p.has(gem):
        say(f"You need a {gem} (cut an uncut {gem} with a chisel).")
        return
    p.take("gold bar")
    if gem:
        p.take(gem)
    p.add(name)
    say(f"You pour the gold into a mould and set it — a {name}!", "byellow")
    p.gain_xp("crafting", xp)
    return True


# --- Runecrafting altars across the realm -----------------------------------
# (the air altar has stood alone long enough; craftrune works at each)
ROOMS.update({
    "mind_altar": dict(name="Mind Altar",
        desc="A wind-scoured shrine on Ice Mountain's shoulder. Thoughts "
             "hum in the stones. ('craftrune' with rune essence)",
        exits={"out": "monastery"}, altar="mind"),
    "water_altar": dict(name="Water Altar",
        desc="A glassy pool deep in the swamp mist. The air tastes of rain. "
             "('craftrune' with rune essence)",
        exits={"out": "swamp"}, altar="water"),
    "earth_altar": dict(name="Earth Altar",
        desc="A ring of standing stones north-east of Varrock, thick with "
             "the smell of loam. ('craftrune' with rune essence)",
        exits={"out": "varrock_east_bank"}, altar="earth"),
    "fire_altar": dict(name="Fire Altar",
        desc="A scorched ruin in the dunes where the sand has turned to "
             "glass. ('craftrune' with rune essence)",
        exits={"out": "al_kharid_square"}, altar="fire"),
    "body_altar": dict(name="Body Altar",
        desc="A squat stone shrine below Ice Mountain, humming with a slow "
             "heartbeat. ('craftrune' with rune essence)",
        exits={"out": "barbarian_village"}, altar="body"),
})
ROOMS["monastery"]["exits"]["altar"] = "mind_altar"
ROOMS["swamp"]["exits"]["altar"] = "water_altar"
ROOMS["varrock_east_bank"]["exits"]["altar"] = "earth_altar"
ROOMS["al_kharid_square"]["exits"]["altar"] = "fire_altar"
ROOMS["barbarian_village"]["exits"]["altar"] = "body_altar"
ROOMS["swamp"]["desc"] += " A still pool glimmers oddly ('altar')."
ROOMS["monastery"]["desc"] += " A path climbs toward the Mind Altar ('altar')."
ROOMS["varrock_east_bank"]["desc"] += " Standing stones rise to the north-east ('altar')."
ROOMS["al_kharid_square"]["desc"] += " Scorched ruins shimmer in the dunes ('altar')."
ROOMS["barbarian_village"]["desc"] += " A humming shrine squats by the rocks ('altar')."
REGIONS.update({"mind_altar": "Edgeville", "water_altar": "Lumbridge",
                "earth_altar": "Varrock", "fire_altar": "AlKharid",
                "body_altar": "Barbarian"})

# --- Yew & magic trees + high-tier fletching ---------------------------------
add_item("yew logs", 160, log_fm_xp=202)
add_item("magic logs", 640, log_fm_xp=303)
TREES["yew"] = ("yew logs", 60, 175)
TREES["magic"] = ("magic logs", 75, 250)
ROOMS["lumbridge_church"]["trees"] = ["yew"]
ROOMS["lumbridge_church"]["desc"] += " Ancient yews shade the graveyard."
ROOMS["seers_village"]["trees"].append("yew")
ROOMS["catherby"]["trees"].append("magic")
ROOMS["catherby"]["desc"] += " A lone magic tree sparkles north of the bank."

for _u, _v in [("yew shortbow (u)", 400), ("yew longbow (u)", 480),
               ("magic shortbow (u)", 800), ("magic longbow (u)", 1050)]:
    add_item(_u, _v)
add_item("yew shortbow", 800, members=True,
         equip={"arange": 47, "slot": "weapon", "req": {"ranged": 40}})
add_item("yew longbow", 960, members=True,
         equip={"arange": 55, "slot": "weapon", "req": {"ranged": 40}})
add_item("magic longbow", 2100, members=True,
         equip={"arange": 71, "slot": "weapon", "req": {"ranged": 50}})
FLETCH_CUT["yew logs"] = [("yew shortbow (u)", 65, 67),
                          ("yew longbow (u)", 70, 75)]
FLETCH_CUT["magic logs"] = [("magic shortbow (u)", 80, 83),
                            ("magic longbow (u)", 85, 91)]
FLETCH_STRING.update({
    "yew shortbow (u)": ("yew shortbow", 65, 67),
    "yew longbow (u)": ("yew longbow", 70, 75),
    "magic shortbow (u)": ("magic shortbow", 80, 83),
    "magic longbow (u)": ("magic longbow", 85, 91),
})

# --- Skill capes (99 mastery; the Wise Old Man sells them in Draynor) --------
SKILLCAPE_PRICE = 99000
for _s in SKILLS:
    add_item(f"{_s} cape", SKILLCAPE_PRICE, equip={
        "dstab": 9, "dslash": 9, "dcrush": 9, "dmagic": 9, "drange": 9,
        "prayer": 1, "slot": "cape", "req": {_s: 99}})


def talk_wise_old_man(p):
    mastered = [s for s in SKILLS if p.base_lvl(s) >= 99]
    if not mastered:
        say("Wise Old Man: \"Master any skill — level 99 — and I'll sell you "
            "its cape of accomplishment. Off you go; greatness takes "
            "grinding.\"")
        return
    say("Wise Old Man: \"Ah, a true master! I can sell you: "
        + ", ".join(f"{s} cape" for s in mastered)
        + f" — {SKILLCAPE_PRICE:,} coins each. Type 'skillcape <skill>'. Each has a "
        "perk while you wear it, or from anywhere once it hangs on a cape rack in your "
        "house.\"",
        "gold")


def cmd_skillcape(p, arg):
    if p.location != "draynor_village":
        say("The Wise Old Man sells skill capes in Draynor Village.", "grey")
        return
    skill = _resolve_skill(arg)
    if not skill:
        return talk_wise_old_man(p)
    if p.base_lvl(skill) < 99:
        say(f"Wise Old Man: \"Come back when your {skill} is level 99 — it's "
            f"{p.base_lvl(skill)} now.\"", "byellow")
        return
    if not p.has("coins", SKILLCAPE_PRICE):
        say(f"Wise Old Man: \"The cape costs {SKILLCAPE_PRICE:,} coins — "
            "mastery must be celebrated properly.\"", "byellow")
        return
    p.take("coins", SKILLCAPE_PRICE)
    p.add(f"{skill} cape")
    banner("CAPE OF ACCOMPLISHMENT", color="gold", line_color="gold")
    say(f"The Wise Old Man drapes the {skill} cape over your shoulders. "
        "Wear it with pride, master.", "gold", "bold")


QUEST_TALK["skillcape"] = talk_wise_old_man
NPC_NAMES["skillcape"] = "the Wise Old Man"
ROOMS["draynor_village"]["npc"] = ["vampyre_slayer", "witch_potion",
                                   "skillcape"]
ROOMS["draynor_village"]["desc"] += (" The Wise Old Man watches the street "
                                     "from his doorway.")
HANDLERS["skillcape"] = cmd_skillcape
BATCHABLE.add("craft")      # jewellery & leatherwork batch nicely now


# ===========================================================================
#  SKILLING SYNERGIES  (jewellery enchanting, thieving stalls)
# ===========================================================================
# Enchanting: gem rings become magic rings with real effects (cosmic runes,
# magic xp). Stalls: Varrock's tea stall and the Ardougne market give
# thieving a proper ladder beyond pickpocketing.

SHOPS["rune"]["cosmic rune"] = 120

# base ring -> (enchanted ring, magic level, xp, runes)
ENCHANT = {
    "sapphire ring": ("ring of recoil", 7, 17,
                      {"cosmic rune": 1, "water rune": 1}),
    "emerald ring": ("ring of life", 27, 37,
                     {"cosmic rune": 1, "air rune": 3}),
    "ruby ring": ("ring of forging", 49, 59,
                  {"cosmic rune": 1, "fire rune": 5}),
    "diamond ring": ("ring of wealth", 57, 67,
                     {"cosmic rune": 1, "earth rune": 10}),
}
add_item("ring of recoil", 900, equip={"slot": "ring"})
add_item("ring of life", 1200, equip={"slot": "ring"})
add_item("ring of forging", 2100, equip={"slot": "ring"})
add_item("ring of wealth", 3600, equip={"slot": "ring"})


def cmd_enchant(p, arg):
    name = arg.strip().lower()
    if not name:
        say("Enchant what? " + ", ".join(
            f"{base} → {e[0]} (magic {e[1]})" for base, e in ENCHANT.items()),
            "bcyan")
        say("  Each needs cosmic + elemental runes (rune shop, or craft "
            "them).", "grey")
        return
    base = name if name in ENCHANT else \
        next((b for b, e in ENCHANT.items()
              if name in b or name in e[0]), None)
    if not base:
        say("You can't enchant that. ('enchant' lists them.)", "grey")
        return
    enchanted, lvl, xp, runes = ENCHANT[base]
    if not p.has(base):
        say(f"You have no {base} (craft one at a furnace).", "byellow")
        return
    if p.lvl("magic") < lvl:
        say(f"You need magic level {lvl} to enchant a {base}.", "byellow")
        return
    if not _consume_runes(p, runes):
        say("You need: " + ", ".join(f"{q}x {r}" for r, q in runes.items())
            + ".", "byellow")
        return
    p.take(base)
    p.add(enchanted)
    say(f"The gem flares with power — your {base} is now a {enchanted}!",
        "bmagenta", "bold")
    p.gain_xp("magic", xp)
    return True


HANDLERS["enchant"] = cmd_enchant
BATCHABLE.add("enchant")

# ring effects live in: _player_recoil (combat), _ring_of_life (combat),
# cmd_smelt (forging), _roll_drops (wealth)

# --- Thieving stalls ---------------------------------------------------------
# stall -> (thieving level, xp, [(loot, weight), ...])
STALLS = {
    "tea stall": (5, 16, [("cup of tea", 1.0)]),
    "baker's stall": (20, 24, [("bread", 0.7), ("cake", 0.3)]),
    "silk stall": (35, 48, [("silk", 1.0)]),
    "gem stall": (75, 160, [("uncut sapphire", 0.55), ("uncut emerald", 0.30),
                            ("uncut ruby", 0.12), ("uncut diamond", 0.03)]),
}
add_item("cup of tea", 10, heal=3)
add_item("silk", 60)


def cmd_steal(p, arg):
    if not getattr(p, "members", False):
        say("Thieving is a members skill. Type 'membership' to unlock it.",
            "bmagenta")
        return
    stalls = ROOMS[p.location].get("stalls", [])
    if not stalls:
        say("There are no stalls to steal from here.")
        return
    want = arg.strip().lower()
    stall = next((s for s in stalls if want and want in s),
                 None if want else stalls[0])
    if not stall:
        say(f"No such stall. Here: {', '.join(stalls)}")
        return
    lvl, xp, loot = STALLS[stall]
    if p.lvl("thieving") < lvl:
        say(f"You need thieving level {lvl} for the {stall}.", "byellow")
        return
    say(f"You wait for the stallkeeper to look away...")
    if random.random() < gather_chance(p.lvl("thieving"), lvl) \
            * (1.1 if _cape(p, "thieving") else 1):
        item = random.choices([i for i, _ in loot],
                              weights=[w for _, w in loot])[0]
        p.add(item)
        say(f"You swipe {item} from the {stall}!", "purple")
        p.gain_xp("thieving", xp)
        return True
    dmg = min(random.randint(1, 3), max(0, p.hp - 1))   # guards won't kill you
    p.hp -= dmg
    say(f"A guard spots you and clubs you for {dmg}! You stumble away, "
        "stunned.", "bred")
    return False


HANDLERS["steal"] = cmd_steal
BATCHABLE.add("steal")
BATCHABLE.add("light")

ROOMS["varrock_square"]["stalls"] = ["tea stall"]
ROOMS["varrock_square"]["desc"] += " A tea stall steams by the fountain."
ROOMS["ardougne"]["stalls"] = ["baker's stall", "silk stall", "gem stall"]
ROOMS["ardougne"]["desc"] += (" Market stalls line the square: baked goods, "
                              "silk, and glittering gems.")


# ===========================================================================
#  MORYTANIA & THE BARROWS  (Priest in Peril -> Canifis -> the six brothers)
# ===========================================================================
# Across the River Salve lies haunted Morytania: complete Priest in Peril
# (King Roald -> Drezel -> slay the temple guardian) to cross. Canifis prowls
# with werewolves, ghasts rot your food in Mort Myre, and at the Barrows you
# can 'dig' into six burial mounds, face each wight's signature power, and
# 'loot' the crypt chest for the famous barrows gear — with set effects.

add_item("spade", 3, tool="spade")
SHOPS["general"]["spade"] = 3
add_item("rotten food", 1)

# --- Morytania monsters ------------------------------------------------------
_add_mob("werewolf",
    {"abonus": 0, "atktype": ["slash"], "att": 60, "cb": 88, "dstab": 20,
     "dslash": 20, "dcrush": 20, "dmagic": 10, "drange": 20, "def": 50,
     "hp": 70, "maxhit": 10, "str": 70, "weak": "magic"},
    [("bones", 1, 1, 1.0), ("coins", 20, 150, 0.8),
     ("grimy ranarr", 1, 1, 0.05)], members=True, rank="hard")

_add_mob("ghast",
    {"abonus": 5, "atktype": ["crush"], "att": 50, "cb": 79, "dstab": 10,
     "dslash": 10, "dcrush": 10, "dmagic": 10, "drange": 10, "def": 40,
     "hp": 45, "maxhit": 8, "str": 55, "weak": "crush"},
    [("coins", 10, 60, 0.5)], members=True, rank="hard")

_add_mob("temple guardian",
    {"abonus": 0, "atktype": ["crush"], "att": 30, "cb": 30, "dstab": 5,
     "dslash": 5, "dcrush": 5, "dmagic": 0, "drange": 5, "def": 20,
     "hp": 49, "maxhit": 6, "str": 35, "weak": "slash"},
    [("bones", 1, 1, 1.0)], members=True, rank="medium")


def _ghast_rot(p, m, dmg):
    foods = [i for i in p.inventory if "heal" in ITEMS.get(i, {})
             and not ITEMS[i].get("potion")]
    if foods:
        food = random.choice(foods)
        p.take(food)
        p.add("rotten food")
        print("  " + paint(f"The ghast's touch rots your {food}!", "green"))


MONSTER_EFFECTS["ghast"] = _ghast_rot

# --- The region ----------------------------------------------------------------
ROOMS.update({
    "paterdomus": dict(name="Paterdomus",
        desc="The temple over the River Salve, last light before Morytania. "
             "Drezel the priest keeps a nervous vigil.",
        exits={"west": "varrock_east_bank", "cross": "canifis"},
        npc="drezel", prayer_altar=True, monsters=[], members=True),
    "canifis": dict(name="Canifis",
        desc="A fog-bound town where the locals smile with too many teeth. "
             "A bank and a quiet tavern serve... whatever the locals are.",
        exits={"back": "paterdomus", "south": "mort_myre"},
        bank=True, monsters=["werewolf"], pickpocket=["man"], members=True),
    "mort_myre": dict(name="Mort Myre Swamp",
        desc="A drowned forest of grasping mist. Ghasts drift between the "
             "trees, hungry for the food in your pack.",
        exits={"north": "canifis", "south": "barrows_mounds"},
        monsters=["ghast"], members=True),
    "barrows_mounds": dict(name="The Barrows",
        desc="Six ancient burial mounds rise from the marsh. The air thrums "
             "with old wrath. ('dig' a mound — bring a spade)",
        exits={"north": "mort_myre"},
        barrows=True, members=True),
})
ROOMS["varrock_east_bank"]["exits"]["east"] = "paterdomus"
ROOMS["varrock_east_bank"]["desc"] += (" The road east runs toward the River "
                                       "Salve.")
ROOMS["canifis"]["qlock"] = (
    "priest_in_peril", ("complete",),
    "The temple doors to Morytania are sealed. (Quest: Priest in Peril — "
    "speak to King Roald in Varrock Palace)")
REGIONS.update({"paterdomus": "Morytania", "canifis": "Morytania",
                "mort_myre": "Morytania", "barrows_mounds": "Morytania"})
TRAVEL_HUBS["canifis"] = "canifis"
TRAVEL_NAMES.append("Canifis")

# --- Priest in Peril (the gate quest) --------------------------------------------
ALL_QUESTS["priest_in_peril"] = "Priest in Peril"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["priest_in_peril"] = 1
NPC_NAMES["priest_in_peril"] = "King Roald"
NPC_NAMES["drezel"] = "Drezel"


def talk_roald(p):
    stage = _q(p, "priest_in_peril")
    if stage == "not_started":
        banner("Quest Start: Priest in Peril", color="purple",
               line_color="bmagenta")
        say("King Roald: \"The priest DREZEL, who keeps the temple on the "
            "River Salve east of here, has not reported in weeks. Go east "
            "from the bank and see that he still stands his watch.\"")
        p.quests["priest_in_peril"] = "started"
    elif stage == "complete":
        say("King Roald: \"Varrock sleeps safer for your work at the Salve.\"")
    else:
        say("King Roald: \"The temple lies east of the east bank. See to "
            "Drezel!\"")


def talk_drezel(p):
    stage = _q(p, "priest_in_peril")
    if stage == "started":
        say("Drezel: \"Thank the gods! Something has crawled up from the "
            "crypt — a GUARDIAN of grave-dust and bone. I cannot bless the "
            "Salve while it prowls. Slay it, please!\"", "byellow")
        p.quests["priest_in_peril"] = "guardian"
    elif stage == "guardian":
        say("Drezel: \"The guardian still prowls the temple — 'fight temple "
            "guardian'!\"")
    elif stage == "cleansed":
        _complete_banner("Priest in Peril")
        say("Drezel blesses the river and throws open the eastern doors. "
            "\"Morytania lies beyond — tread carefully, friend.\" "
            "1406 prayer xp awarded!")
        p.gain_xp("prayer", 1406)
        p.quests["priest_in_peril"] = "complete"
    elif stage == "complete":
        say("Drezel: \"The Salve holds. May it always.\"")
    else:
        say("Drezel: \"A traveller? Speak to King Roald if you would aid "
            "Varrock.\"")


QUEST_TALK["priest_in_peril"] = talk_roald
QUEST_TALK["drezel"] = talk_drezel
ROOMS["varrock_palace"]["npc"] = "priest_in_peril"
ROOMS["varrock_palace"]["desc"] += " King Roald holds court within."
QUEST_HINTS["priest_in_peril"] = {
    "started": "find Drezel at Paterdomus — east from East Varrock's bank",
    "guardian": "slay the temple guardian at Paterdomus",
    "cleansed": "speak to Drezel to bless the Salve",
}

# --- The six brothers ---------------------------------------------------------------
# name -> (attack style key, signature note)
BROTHERS = {
    "ahrim the blighted": "magic",
    "dharok the wretched": "melee",
    "guthan the infested": "melee",
    "karil the tainted": "ranged",
    "torag the corrupted": "melee",
    "verac the defiled": "melee",
}

_BROTHER_STATS = {"abonus": 30, "att": 100, "cb": 115, "dstab": 60,
                  "dslash": 60, "dcrush": 60, "dmagic": 40, "drange": 60,
                  "def": 70, "hp": 100, "maxhit": 16, "str": 100,
                  "weak": "magic"}
for _b in BROTHERS:
    _s = dict(_BROTHER_STATS)
    _s["atktype"] = ["slash"]
    _add_mob(_b, _s, [("coins", 100, 600, 0.6)], members=True)
    MONSTERS[_b]["boss"] = True
    MONSTERS[_b]["rank"] = "boss"
    _BOSSES.add(_b)

BARROWS_ART = r'''
        _______
       /  RIP  \
      |  .-=-.  |
      | (  x  ) |
     _|__|___|__|_
'''
def _brother_intro(name):
    return [_tint(BARROWS_ART, "grey", "dim"), _tint(BARROWS_ART, "grey"),
            _tint(BARROWS_ART, "purple", "bold"),
            _tint(BARROWS_ART, "bmagenta", "bold")]


def _brother_death(name):
    return [_tint(BARROWS_ART, "purple"), _tint(BARROWS_ART, "grey"),
            _tint(BARROWS_ART, "grey", "dim")]


for _b in BROTHERS:
    MONSTER_ART[_b] = BARROWS_ART
    BOSS_INTRO[_b] = _brother_intro
    BOSS_DEATH[_b] = _brother_death


def _brother_take_turn(p, m):
    """Each wight fights with its brother's old power."""
    name = m["name"].split(" ")[0]
    style = BROTHERS[m["name"]]
    verb = {"magic": "hurls a gout of blighted fire",
            "ranged": "looses a volley of black bolts",
            "melee": "swings his weapon in a killing arc"}
    say(f"{m['name'].title()} {verb[style]}!", "purple", "bold")
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    dtype = {"magic": "magic", "ranged": "ranged"}.get(style, "crush")
    p_def_roll = _player_def_roll(p, dtype)
    max_hit = m["max_hit"]
    if name == "dharok":                # hits harder as HIS wounds deepen
        max_hit = int(max_hit * (1 + (1 - m["cur"] / m["hp"])))
    prot = {"magic": "magic", "ranged": "ranged"}.get(style, "melee")
    protected = p.prayer_protects(prot) and name != "verac"
    if random.random() < _accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, max_hit)
        if protected:
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        hpbar = "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0),
                                                         p.max_hp, 18)
        if name == "verac" and dmg and p.prayer_protects("melee"):
            print("  " + paint(f"Verac's flail swings THROUGH your prayer "
                               f"for {dmg}!", "bmagenta") + hpbar)
        elif dmg == 0:
            print("  " + paint("Its blow grazes you. (0)", "grey") + hpbar)
        else:
            print("  " + paint(f"It hits you for {dmg}.", "bred") + hpbar)
        if p.hp > 0 and dmg > 0:
            _player_recoil(p, m, dmg)
            if name == "ahrim" and random.random() < 0.25:
                p.stat_drain["strength"] = p.stat_drain.get("strength", 0) + 2
                print("  " + paint("Ahrim's blight saps your strength! (-2)",
                                   "bblue"))
            elif name == "guthan" and m["cur"] < m["hp"]:
                heal = dmg // 2
                if heal:
                    m["cur"] = min(m["hp"], m["cur"] + heal)
                    print("  " + paint(f"Guthan's spear siphons your life "
                                       f"(+{heal}).", "lime"))
            elif name == "torag" and random.random() < 0.25:
                p.run_energy = max(0, getattr(p, "run_energy", 100) - 20)
                print("  " + paint("Torag's hammers crush your stamina "
                                   "(-20 energy).", "bblue"))
            elif name == "karil" and random.random() < 0.25:
                p.stat_drain["defence"] = p.stat_drain.get("defence", 0) + 2
                print("  " + paint("Karil's taint corrodes your defence! "
                                   "(-2)", "bblue"))
    else:
        print("  " + paint("You weather the wight's assault.", "grey"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer points).",
                               "bmagenta"))
    return "died" if p.hp <= 0 else None


for _b in BROTHERS:
    BOSS_TURN[_b] = _brother_take_turn

# --- dig / loot ------------------------------------------------------------------------
def cmd_dig(p, arg):
    if p.location == "falador_park":
        if not p.find_tool("spade"):
            say("You need a spade (general store).", "byellow")
            return
        say("You dig into the great molehill and tumble into a dark, "
            "earth-smelling burrow...", "brown")
        p.location = "mole_lair"
        return cmd_look(p, "")
    if p.location != "barrows_mounds":
        say("There's nothing worth digging here.", "grey")
        return
    if not p.find_tool("spade"):
        say("You need a spade (general store).", "byellow")
        return
    slain = set(getattr(p, "barrows", []))
    left = [b for b in BROTHERS if b not in slain]
    if not left:
        say("All six mounds lie quiet. The tunnel below is open — 'loot' "
            "the chest!", "bgreen")
        return
    want = arg.strip().lower()
    target = next((b for b in left if want and want in b), left[0])
    say(f"You dig into the mound... and drop into a burial crypt. "
        f"({len(slain)}/6 brothers at rest)", "purple")
    _start_combat(p, target)


def cmd_loot(p, _a):
    if p.location != "barrows_mounds":
        say("There's no chest to loot here.", "grey")
        return
    slain = set(getattr(p, "barrows", []))
    left = [b for b in BROTHERS if b not in slain]
    if left:
        say(f"The tunnel is sealed while brothers still stir — {len(left)} "
            "mound(s) to go. ('dig')", "byellow")
        return
    p.barrows = []
    p.barrows_loots = getattr(p, "barrows_loots", 0) + 1
    show_art(ART_QUEST, "gold", center=True)
    banner("THE BARROWS CHEST", color="purple", line_color="bmagenta")
    coins = random.randint(4000, 20000)
    p.add("coins", coins)
    say(f"  Coins x{coins:,}", "gold")
    for rune, lo, hi in [("death rune", 8, 40), ("chaos rune", 15, 60),
                         ("nature rune", 5, 25)]:
        q = random.randint(lo, hi)
        p.add(rune, q)
        say(f"  {rune} x{q}", "byellow")
    if random.random() < 0.30:
        piece = random.choice(BARROWS_GEAR)
        p.add(piece)
        _log_loot(p, piece, 1, "barrows")
        say(f"  ✦ BARROWS: {piece}!", "bmagenta", "bold")
    else:
        say("  (No barrows equipment this time — the brothers stir again.)",
            "grey")
    say("The mounds seal themselves behind you. The dead do not stay dead "
        "here.", "purple")


HANDLERS["dig"] = cmd_dig
HANDLERS["loot"] = cmd_loot


def _barrows_on_kill(p, target):
    if target not in BROTHERS or p.location != "barrows_mounds":
        return
    if target not in p.barrows:
        p.barrows.append(target)
    n = len(p.barrows)
    if n >= len(BROTHERS):
        say("The last wight crumbles. Below the mounds, a tunnel grinds "
            "open — 'loot' the chest!", "bmagenta", "bold")
    else:
        say(f"{target.title()} returns to his rest. ({n}/6 — 'dig' the next "
            "mound)", "purple")


# --- Barrows gear (weapon + body per brother; wear both for the set effect) ---
BARROWS_GEAR = [
    "dharok's greataxe", "dharok's platebody",
    "ahrim's staff", "ahrim's robetop",
    "karil's crossbow", "karil's leathertop",
    "guthan's warspear", "guthan's platebody",
    "torag's hammers", "torag's platebody",
    "verac's flail", "verac's brassard",
]
add_item("dharok's greataxe", 800000, members=True, equip={
    "aslash": 90, "acrush": 70, "str": 105, "slot": "weapon",
    "req": {"attack": 70}})
add_item("dharok's platebody", 800000, members=True, equip={
    "dstab": 90, "dslash": 88, "dcrush": 85, "dmagic": -5, "drange": 90,
    "slot": "body", "req": {"defence": 70}})
add_item("ahrim's staff", 700000, members=True, equip={
    "amagic": 25, "dmagic": 15, "mdmg": 5, "slot": "weapon",
    "req": {"magic": 70}})
add_item("ahrim's robetop", 700000, members=True, equip={
    "amagic": 22, "dmagic": 60, "dstab": 35, "dslash": 30, "dcrush": 40,
    "slot": "body", "req": {"magic": 70}})
add_item("karil's crossbow", 700000, members=True, equip={
    "arange": 94, "slot": "weapon", "req": {"ranged": 70}})
add_item("karil's leathertop", 700000, members=True, equip={
    "drange": 90, "dmagic": 45, "dstab": 45, "dslash": 40, "dcrush": 45,
    "arange": 3, "slot": "body", "req": {"ranged": 70}})
add_item("guthan's warspear", 750000, members=True, equip={
    "astab": 85, "aslash": 70, "acrush": 70, "str": 85, "slot": "weapon",
    "req": {"attack": 70}})
add_item("guthan's platebody", 750000, members=True, equip={
    "dstab": 88, "dslash": 86, "dcrush": 83, "dmagic": -5, "drange": 88,
    "slot": "body", "req": {"defence": 70}})
add_item("torag's hammers", 700000, members=True, equip={
    "acrush": 90, "str": 90, "slot": "weapon", "req": {"attack": 70}})
add_item("torag's platebody", 700000, members=True, equip={
    "dstab": 92, "dslash": 90, "dcrush": 88, "dmagic": -4, "drange": 92,
    "slot": "body", "req": {"defence": 70}})
add_item("verac's flail", 750000, members=True, equip={
    "acrush": 88, "astab": 70, "str": 84, "prayer": 3, "slot": "weapon",
    "req": {"attack": 70}})
add_item("verac's brassard", 750000, members=True, equip={
    "dstab": 85, "dslash": 83, "dcrush": 84, "dmagic": 0, "drange": 85,
    "prayer": 3, "slot": "body", "req": {"defence": 70}})


# ===========================================================================
#  REGIONAL GAP-FILL  (the world's completed regions get their missing bits)
# ===========================================================================

# --- Pickables (data-driven 'pick') ------------------------------------------
add_item("banana", 2, heal=2)
ROOMS["lumbridge_farm"]["pick"] = ["grain"]
ROOMS["draynor_village"]["pick"] = ["grain"]
ROOMS["karamja_port"]["pick"] = ["banana"]
ROOMS["karamja_port"]["desc"] += " Banana palms sway overhead."
ROOMS["seers_village"]["pick"] = ["flax"]
ROOMS["seers_village"]["desc"] += " A blue flax field ripples south of town."
ROOMS["falador_east"]["pick"] = ["cabbage"]
ROOMS["falador_east"]["desc"] += " The famous cabbage patch grows by the wall."
BATCHABLE.add("pick")

# --- Fishing spots the regions were missing -----------------------------------
ROOMS["draynor_village"]["fish_tools"] = ["net"]
ROOMS["draynor_village"]["desc"] += " Fishing spots bubble along the riverbank."
ROOMS["karamja_port"]["fish_tools"] = ["net", "rod", "cage", "harpoon"]
ROOMS["karamja_port"]["desc"] += (" The dock heaves with lobster pots and "
                                  "harpoon fishers.")

# --- Edgeville's famous yews ----------------------------------------------------
ROOMS["edgeville"]["trees"] = ["yew"]
ROOMS["edgeville"]["desc"] += " A stand of old yews grows south of the bank."

# --- The Wilderness gets its green dragons + the Chaos Temple -------------------
ROOMS["deep_wilderness"]["monsters"].append("green dragon")
ROOMS["deep_wilderness"]["desc"] += (" Green dragons wheel over the blasted "
                                     "ground.")
ROOMS.update({
    "chaos_temple": dict(name="Chaos Temple",
        desc="A ruined shrine to the god of chaos, deep in the wastes. "
             "Burying bones at its blood-stained altar honours something "
             "hungry. (bones buried here give +50% prayer xp)",
        exits={"south": "deep_wilderness"},
        prayer_altar=True, chaos_altar=True, monsters=["dark wizard"]),
})
ROOMS["deep_wilderness"]["exits"]["temple"] = "chaos_temple"
REGIONS["chaos_temple"] = "Wilderness"

# --- The Giant Mole beneath Falador Park -----------------------------------------
add_item("mole claw", 3500)
add_item("mole skin", 1500)

MOLE_ART = r'''
        ______________
       /  .-.    .-.  \
      |  ( o )  ( o )  |__
      |   `-'.--.`-'   |  \__
       \    (####)    /  \/..\
     ___\__ `~~~~' __/____\/\/
    /_/\_\/_______\/_/\_\_\/
'''


def _mole_intro(name):
    return [_tint(MOLE_ART, "brown"), _tint(MOLE_ART, "byellow"),
            _tint(MOLE_ART, "brown", "bold")]


def _mole_death(name):
    return [_tint(MOLE_ART, "brown"), _tint(MOLE_ART, "grey", "dim")]


def _mole_dirt(p, m, dmg):
    p.stat_drain["attack"] = p.stat_drain.get("attack", 0) + 2
    print("  " + paint("Dirt sprays into your eyes! (-2 attack)", "bblue"))


MOLE_ATTACKS = [
    {"label": "a raking claw swipe", "verb": "lashes out with",
     "color": ("brown", "bold"),
     "builder": lambda: [_tint(MOLE_ART, "brown", "bold")],
     "mult": 1.2, "w": 4, "atype": "slash"},
    {"label": "a spray of blinding dirt", "verb": "kicks up",
     "color": ("byellow",),
     "builder": lambda: [_tint(MOLE_ART, "byellow")],
     "mult": 0.8, "w": 2, "atype": "ranged", "effect": _mole_dirt},
    {"label": "a burrowing charge from below", "verb": "erupts in",
     "color": ("brown", "bold"),
     "builder": lambda: [_tint(MOLE_ART, "brown")],
     "mult": 1.4, "w": 2, "atype": "crush"},
]


def _mole_take_turn(p, m):
    if m["cur"] < m["hp"] and random.random() < 0.2:
        heal = random.randint(8, 15)
        m["cur"] = min(m["hp"], m["cur"] + heal)
        say("The Giant Mole burrows away in a spray of soil... and "
            f"resurfaces, refreshed. (+{heal})", "brown")
        return None
    return _boss_take_turn(p, m, MOLE_ATTACKS)


_add_mob("giant mole",
    {"abonus": 10, "atktype": ["slash", "crush"], "att": 60, "cb": 90,
     "dstab": 30, "dslash": 40, "dcrush": 40, "dmagic": 20, "drange": 40,
     "def": 60, "hp": 120, "maxhit": 12, "str": 70, "weak": "stab"},
    [("big bones", 1, 1, 1.0), ("mole claw", 1, 1, 1.0),
     ("mole skin", 1, 3, 1.0), ("coins", 200, 1500, 0.9)], rank="boss")
MONSTERS["giant mole"]["boss"] = True
_BOSSES.add("giant mole")
BOSS_INTRO["giant mole"] = _mole_intro
BOSS_DEATH["giant mole"] = _mole_death
BOSS_TURN["giant mole"] = _mole_take_turn
MONSTER_ART["giant mole"] = MOLE_ART

ROOMS.update({
    "falador_park": dict(name="Falador Park",
        desc="A tidy garden of hedges and flowerbeds — ruined by an "
             "enormous molehill in the lawn. ('dig' it, if you dare)",
        exits={"south": "falador_square"}),
    "mole_lair": dict(name="Mole Lair",
        desc="A vast earthen warren beneath the park. Something huge moves "
             "in the dark, showering soil from the ceiling.",
        exits={"up": "falador_park"},
        monsters=["giant mole"], dig_entry=True),
})
ROOMS["falador_square"]["exits"]["park"] = "falador_park"
ROOMS["falador_square"]["desc"] += " Falador Park lies north ('park')."
REGIONS.update({"falador_park": "Falador", "mole_lair": "Falador"})


# ===========================================================================
#  SKILLING EXPANSION III  (high runecrafting, wilderness agility, slayer
#  rewards)
# ===========================================================================

# --- High runecrafting altars -------------------------------------------------
RUNECRAFT.update({"chaos rune": (35, 8.5), "nature rune": (44, 9),
                  "law rune": (54, 9.5), "death rune": (65, 10)})
ROOMS["chaos_temple"]["altar"] = "chaos"     # the temple earns its name
ROOMS["chaos_temple"]["desc"] += (" The blood-stained altar also binds "
                                  "essence into chaos runes ('craftrune').")
ROOMS.update({
    "nature_altar": dict(name="Nature Altar",
        desc="A living shrine deep in the Karamja jungle, vines coiling "
             "over ancient stone. ('craftrune' with rune essence)",
        exits={"out": "brimhaven"}, altar="nature", members=True),
    "law_altar": dict(name="Law Altar",
        desc="A wind-swept holy islet off Catherby's shore, humming with "
             "order. ('craftrune' with rune essence)",
        exits={"boat": "catherby"}, altar="law", members=True),
    "death_altar": dict(name="Death Altar",
        desc="A lightless crypt beneath Paterdomus where the air itself "
             "feels thin. ('craftrune' with rune essence)",
        exits={"up": "paterdomus"}, altar="death", members=True,
        qlock=("priest_in_peril", ("complete",),
               "Drezel bars the crypt stair. (Quest: Priest in Peril)")),
})
ROOMS["brimhaven"]["exits"]["altar"] = "nature_altar"
ROOMS["brimhaven"]["desc"] += " A vine-choked shrine glows in the jungle ('altar')."
ROOMS["catherby"]["exits"]["islet"] = "law_altar"
ROOMS["catherby"]["desc"] += " A ferryman poles out to a holy islet ('islet')."
ROOMS["paterdomus"]["exits"]["crypt"] = "death_altar"
REGIONS.update({"nature_altar": "Karamja", "law_altar": "Kandarin",
                "death_altar": "Morytania"})

# --- Wilderness agility course (level 52; great xp, real teeth) ---------------
ROOMS.update({
    "wilderness_course": dict(name="Wilderness Agility Course",
        desc="A gauntlet of rope swings and log balances strung over a "
             "ravine in the wastes. Only the sure-footed survive. "
             "('agility' to run a lap)",
        exits={"south": "deep_wilderness"},
        agility_course=(52, 48, 9)),
})
ROOMS["deep_wilderness"]["exits"]["course"] = "wilderness_course"
ROOMS["deep_wilderness"]["desc"] += (" Ropes and logs of an agility course "
                                     "sway over a ravine ('course').")
REGIONS["wilderness_course"] = "Wilderness"

# --- Slayer rewards (Vannaka trades slayer points) ------------------------------
add_item("slayer helmet", 50000, members=True, equip={
    "dstab": 30, "dslash": 32, "dcrush": 27, "dmagic": -1, "drange": 30,
    "slot": "head", "req": {"defence": 10}})

SLAYER_REWARDS = {
    "slayer helmet": (60, "a snarling helmet: +15% accuracy & damage "
                          "against your slayer task"),
    "slayer tome": (25, "Vannaka's teachings: +2,500 slayer xp, instantly"),
    "task skip": (8, "abandon your current task and get a fresh one"),
}


def cmd_slayerbuy(p, arg):
    if not getattr(p, "members", False):
        say("Slayer is a members skill. Type 'membership' to unlock it.",
            "bmagenta")
        return
    if p.location != "edgeville":
        say("Vannaka trades slayer points in Edgeville.", "grey")
        return
    want = arg.strip().lower()
    if not want:
        banner("Slayer Rewards", color="teal", line_color="teal")
        print("  " + paint(f"Your points: {p.slayer_points}", "white"))
        for name, (cost, desc) in SLAYER_REWARDS.items():
            print(f"  {name:14} " + paint(f"{cost:>3} pts", "teal")
                  + "  " + paint(desc, "grey"))
        say("  Buy with 'slayerbuy <reward>'.", "grey")
        return
    name = next((n for n in SLAYER_REWARDS if want in n), None)
    if not name:
        say("Vannaka doesn't trade that. ('slayerbuy' lists rewards.)", "grey")
        return
    cost, _desc = SLAYER_REWARDS[name]
    if p.slayer_points < cost:
        say(f"You need {cost} slayer points ({p.slayer_points} held). "
            "Complete tasks to earn more.", "byellow")
        return
    if name == "task skip" and not getattr(p, "slayer_task", None):
        say("You have no task to skip — see Vannaka ('talk').", "grey")
        return
    p.slayer_points -= cost
    if name in ("earmuffs", "mirror shield", "rock hammer"):
        p.add(name)
        say(f"Vannaka hands over the {name}. Use it well.", "teal")
        return
    if name == "slayer helmet":
        p.add("slayer helmet")
        say("Vannaka hands you a snarling SLAYER HELMET. Wear it on task "
            "and strike true.", "teal", "bold")
    elif name == "slayer tome":
        say("You absorb Vannaka's hard-won knowledge.", "teal")
        p.gain_xp("slayer", 2500)
    elif name == "task skip":
        p.slayer_task = None
        p.task_streak = 0
        say("Vannaka waves the task away. 'Talk' to me for a new one.",
            "teal")


HANDLERS["slayerbuy"] = cmd_slayerbuy
HANDLERS["rewards"] = cmd_slayerbuy


# ===========================================================================
#  INTERFACE REFINEMENTS  (character dashboard + item effect notes)
# ===========================================================================
def cmd_me(p, _a):
    """One-screen character dashboard."""
    banner(f"{p.name} — Combat level {p.combat_level()}", color="gold")
    total = sum(p.lvl(s) for s in SKILLS)
    txp = sum(p.skills[s] for s in SKILLS)
    done = sum(1 for k in ALL_QUESTS if _q(p, k) == "complete")
    ach = len(getattr(p, "achievements", []))
    bosses = getattr(p, "bosses", [])
    bank_val = sum(ITEMS.get(i, {}).get("value", 0) * q
                   for i, q in p.bank.items())
    task = getattr(p, "slayer_task", None)
    task_str = (f"  ·  task: {task['remaining']}/{task['amount']} "
                f"{task['monster']}s" if task and task.get("remaining")
                else "")
    log = _log_items()
    pages = sum(_log_count(p, g["items"]) == len(g["items"])
                for g in _log_pages().values())
    rows = [
        ("Total level", f"{total}   ({txp:,} xp)"),
        ("Quests", f"{done}/{len(ALL_QUESTS)} complete  ·  "
                   f"{quest_points(p)} quest points"),
        ("Achievements", f"{ach}/{len(ACHIEVEMENTS)} unlocked"),
        ("Collection", f"{_log_count(p, log)}/{len(log)} items  \u00b7  {pages}/"
                       f"{len(_log_pages())} pages"
                       + (f"  \u00b7  {_log_rank(p)}" if _log_rank(p) else "")),
        ("Combat", f"{getattr(p, 'kills', 0):,} kills  ·  "
                   f"{len(bosses)}/{len(_BOSSES)} bosses slain"),
        ("Slayer", f"level {p.lvl('slayer')}  ·  "
                   f"{p.slayer_points} points{task_str}"),
        ("Barrows", f"{getattr(p, 'barrows_loots', 0)} chest(s) looted"),
        ("Wealth", f"{p.coins:,} coins held  ·  bank worth ~{bank_val:,} gp"),
        ("Location", ROOMS[p.location]["name"]
                     + ("  ·  member" if p.members else "")),
    ]
    for k, v in rows:
        print("  " + paint(f"{k:13}", "byellow") + paint(v, "white"))
    first = getattr(p, "log_first", None)
    if first:
        say("  Latest log find: " + list(first)[-1], "grey")
    if bosses:
        say("  Bosses: " + ", ".join(sorted(bosses)), "grey")
    print("  " + paint("Next up      ", "bcyan", "bold")
          + paint(_next_goal(p), "bcyan"))
    say("  ('stats' for skills, 'quests', 'achievements', 'bestiary', 'log')", "grey")


HANDLERS["me"] = cmd_me
HANDLERS["character"] = cmd_me
HANDLERS["profile"] = cmd_me

# ===========================================================================
#  FARMING  (the 21st skill — crops grow on the action clock while you play)
# ===========================================================================
# 'plant <seed>' at a patch, adventure elsewhere, come back and 'harvest'.
# 'farm' shows every patch you own, anywhere in the world.

# seed -> (patch type, level, actions to grow, product, min, max, xp/harvest)
SEEDS = {
    "potato seed": ("allotment", 1, 30, "potato", 3, 6, 9),
    "onion seed": ("allotment", 5, 35, "onion", 3, 6, 11),
    "cabbage seed": ("allotment", 7, 40, "cabbage", 3, 6, 12),
    "sweetcorn seed": ("allotment", 20, 50, "sweetcorn", 3, 6, 19),
    "watermelon seed": ("allotment", 47, 70, "watermelon", 3, 5, 49),
    "guam seed": ("herb", 9, 45, "grimy guam", 3, 5, 13),
    "marrentill seed": ("herb", 14, 50, "grimy marrentill", 3, 5, 15),
    "tarromin seed": ("herb", 19, 55, "grimy tarromin", 3, 5, 18),
    "ranarr seed": ("herb", 32, 65, "grimy ranarr", 3, 5, 31),
}
for _s in SEEDS:
    add_item(_s, 40 if "ranarr" in _s else 4)
add_item("potato", 3, heal=2)
add_item("onion", 3, heal=1)
add_item("sweetcorn", 10, heal=3)
add_item("watermelon", 30, heal=5)

SHOPS["farming"] = {"potato seed": 4, "onion seed": 6, "cabbage seed": 8,
                    "sweetcorn seed": 25, "guam seed": 10,
                    "marrentill seed": 16, "tarromin seed": 24}

ROOMS["falador_park"]["patches"] = ["allotment", "herb"]
ROOMS["falador_park"]["shop"] = "farming"
ROOMS["falador_park"]["desc"] += (" A gardener tends tilled farming patches "
                                  "and sells seeds.")
ROOMS["lumbridge_farm"]["patches"] = ["allotment"]
ROOMS["lumbridge_farm"]["desc"] += " A tilled allotment patch waits for seeds."
ROOMS["catherby"]["patches"] = ["allotment", "herb"]
ROOMS["catherby"]["desc"] += " Farming patches line the shore road."
ROOMS["ardougne"]["patches"] = ["allotment", "herb"]
ROOMS["ardougne"]["desc"] += " Tilled patches sit north of the market."
ROOMS["canifis"]["patches"] = ["herb"]
ROOMS["canifis"]["desc"] += " A dark-soiled herb patch grows strangely well."

# the Draynor seed stall feeds thieving into farming
STALLS["seed stall"] = (27, 10, [("potato seed", 0.25), ("onion seed", 0.2),
                                 ("cabbage seed", 0.15),
                                 ("guam seed", 0.15),
                                 ("marrentill seed", 0.1),
                                 ("tarromin seed", 0.08),
                                 ("sweetcorn seed", 0.04),
                                 ("ranarr seed", 0.02),
                                 ("watermelon seed", 0.01)])
ROOMS["draynor_village"]["stalls"] = ["seed stall"]
ROOMS["draynor_village"]["desc"] += " A seed stall stands in the market."


def _patch_state(p, crop):
    """(ready?, actions left) for a planted crop."""
    grow = SEEDS[crop["seed"]][2]
    elapsed = getattr(p, "actions", 0) - crop["at"]
    return elapsed >= grow, max(0, grow - elapsed)


def _farm_gate(p):
    if not getattr(p, "members", False):
        say("Farming is a members skill. Type 'membership' to unlock it.",
            "bmagenta")
        return False
    return True


def cmd_plant(p, arg):
    if not _farm_gate(p):
        return
    patches = _room_view(p).get("patches", [])
    if not patches:
        say("There's no farming patch here. (Lumbridge farm, Falador Park, "
            "Catherby, Ardougne, Canifis)", "grey")
        return
    want = arg.strip().lower()
    if want and not want.endswith(" seed"):
        want += " seed"
    seed = want if want in SEEDS else \
        next((s for s in SEEDS if want and want in s), None) if want else \
        next((s for s in SEEDS if p.has(s)
              and SEEDS[s][0] in patches), None)
    if not seed:
        have = [s for s in SEEDS if p.has(s)]
        say("Plant what? You have: " + (", ".join(have) if have else
            "no seeds (seed stall in Draynor, farming shop in Falador Park, "
            "or monster drops)."), "bcyan")
        return
    ptype, lvl, grow, product, lo, hi, xp = SEEDS[seed]
    if ptype not in patches:
        say(f"No {ptype} patch here for {seed}.", "byellow")
        return
    pid = f"{p.location}:{ptype}"
    crop = getattr(p, "farm", {}).get(pid)
    if crop:
        ready, left = _patch_state(p, crop)
        say(f"The {ptype} patch already grows {crop['seed'].replace(' seed', '')}"
            + (" — it's READY ('harvest')." if ready
               else f" (~{left} actions to go)."), "byellow")
        return
    if p.lvl("farming") < lvl:
        say(f"You need farming level {lvl} to plant {seed}.", "byellow")
        return
    if not p.has(seed):
        say(f"You have no {seed}.", "byellow")
        return
    p.take(seed)
    p.farm[pid] = {"seed": seed, "at": getattr(p, "actions", 0)}
    say(f"You sow the {seed} into the {ptype} patch. It will be ready in "
        f"about {grow} actions — go adventure and come back!", "green")
    p.gain_xp("farming", _plant_xp(seed))
    return True


def cmd_harvest(p, arg):
    if not _farm_gate(p):
        return
    patches = _room_view(p).get("patches", [])
    if not patches:
        say("There's no farming patch here.", "grey")
        return
    want = arg.strip().lower()
    grown = [(t, getattr(p, "farm", {}).get(f"{p.location}:{t}"))
             for t in patches]
    grown = [(t, c) for t, c in grown if c and (not want or want in t)]
    if not grown:
        say("Nothing is planted here." if not want else
            f"Nothing growing in a '{want}' patch here.", "grey")
        return
    harvested = False
    for ptype, crop in grown:
        ready, left = _patch_state(p, crop)
        name = crop["seed"].replace(" seed", "")
        if not ready:
            say(f"The {name} isn't ready — about {left} actions to go.",
                "byellow")
            continue
        _pick_crop(p, ptype, crop)
        harvested = True
    return True if harvested else None


def cmd_farm(p, _a):
    if not _farm_gate(p):
        return
    banner("Your Patches", color="green", line_color="green")
    farm = getattr(p, "farm", {})
    if not farm:
        say("  Nothing planted anywhere. Patches: Lumbridge farm, Falador "
            "Park, Catherby, Ardougne, Canifis; trees also in Varrock, "
            "Taverley and the Gnome Stronghold. Stand at one and 'farm <seed>'. "
            "Get seeds from the Draynor "
            "seed stall, the Falador Park shop, or drops.", "grey")
        return
    for pid, crop in sorted(farm.items()):
        room, ptype = pid.split(":")
        ready, left = _patch_state(p, crop)
        name = crop["seed"].replace(" seed", "")
        state = paint("READY — 'farm' it!", "bgreen", "bold") if ready \
            else paint(f"~{left} actions to go", "byellow")
        print("  " + paint(f"{ROOMS[room]['name']:22}", "white")
              + paint(f"{ptype:10}", "grey")
              + paint(f"{name:12}", "green") + state)
    say(f"  Lifetime crops harvested: {getattr(p, 'crops', 0)}", "grey")


HANDLERS["plant"] = cmd_plant
HANDLERS["sow"] = cmd_plant
HANDLERS["harvest"] = cmd_harvest
HANDLERS["farm"] = cmd_farm
HANDLERS["patches"] = cmd_farm

# a few growers drop seeds now
for _mob, _seed, _ch in [("goblin", "potato seed", 0.15),
                         ("goblin", "cabbage seed", 0.08),
                         ("barbarian", "guam seed", 0.10),
                         ("hobgoblin", "marrentill seed", 0.10),
                         ("guard", "tarromin seed", 0.08),
                         ("moss giant", "ranarr seed", 0.05),
                         ("chaos druid", "ranarr seed", 0.06),
                         ("hill giant", "guam seed", 0.10),
                         ("ice giant", "watermelon seed", 0.05)]:
    if _mob in MONSTERS:
        MONSTERS[_mob]["drops"].append((_seed, 1, 2, _ch))


# ===========================================================================
#  CONSTRUCTION  (the 22nd skill — a house of your own outside Rimmington)
# ===========================================================================
# Saw logs into planks at the Varrock sawmill, claim your house ('go house'
# from Rimmington), and 'build' furniture with real perks — up to a portal
# chamber that teleports you home from anywhere.

add_item("plank", 30)
add_item("oak plank", 120)

# furniture -> (construction level, {materials}, xp, perk blurb)
FURNITURE = {
    "crude chair": (1, {"plank": 2}, 58,
                    "somewhere to sit. It's a start."),
    "oak bed": (10, {"oak plank": 3}, 180,
                "'rest' at home restores EVERYTHING — prayers included"),
    "workbench": (20, {"oak plank": 4}, 240,
                  "works as an anvil — 'smith' at home"),
    "kitchen range": (25, {"plank": 4, "steel bar": 1}, 140,
                      "'cook' at home"),
    "chapel altar": (45, {"oak plank": 6, "gold bar": 1}, 360,
                     "'pray altar' at home restores prayer points"),
    "portal chamber": (65, {"oak plank": 8, "law rune": 20}, 480,
                       "'home' teleports you here from anywhere"),
    # these are for training: build them again and again
    "oak table": (22, {"oak plank": 4}, 240, "good for training"),
    "carved oak table": (31, {"oak plank": 6}, 360, "good for training"),
    "oak larder": (33, {"oak plank": 8}, 480, "good for training"),
    "mahogany table": (52, {"mahogany plank": 6}, 840, "good for training"),
    "teak bench": (66, {"teak plank": 6}, 540, "good for training"),
    "oak dungeon door": (74, {"oak plank": 10}, 600, "good for training"),
    "gnome bench": (77, {"mahogany plank": 6}, 840, "good for training"),
}

ROOMS.update({
    "sawmill": dict(name="Varrock Sawmill",
        desc="A creaking mill north of the Grand Exchange. The operator "
             "saws logs into planks for a fee. ('saw logs [n]' — plain 25gp, "
             "oak 60gp, teak 125gp, mahogany 375gp)",
        exits={"south": "grand_exchange"}),
    "your_house": dict(name="Your House",
        desc="Your own plot on the edge of Rimmington. What it becomes is "
             "up to you. ('build' to see what you can add)",
        exits={"out": "rimmington"}),
})
ROOMS["grand_exchange"]["exits"]["mill"] = "sawmill"
ROOMS["grand_exchange"]["desc"] += " A sawmill creaks to the north ('mill')."
ROOMS["rimmington"]["exits"]["house"] = "your_house"
ROOMS["rimmington"]["desc"] += " Your house plot sits west of the village ('house')."
REGIONS.update({"sawmill": "Varrock", "your_house": "Rimmington"})

_SAW = {"logs": ("plank", 25), "oak logs": ("oak plank", 60)}


def cmd_saw(p, arg):
    if p.location != "sawmill":
        say("You need the sawmill, north of the Grand Exchange.", "grey")
        return
    want = arg.strip().lower() or next((l for l in _SAW if p.has(l)), "logs")
    logs = want if want in _SAW else want + " logs" \
        if want + " logs" in _SAW else None
    if not logs:
        say("The sawmill takes: " + ", ".join(_SAW), "grey")
        return
    plank, fee = _SAW[logs]
    if not p.has(logs):
        say(f"You have no {logs}.", "byellow")
        return
    if not p.has("coins", fee):
        say(f"The operator charges {fee} coins per {plank}.", "byellow")
        return
    p.take(logs)
    p.take("coins", fee)
    p.add(plank)
    say(f"The saw screams through the {logs} — one {plank}. (-{fee} coins)")
    return True


def cmd_build(p, arg):
    if not getattr(p, "members", False):
        say("Construction is a members skill. Type 'membership' to unlock "
            "it.", "bmagenta")
        return
    if p.location != "your_house":
        say("You can only build in your own house ('go house' from "
            "Rimmington).", "grey")
        return
    want = arg.strip().lower()
    if not want and _QUIET:
        return
    if not want:
        banner("Your House — Construction", color="brown", line_color="brown")
        for name, (lvl, mats, xp, perk) in FURNITURE.items():
            built = name in p.house
            mark = (paint("✓ ", "bgreen") if built else "") + \
                paint(f"lvl {lvl}: " + ", ".join(f"{q}x {m}"
                      for m, q in mats.items()), "grey")
            print("  " + paint(f"{name:17}", "bwhite" if not built else "grey")
                  + mark + "  " + paint(perk, "bcyan"))
        say("  'build <furniture> [n|all]' — you'll need a hammer. Build a "
            "piece again to replace it: the XP is the same. Planks come from "
            "the Varrock sawmill.", "grey")
        return
    name = want if want in FURNITURE else \
        next((f for f in FURNITURE if want in f), None)
    if not name:
        say("You can't build that. ('build' lists your options.)", "grey")
        return
    lvl, mats, xp, perk = FURNITURE[name]
    if p.lvl("construction") < lvl:
        say(f"You need construction level {lvl} for a {name}.", "byellow")
        return
    if not p.find_tool("hammer"):
        say("You need a hammer.", "byellow")
        return
    missing = [f"{q}x {m}" for m, q in mats.items() if not p.has(m, q)]
    if missing:
        say("You still need: " + ", ".join(missing) + ".", "byellow")
        return
    for m, q in mats.items():
        p.take(m, q)
    if name in p.house:
        say(f"You take out the old {name} and build a new one.", "bgreen")
    else:
        p.house.append(name)
        if not _QUIET:
            banner(f"Built: {name}", color="brown", line_color="brown")
        say(f"You hammer the {name} together. ({perk})", "bgreen")
    p.gain_xp("construction", _plank_xp(p, xp))
    return True


def cmd_home(p, _a):
    if "portal chamber" not in getattr(p, "house", []):
        say("You have no portal chamber. (Build one in your house — "
            "construction 65.)", "grey")
        return
    if p.location == "your_house":
        say("You're already home.", "grey")
        return
    say("The portal hums and folds the world around you — you step out "
        "into your own house.", "bmagenta")
    p.location = "your_house"
    cmd_look(p, "")


HANDLERS["saw"] = cmd_saw
HANDLERS["build"] = cmd_build
HANDLERS["home"] = cmd_home
BATCHABLE.update({"saw", "build"})

# ===========================================================================
#  HUNTER  (the 23rd skill — traps spring on the action clock)
# ===========================================================================
# Buy traps at the Feldip Hunting Grounds south of Ardougne, 'settrap' for a
# creature, adventure a while, and 'check' your traps. More levels = more
# simultaneous traps.

# creature -> (trap item, level, actions to spring, catch xp, {loot: qty})
HUNT = {
    "crimson swift": ("bird snare", 1, 12, 34,
                      {"raw bird meat": 1, "feather": 8}),
    "copper longtail": ("bird snare", 9, 12, 61,
                        {"raw bird meat": 1, "feather": 12}),
    "barb-tailed kebbit": ("box trap", 33, 16, 168, {"kebbit spike": 2}),
    "grey chinchompa": ("box trap", 53, 18, 198, {"chinchompa": 1}),
    "red chinchompa": ("box trap", 63, 20, 265, {"red chinchompa": 1}),
}
add_item("bird snare", 6)
add_item("box trap", 38)
add_item("raw bird meat", 4)
RAW_TO_COOKED["raw bird meat"] = ("cooked bird meat", "burnt chicken", 1)
COOK_XP["raw bird meat"] = 30
add_item("cooked bird meat", 8, heal=4)
add_item("kebbit spike", 250)
add_item("chinchompa", 700)
add_item("red chinchompa", 1500)

SHOPS["hunter"] = {"bird snare": 6, "box trap": 38}

ROOMS.update({
    "feldip_hills": dict(name="Feldip Hunting Grounds",
        desc="Rolling scrubland south of Ardougne, alive with darting birds "
             "and chinchompas. A grizzled tracker sells traps. "
             "('settrap <creature>', then 'check' later)",
        exits={"north": "ardougne"}, shop="hunter", members=True),
})
ROOMS["ardougne"]["exits"]["south"] = "feldip_hills"
ROOMS["ardougne"]["desc"] += " Hunting grounds stretch to the south."
REGIONS["feldip_hills"] = "Kandarin"


def _trap_slots(p):
    return 1 + _cape(p, "hunter") + p.lvl("hunter") // 20      # 1 at lvl 1 -> 5 at 80+


def _hunter_gate(p):
    if not getattr(p, "members", False):
        say("Hunter is a members skill. Type 'membership' to unlock it.",
            "bmagenta")
        return False
    return True


def cmd_settrap(p, arg):
    if not _hunter_gate(p):
        return
    if p.location != "feldip_hills":
        say("The hunting grounds are south of Ardougne.", "grey")
        return
    want = arg.strip().lower()
    creature = next((c for c in HUNT if want and want in c), None)
    if not creature:
        say("Trap what? " + "; ".join(
            f"{c} (lvl {v[1]}, {v[0]})" for c, v in HUNT.items()), "bcyan")
        return
    trap, lvl, spring, xp, loot = HUNT[creature]
    if p.lvl("hunter") < lvl:
        say(f"You need hunter level {lvl} for {creature}s.", "byellow")
        return
    if not p.has(trap):
        say(f"You need a {trap} (sold here).", "byellow")
        return
    traps = getattr(p, "traps", {})
    if len(traps) >= _trap_slots(p):
        say(f"You can only manage {_trap_slots(p)} trap(s) at your level — "
            "'check' the ones you have.", "byellow")
        return
    p.take(trap)
    slot = str(max([int(k) for k in traps] + [0]) + 1)
    traps[slot] = {"creature": creature, "at": getattr(p, "actions", 0)}
    p.traps = traps
    say(f"You set the {trap} for a {creature}. Give it ~{spring} actions, "
        "then 'check'.", "orange")
    p.gain_xp("hunter", max(3, xp // 8))
    return True


def cmd_checktraps(p, _a):
    if not _hunter_gate(p):
        return
    traps = getattr(p, "traps", {})
    if not traps:
        say("You have no traps set. ('settrap' at the Feldip Hunting "
            "Grounds)", "grey")
        return
    if p.location != "feldip_hills":
        say(f"Your {len(traps)} trap(s) are at the Feldip Hunting Grounds — "
            "go there to 'check' them.", "grey")
        return
    for slot in sorted(traps, key=int):
        info = traps[slot]
        creature = info["creature"]
        trap, lvl, spring, xp, loot = HUNT[creature]
        elapsed = getattr(p, "actions", 0) - info["at"]
        if elapsed < spring:
            say(f"  The {trap} for the {creature} hasn't sprung yet "
                f"(~{spring - elapsed} actions).", "byellow")
            continue
        del traps[slot]
        chance = clamp(0.45 + (p.lvl("hunter") - lvl) * 0.015, 0.45, 0.95)
        if random.random() < chance:
            got = ", ".join(f"{q}x {i}" for i, q in loot.items())
            for i, q in loot.items():
                p.add(i, q)
            p.add(trap)                       # trap recovered
            say(f"  Caught a {creature}! ({got})", "bgreen")
            p.gain_xp("hunter", xp)
        else:
            p.add(trap)
            say(f"  The {creature} sprang the trap and escaped. You reset "
                "the pieces.", "grey")
    return True


HANDLERS["settrap"] = cmd_settrap
HANDLERS["trap"] = cmd_settrap
HANDLERS["check"] = cmd_checktraps
HANDLERS["checktraps"] = cmd_checktraps
HANDLERS["traps"] = cmd_checktraps


# ===========================================================================
#  GOD WARS DUNGEON  (four generals, kill count, godswords)
# ===========================================================================
# A frozen chasm in the deep Wilderness. Slay a god's followers for kill
# count (10 opens their general's door — and is consumed). Each general
# fights differently; all drop godsword shards, rarely their hilt. Smith 3
# shards into a blade (smithing 80), then 'smith <god> godsword'.

GWD_FOLLOWERS = {"spiritual warrior": "bandos", "aviansie": "armadyl",
                 "bloodveld": "zamorak", "knight of saradomin": "saradomin"}

_add_mob("spiritual warrior",
    {"abonus": 15, "atktype": ["slash"], "att": 80, "cb": 115, "dstab": 40,
     "dslash": 40, "dcrush": 35, "dmagic": 20, "drange": 40, "def": 60,
     "hp": 65, "maxhit": 11, "str": 85, "weak": "crush"},
    [("big bones", 1, 1, 1.0), ("coins", 80, 400, 0.8)],
    members=True, rank="elite")
_add_mob("aviansie",
    {"abonus": 25, "atktype": ["ranged"], "att": 70, "cb": 92, "dstab": 30,
     "dslash": 30, "dcrush": 30, "dmagic": 30, "drange": 45, "def": 55,
     "hp": 60, "maxhit": 10, "str": 60, "weak": "ranged"},
    [("bones", 1, 1, 1.0), ("coins", 60, 350, 0.8),
     ("adamant bar", 1, 2, 0.15)], members=True, rank="elite")
MONSTERS["aviansie"]["flying"] = True
_add_mob("bloodveld",
    {"abonus": 10, "atktype": ["crush"], "att": 75, "cb": 76, "dstab": 25,
     "dslash": 25, "dcrush": 25, "dmagic": 25, "drange": 25, "def": 50,
     "hp": 70, "maxhit": 10, "str": 80, "weak": "slash"},
    [("big bones", 1, 1, 1.0), ("coins", 60, 350, 0.8)],
    members=True, rank="elite")
_add_mob("knight of saradomin",
    {"abonus": 20, "atktype": ["slash"], "att": 85, "cb": 101, "dstab": 45,
     "dslash": 45, "dcrush": 40, "dmagic": 30, "drange": 45, "def": 65,
     "hp": 65, "maxhit": 11, "str": 80, "weak": "crush"},
    [("bones", 1, 1, 1.0), ("coins", 80, 400, 0.8)],
    members=True, rank="elite")

# --- the generals -------------------------------------------------------------
_GOD_ART = r'''
        \\  ______________  //
         \\/    \    /    \//
         |  (@)  |  |  (@)  |
          \_____/ || \_____/
           /##### || #####\
          |__/  WAAAGH  \__|
'''


def _god_intro(name):
    return [_tint(_GOD_ART, "grey"), _tint(_GOD_ART, "byellow", "bold"),
            _tint(_GOD_ART, "bred", "bold")]


def _god_death(name):
    return [_tint(_GOD_ART, "bred"), _tint(_GOD_ART, "grey", "dim")]


def _stomp_drain(p, m, dmg):
    p.stat_drain["defence"] = p.stat_drain.get("defence", 0) + 2
    print("  " + paint("The stomp rattles your armour! (-2 defence)", "bblue"))


GRAARDOR_ATTACKS = [
    {"label": "a fist like a falling boulder", "verb": "swings",
     "color": ("bred", "bold"),
     "builder": lambda: [_tint(_GOD_ART, "bred", "bold")],
     "mult": 1.3, "w": 4, "atype": "crush"},
    {"label": "a squall of skull-sized gravel", "verb": "hurls",
     "color": ("byellow",),
     "builder": lambda: [_tint(_GOD_ART, "byellow")],
     "mult": 0.9, "w": 3, "atype": "ranged"},
    {"label": "a ground-splitting stomp", "verb": "delivers",
     "color": ("brown", "bold"),
     "builder": lambda: [_tint(_GOD_ART, "brown", "bold")],
     "mult": 1.1, "w": 2, "atype": "crush", "effect": _stomp_drain},
]

KREE_ATTACKS = [
    {"label": "a shrieking blast of wind", "verb": "summons",
     "color": ("bcyan", "bold"),
     "builder": lambda: [_tint(_GOD_ART, "bcyan", "bold")],
     "mult": 1.2, "w": 3, "atype": "ranged"},
    {"label": "a spiralling tornado", "verb": "conjures",
     "color": ("bwhite",),
     "builder": lambda: [_tint(_GOD_ART, "bwhite")],
     "mult": 1.0, "w": 2, "atype": "magic"},
]

KRIL_ATTACKS = [
    {"label": "twin blazing scimitars", "verb": "whirls",
     "color": ("bred", "bold"),
     "builder": lambda: [_tint(_GOD_ART, "bred", "bold")],
     "mult": 1.2, "w": 3, "atype": "slash"},
    {"label": "a gout of demonfire", "verb": "breathes",
     "color": ("orange", "bold"),
     "builder": lambda: [_tint(_GOD_ART, "orange", "bold")],
     "mult": 1.0, "w": 2, "atype": "magic"},
]

ZILYANA_MELEE = [
    {"label": "her crackling blade", "verb": "flickers in with",
     "color": ("bwhite", "bold"),
     "builder": lambda: [_tint(_GOD_ART, "bwhite", "bold")],
     "mult": 1.0, "w": 1, "atype": "slash"},
]
ZILYANA_MAGIC = [
    {"label": "a bolt of searing light", "verb": "hurls",
     "color": ("byellow", "bold"),
     "builder": lambda: [_tint(_GOD_ART, "byellow", "bold")],
     "mult": 1.0, "w": 1, "atype": "magic"},
]


def _kril_take_turn(p, m):
    # his scythe smashes THROUGH protection prayers a quarter of the time
    if p.prayer_protects("melee") and random.random() < 0.25:
        dmg = random.randint(10, m["max_hit"] + 6)
        p.hp -= dmg
        drain = random.randint(8, 16)
        p.prayer_points = max(0, p.prayer_points - drain)
        say("K'ril Tsutsaroth roars — his scythe tears STRAIGHT THROUGH "
            f"your prayer for {dmg}! (-{drain} prayer)", "bred", "bold")
        print("  " + paint("HP ", "white")
              + bar_meter(max(p.hp, 0), p.max_hp, 18))
        return "died" if p.hp <= 0 else None
    return _boss_take_turn(p, m, KRIL_ATTACKS)


def _zilyana_take_turn(p, m):
    if _boss_take_turn(p, m, ZILYANA_MELEE) == "died":
        return "died"
    say("She blurs with impossible speed — a second strike!", "bwhite")
    return _boss_take_turn(p, m, ZILYANA_MAGIC)


_GENERALS = {
    "general graardor": ("bandos",
        {"abonus": 40, "atktype": ["crush", "ranged"], "att": 180, "cb": 624,
         "dstab": 70, "dslash": 70, "dcrush": 60, "dmagic": 60, "drange": 70,
         "def": 90, "hp": 255, "maxhit": 26, "str": 190, "weak": "stab"},
        [("big bones", 1, 1, 1.0), ("coins", 2000, 9000, 1.0),
         ("bandos chestplate", 1, 1, 0.08), ("bandos tassets", 1, 1, 0.08),
         ("godsword shard", 1, 1, 0.25), ("bandos hilt", 1, 1, 0.05)],
        lambda p, m: _boss_take_turn(p, m, GRAARDOR_ATTACKS)),
    "kree'arra": ("armadyl",
        {"abonus": 45, "atktype": ["ranged", "magic"], "att": 160, "cb": 580,
         "dstab": 60, "dslash": 60, "dcrush": 60, "dmagic": 70, "drange": 75,
         "def": 80, "hp": 230, "maxhit": 20, "str": 150, "weak": "ranged"},
        [("big bones", 1, 1, 1.0), ("coins", 2000, 9000, 1.0),
         ("armadyl chestplate", 1, 1, 0.08),
         ("armadyl chainskirt", 1, 1, 0.08),
         ("godsword shard", 1, 1, 0.25), ("armadyl hilt", 1, 1, 0.05)],
        lambda p, m: _boss_take_turn(p, m, KREE_ATTACKS)),
    "k'ril tsutsaroth": ("zamorak",
        {"abonus": 40, "atktype": ["slash", "magic"], "att": 170, "cb": 650,
         "dstab": 65, "dslash": 65, "dcrush": 65, "dmagic": 65, "drange": 65,
         "def": 85, "hp": 255, "maxhit": 24, "str": 180, "weak": "slash"},
        [("big bones", 1, 1, 1.0), ("coins", 2000, 9000, 1.0),
         ("zamorakian spear", 1, 1, 0.08),
         ("godsword shard", 1, 1, 0.25), ("zamorak hilt", 1, 1, 0.05)],
        _kril_take_turn),
    "commander zilyana": ("saradomin",
        {"abonus": 50, "atktype": ["slash", "magic"], "att": 175, "cb": 596,
         "dstab": 60, "dslash": 60, "dcrush": 55, "dmagic": 70, "drange": 60,
         "def": 80, "hp": 240, "maxhit": 16, "str": 150, "weak": "crush"},
        [("bones", 1, 1, 1.0), ("coins", 2000, 9000, 1.0),
         ("saradomin sword", 1, 1, 0.10),
         ("godsword shard", 1, 1, 0.25), ("saradomin hilt", 1, 1, 0.05)],
        _zilyana_take_turn),
}
for _g, (_god, _st, _drops, _turn) in _GENERALS.items():
    _add_mob(_g, _st, _drops, members=True)
    MONSTERS[_g]["boss"] = True
    MONSTERS[_g]["rank"] = "boss"
    _BOSSES.add(_g)
    BOSS_TURN[_g] = _turn
    BOSS_INTRO[_g] = _god_intro
    BOSS_DEATH[_g] = _god_death
MONSTERS["kree'arra"]["flying"] = True

# --- the rooms ------------------------------------------------------------------
ROOMS.update({
    "gwd_entrance": dict(name="God Wars Dungeon",
        desc="A frozen chasm where four god armies wage an endless war. "
             "Sealed doors bear each god's sigil — slay their followers for "
             "the kill count to enter (10 per door).",
        exits={"up": "deep_wilderness", "bandos": "bandos_stronghold",
               "armadyl": "armadyl_eyrie", "zamorak": "zamorak_fortress",
               "saradomin": "saradomin_encampment"},
        gwd=True, members=True),
    "bandos_stronghold": dict(name="Bandos' Stronghold",
        desc="Ogre-forged iron and the stink of war. Spiritual warriors "
             "drill for a battle that never ends.",
        exits={"out": "gwd_entrance", "door": "graardor_arena"},
        monsters=["spiritual warrior"], gwd=True, members=True),
    "graardor_arena": dict(name="Graardor's Arena",
        desc="A shattered throne room. GENERAL GRAARDOR bellows a challenge "
             "that cracks the ice.",
        exits={"out": "bandos_stronghold"},
        monsters=["general graardor"], kc_lock=("bandos", 10),
        gwd=True, members=True),
    "armadyl_eyrie": dict(name="Armadyl's Eyrie",
        desc="A wind-scoured spire open to the black sky. Aviansie wheel "
             "overhead on vast wings.",
        exits={"out": "gwd_entrance", "door": "kree_arena"},
        monsters=["aviansie"], gwd=True, members=True),
    "kree_arena": dict(name="Kree'arra's Roost",
        desc="The eyrie's summit. KREE'ARRA hangs in the howling air — "
             "blades will barely reach him up there.",
        exits={"out": "armadyl_eyrie"},
        monsters=["kree'arra"], kc_lock=("armadyl", 10),
        gwd=True, members=True),
    "zamorak_fortress": dict(name="Zamorak's Fortress",
        desc="Black iron and open flame. Bloodvelds drag their tongues "
             "across the ice.",
        exits={"out": "gwd_entrance", "door": "kril_arena"},
        monsters=["bloodveld"], gwd=True, members=True),
    "kril_arena": dict(name="K'ril's Sanctum",
        desc="A cathedral of fire. K'RIL TSUTSAROTH unfurls to his full "
             "height — prayers mean little to his scythe.",
        exits={"out": "zamorak_fortress"},
        monsters=["k'ril tsutsaroth"], kc_lock=("zamorak", 10),
        gwd=True, members=True),
    "saradomin_encampment": dict(name="Saradomin's Encampment",
        desc="White banners over cold ground. Knights of Saradomin hold "
             "their line with weary discipline.",
        exits={"out": "gwd_entrance", "door": "zilyana_arena"},
        monsters=["knight of saradomin"], gwd=True, members=True),
    "zilyana_arena": dict(name="Zilyana's Ground",
        desc="A ring of shattered ice. COMMANDER ZILYANA paces faster than "
             "the eye can follow.",
        exits={"out": "saradomin_encampment"},
        monsters=["commander zilyana"], kc_lock=("saradomin", 10),
        gwd=True, members=True),
})
ROOMS["deep_wilderness"]["exits"]["chasm"] = "gwd_entrance"
ROOMS["deep_wilderness"]["desc"] += (" A frozen chasm yawns in the north — "
                                     "the God Wars rage below ('chasm').")
for _rm in ("gwd_entrance", "bandos_stronghold", "graardor_arena",
            "armadyl_eyrie", "kree_arena", "zamorak_fortress", "kril_arena",
            "saradomin_encampment", "zilyana_arena"):
    REGIONS[_rm] = "Wilderness"

# --- god gear ----------------------------------------------------------------------
add_item("bandos chestplate", 2500000, members=True, equip={
    "dstab": 92, "dslash": 90, "dcrush": 88, "dmagic": -5, "drange": 92,
    "str": 4, "slot": "body", "req": {"defence": 65}})
add_item("bandos tassets", 2000000, members=True, equip={
    "dstab": 85, "dslash": 82, "dcrush": 80, "dmagic": -5, "drange": 85,
    "str": 2, "slot": "legs", "req": {"defence": 65}})
add_item("armadyl chestplate", 2500000, members=True, equip={
    "arange": 33, "dstab": 55, "dslash": 55, "dcrush": 55, "dmagic": 50,
    "drange": 90, "slot": "body", "req": {"ranged": 70}})
add_item("armadyl chainskirt", 2000000, members=True, equip={
    "arange": 20, "dstab": 50, "dslash": 50, "dcrush": 50, "dmagic": 45,
    "drange": 85, "slot": "legs", "req": {"ranged": 70}})
add_item("zamorakian spear", 2000000, members=True, equip={
    "astab": 85, "aslash": 65, "acrush": 65, "str": 75, "prayer": 2,
    "slot": "weapon", "req": {"attack": 70}})
add_item("saradomin sword", 1200000, members=True, equip={
    "aslash": 82, "acrush": 60, "str": 82, "prayer": 1,
    "slot": "weapon", "req": {"attack": 70}})
add_item("godsword shard", 100000, members=True)
add_item("godsword blade", 350000, members=True)
for _h in ("bandos hilt", "armadyl hilt", "zamorak hilt", "saradomin hilt"):
    add_item(_h, 500000, members=True)

_GS_EQUIP = {"aslash": 95, "acrush": 80, "str": 110, "slot": "weapon",
             "req": {"attack": 75}}
for _gs in ("bandos godsword", "armadyl godsword", "zamorak godsword",
            "saradomin godsword"):
    add_item(_gs, 3000000, members=True, equip=dict(_GS_EQUIP))


def _bgs_after(p, m):
    m["defence"] = max(1, m["defence"] - 15)
    print("  " + paint("The blow SHATTERS its defences!", "byellow"))


def _zgs_after(p, m):
    m["stunned"] = True
    print("  " + paint("Ice erupts — it is frozen solid and loses its "
                       "next turn!", "bcyan"))


def _sgs_after(p, m):
    heal = 15
    p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
    p.prayer_points = min(p.prayer_max(), p.prayer_points + 5)
    print("  " + paint(f"Holy light knits your wounds (+{heal} hp, "
                       "+5 prayer).", "bgreen"))


SPECIAL_ATTACKS.update({
    "bandos godsword": {"name": "Warstrike", "cost": 50, "hits": 1,
                        "acc": 1.2, "dmg": 1.21, "after": _bgs_after,
                        "desc": "a colossal blow that shatters the enemy's "
                                "defences"},
    "armadyl godsword": {"name": "Judgement", "cost": 50, "hits": 1,
                         "acc": 1.2, "dmg": 1.375,
                         "desc": "the heaviest single strike in the game"},
    "zamorak godsword": {"name": "Ice Cleave", "cost": 50, "hits": 1,
                         "acc": 1.1, "dmg": 1.1, "after": _zgs_after,
                         "desc": "freezes the enemy solid — it loses its "
                                 "next turn"},
    "saradomin godsword": {"name": "Healing Blade", "cost": 50, "hits": 1,
                           "acc": 1.1, "dmg": 1.1, "after": _sgs_after,
                           "desc": "restores your health and prayer as it "
                                   "strikes"},
})


def _smith_godsword(p, arg):
    """'smith godsword' (3 shards -> blade), 'smith <god> godsword'."""
    a = arg.strip().lower()
    god = next((g for g in ("bandos", "armadyl", "zamorak", "saradomin")
                if a.startswith(g)), None)
    if god:
        if not p.has("godsword blade"):
            say("You need a godsword blade (smith 3 godsword shards).",
                "byellow")
            return
        hilt = f"{god} hilt"
        if not p.has(hilt):
            say(f"You need a {hilt} — {god}'s general guards it.", "byellow")
            return
        p.take("godsword blade")
        p.take(hilt)
        sword = f"{god} godsword"
        p.add(sword)
        banner(sword.upper(), color="gold", line_color="gold")
        say(f"The hilt seats with a sound like a struck bell. The "
            f"{sword.upper()} is whole again.", "gold", "bold")
        p.gain_xp("smithing", 200)
        return
    if p.lvl("smithing") < 80:
        say("You need smithing level 80 to reforge a godsword blade.",
            "byellow")
        return
    if not p.has("godsword shard", 3):
        say(f"You need 3 godsword shards ({p.count('godsword shard')} held) "
            "— the generals drop them.", "byellow")
        return
    p.take("godsword shard", 3)
    p.add("godsword blade")
    say("You hammer the three shards into a single terrible GODSWORD BLADE. "
        "Now for a hilt... ('smith <god> godsword')", "gold", "bold")
    p.gain_xp("smithing", 400)


# items whose powers aren't visible in raw stats — shown by 'examine'
EFFECT_NOTES = {
    "ring of recoil": "when a monster hits you, it takes 1 damage back "
                      "(can't land the killing blow)",
    "ring of life": "at a tenth of your health it crumbles and teleports "
                    "you to Lumbridge, alive",
    "ring of forging": "iron bars never fail to smelt while worn",
    "ring of wealth": "+25% coins from monster drops",
    "slayer helmet": "+15% accuracy and damage against your slayer task",
    "anti-dragon shield": "soaks dragonfire — breath damage cut to a third",
    "fire cape": "proof you conquered the Fight Caves; the best cape there is",
    "spade": "digs into burial mounds and suspicious molehills",
}
_BARROWS_SET_NOTES = {
    "dharok": "SET (weapon+body): your max hit climbs as YOUR hp falls — "
              "up to double at death's door",
    "ahrim": "SET (weapon+body): magic hits may sap the monster's strength",
    "karil": "SET (weapon+body): ranged hits may corrode the monster's "
             "defence",
    "guthan": "SET (weapon+body): a quarter of your hits siphon life, "
              "healing you",
    "torag": "SET (weapon+body): hits may leave the monster reeling, "
             "losing its turn",
    "verac": "SET (weapon+body): a quarter of your misses strike true "
             "anyway",
}
for _piece in BARROWS_GEAR:
    EFFECT_NOTES[_piece] = _BARROWS_SET_NOTES[_piece.split("'")[0]]


def _barrows_set(p):
    """The brother whose weapon AND body you wear (else None)."""
    w = p.equipment.get("weapon") or ""
    b = p.equipment.get("body") or ""
    for bro in ("dharok", "ahrim", "karil", "guthan", "torag", "verac"):
        if w.startswith(bro) and b.startswith(bro):
            return bro
    return None


def _barrows_set_proc(p, m, bro, kind, dmg):
    """On-hit set effects (dharok & verac are handled in the hit roll)."""
    if bro == "guthan" and random.random() < 0.25 and p.hp < p.max_hp:
        heal = max(1, dmg // 2)
        p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
        print("  " + paint(f"Guthan's spear siphons life (+{heal} hp).",
                           "lime"))
    elif bro == "ahrim" and kind == "magic" and random.random() < 0.25:
        m["attack"] = max(1, m["attack"] - 5)
        print("  " + paint("Ahrim's blight saps its strength!", "bblue"))
    elif bro == "karil" and kind == "ranged" and random.random() < 0.25:
        m["defence"] = max(1, m["defence"] - 5)
        print("  " + paint("Karil's taint corrodes its defence!", "bblue"))
    elif bro == "torag" and random.random() < 0.15:
        m["stunned"] = True
        print("  " + paint("Torag's hammers leave it reeling!", "teal"))


def _cave_on_kill(p, target):
    """Advance the Fight Caves after each wave kill; crown the champion."""
    wave = getattr(p, "cave_wave", 0)
    if not wave or p.location != "fight_caves" \
            or target != CAVE_WAVES[wave - 1]:
        return
    if wave < len(CAVE_WAVES):
        p.cave_wave += 1
        nxt = CAVE_WAVES[p.cave_wave - 1]
        say(f"Wave {wave} cleared! Catch your breath, eat up — then 'next' "
            f"(wave {p.cave_wave}/{len(CAVE_WAVES)}: {nxt}).",
            "byellow", "bold")
    else:
        p.cave_wave = 0
        show_art(ART_QUEST, "gold", center=True)
        banner("THE FIGHT CAVES — CONQUERED", color="orange", line_color="red")
        p.add("fire cape")
        _log_loot(p, "fire cape", 1, "tztok-jad")
        say("TzHaar-Mej-Jal: \"You defeated TzTok-Jad?! Unbelievable, JalYt! "
            "Take this — you have earned it.\"", "orange", "bold")
        say("You receive a FIRE CAPE! ('equip fire cape')", "bgreen", "bold")


# ===========================================================================
#  THE KHARIDIAN DESERT  (heat, thieves, the Duel Arena, and the Queen)
# ===========================================================================
# South through the Shantay Pass the sun becomes a monster: carry waterskins
# or burn. Pollnivneach fences stolen goods, Nardah's fountain restores the
# faithful, gamblers stake coins at the Duel Arena — and beneath the sands,
# the Kalphite Queen waits in two bodies.

add_item("waterskin", 10)
add_item("kebab", 12, heal=6)

SHOPS["shantay"] = {"waterskin": 10, "knife": 6, "bread": 12}
SHOPS["kebab"] = {"kebab": 12, "waterskin": 12}

PICKPOCKET["menaphite thug"] = (65, 137, 140, 5)

_add_mob("desert bandit",
    {"abonus": 10, "atktype": ["slash"], "att": 40, "cb": 41, "dstab": 15,
     "dslash": 15, "dcrush": 15, "dmagic": 10, "drange": 15, "def": 30,
     "hp": 40, "maxhit": 6, "str": 40, "weak": "crush"},
    [("coins", 20, 180, 0.9), ("waterskin", 1, 2, 0.3)],
    members=True, rank="medium")

_add_mob("kalphite worker",
    {"abonus": 5, "atktype": ["crush"], "att": 25, "cb": 28, "dstab": 20,
     "dslash": 20, "dcrush": 10, "dmagic": 15, "drange": 20, "def": 22,
     "hp": 32, "maxhit": 4, "str": 25, "weak": "crush"},
    [("coins", 10, 80, 0.7), ("waterskin", 1, 1, 0.1)],
    members=True, rank="medium")

_add_mob("kalphite soldier",
    {"abonus": 20, "atktype": ["crush"], "att": 75, "cb": 85, "dstab": 45,
     "dslash": 45, "dcrush": 25, "dmagic": 35, "drange": 45, "def": 60,
     "hp": 90, "maxhit": 12, "str": 80, "weak": "crush"},
    [("coins", 80, 400, 0.9), ("mithril bar", 1, 1, 0.1)],
    members=True, rank="elite")

# --- the Queen: two bodies, one grudge ------------------------------------------
KQ_ART = r"""
       \_          _/
        \ \__    __/ /
     ____\/##\==/##\/____
    <=((  \(@)==(@)/  ))=>
        \_/|/    \|\_/
      _/  /|      |\  \_
     <__ / |______| \ __>
"""


def _kq_intro(name):
    return [_tint(KQ_ART, "brown"), _tint(KQ_ART, "byellow", "bold"),
            _tint(KQ_ART, "orange", "bold")]


def _kq_death(name):
    return [_tint(KQ_ART, "orange"), _tint(KQ_ART, "grey", "dim")]


KQ_ATTACKS = [
    {"label": "her scything mandibles", "verb": "snaps with",
     "color": ("byellow", "bold"),
     "builder": lambda: [_tint(KQ_ART, "byellow", "bold")],
     "mult": 1.2, "w": 3, "atype": "crush"},
    {"label": "a hail of hardened chitin", "verb": "flings",
     "color": ("brown",),
     "builder": lambda: [_tint(KQ_ART, "brown")],
     "mult": 1.0, "w": 2, "atype": "ranged"},
    {"label": "a crackling bolt of hive-magic", "verb": "spits",
     "color": ("bmagenta", "bold"),
     "builder": lambda: [_tint(KQ_ART, "bmagenta", "bold")],
     "mult": 1.1, "w": 2, "atype": "magic"},
]

_add_mob("kalphite queen",
    {"abonus": 35, "atktype": ["crush", "ranged", "magic"], "att": 150,
     "cb": 333, "dstab": 70, "dslash": 70, "dcrush": 50, "dmagic": 60,
     "drange": 70, "def": 85, "hp": 255, "maxhit": 22, "str": 150,
     "weak": "crush"},
    [("big bones", 1, 1, 1.0), ("coins", 3000, 12000, 1.0),
     ("dragon chainbody", 1, 1, 0.04), ("uncut diamond", 1, 2, 0.15),
     ("grimy ranarr", 1, 3, 0.3), ("waterskin", 2, 4, 0.5)], members=True)
MONSTERS["kalphite queen"]["boss"] = True
MONSTERS["kalphite queen"]["rank"] = "boss"
MONSTERS["kalphite queen"]["carapace"] = True
MONSTERS["kalphite queen"]["transform"] = True
MONSTERS["kalphite queen"]["transform_flies"] = True
_BOSSES.add("kalphite queen")
BOSS_INTRO["kalphite queen"] = _kq_intro
BOSS_DEATH["kalphite queen"] = _kq_death
BOSS_TURN["kalphite queen"] = lambda p, m: _boss_take_turn(p, m, KQ_ATTACKS)
MONSTER_ART["kalphite queen"] = KQ_ART

# --- the region -------------------------------------------------------------------
ROOMS.update({
    "shantay_pass": dict(name="Shantay Pass",
        desc="The gate to the Kharidian Desert. Shantay eyes your pack: "
             "'Waterskins, friend. The sun out there is a murderer.'",
        exits={"north": "al_kharid_square", "south": "desert_road"},
        shop="shantay", desert=True, members=True),
    "desert_road": dict(name="Kharidian Dunes",
        desc="An ocean of sand rolling south. Bandits shadow the caravan "
             "routes, and something vast has tunnelled under the western "
             "dunes ('hive').",
        exits={"north": "shantay_pass", "south": "pollnivneach",
               "hive": "kalphite_hive"},
        monsters=["desert bandit", "scorpion"], hostile=True, desert=True,
        members=True),
    "pollnivneach": dict(name="Pollnivneach",
        desc="A lawless town of thieves and kebab smoke, halfway to "
             "nowhere. Menaphite thugs swagger between the tents — light "
             "fingers could live well here.",
        exits={"north": "desert_road", "south": "nardah"},
        pickpocket=["menaphite thug", "man"], shop="kebab", desert=True,
        members=True),
    "nardah": dict(name="Nardah",
        desc="A shrine town at the desert's edge, built around a holy "
             "fountain said to wash away any weariness ('pray altar').",
        exits={"north": "pollnivneach"},
        bank=True, prayer_altar=True, desert=True, members=True),
    "kalphite_hive": dict(name="Kalphite Hive",
        desc="A honeycomb of waxy tunnels breathing hot, sweet air. "
             "Workers boil out of the dark, and a deeper shaft descends "
             "('down').",
        exits={"out": "desert_road", "down": "kq_lair"},
        monsters=["kalphite worker", "kalphite soldier"], hostile=True,
        desert=True, members=True),
    "kq_lair": dict(name="The Queen's Chamber",
        desc="The heart of the hive. THE KALPHITE QUEEN towers over her "
             "eggs, carapace glinting like wet amber.",
        exits={"up": "kalphite_hive"},
        monsters=["kalphite queen"], desert=True, members=True),
    "duel_arena": dict(name="Duel Arena",
        desc="A colosseum of hot sandstone east of Al Kharid. The "
             "Duelmaster takes stakes and the crowd takes sides. "
             "('duel <coins>' to fight under the rules of the house)",
        exits={"west": "al_kharid_square"},
        npc="duelmaster", desert=True, members=True),
})
ROOMS["al_kharid_square"]["exits"]["south"] = "shantay_pass"
ROOMS["al_kharid_square"]["exits"]["arena"] = "duel_arena"
ROOMS["al_kharid_square"]["desc"] += (" The Shantay Pass opens south, and "
                                      "the Duel Arena roars east ('arena').")
for _rm in ("shantay_pass", "desert_road", "pollnivneach", "nardah",
            "kalphite_hive", "kq_lair", "duel_arena"):
    REGIONS[_rm] = "AlKharid"
TRAVEL_HUBS["pollnivneach"] = "pollnivneach"
TRAVEL_NAMES.append("Pollnivneach")

# the Nardah fountain washes away everything
def _nardah_blessing(p):
    p.hp = p.max_hp
    p.poison = 0
    p.stat_drain = {}


# --- the Duel Arena -----------------------------------------------------------------
_add_mob("arena duelist",
    {"abonus": 15, "atktype": ["slash"], "att": 60, "cb": 70, "dstab": 30,
     "dslash": 30, "dcrush": 30, "dmagic": 25, "drange": 30, "def": 50,
     "hp": 70, "maxhit": 9, "str": 60, "weak": "crush"},
    [], members=True, rank="hard")

DUEL_RULES = ["no food", "no prayer", "no specials", "anything goes"]


def talk_duelmaster(p):
    say("Duelmaster: \"Stake your coins and fight my champions \u2014 "
        "matched to your measure, under the rules of the house. Win and "
        "I pay DOUBLE. 'duel <coins>' (minimum 100). Lose \u2014 or "
        "yield \u2014 and the stake is mine.\"", "gold")


QUEST_TALK["duelmaster"] = talk_duelmaster
NPC_NAMES["duelmaster"] = "the Duelmaster"


def cmd_duel(p, arg):
    if not getattr(p, "members", False):
        say("The Duel Arena is members-only. Type 'membership'.", "bmagenta")
        return
    if p.location != "duel_arena":
        say("The Duel Arena is east of Al Kharid.", "grey")
        return
    if getattr(p, "combat", None) is not None:
        say("You're already fighting!", "bred")
        return
    try:
        stake = int(arg.strip().split()[0])
    except (ValueError, IndexError):
        say("Stake how much? 'duel 500' (minimum 100 coins).", "bcyan")
        return
    if stake < 100:
        say("The Duelmaster sneers: \"Minimum stake is 100 coins.\"",
            "grey")
        return
    if not p.has("coins", stake):
        say(f"You don't have {stake:,} coins to stake.", "byellow")
        return
    p.take("coins", stake)
    rule = random.choice(DUEL_RULES)
    p.duel = {"stake": stake, "rule": rule}
    banner("DUEL!", color="gold", line_color="gold")
    say(f"Stake: {stake:,} coins.  House rule: {rule.upper()}.",
        "gold", "bold")
    _start_combat(p, "arena duelist")
    # the house matches champions to your measure
    m = p.combat
    cb = p.combat_level()
    m["attack"] = max(20, int(cb * 0.9))
    m["defence"] = max(15, int(cb * 0.7))
    m["max_hit"] = max(4, cb // 9)
    m["hp"] = m["cur"] = max(40, p.max_hp - 10)
    m["level"] = cb


def _duel_loss(p):
    duel = getattr(p, "duel", None)
    p.duel = None
    p.combat = None
    _clear_status(p)
    p.hp = max(p.hp, 1)
    stake = duel["stake"] if duel else 0
    say(f"The Duelmaster collects your stake of {stake:,} coins. The "
        "medics drag you out \u2014 beaten, breathing, and poorer.",
        "byellow")
    p.location = "duel_arena"
    return True


HANDLERS["duel"] = cmd_duel


# ===========================================================================
#  THE SLAYER TOWER & SLAYER OVERHAUL
# ===========================================================================
# Three floors of horrors over Canifis, each gated by slayer level, several
# demanding the right counter-gear. Masters now come in tiers: Turael
# (Taverley, gentle), Vannaka (Edgeville, standard), Duradel (Brimhaven,
# brutal). Task streaks pay bonus points at every 5th and 10th task.

# --- counter-gear -------------------------------------------------------------
add_item("earmuffs", 200, members=True, equip={
    "dstab": 1, "dslash": 1, "dcrush": 1, "slot": "head"})
add_item("mirror shield", 5000, members=True, equip={
    "dstab": 20, "dslash": 22, "dcrush": 20, "dmagic": 25, "drange": 22,
    "slot": "shield", "req": {"defence": 20}})
add_item("rock hammer", 500, members=True, tool="rock hammer")

SLAYER_REWARDS.update({
    "earmuffs": (5, "blocks a banshee's mind-splitting scream"),
    "mirror shield": (15, "turns a basilisk's gaze back on itself"),
    "rock hammer": (10, "shatters a dying gargoyle before it reforms"),
})


def _has_slayer_helm(p):
    return p.equipment.get("head") == "slayer helmet"


def _banshee_scream(p, m, dmg):
    if _has_slayer_helm(p) or p.equipment.get("head") == "earmuffs":
        return
    for s in ("attack", "strength"):
        p.stat_drain[s] = p.stat_drain.get(s, 0) + 2
    print("  " + paint("The banshee's SCREAM splits your mind! (-2 attack & "
                       "strength \u2014 earmuffs would block it)", "bblue"))


def _basilisk_gaze(p, m, dmg):
    if p.equipment.get("shield") == "mirror shield":
        return
    for s in ("attack", "defence"):
        p.stat_drain[s] = p.stat_drain.get(s, 0) + 3
    print("  " + paint("You meet the basilisk's gaze! (-3 attack & defence "
                       "\u2014 a mirror shield would protect you)", "bblue"))


def _spectre_stench(p, m, dmg):
    if _has_slayer_helm(p):
        return
    for s in ("attack", "strength", "defence"):
        p.stat_drain[s] = p.stat_drain.get(s, 0) + 3
    print("  " + paint("The spectre's stench sears your lungs! (-3 combat "
                       "stats \u2014 a slayer helmet would seal it out)",
                       "bblue"))


MONSTER_EFFECTS["banshee"] = _banshee_scream
MONSTER_EFFECTS["basilisk"] = _basilisk_gaze
MONSTER_EFFECTS["aberrant spectre"] = _spectre_stench

# --- the tower's residents -----------------------------------------------------
_add_mob("crawling hand",
    {"abonus": 0, "atktype": ["crush"], "att": 8, "cb": 8, "dstab": 0,
     "dslash": 0, "dcrush": 0, "dmagic": 0, "drange": 0, "def": 6,
     "hp": 16, "maxhit": 2, "str": 8, "weak": "crush"},
    [("coins", 2, 30, 0.7), ("leather gloves", 1, 1, 0.15)],
    members=True, rank="easy")
MONSTERS["crawling hand"]["slayer_req"] = 5

_add_mob("banshee",
    {"abonus": 10, "atktype": ["magic"], "att": 20, "cb": 23, "dstab": 5,
     "dslash": 5, "dcrush": 5, "dmagic": 10, "drange": 5, "def": 15,
     "hp": 22, "maxhit": 3, "str": 15, "weak": "crush"},
    [("coins", 10, 60, 0.7), ("grimy guam", 1, 2, 0.2),
     ("grimy marrentill", 1, 1, 0.12)], members=True, rank="medium")
MONSTERS["banshee"]["slayer_req"] = 15

_add_mob("basilisk",
    {"abonus": 15, "atktype": ["slash"], "att": 55, "cb": 61, "dstab": 25,
     "dslash": 25, "dcrush": 25, "dmagic": 15, "drange": 25, "def": 45,
     "hp": 75, "maxhit": 9, "str": 55, "weak": "crush"},
    [("coins", 40, 200, 0.8), ("grimy ranarr", 1, 1, 0.05),
     ("uncut sapphire", 1, 1, 0.06), ("mithril bar", 1, 1, 0.1)],
    members=True, rank="hard")
MONSTERS["basilisk"]["slayer_req"] = 40

_add_mob("aberrant spectre",
    {"abonus": 25, "atktype": ["magic"], "att": 70, "cb": 96, "dstab": 30,
     "dslash": 30, "dcrush": 30, "dmagic": 35, "drange": 30, "def": 55,
     "hp": 90, "maxhit": 11, "str": 70, "weak": "ranged"},
    [("coins", 50, 250, 0.7), ("grimy ranarr", 1, 2, 0.18),
     ("grimy tarromin", 1, 2, 0.15), ("grimy guam", 1, 3, 0.2),
     ("ranarr seed", 1, 1, 0.04)], members=True, rank="elite")
MONSTERS["aberrant spectre"]["slayer_req"] = 60

_add_mob("gargoyle",
    {"abonus": 20, "atktype": ["crush"], "att": 90, "cb": 111, "dstab": 55,
     "dslash": 55, "dcrush": 40, "dmagic": 40, "drange": 55, "def": 70,
     "hp": 105, "maxhit": 11, "str": 90, "weak": "crush"},
    [("coins", 400, 1500, 0.9), ("adamant bar", 1, 2, 0.2),
     ("gold ore", 2, 5, 0.2), ("rune full helm", 1, 1, 0.03),
     ("granite maul", 1, 1, 0.01)], members=True, rank="elite")
MONSTERS["gargoyle"]["slayer_req"] = 75
MONSTERS["gargoyle"]["finisher"] = "rock hammer"

_add_mob("abyssal demon",
    {"abonus": 45, "atktype": ["slash"], "att": 95, "cb": 124, "dstab": 45,
     "dslash": 45, "dcrush": 45, "dmagic": 45, "drange": 45, "def": 75,
     "hp": 150, "maxhit": 8, "str": 85, "weak": "slash"},
    [("coins", 200, 1200, 0.9), ("abyssal whip", 1, 1, 0.02),
     ("grimy ranarr", 1, 1, 0.08), ("chaos rune", 5, 20, 0.3)],
    members=True, rank="elite")
MONSTERS["abyssal demon"]["slayer_req"] = 85

# --- the tower ------------------------------------------------------------------
ROOMS.update({
    "slayer_tower_1": dict(name="Slayer Tower \u2014 Ground Floor",
        desc="A crumbling gothic tower over Canifis. Severed hands drag "
             "themselves across the flagstones, and something upstairs is "
             "screaming.",
        exits={"out": "canifis", "up": "slayer_tower_2"},
        monsters=["crawling hand", "banshee"], hostile=True, members=True),
    "slayer_tower_2": dict(name="Slayer Tower \u2014 First Floor",
        desc="Scaled things slither between the pillars, and the fleshy "
             "walls pulse. Don't meet anything's eye.",
        exits={"down": "slayer_tower_1", "up": "slayer_tower_3"},
        monsters=["basilisk", "bloodveld"], hostile=True, members=True),
    "slayer_tower_3": dict(name="Slayer Tower \u2014 Top Floor",
        desc="Stone sentinels perch in the rafters over a floor scarred "
             "with teleport burns. The air smells of sulphur and rot.",
        exits={"down": "slayer_tower_2"},
        monsters=["aberrant spectre", "gargoyle", "abyssal demon"],
        hostile=True, members=True),
})
ROOMS["canifis"]["exits"]["tower"] = "slayer_tower_1"
ROOMS["canifis"]["desc"] += (" The Slayer Tower looms over the town "
                             "('tower').")
REGIONS.update({"slayer_tower_1": "Morytania", "slayer_tower_2": "Morytania",
                "slayer_tower_3": "Morytania"})

# --- masters in tiers --------------------------------------------------------------
TURAEL_TARGETS = ["chicken", "cow", "goblin", "giant rat", "scorpion",
                  "giant spider", "imp", "skeleton", "zombie"]
DURADEL_TARGETS = ["bloodveld", "basilisk", "aberrant spectre", "gargoyle",
                   "abyssal demon", "green dragon", "werewolf", "ice giant",
                   "greater demon", "hill giant"]


def _assign_task(p, master, targets, lo, hi):
    task = p.slayer_task
    if task and task["remaining"] > 0:
        say(f"{master}: \"You're still on the hunt \u2014 "
            f"{task['remaining']} of {task['amount']} "
            f"{task['monster']}s to go.\"", "teal")
        return
    pool = [t for t in targets if t in MONSTERS
            and p.lvl("slayer") >= MONSTERS[t].get("slayer_req", 0)]
    if not pool:
        pool = [t for t in targets if t in MONSTERS][:1]
    mon = random.choice(pool)
    amt = random.randint(lo, hi)
    p.slayer_task = {"monster": mon, "amount": amt, "remaining": amt}
    banner("Slayer Assignment", color="teal", line_color="teal")
    say(f"{master}: \"Your task: slay {amt} {mon}s.\"", "teal")
    locs = sorted({ROOMS[k]["name"] for k, r in ROOMS.items()
                   if mon in r.get("monsters", [])})
    if locs:
        say("  Find them at: " + ", ".join(locs[:4]), "grey")
    say("  (Check progress with 'task'; spend points with 'slayerbuy'.)",
        "grey")


def talk_turael(p):
    if not getattr(p, "members", False):
        say("Turael: \"Slayer is a members art, friend.\"", "bmagenta")
        return
    _assign_task(p, "Turael", TURAEL_TARGETS, 8, 15)


def talk_duradel(p):
    if not getattr(p, "members", False):
        say("Duradel: \"Members only, and I don't repeat myself.\"",
            "bmagenta")
        return
    if p.combat_level() < 100 or p.lvl("slayer") < 50:
        say("Duradel: \"Come back at combat 100 and slayer 50. I don't "
            "waste my lists on the soft.\"", "byellow")
        return
    _assign_task(p, "Duradel", DURADEL_TARGETS, 15, 35)


QUEST_TALK["turael"] = talk_turael
QUEST_TALK["duradel"] = talk_duradel
NPC_NAMES["turael"] = "Turael"
NPC_NAMES["duradel"] = "Duradel"
ROOMS["taverley"]["npc"] = "turael"
ROOMS["taverley"]["desc"] += " Turael, the gentlest of slayer masters, trims his hedge."
ROOMS["brimhaven"]["npc"] = "duradel"
ROOMS["brimhaven"]["desc"] += " Duradel watches the docks, arms crossed."

EFFECT_NOTES.update({
    "earmuffs": "blocks a banshee's scream (a slayer helmet also works)",
    "mirror shield": "reflects a basilisk's gaze",
    "rock hammer": "shatters dying gargoyles before their stone reforms",
})
EFFECT_NOTES["slayer helmet"] = ("+15% accuracy and damage against your "
                                 "slayer task; blocks banshee screams and "
                                 "spectre stench")


# ===========================================================================
#  THE WORLD PUSHES BACK  (ambushes, training focus, nests, ambience)
# ===========================================================================

# --- melee training focus ----------------------------------------------------
def cmd_train(p, arg):
    """Aim your melee xp: attack (accurate), strength (aggressive),
    defence (defensive), or shared."""
    want = arg.strip().lower()
    names = {"attack": "attack", "accurate": "attack",
             "strength": "strength", "aggressive": "strength",
             "str": "strength",
             "defence": "defence", "defensive": "defence", "def": "defence",
             "shared": "shared", "controlled": "shared", "all": "shared"}
    if not want:
        cur = getattr(p, "train", "shared")
        say(f"Melee training focus: {cur}. "
            "('train attack|strength|defence|shared' \u2014 ranged and magic "
            "train themselves)", "bcyan")
        return
    focus = names.get(want)
    if not focus:
        say("Train what? attack (accurate), strength (aggressive), "
            "defence (defensive), or shared.", "grey")
        return
    p.train = focus
    if focus == "shared":
        say("You balance your technique \u2014 melee xp is shared across "
            "attack, strength and defence.", "bcyan")
    else:
        say(f"You focus your technique \u2014 melee kills now train {focus}.",
            "bcyan")


HANDLERS["train"] = cmd_train
HANDLERS["focus"] = cmd_train

# --- bird's nests (woodcutting's little jackpot) --------------------------------
_NEST_LOOT = [("potato seed", 18), ("onion seed", 14), ("cabbage seed", 12),
              ("guam seed", 12), ("marrentill seed", 8), ("tarromin seed", 6),
              ("sweetcorn seed", 5), ("gold ring", 10), ("sapphire ring", 6),
              ("emerald ring", 4), ("ranarr seed", 3), ("watermelon seed", 2)]


# Every nest leaves its empty nest behind, whoever it came from.
add_item("bird's nest", 450, members=True, no_ge=True)


def _birds_nest(p):
    prize = random.choices([i for i, _ in _NEST_LOOT],
                           weights=[w for _, w in _NEST_LOOT])[0]
    p.add(prize)
    p.add("bird's nest")
    print("  " + paint(f"\u2726 A bird's nest tumbles from the branches "
                       f"\u2014 inside: {prize}!", "gold", "bold"))


# --- hostile territory: some places attack YOU ----------------------------------
for _rm in ("wilderness_edge", "deep_wilderness", "chaos_temple",
            "wilderness_course", "varrock_sewers", "edgeville_dungeon",
            "stronghold_security", "members_dungeon", "taverley_dungeon",
            "melzars_maze", "icy_cavern", "draynor_manor",
            "black_knights_fortress", "mort_myre", "crandor",
            "karamja_volcano", "gwd_entrance", "bandos_stronghold",
            "armadyl_eyrie", "zamorak_fortress", "saradomin_encampment"):
    if _rm in ROOMS:
        ROOMS[_rm]["hostile"] = True


def _maybe_ambush(p):
    """Entering hostile ground can start a fight on THEIR terms. Strong
    adventurers get left alone (double a monster's level and it ignores
    you), and bosses never lurk."""
    r = ROOMS[p.location]
    if not r.get("hostile") or getattr(p, "combat", None) is not None:
        return
    if getattr(p, "auto", None) is not None:
        return
    cb = p.combat_level()
    lurkers = [m for m in _room_monsters(p)
               if not MONSTERS[m].get("boss")
               and (MONSTERS[m].get("level") or 1) * 2 >= cb
               and p.lvl("slayer") >= MONSTERS[m].get("slayer_req", 0)]
    if not lurkers or random.random() > 0.30:
        return
    m = random.choice(lurkers)
    say(f"\u26a0 Ambush! A {m} lunges at you from the shadows!",
        "bred", "bold")
    _start_combat(p, m)


# --- ambient flavour on the road --------------------------------------------------
REGION_AMBIENT = {
    "Wilderness": [
        "A cold wind drags ash across the wastes.",
        "Somewhere out in the grey, something howls.",
        "Old bones crunch underfoot.",
    ],
    "Morytania": [
        "The mist thickens, and the light gives up early here.",
        "Something watches from between the trees. It does not blink.",
        "A church bell tolls, far off and wrong.",
    ],
    "Karamja": [
        "Parrots shriek somewhere in the green.",
        "The volcano grumbles in its sleep.",
        "The air is thick enough to drink.",
    ],
    "AlKharid": [
        "Heat shimmers off the dunes.",
        "Sand hisses across the road.",
    ],
    "Kandarin": [
        "Bees drone through the long grass.",
        "A cart rattles by on the King's road.",
    ],
}


REGIONS.update({
    "giant_lair": "Edgeville", "mining_guild": "Falador",
    "crafting_guild": "Falador", "monastery": "Edgeville",
    "deep_wilderness": "Wilderness", "taverley": "Kandarin",
    "taverley_dungeon": "Kandarin", "white_wolf_mountain": "Kandarin",
    "catherby": "Kandarin", "seers_village": "Kandarin",
    "ardougne": "Kandarin", "brimhaven": "Karamja",
    "karamja_volcano": "Karamja", "crandor": "Crandor",
    "elvarg_lair": "Crandor",
})


def _ambient(p):
    lines = REGION_AMBIENT.get(REGIONS.get(p.location, ""))
    if lines and random.random() < 0.22:
        say(random.choice(lines), "grey")


# ===========================================================================
#  HIGHER HERBS AND POTIONS
# ===========================================================================
# Levels, ingredients and XP are Old School's, except the overload. Nothing
# here can be bought before you have had one: seeds are in 81_farming.py, and every
# second ingredient is picked, dropped or found in a nest.
for _h, (_leaf, _lvl, _xp, _v) in {
        "grimy toadflax": ("toadflax", 30, 8, 60),
        "grimy avantoe": ("avantoe", 48, 10, 90),
        "grimy snapdragon": ("snapdragon", 59, 12, 250),
        "grimy lantadyme": ("lantadyme", 67, 13, 200),
        "grimy dwarf weed": ("dwarf weed", 70, 14, 220),
        "grimy torstol": ("torstol", 75, 15, 400)}.items():
    HERBS[_h] = (_leaf, _lvl, _xp)
    add_item(_h, _v, members=True, no_ge=True)
    add_item(_leaf, _v, members=True, no_ge=True)
for _i, _v in (("red spiders' eggs", 40), ("mort myre fungus", 60),
               ("dragon scale dust", 150), ("wine of zamorak", 200),
               ("potato cactus", 120)):
    add_item(_i, _v, members=True, no_ge=True)
for _rm, _i in (("varrock_sewers", "red spiders' eggs"),
                ("mort_myre", "mort myre fungus"),
                ("chaos_temple", "wine of zamorak"),
                ("kalphite_hive", "potato cactus")):
    ROOMS[_rm]["pick"] = ROOMS[_rm].get("pick", []) + [_i]
    ROOMS[_rm]["desc"] += f" You could pick some {_i} here."
for _mob, _i, _ch in (("deadly red spider", "red spiders' eggs", 0.5),
                      ("aberrant spectre", "grimy avantoe", 0.12),
                      ("gargoyle", "grimy lantadyme", 0.08),
                      ("abyssal demon", "grimy snapdragon", 0.08)):
    MONSTERS[_mob]["drops"].append((_i, 1, 2, _ch))

BREW_HEAL = 32
POTION_KILLS = 5            # how long antifire and poison immunity last
_SUPERS = ("attack", "strength", "defence")
# "needs" replaces the usual herb + second + vial of water.
_HIGH_POTIONS = {
    "restore potion": (22, 62.5, 100, ("restore", "stats", 0),
                       ("harralander", "red spiders' eggs"),
                       "restores drained combat stats"),
    "superantipoison": (48, 106.3, 200, ("cure", "poison", 1),
                        ("irit leaf", "unicorn horn dust"),
                        f"cures poison and keeps it away for {POTION_KILLS} kills"),
    "super energy": (52, 117.5, 200, ("restore", "energy", 1),
                     ("avantoe", "mort myre fungus"), "restores 80% run energy"),
    "super restore": (63, 142.5, 600, ("restore", "all", 0),
                      ("snapdragon", "red spiders' eggs"),
                      "restores every drained stat, and prayer by half your level + 10"),
    "antifire": (69, 157.5, 500, ("fire", "fire", 0),
                 ("lantadyme", "dragon scale dust"),
                 "cuts dragonfire to a third, or to nothing with a dragonfire "
                 f"shield, for {POTION_KILLS} kills"),
    "ranging potion": (72, 162.5, 500, ("boost", "ranged", 1),
                       ("dwarf weed", "wine of zamorak"), "boosts ranged"),
    "magic potion": (76, 172.5, 500, ("boost", "magic", 1),
                     ("lantadyme", "potato cactus"), "boosts magic"),
    "saradomin brew": (81, 180, 1200, ("brew", "hitpoints", 0),
                       ("toadflax", "bird's nest"),
                       f"heals {BREW_HEAL}, even above your maximum, and boosts "
                       "defence; counts as food"),
    "super combat": (90, 150, 1500, ("boost", _SUPERS, 1),
                     {"torstol": 1, "super attack": 1, "super strength": 1,
                      "super defence": 1}, "a super attack, strength and defence in one"),
    "super antifire": (92, 130, 2500, ("fire", "superfire", 0),
                       {"antifire": 1, "superior dragon bones": 1},
                       f"no dragonfire damage at all for {POTION_KILLS} kills"),
    "overload": (96, 300, 1500, ("boost", _SUPERS + ("ranged", "magic"), 1),
                 {"torstol": 1, "super combat": 1, "ranging potion": 1,
                  "magic potion": 1}, "every combat boost in one drink"),
}
for _n, (_lvl, _xp, _v, _eff, _mats, _note) in _HIGH_POTIONS.items():
    POTIONS[_n] = {"lvl": _lvl, "xp": _xp, "value": _v, "effect": _eff}
    if isinstance(_mats, dict):
        POTIONS[_n]["needs"] = _mats
    else:
        POTIONS[_n]["herb"], POTIONS[_n]["second"] = _mats
    add_item(_n, _v, members=True, no_ge=True, potion=True,
             **({"heal": BREW_HEAL} if _n == "saradomin brew" else {}))
    EFFECT_NOTES[_n] = _note
POTIONS["overload"]["makes"] = 4


def _brew_needs(name):
    r = POTIONS[name]
    return r.get("needs") or {r["herb"]: 1, r["second"]: 1, "vial of water": 1}


def _heal_top(p, food):
    """How far this food can heal: a brew or an anglerfish goes past the
    maximum."""
    return p.max_hp + (p.max_hp * 15 // 100 + 2 if food == "saradomin brew"
                       else 22 if food == "anglerfish" else 0)


def _swallow(p, food):
    """Eat one, by hand or by reflex."""
    p.take(food)
    p.hp = max(p.hp, min(_heal_top(p, food), p.hp + ITEMS[food]["heal"]))
    if food == "saradomin brew":
        p.stat_boost["defence"] = max(p.stat_boost.get("defence", 0),
                                      p.base_lvl("defence") // 5 + 2)


def _potion_on(p, kind):
    return (getattr(p, "potion_kills", None) or {}).get(kind, 0) > 0


def _potions_wear_off(p):
    """Called once per kill."""
    left = getattr(p, "potion_kills", None)
    if left:
        p.potion_kills = {k: n - 1 for k, n in left.items() if n > 1}


def _drink_effect(p, name, kind, target, tier):
    """The effects that came with the higher potions. Returns False, with the
    bottle still full, when it would do nothing."""
    if kind == "restore":
        drained = {s: n for s, n in p.stat_drain.items() if n > 0}
        if not drained and (target == "stats" or p.prayer_points >= p.prayer_max()):
            say(f"Nothing to restore. You keep the {name}.", "grey")
            return False
        p.stat_drain = {} if target == "all" else {
            s: n - (10 + p.base_lvl(s) * 3 // 10) for s, n in drained.items()
            if n > 10 + p.base_lvl(s) * 3 // 10}
        text = "Your stats are restored" if not p.stat_drain else "Your stats recover"
        if target == "all":
            p.prayer_points = min(p.prayer_max(), p.prayer_points
                                  + int(p.prayer_max() * 0.5) + 10)
            text += f". Prayer points: {int(p.prayer_points)}/{int(p.prayer_max())}"
        say(f"You drink the {name}. {text}.", "lime", "bold")
    elif kind == "fire" or kind == "cure":
        p.poison = 0 if kind == "cure" else getattr(p, "poison", 0)
        p.potion_kills = dict(getattr(p, "potion_kills", None) or {},
                              **{target: POTION_KILLS})
        say(f"You drink the {name}. {'Dragonfire' if kind == 'fire' else 'Poison'} "
            f"protection for {POTION_KILLS} kills.", "orange" if kind == "fire" else "bgreen")
    elif kind == "brew":
        if p.hp >= _heal_top(p, name):
            say(f"You can't hold any more health. You keep the {name}.", "grey")
            return False
        p.add(name)             # cmd_drink took it; _swallow takes it again
        _swallow(p, name)
        say(f"You drink the {name}. (HP: {p.hp}/{p.max_hp})", "lime", "bold")
    return True


def _handy_potion(p, m):
    """The potion worth a button in this fight, or the first one carried."""
    pots = [i for i in p.inventory if ITEMS.get(i, {}).get("potion")
            and "heal" not in ITEMS[i]]
    first = lambda *names: next((n for n in names if n in pots), None)
    drain = max((getattr(p, "stat_drain", None) or {}).values(), default=0)
    main = {"ranged": "ranging potion", "magic": "magic potion"}.get(p.style, "super combat")
    boosted = any(v > 0 for v in p.stat_boost.values())
    return (getattr(p, "poison", 0) > 0 and first("superantipoison", "antipoison")
            or drain >= 5 and first("super restore", "restore potion")
            or p.prayer_points < p.prayer_max() * 0.4
            and first("prayer potion", "super restore")
            or m["name"] in _FIRE_BREATHERS and not _potion_on(p, "fire")
            and not _potion_on(p, "superfire") and first("super antifire", "antifire")
            or not boosted and first("overload", main, "super strength", "super attack",
                                     "super defence", "strength potion", "attack potion",
                                     "defence potion")
            or next(iter(pots), None))
# ===========================================================================
#  THE FREMENNIK PROVINCE  (the Trials, rock crabs, and the three Kings)
# ===========================================================================
# Rellekka lies north of Seers' Village. The Fremennik Trials earn you a
# Fremennik name and the sail to Waterbirth Island, where the Dagannoth
# Kings circle beneath the rock — a tribrid trio: magic fells Rex, arrows
# fell Prime, steel fells Supreme. Their rings have no equal.

# --- items -----------------------------------------------------------------
add_item("lyre", 40, members=True)
add_item("yak-hide", 60, members=True)
add_item("dagannoth bones", 110, bury=("prayer", 62), members=True)
add_item("helm of neitiznot", 55000, members=True,
         equip={"slot": "head", "dstab": 31, "dslash": 29, "dcrush": 34,
                "dmagic": 3, "drange": 30, "str": 3, "prayer": 3,
                "quest": "fremennik_trials"})
add_item("berserker ring", 45000, members=True,
         equip={"slot": "ring", "str": 4, "dstab": 4, "dslash": 4,
                "dcrush": 4})
add_item("warrior ring", 30000, members=True,
         equip={"slot": "ring", "aslash": 4, "dslash": 4})
add_item("archers ring", 42000, members=True,
         equip={"slot": "ring", "arange": 4, "drange": 4})
add_item("seers ring", 38000, members=True,
         equip={"slot": "ring", "amagic": 6, "dmagic": 6})
add_item("dragon axe", 61000, members=True, tool="axe", tier=7,
         equip={"slot": "weapon", "aslash": 38, "acrush": 32, "str": 42,
                "req": {"woodcutting": 61}})
EFFECT_NOTES["dragon axe"] = ("the finest axe in Gielinor — its edge counts "
                              "as +3 woodcutting levels while you chop")
EFFECT_NOTES["helm of neitiznot"] = ("the Jarl's gift: a berserker helm "
                                     "without the drawbacks, blessed for "
                                     "prayer")
SHOPS["neitiznot"] = {"helm of neitiznot": 55000, "harpoon": 5,
                      "lobster pot": 20}

# --- creatures ---------------------------------------------------------------
_add_mob("rock crab",
    {"abonus": 0, "atktype": ["crush"], "att": 5, "cb": 13, "dstab": 8,
     "dslash": 8, "dcrush": 8, "dmagic": 0, "drange": 8, "def": 5,
     "hp": 50, "maxhit": 1, "str": 10, "weak": "crush"},
    [("coins", 1, 12, 0.3), ("raw tuna", 1, 1, 0.1)],
    members=True, rank="easy")
_add_mob("yak",
    {"abonus": 0, "atktype": ["crush"], "att": 10, "cb": 22, "dstab": 5,
     "dslash": 5, "dcrush": 5, "dmagic": 0, "drange": 5, "def": 10,
     "hp": 50, "maxhit": 2, "str": 15, "weak": "stab"},
    [("yak-hide", 1, 1, 1.0), ("bones", 1, 1, 1.0)],
    members=True, rank="easy")
_add_mob("dagannoth",
    {"abonus": 30, "atktype": ["ranged"], "att": 80, "cb": 90, "dstab": 60,
     "dslash": 60, "dcrush": 60, "dmagic": 30, "drange": 60, "def": 70,
     "hp": 70, "maxhit": 9, "str": 80, "weak": "magic"},
    [("bones", 1, 1, 1.0), ("coins", 40, 220, 0.8),
     ("blood rune", 2, 6, 0.15), ("grimy ranarr", 1, 1, 0.05),
     ("steel arrow", 5, 20, 0.3)],
    members=True, rank="elite")
_add_mob("the draugen",
    {"abonus": 20, "atktype": ["magic"], "att": 60, "cb": 69, "dstab": 30,
     "dslash": 30, "dcrush": 20, "dmagic": 40, "drange": 30, "def": 50,
     "hp": 60, "maxhit": 7, "str": 60, "weak": "crush"},
    [("coins", 200, 500, 1.0)], members=True, rank="hard")
DURADEL_TARGETS.append("dagannoth")

# --- wave spells (magic's missing top end — Rex demands a real spellbook) ----
add_item("blood rune", 400, members=True)
SHOPS["rune"]["blood rune"] = 450
SPELLS.update({
    "wind wave":  {"type": "combat", "max": 17, "lvl": 62, "xp": 36,
                   "runes": {"air rune": 5, "blood rune": 1}},
    "water wave": {"type": "combat", "max": 18, "lvl": 65, "xp": 37.5,
                   "runes": {"water rune": 7, "air rune": 5, "blood rune": 1}},
    "earth wave": {"type": "combat", "max": 19, "lvl": 70, "xp": 40,
                   "runes": {"earth rune": 7, "air rune": 5, "blood rune": 1}},
    "fire wave":  {"type": "combat", "max": 20, "lvl": 75, "xp": 42.5,
                   "runes": {"fire rune": 7, "air rune": 5, "blood rune": 1}},
})

# --- the three Kings ----------------------------------------------------------
DK_ART = r"""
              ,--.___
         __.-'   \o  `\__
     _.-'    /\   \      `--.
   ,'   /\  /  \   \  /\     `.
  /    /  \/    \   \/  \      \
  ~^~^~/    ~^~^~\   ~^~^\~^~^~^~
"""

_DK_TINT = {"dagannoth rex": "bred", "dagannoth prime": "bcyan",
            "dagannoth supreme": "bgreen"}


def _dk_intro(name):
    c = _DK_TINT.get(name, "bcyan")
    return [_tint(DK_ART, "grey"), _tint(DK_ART, c, "bold")]


def _dk_death(name):
    c = _DK_TINT.get(name, "bcyan")
    return [_tint(DK_ART, c), _tint(DK_ART, "grey", "dim")]


# while you fight one King, the other two circle the lair
_DK_SNIPE = {
    "dagannoth rex": ("melee",
        "REX barrels through the shallows, jaws snapping at your blind side"),
    "dagannoth prime": ("magic",
        "PRIME rears from the water and spits a crackling bolt at your back"),
    "dagannoth supreme": ("ranged",
        "SUPREME wheels past and rakes you with a volley of spikes"),
}


def _dk_take_turn(p, m, attacks):
    if random.random() < 0.22:
        name = random.choice([k for k in _DK_SNIPE if k != m["name"]])
        style, flavor = _DK_SNIPE[name]
        print("  " + paint(flavor + "!", "bcyan"))
        if p.prayer_protects(style):
            print("  " + paint("Your prayer turns the ambush aside.", "teal"))
        else:
            dmg = random.randint(2, 13)
            p.hp -= dmg
            print("  " + paint(f"It strikes from nowhere for {dmg}. "
                               f"(protect from {style}!)", "bred"))
            if p.hp <= 0:
                return "died"
    return _boss_take_turn(p, m, attacks)


REX_ATTACKS = [
    {"label": "jaws like a ship's ram", "verb": "lunges with",
     "color": ("bred", "bold"),
     "builder": lambda: [_tint(DK_ART, "bred", "bold")],
     "mult": 1.2, "w": 3, "atype": "stab"},
    {"label": "a tail-sweep that shakes the cavern", "verb": "spins into",
     "color": ("orange",),
     "builder": lambda: [_tint(DK_ART, "orange")],
     "mult": 1.0, "w": 2, "atype": "crush"},
]
PRIME_ATTACKS = [
    {"label": "a bolt of deep-water lightning", "verb": "spits",
     "color": ("bcyan", "bold"),
     "builder": lambda: [_tint(DK_ART, "bcyan", "bold")],
     "mult": 1.2, "w": 3, "atype": "magic"},
    {"label": "a scalding geyser", "verb": "summons",
     "color": ("bblue",),
     "builder": lambda: [_tint(DK_ART, "bblue")],
     "mult": 1.0, "w": 2, "atype": "magic"},
]
SUPREME_ATTACKS = [
    {"label": "a storm of barbed spikes", "verb": "launches",
     "color": ("bgreen", "bold"),
     "builder": lambda: [_tint(DK_ART, "bgreen", "bold")],
     "mult": 1.2, "w": 3, "atype": "ranged"},
    {"label": "a darting peck", "verb": "snaps out",
     "color": ("green",),
     "builder": lambda: [_tint(DK_ART, "green")],
     "mult": 0.8, "w": 1, "atype": "stab"},
]

_DK_KINGS = {
    "dagannoth rex": (
        {"abonus": 45, "atktype": ["stab"], "att": 180, "cb": 303,
         "dstab": 220, "dslash": 220, "dcrush": 220, "dmagic": 0,
         "drange": 220, "def": 90, "hp": 255, "maxhit": 26, "str": 180,
         "weak": "magic"},
        [("dagannoth bones", 1, 1, 1.0), ("coins", 1500, 8000, 1.0),
         ("berserker ring", 1, 1, 0.05), ("warrior ring", 1, 1, 0.05),
         ("dragon axe", 1, 1, 0.03), ("grimy ranarr", 1, 3, 0.25)],
        REX_ATTACKS),
    "dagannoth prime": (
        {"abonus": 45, "atktype": ["magic"], "att": 180, "cb": 303,
         "dstab": 220, "dslash": 220, "dcrush": 220, "dmagic": 220,
         "drange": 0, "def": 90, "hp": 255, "maxhit": 25, "str": 180,
         "weak": "ranged"},
        [("dagannoth bones", 1, 1, 1.0), ("coins", 1500, 8000, 1.0),
         ("seers ring", 1, 1, 0.05), ("dragon axe", 1, 1, 0.03),
         ("blood rune", 5, 20, 0.5), ("nature rune", 10, 40, 0.4)],
        PRIME_ATTACKS),
    "dagannoth supreme": (
        {"abonus": 45, "atktype": ["ranged"], "att": 180, "cb": 303,
         "dstab": 10, "dslash": 10, "dcrush": 10, "dmagic": 220,
         "drange": 220, "def": 90, "hp": 255, "maxhit": 24, "str": 180,
         "weak": "slash"},
        [("dagannoth bones", 1, 1, 1.0), ("coins", 1500, 8000, 1.0),
         ("archers ring", 1, 1, 0.05), ("dragon axe", 1, 1, 0.03),
         ("raw swordfish", 2, 5, 0.5)],
        SUPREME_ATTACKS),
}
for _k, (_st, _drops, _atk) in _DK_KINGS.items():
    _add_mob(_k, _st, _drops, members=True)
    MONSTERS[_k]["boss"] = True
    MONSTERS[_k]["rank"] = "boss"
    _BOSSES.add(_k)
    BOSS_TURN[_k] = (lambda atk: (lambda p, m: _dk_take_turn(p, m, atk)))(_atk)
    BOSS_INTRO[_k] = _dk_intro
    BOSS_DEATH[_k] = _dk_death
    MONSTER_ART[_k] = DK_ART

# --- the province --------------------------------------------------------------
ROOMS.update({
    "rellekka": dict(name="Rellekka",
        desc="A palisaded seafarers' town of longhalls, woodsmoke and "
             "gull-cry. Brundt the Chieftain holds court, Olaf the Bard "
             "hums over his strings, and longships rock at the dock "
             "('sail'). Rock crabs bask along the coast ('coast'), and the "
             "Jarl's isle of Neitiznot lies over the water ('isles').",
        exits={"south": "seers_village", "coast": "rock_crab_coast",
               "sail": "waterbirth_island", "isles": "neitiznot"},
        bank=True, npc=["fremennik_trials", "olaf"], members=True),
    "rock_crab_coast": dict(name="Rock Crab Coast",
        desc="A cold grey shore where boulders sprout legs if you step too "
             "close. Warriors come from across Gielinor to batter the "
             "crabs' shells — they hit like pebbles and last like rocks.",
        exits={"west": "rellekka"},
        monsters=["rock crab"], fish_tools=["cage", "harpoon"],
        members=True),
    "neitiznot": dict(name="Neitiznot",
        desc="A tidy isle of yak-paddocks and fresh-cut timber. The Jarl's "
             "armoury sells his famous helm — to those the Fremennik call "
             "kin.",
        exits={"sail": "rellekka"},
        monsters=["yak"], shop="neitiznot", members=True),
    "waterbirth_island": dict(name="Waterbirth Island",
        desc="A storm-lashed rock where dagannoths boil out of blowholes. "
             "A sea-cave mouth yawns at the waterline ('cave').",
        exits={"sail": "rellekka", "cave": "waterbirth_dungeon"},
        monsters=["dagannoth", "rock crab"], hostile=True, members=True,
        qlock=("fremennik_trials", ("complete",),
               "Jarvald bars the gangplank: 'Waterbirth is FREMENNIK "
               "water, outerlander.' (Quest: The Fremennik Trials — speak "
               "to Brundt in Rellekka)")),
    "waterbirth_dungeon": dict(name="Waterbirth Dungeon",
        desc="Sea-cut tunnels booming with surf. Dagannoths swarm the "
             "dark, and the deepest shaft breathes like something asleep "
             "('deep').",
        exits={"up": "waterbirth_island", "deep": "dks_lair"},
        monsters=["dagannoth"], hostile=True, members=True),
    "dks_lair": dict(name="The Kings' Lair",
        desc="A drowned cathedral of rock. THREE KINGS circle in the black "
             "water: REX the crusher, PRIME the storm-caller, SUPREME the "
             "spike-thrower. Fight one and the others circle...",
        exits={"up": "waterbirth_dungeon"},
        monsters=["dagannoth rex", "dagannoth prime", "dagannoth supreme"],
        members=True),
})
ROOMS["seers_village"]["exits"]["north"] = "rellekka"
ROOMS["seers_village"]["desc"] += (" North, the road runs cold toward "
                                   "Rellekka and the Fremennik Province.")
for _rm in ("rellekka", "rock_crab_coast", "neitiznot", "waterbirth_island",
            "waterbirth_dungeon", "dks_lair"):
    REGIONS[_rm] = "Fremennik"
TRAVEL_HUBS["rellekka"] = "rellekka"
TRAVEL_NAMES.append("Rellekka")
REGION_AMBIENT["Fremennik"] = [
    "Gulls scream over the grey water.",
    "Somewhere in the longhall, a saga finds its chorus.",
    "The surf drags cold fingers up the shingle.",
    "A war-horn sounds far out across the sound, and falls silent.",
]

# --- The Fremennik Trials (3 QP) ---------------------------------------------
ALL_QUESTS["fremennik_trials"] = "The Fremennik Trials"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["fremennik_trials"] = 3
NPC_NAMES["fremennik_trials"] = "Brundt the Chieftain"
NPC_NAMES["olaf"] = "Olaf the Bard"
QUEST_STARTS["fremennik_trials"] = "Brundt the Chieftain, Rellekka"
QUEST_HINTS["fremennik_trials"] = {
    "hunt": "slay the Draugen haunting the rock crab coast east of Rellekka",
    "hunted": "report your kill to Brundt the Chieftain",
    "lyre": "bring Olaf the Bard maple logs and 2 balls of wool",
    "song": "perform in the longhall — talk to Brundt, lyre in hand",
    "feast": "bring Brundt 3 swordfish (cooked) for the longhall table",
}

_FREM_NAMES = ["Skulgrimen", "Thorvald", "Sigli", "Manni", "Swensen",
               "Peer", "Thora", "Asleif", "Borrokar", "Freygerd"]


def _frem_name(p):
    return _FREM_NAMES[sum(ord(c) for c in p.name) % len(_FREM_NAMES)]


def talk_brundt(p):
    stage = _q(p, "fremennik_trials")
    if stage == "not_started":
        banner("Quest Start: The Fremennik Trials", color="purple",
               line_color="bmagenta")
        say("Brundt the Chieftain: \"An outerlander wants to sail OUR "
            "waters? Then become one of us. Three trials: the HUNT, the "
            "SONG, and the FEAST. First — a DRAUGEN, a drowned man's "
            "spite, haunts the crab coast. Slay it.\"")
        p.quests["fremennik_trials"] = "hunt"
    elif stage == "hunt":
        say("Brundt: \"The Draugen still walks the coast east of here. "
            "'fight the draugen'!\"")
    elif stage == "hunted":
        say("Brundt: \"The Draugen unmade! You hunt like one of us. Now "
            "the SONG — Olaf the Bard will build you a lyre, if you bring "
            "him maple logs and two balls of wool.\"", "byellow")
        p.quests["fremennik_trials"] = "lyre"
    elif stage == "lyre":
        say("Brundt: \"Speak to Olaf — maple logs and two balls of wool "
            "for your lyre.\"")
    elif stage == "song":
        if not p.has("lyre"):
            say("Brundt: \"You'd perform empty-handed? Where is your "
                "lyre?\"")
            return
        say("You strike the strings. The longhall falls quiet... then "
            "stamps and roars along until the rafters shake!", "bcyan",
            "bold")
        say("Brundt: \"HA! The song is yours. Last comes the FEAST — "
            "bring three swordfish, cooked and steaming, for the long "
            "table.\"", "byellow")
        p.quests["fremennik_trials"] = "feast"
    elif stage == "feast":
        if p.count("swordfish") < 3:
            say("Brundt: \"Three cooked swordfish for the table! Catherby "
                "and Musa Point run thick with them — bring a harpoon.\"")
            return
        p.take("swordfish", 3)
        _complete_banner("The Fremennik Trials")
        name = _frem_name(p)
        say(f"The feast is laid and the horns are drained. The longhall "
            f"rises as one and roars your Fremennik name: {name.upper()}! "
            "2,812 xp awarded across six skills — and the sail to "
            "WATERBIRTH ISLAND is yours.", "gold", "bold")
        for _s in ("attack", "strength", "defence", "hitpoints",
                   "fishing", "woodcutting"):
            p.gain_xp(_s, 2812)
        p.quests["fremennik_trials"] = "complete"
    elif stage == "complete":
        say(f"Brundt: \"{_frem_name(p)}! The Kings still circle beneath "
            "Waterbirth, if your arm itches for glory.\"")


def talk_olaf(p):
    stage = _q(p, "fremennik_trials")
    if stage == "lyre":
        if p.has("maple logs") and p.count("ball of wool") >= 2:
            p.take("maple logs", 1)
            p.take("ball of wool", 2)
            p.add("lyre")
            p.quests["fremennik_trials"] = "song"
            say("Olaf carves the maple, twists the wool to strings, and "
                "hands you a LYRE. \"Now play it for the chieftain — and "
                "don't you dare go flat.\"", "bgreen")
        else:
            say("Olaf: \"Maple logs and two balls of wool. Seers' maples "
                "stand south of here, and their spinning wheel isn't "
                "far.\"")
    elif stage == "song":
        say("Olaf: \"You have the lyre — go play the longhall, "
            "outerlander!\"")
    else:
        say("Olaf hums a saga of three Kings beneath Waterbirth: the "
            "crusher, the storm-caller, the spike-thrower — and the rings "
            "they hoard.")


QUEST_TALK["fremennik_trials"] = talk_brundt
QUEST_TALK["olaf"] = talk_olaf


# ===========================================================================
#  TROLL COUNTRY  (Burthorpe, the Warriors' Guild, and the Troll Stronghold)
# ===========================================================================
# Burthorpe sits north of Taverley. The Warriors' Guild weighs your arm at
# the door (attack + strength 130) and its cyclopes yield DEFENDERS tier by
# tier; Death Plateau climbs to the Troll Stronghold and the peak of
# Trollheim — where a crack in the mountain drops into the God Wars.

# --- defenders: off-hand weapons, earned in order ---------------------------
_DEFENDER_TIERS = [("bronze", 3, 1, 300), ("iron", 5, 2, 700),
                   ("steel", 8, 3, 1500), ("black", 11, 4, 3000),
                   ("mithril", 14, 5, 6000), ("adamant", 17, 5, 12000),
                   ("rune", 20, 6, 35000)]
DEFENDER_ORDER = [f"{n} defender" for n, _a, _s, _v in _DEFENDER_TIERS]
for _dn, _da, _ds, _dv in _DEFENDER_TIERS:
    add_item(f"{_dn} defender", _dv, members=True,
             equip={"slot": "shield", "astab": _da, "aslash": _da,
                    "acrush": _da, "dstab": _da, "dslash": _da,
                    "dcrush": _da, "str": _ds})
# The last one is rarer, asks for Defence 60 and is never for sale.
DEFENDER_ORDER.append("dragon defender")
DRAGON_DEFENDER_CHANCE = 0.01
add_item("dragon defender", 100000, members=True, no_ge=True,
         equip={"slot": "shield", "astab": 25, "aslash": 24, "acrush": 23,
                "dstab": 25, "dslash": 24, "dcrush": 23, "str": 6,
                "req": {"defence": 60}})
EFFECT_NOTES["dragon defender"] = ("the best defender the guild has: a rare drop "
                                   "from its cyclopes once you have found the rune one")
EFFECT_NOTES["rune defender"] = ("an off-hand blade — attack bonuses in the "
                                 "shield slot; guild cyclopes award each "
                                 "tier in order")


def _best_defender(p):
    """Index of the best defender the player owns anywhere, or -1."""
    best = -1
    for i, d in enumerate(DEFENDER_ORDER):
        if p.has(d) or d in p.equipment.values() \
                or d in getattr(p, "bank", {}):
            best = i
    return best


# --- creatures ---------------------------------------------------------------
_add_mob("cyclops",
    {"abonus": 15, "atktype": ["crush"], "att": 50, "cb": 56, "dstab": 25,
     "dslash": 25, "dcrush": 25, "dmagic": 10, "drange": 25, "def": 45,
     "hp": 60, "maxhit": 7, "str": 50, "weak": "stab"},
    [("big bones", 1, 1, 1.0), ("coins", 20, 120, 0.7)],
    members=True, rank="hard")
_add_mob("mountain troll",
    {"abonus": 20, "atktype": ["crush"], "att": 60, "cb": 69, "dstab": 40,
     "dslash": 40, "dcrush": 30, "dmagic": 20, "drange": 40, "def": 55,
     "hp": 60, "maxhit": 8, "str": 65, "weak": "slash"},
    [("big bones", 1, 1, 1.0), ("coins", 20, 150, 0.7),
     ("earth rune", 5, 20, 0.3), ("grimy ranarr", 1, 1, 0.04)],
    members=True, rank="hard")
_add_mob("thrower troll",
    {"abonus": 25, "atktype": ["ranged"], "att": 65, "cb": 76, "dstab": 40,
     "dslash": 40, "dcrush": 35, "dmagic": 25, "drange": 45, "def": 60,
     "hp": 64, "maxhit": 9, "str": 70, "weak": "slash"},
    [("big bones", 1, 1, 1.0), ("coins", 30, 180, 0.7),
     ("law rune", 1, 4, 0.15)],
    members=True, rank="hard")
_add_mob("troll general",
    {"abonus": 30, "atktype": ["crush"], "att": 90, "cb": 91, "dstab": 55,
     "dslash": 55, "dcrush": 45, "dmagic": 30, "drange": 55, "def": 75,
     "hp": 90, "maxhit": 11, "str": 90, "weak": "slash"},
    [("big bones", 1, 1, 1.0), ("coins", 100, 500, 0.9),
     ("nature rune", 5, 15, 0.3), ("grimy ranarr", 1, 2, 0.08)],
    members=True, rank="elite")

# --- DAD, the gatekeeper ------------------------------------------------------
DAD_ART = r"""
        ______
     .-'      '-.
    /  O      O  \
   |      __      |
   |  \________/  |
    \   ______   /
   .-'-.|      |.-'-.
  /     '------'     \
"""


def _dad_intro(name):
    return [_tint(DAD_ART, "grey"), _tint(DAD_ART, "byellow", "bold")]


def _dad_death(name):
    return [_tint(DAD_ART, "byellow"), _tint(DAD_ART, "grey", "dim")]


def _dad_stagger(p, m, dmg):
    p.stat_drain["defence"] = p.stat_drain.get("defence", 0) + 2
    print("  " + paint("The slam rattles your bones! (-2 defence)", "bblue"))


DAD_ATTACKS = [
    {"label": "a haymaker like a falling pine", "verb": "swings",
     "color": ("byellow", "bold"),
     "builder": lambda: [_tint(DAD_ART, "byellow", "bold")],
     "mult": 1.3, "w": 3, "atype": "crush"},
    {"label": "a boulder the size of a cartwheel", "verb": "hurls",
     "color": ("grey", "bold"),
     "builder": lambda: [_tint(DAD_ART, "grey", "bold")],
     "mult": 1.0, "w": 2, "atype": "ranged"},
    {"label": "a ground-slam", "verb": "drops into",
     "color": ("brown",),
     "builder": lambda: [_tint(DAD_ART, "brown")],
     "mult": 0.8, "w": 2, "atype": "crush", "effect": _dad_stagger},
]

_add_mob("dad",
    {"abonus": 35, "atktype": ["crush", "ranged"], "att": 100, "cb": 101,
     "dstab": 60, "dslash": 60, "dcrush": 50, "dmagic": 35, "drange": 60,
     "def": 80, "hp": 120, "maxhit": 13, "str": 100, "weak": "slash"},
    [("big bones", 1, 1, 1.0), ("coins", 300, 1200, 1.0),
     ("law rune", 2, 8, 0.4)], members=True)
MONSTERS["dad"]["boss"] = True
MONSTERS["dad"]["rank"] = "boss"
_BOSSES.add("dad")
BOSS_TURN["dad"] = lambda p, m: _boss_take_turn(p, m, DAD_ATTACKS)
BOSS_INTRO["dad"] = _dad_intro
BOSS_DEATH["dad"] = _dad_death
MONSTER_ART["dad"] = DAD_ART

# --- the region ----------------------------------------------------------------
ROOMS.update({
    "burthorpe": dict(name="Burthorpe",
        desc="A garrison town under the mountains, all drill-yards and "
             "watchfires. Denulth of the Imperial Guard frets over his "
             "maps, the Warriors' Guild stands open to proven arms "
             "('guild'), and Death Plateau looms above ('plateau').",
        exits={"south": "taverley", "guild": "warriors_guild",
               "plateau": "death_plateau"},
        bank=True, npc="troll_stronghold", members=True),
    "warriors_guild": dict(name="Warriors' Guild",
        desc="Ghommal's hall of clashing steel. In the cyclops pen, "
             "one-eyed giants guard the armoury's DEFENDERS — hold your "
             "best and slay for the next tier.",
        exits={"out": "burthorpe"},
        monsters=["cyclops"], members=True,
        stat_lock=(["attack", "strength"], 130,
                   "Ghommal bars the door: 'Da Warriors' Guild is for "
                   "WARRIORS. Come back wiv attack an' strength what add "
                   "to 130.'")),
    "death_plateau": dict(name="Death Plateau",
        desc="A wind-scoured shelf of scree where trolls squat among the "
             "boulders — some of the boulders squat back. The stronghold "
             "gate is carved into the cliff above ('up').",
        exits={"down": "burthorpe", "up": "troll_stronghold"},
        monsters=["mountain troll", "thrower troll"], hostile=True,
        members=True),
    "troll_stronghold": dict(name="Troll Stronghold",
        desc="A reeking warren of tunnels behind a gate of lashed pines. "
             "DAD fills the gate-hall, and somewhere deeper a prisoner "
             "rattles his chains.",
        exits={"out": "death_plateau", "peak": "trollheim"},
        monsters=["dad", "troll general"], hostile=True, members=True,
        npc="godric",
        qlock=("troll_stronghold",
               ("started", "dad", "freed", "complete"),
               "The stronghold gate is barred from within. (Quest: Troll "
               "Stronghold — speak to Denulth in Burthorpe)")),
    "trollheim": dict(name="Trollheim",
        desc="The roof of Troll Country. From the summit you can see half "
             "of Gielinor — and a crack in the mountainside that breathes "
             "frost, descending into the God Wars ('chasm').",
        exits={"down": "troll_stronghold", "chasm": "gwd_entrance"},
        members=True),
})
ROOMS["taverley"]["exits"]["north"] = "burthorpe"
ROOMS["taverley"]["desc"] += " Burthorpe's watchfires glow to the north."
ROOMS["gwd_entrance"]["exits"]["climb"] = "trollheim"
REGIONS.update({"burthorpe": "Asgarnia", "warriors_guild": "Asgarnia",
                "death_plateau": "Trollheim", "troll_stronghold": "Trollheim",
                "trollheim": "Trollheim"})
TRAVEL_HUBS["burthorpe"] = "burthorpe"
TRAVEL_NAMES.append("Burthorpe")
REGION_AMBIENT["Trollheim"] = [
    "Wind screams over the scree.",
    "Somewhere above, rock grinds on rock — or a troll laughs.",
    "Loose stones clatter away down the mountainside.",
]

# --- Troll Stronghold (1 QP) ---------------------------------------------------
ALL_QUESTS["troll_stronghold"] = "Troll Stronghold"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["troll_stronghold"] = 1
NPC_NAMES["troll_stronghold"] = "Denulth"
NPC_NAMES["godric"] = "Godric"
QUEST_STARTS["troll_stronghold"] = "Denulth, Burthorpe"
QUEST_HINTS["troll_stronghold"] = {
    "started": "climb Death Plateau and breach the Troll Stronghold ('up')",
    "dad": "DAD is beaten — find Godric in the stronghold and set him free",
    "freed": "return to Denulth in Burthorpe",
}


def talk_denulth(p):
    stage = _q(p, "troll_stronghold")
    if stage == "not_started":
        banner("Quest Start: Troll Stronghold", color="purple",
               line_color="bmagenta")
        say("Denulth: \"The trolls have taken GODRIC of the Imperial Guard "
            "and dragged him to their stronghold above Death Plateau. "
            "Their gatekeeper is a brute they call DAD. Beat the troll, "
            "breach the gate, bring our man home.\"")
        p.quests["troll_stronghold"] = "started"
    elif stage in ("started", "dad"):
        say("Denulth: \"The stronghold is up the plateau — beat DAD at the "
            "gate and find Godric!\"")
    elif stage == "freed":
        _complete_banner("Troll Stronghold")
        say("Godric limps into the drill-yard behind you and the garrison "
            "erupts. Denulth: \"The Guard owes you a debt.\" 8,000 "
            "agility and strength xp awarded!", "gold", "bold")
        p.gain_xp("agility", 8000)
        p.gain_xp("strength", 8000)
        p.quests["troll_stronghold"] = "complete"
    elif stage == "complete":
        say("Denulth: \"Burthorpe sleeps easier with you on the wall, "
            "friend.\"")


def talk_godric(p):
    stage = _q(p, "troll_stronghold")
    if stage == "dad":
        say("You snap the crude troll chains. Godric: \"Thought I was "
            "stew, friend. Let's get off this mountain — Denulth will "
            "want to see us both.\"", "bgreen")
        p.quests["troll_stronghold"] = "freed"
    elif stage == "started":
        say("Godric (from the shadows): \"The gatekeeper! Deal with DAD "
            "first or we'll never walk out — 'fight dad'!\"")
    elif stage in ("freed", "complete"):
        say("The empty chains rattle in the draught.")
    else:
        say("A prisoner's voice echoes somewhere deeper in the warren.")


QUEST_TALK["troll_stronghold"] = talk_denulth
QUEST_TALK["godric"] = talk_godric


# ===========================================================================
#  COLLECTION LOG
# ===========================================================================
# p.loot_log   {item: how many monsters, chests and minigames gave} (all loot)
# p.log_first  {item: [where, kill count]} for log items, in the order found
# p.log_last   {page: kill count at its last log item}, for the dry streak
# As in Old School, an item counts everywhere it is listed once it is found.

LOG_SECTIONS = ("bosses", "raids", "minigames", "monsters")
# Boss drops above 1 in 10 that still belong in the log.
_LOG_ALSO = {"godsword shard", "odium shard", "malediction shard", "mole claw",
             "mole skin", "god cape", "god staff"}
_LOG_ONCE = {"elvarg", "galvek"}        # quest fights that cannot be repeated
_LOG_GROUPS = {"dagannoth rex": "dagannoth kings", "dagannoth prime": "dagannoth kings",
               "dagannoth supreme": "dagannoth kings",
               "iron dragon": "metal dragons", "steel dragon": "metal dragons",
               "mithril dragon": "metal dragons", "rune dragon": "metal dragons",
               "adamant dragon": "metal dragons", "kolodion": "mage arena",
               "verzik vitur": "theatre of blood"}
# Share of the log needed for each rank, best first (Old School's rank names).
LOG_RANKS = ((0.9, "Gilded"), (0.8, "Dragon"), (0.65, "Rune"), (0.5, "Adamant"),
             (0.4, "Mithril"), (0.3, "Black"), (0.2, "Steel"), (0.1, "Iron"),
             (0.05, "Bronze"))
_LOG_PAGES = {}


def _log_pages():
    """{page: {"section", "from": [monsters], "items": {item: [(source, chance)]}}}"""
    if _LOG_PAGES:
        return _LOG_PAGES
    pages = {}

    def put(page, section, source, item, chance):
        pg = pages.setdefault(page, {"section": section, "from": [], "items": {}})
        if source not in pg["from"]:
            pg["from"].append(source)
        pg["items"].setdefault(item, []).append((source, chance))

    for m, d in MONSTERS.items():
        if m in _LOG_ONCE:
            continue
        for item, _lo, _hi, c in d.get("drops") or []:
            if d.get("boss"):
                keep = 0 < c <= 0.1 or item in _LOG_ALSO
            else:
                keep = 0 < c <= 0.05 and (item == "giant key" or
                                          ITEMS[item]["value"] >= 2000)
            if keep:
                put(_LOG_GROUPS.get(m, m), "raids" if m == "verzik vitur" else
                    "bosses" if d.get("boss") else "monsters", m, item, c)
    for item in BARROWS_GEAR:
        put("barrows", "minigames", "barrows", item, 0.30 / len(BARROWS_GEAR))
    put("fight caves", "minigames", "tztok-jad", "fire cape", 1)
    put("inferno", "minigames", "tzkal-zuk", "infernal cape", 1)
    for item in DEFENDER_ORDER:
        put("warriors' guild", "minigames", "cyclops", item,
            DRAGON_DEFENDER_CHANCE if item == "dragon defender" else 0.20)
    put("pyramid plunder", "minigames", "pyramid plunder", "pharaoh's sceptre", 0.04)
    _LOG_PAGES.update(sorted(pages.items()))
    return _LOG_PAGES


def _log_items():
    return {i for pg in _log_pages().values() for i in pg["items"]}


def _source_kills(p, source):
    if source == "barrows":
        return getattr(p, "barrows_loots", 0)
    return (getattr(p, "kill_log", None) or {}).get(source, 0)


def _page_kills(p, page):
    return sum(_source_kills(p, s) for s in _log_pages()[page]["from"])


def _log_count(p, items):
    """How many of these log items the player has found."""
    return sum(1 for i in items if i in (getattr(p, "log_first", None) or {}))


def _log_rank(p):
    items = _log_items()
    share = _log_count(p, items) / len(items)
    return next((name for need, name in LOG_RANKS if share >= need), "")


def _log_loot(p, item, qty, source):
    """Called wherever loot is handed out. Records it, and announces the first
    of each log item. An auto-fight hides its own text, so it repeats
    p.log_news afterwards."""
    if item == "coins" or qty <= 0:
        return
    p.loot_log = getattr(p, "loot_log", None) or {}
    p.loot_log[item] = p.loot_log.get(item, 0) + qty
    if item not in _log_items():
        return
    p.log_first = getattr(p, "log_first", None) or {}
    p.log_last = getattr(p, "log_last", None) or {}
    pages = _log_pages()
    mine = [n for n, pg in pages.items() if item in pg["items"]]
    for n in mine:
        if source in pages[n]["from"]:
            p.log_last[n] = _page_kills(p, n)
    if item in p.log_first:
        return
    rank = _log_rank(p)
    p.log_first[item] = [source, _source_kills(p, source)]
    news = [(f"\u2605 COLLECTION LOG: {item} ({_log_count(p, _log_items())}"
             f"/{len(_log_items())})", "gold")]
    for n in mine:
        have, of = _log_count(p, pages[n]["items"]), len(pages[n]["items"])
        if have == of:
            news.append((f"\u2605 PAGE COMPLETE: {n} ({of}/{of})", "bgreen"))
        elif source in pages[n]["from"]:
            news.append((f"  {n}: {have}/{of}", "bcyan"))
    if _log_rank(p) != rank:
        news.append((f"\u2605 COLLECTION RANK: {_log_rank(p)}", "bmagenta"))
    for text, color in news:
        print("  " + paint(text, color, "bold"))
    p.log_news = (getattr(p, "log_news", None) or []) + news


# --- reading it -------------------------------------------------------------------
def _log_score(have, of):
    return paint(f"{have}/{of}", "bgreen" if have == of else
                 "byellow" if have else "grey")


def _log_kills_text(p, page):
    n = _page_kills(p, page)
    what = {"barrows": "chest"}.get(page, "kill")
    return f"{n:,} {what}{'s' if n != 1 else ''}" if n else ""


def _log_section(p, section):
    pages = {n: pg for n, pg in _log_pages().items() if pg["section"] == section}
    items = {i for pg in pages.values() for i in pg["items"]}
    banner(f"Log: {section}  ({_log_count(p, items)}/{len(items)})", color="gold")
    for n, pg in pages.items():
        have, of = _log_count(p, pg["items"]), len(pg["items"])
        print("  " + paint(f"{n:27}", "bgreen" if have == of else
                           "bwhite" if have or _page_kills(p, n) else "grey")
              + " " * (5 - len(f"{have}/{of}")) + _log_score(have, of)
              + paint("  " + _log_kills_text(p, n), "grey"))
    say("  'log <name>' opens a page.", "grey")


def _log_page(p, page):
    pg = _log_pages()[page]
    have, of = _log_count(p, pg["items"]), len(pg["items"])
    banner(f"Log: {page}  ({have}/{of})", color="bgreen" if have == of else "gold")
    kills = _page_kills(p, page)
    if kills:
        last = (getattr(p, "log_last", None) or {}).get(page)
        print("  " + paint(_log_kills_text(p, page), "bcyan") + paint(
            "" if last is None else f"  ({kills - last:,} since the last log item)",
            "grey"))
    first = getattr(p, "log_first", None) or {}
    for i, sources in pg["items"].items():
        if i in first:
            where, at = first[i]
            print("  " + paint(f"\u2713 {i}", "bgreen")
                  + paint(f" x{p.loot_log.get(i, 1):,}", "white")
                  + paint(f"  first: {where}" + (f", kill {at:,}" if at and
                          where != "barrows" else f", chest {at:,}" if at else "")
                          , "grey"))
            continue
        miss = 1.0
        for s, c in sources:
            miss *= (1 - c) ** _source_kills(p, s)
        best = max(c for _s, c in sources)
        if page == "warriors' guild":
            note, miss = f"1 in {round(1 / best)}, one tier at a time", 1.0
        else:
            note = "sure to drop" if best >= 1 else f"1 in {round(1 / best):,}"
        if len(pg["from"]) > 1:
            note += " from " + ", ".join(s for s, _c in sources)
        print("  " + paint(f"\u00b7 {i}", "white") + paint(
            f"  {note}" + (f"; {1 - miss:.0%} would have it by now"
                           if miss < 0.995 and best < 1 else ""), "grey"))


def _log_missing(p):
    rows = []
    for n, pg in _log_pages().items():
        left = [i for i in pg["items"] if i not in (getattr(p, "log_first", None) or {})]
        if left and (len(left) < len(pg["items"]) or _page_kills(p, n)):
            rows.append((len(left), n, left))
    banner("Log: closest to done", color="gold")
    if not rows:
        say("  No page is started yet. 'log bosses' lists them.", "grey")
    for _k, n, left in sorted(rows)[:10]:
        say(f"  {n}: " + ", ".join(left[:4])
            + (f" and {len(left) - 4} more" if len(left) > 4 else ""), "white")


def _log_recent(p):
    first = getattr(p, "log_first", None) or {}
    banner("Log: latest finds", color="gold")
    if not first:
        say("  Nothing yet.", "grey")
    for i in list(first)[::-1][:12]:
        where, at = first[i]
        print("  " + paint(i, "bwhite") + paint(
            f"  {where}" + (f", {'chest' if where == 'barrows' else 'kill'} {at:,}"
                            if at else ""), "grey"))


def cmd_log(p, arg):
    want = " ".join(arg.lower().split())
    pages, items = _log_pages(), _log_items()
    if want in LOG_SECTIONS:
        return _log_section(p, want)
    if want in ("missing", "next"):
        return _log_missing(p)
    if want in ("recent", "latest"):
        return _log_recent(p)
    if want:
        mine = {m: n for n, pg in reversed(pages.items()) for m in pg["from"]}
        for pool in (pages, mine, items):
            hits = [want] if want in pool else [n for n in pool if want in n]
            opened = sorted({mine.get(h, h) if pool is mine else h for h in hits})
            if len(opened) > 1:
                say("Which one? " + ", ".join(opened[:12]), "grey")
                return
            if opened and pool is items:
                item = opened[0]
                n = (getattr(p, "loot_log", None) or {}).get(item, 0)
                say(f"{item}: " + (f"{n:,} found" if item in (
                    getattr(p, "log_first", None) or {}) else "not found yet") + ".", "bwhite")
                say("  Pages: " + ", ".join(k for k in pages
                                            if item in pages[k]["items"]), "grey")
                return
            if opened:
                return _log_page(p, opened[0])
        say(f"No such log page or item: {want}. ('log' lists the sections.)")
        return
    have, rank = _log_count(p, items), _log_rank(p)
    banner(f"Collection log  ({have}/{len(items)})", color="gold")
    done = sum(_log_count(p, pg["items"]) == len(pg["items"]) for pg in pages.values())
    print("  " + bar_meter(have, len(items), 18) + paint(
        f"   {done}/{len(pages)} pages", "white"))
    nxt = next(((need, r) for need, r in LOG_RANKS[::-1] if have < need * len(items)), None)
    print("  " + paint(f"Rank: {rank or 'none yet'}", "bmagenta") + (paint(
        f"   {-(-nxt[0] * len(items) // 1) - have:.0f} more for {nxt[1]}", "grey")
        if nxt else ""))
    for s in LOG_SECTIONS:
        got = {i for pg in pages.values() if pg["section"] == s for i in pg["items"]}
        print("   " + paint(f"log {s:10}", "bcyan") + " "
              + _log_score(_log_count(p, got), len(got)))
    print("   " + paint("log missing", "bcyan") + paint("   pages closest to done", "grey"))
    print("   " + paint("log recent", "bcyan") + paint("    your latest finds", "grey"))
    for m in _room_monsters(p):
        n = next((k for k, pg in pages.items() if m in pg["from"]), None)
        if n:
            print("   " + paint(f"log {n}", "bcyan") + "  " + _log_score(
                _log_count(p, pages[n]["items"]), len(pages[n]["items"]))
                + paint("  (here)", "grey"))


for _v in ("log", "clog", "collection"):
    HANDLERS[_v] = cmd_log


def _log_note(p, item):
    """For 'examine <item>'."""
    if item not in _log_items():
        return ""
    n = (getattr(p, "loot_log", None) or {}).get(item, 0)
    return "collection log: " + (f"found, {n:,} in all" if item in (
        getattr(p, "log_first", None) or {}) else "not found yet")


# --- achievements -------------------------------------------------------------------
ACHIEVEMENTS.update({
    "log_page": ("Page Turner", "Finish a page of your collection log."),
    "log_half": ("Curator", "Fill half of your collection log."),
    "log_full": ("Completionist", "Fill every slot in your collection log."),
})
_earned_before_log = _earned_achievements


def _earned_achievements(p):                        # noqa: F811 (wraps prior)
    got = _earned_before_log(p)
    first = getattr(p, "log_first", None)
    if first:
        items = _log_items()
        have = _log_count(p, items)
        if any(all(i in first for i in pg["items"]) for pg in _log_pages().values()):
            got.add("log_page")
        if have * 2 >= len(items):
            got.add("log_half")
        if have == len(items):
            got.add("log_full")
    return got
# ===========================================================================
#  KANDARIN COMPLETION  (Camelot, the Waterfall, gnomes, and two guilds)
# ===========================================================================
# Camelot rises by Seers' Village; Baxtorian Falls thunders north of
# Ardougne; the Tree Gnome Stronghold and Yanille fill the west. The
# Fishing Guild (68) and Magic Guild (66) reuse the stat_lock gate, and
# sharks arrive as the endgame food.

# --- sharks: the food upgrade -------------------------------------------------
add_item("raw shark", 300, members=True)
add_item("shark", 450, heal=20, members=True)
FISH["harpoon"].append(("raw shark", 76, 110))
RAW_TO_COOKED["raw shark"] = ("shark", "burnt fish", 80)
COOK_XP["raw shark"] = 210

# --- excalibur + odds and ends ------------------------------------------------
add_item("excalibur", 20000, members=True,
         equip={"slot": "weapon", "astab": 20, "aslash": 29, "str": 25,
                "req": {"attack": 30}, "quest": "merlins_crystal"})


def _excal_guard(p, m):
    p.stat_boost["defence"] = p.stat_boost.get("defence", 0) + 8
    print("  " + paint("Excalibur flares — your guard hardens! (+8 defence "
                       "for this fight)", "bcyan"))


SPECIAL_ATTACKS["excalibur"] = {
    "name": "Sanctuary", "cost": 100, "hits": 1, "acc": 1.0, "dmg": 0.5,
    "desc": "a warding strike: +8 defence for the rest of the fight",
    "after": _excal_guard}
EFFECT_NOTES["excalibur"] = ("the Lady of the Lake's blade — its special "
                             "hardens your defence by 8 for the fight")
add_item("gnome cocktail", 30, heal=5, members=True)
add_item("glarial's amulet", 100, members=True)
SHOPS["gnome"] = {"gnome cocktail": 30, "banana": 5}
SHOPS["fishing_guild"] = {"harpoon": 5, "lobster pot": 20,
                          "small fishing net": 5}
SHOPS["magic_guild"] = {"air rune": 4, "water rune": 4, "earth rune": 4,
                        "fire rune": 4, "mind rune": 3, "chaos rune": 90,
                        "death rune": 180, "cosmic rune": 100,
                        "law rune": 240, "nature rune": 180,
                        "blood rune": 380, "mystic hat": 15000}

# --- fire giants ----------------------------------------------------------------
_add_mob("fire giant",
    {"abonus": 25, "atktype": ["slash"], "att": 70, "cb": 86, "dstab": 40,
     "dslash": 40, "dcrush": 40, "dmagic": 15, "drange": 45, "def": 65,
     "hp": 111, "maxhit": 10, "str": 80, "weak": "slash"},
    [("big bones", 1, 1, 1.0), ("coins", 30, 300, 0.8),
     ("fire rune", 10, 30, 0.6), ("blood rune", 2, 5, 0.1),
     ("grimy ranarr", 1, 1, 0.05), ("rune scimitar", 1, 1, 0.015)],
    members=True, rank="elite")

# --- the region -------------------------------------------------------------------
ROOMS.update({
    "camelot": dict(name="Camelot Castle",
        desc="White towers over blue banners. King Arthur keeps an "
             "improbable court here — and high in the tallest tower, "
             "something glitters man-shaped in a shard of crystal "
             "('search').",
        exits={"south": "seers_village"},
        npc="merlins_crystal", members=True),
    "baxtorian_falls": dict(name="Baxtorian Falls",
        desc="The river throws itself off the cliff in a standing wall of "
             "thunder. Almera's cottage clings to the bank, an old "
             "tombstone leans in the spray ('search'), and a ledge runs "
             "behind the water ('cave').",
        exits={"south": "ardougne", "cave": "waterfall_cave"},
        npc="waterfall_quest", members=True),
    "waterfall_cave": dict(name="Chambers of Baxtorian",
        desc="A drowned elven hall behind the falls. FIRE GIANTS doze "
             "against pillars that remember better kings, and an altar "
             "waits at the heart of it ('search').",
        exits={"out": "baxtorian_falls"},
        monsters=["fire giant"], hostile=True, members=True,
        qlock=("waterfall_quest", ("amulet", "complete"),
               "The wall of water hurls you back. (Quest: Waterfall Quest "
               "— Almera at the falls; Glarial's amulet opens the way)")),
    "tree_gnome_stronghold": dict(name="Tree Gnome Stronghold",
        desc="A city in the boughs of a single vast tree. Gnome gliders "
             "creak overhead, cocktail waiters weave along the walkways, "
             "and the beginners' agility course loops the roots "
             "('agility').",
        exits={"east": "ardougne"},
        shop="gnome", agility_course=(1, 10, 1), members=True),
    "fishing_guild": dict(name="Fishing Guild",
        desc="Hemenster's guild of master anglers — harpoon wharves, "
             "lobster pools, and water that practically boils with "
             "SHARKS.",
        exits={"out": "seers_village"},
        bank=True, fish_tools=["harpoon", "cage"],
        shop="fishing_guild", members=True,
        stat_lock=(["fishing"], 68,
                   "The guild master blocks the gate: 'Members catch "
                   "their own weight, friend. Fishing 68 and you're "
                   "in.'")),
    "yanille": dict(name="Yanille",
        desc="A walled frontier town at Kandarin's southern edge, all "
             "watchtowers and wizardry. The Magic Guild's spire hums "
             "behind the market ('guild').",
        exits={"north": "ardougne", "guild": "magic_guild"},
        bank=True, members=True),
    "magic_guild": dict(name="Magic Guild",
        desc="The Wizards' Guild of Yanille: floating candles, arguing "
             "portals, and a shop that sells every rune a war could "
             "want.",
        exits={"out": "yanille"},
        shop="magic_guild", members=True,
        stat_lock=(["magic"], 66,
                   "The doorman's eyes glow: 'Magic 66, or the door "
                   "stays a wall.'")),
})
ROOMS["seers_village"]["exits"]["castle"] = "camelot"
ROOMS["seers_village"]["exits"]["guild"] = "fishing_guild"
ROOMS["seers_village"]["desc"] += (" Camelot's banners fly to the "
                                   "north-east ('castle'), and the Fishing "
                                   "Guild works the water at Hemenster "
                                   "('guild').")
ROOMS["ardougne"]["exits"]["falls"] = "baxtorian_falls"
ROOMS["ardougne"]["exits"]["gnome"] = "tree_gnome_stronghold"
ROOMS["ardougne"]["exits"]["yanille"] = "yanille"
for _rm in ("camelot", "baxtorian_falls", "waterfall_cave",
            "tree_gnome_stronghold", "fishing_guild", "yanille",
            "magic_guild"):
    REGIONS[_rm] = "Kandarin"
TRAVEL_HUBS["yanille"] = "yanille"
TRAVEL_NAMES.append("Yanille")
TRAVEL_HUBS["gnome stronghold"] = "tree_gnome_stronghold"
TRAVEL_NAMES.append("Gnome Stronghold")

# --- Waterfall Quest (1 QP) -----------------------------------------------------
ALL_QUESTS["waterfall_quest"] = "Waterfall Quest"
QUEST_POINTS["waterfall_quest"] = 1
NPC_NAMES["waterfall_quest"] = "Almera"
QUEST_STARTS["waterfall_quest"] = "Almera, Baxtorian Falls (north of " \
                                  "Ardougne)"
QUEST_HINTS["waterfall_quest"] = {
    "started": "search the tombstone by the falls for Glarial's amulet",
    "amulet": "enter the cave behind the falls and 'search' the altar",
}


def talk_almera(p):
    stage = _q(p, "waterfall_quest")
    if stage == "not_started":
        banner("Quest Start: Waterfall Quest", color="purple",
               line_color="bmagenta")
        say("Almera: \"My boy Hudon's obsessed with the treasure of "
            "BAXTORIAN, the elf-king drowned under these falls. They say "
            "only Glarial's amulet opens his halls — her grave lies "
            "somewhere by the water. Mind the currents, dear.\"")
        p.quests["waterfall_quest"] = "started"
    elif stage == "started":
        say("Almera: \"Glarial's grave is close — 'search' by the "
            "falls.\"")
    elif stage == "amulet":
        say("Almera: \"The amulet! Then the way behind the water is open "
            "('cave'). Mind the giants, dear.\"")
    else:
        say("Almera: \"Hudon still hasn't done the dishes, treasure or "
            "no.\"")


QUEST_TALK["waterfall_quest"] = talk_almera

# --- Merlin's Crystal (6 QP) -----------------------------------------------------
ALL_QUESTS["merlins_crystal"] = "Merlin's Crystal"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["merlins_crystal"] = 6
NPC_NAMES["merlins_crystal"] = "King Arthur"
NPC_NAMES["lady_lake"] = "The Lady of the Lake"
QUEST_STARTS["merlins_crystal"] = "King Arthur, Camelot (by Seers' Village)"
QUEST_HINTS["merlins_crystal"] = {
    "excalibur": "seek the Lady of the Lake in Catherby — bring bread",
    "shatter": "strike the crystal atop Camelot ('search') with Excalibur",
}


def talk_arthur(p):
    stage = _q(p, "merlins_crystal")
    if stage == "not_started":
        banner("Quest Start: Merlin's Crystal", color="purple",
               line_color="bmagenta")
        say("King Arthur: \"My wizard MERLIN out-clevered himself and is "
            "sealed in his own crystal atop the tower. Steel won't scratch "
            "it — only EXCALIBUR. The Lady of the Lake keeps it; she "
            "waits at Catherby. A warning: she tests strangers.\"")
        p.quests["merlins_crystal"] = "excalibur"
    elif stage == "excalibur":
        say("King Arthur: \"The Lady of the Lake, at Catherby. Take her "
            "test — and take bread, is my advice.\"")
    elif stage == "shatter":
        say("King Arthur: \"You bear Excalibur! The tower stair is yours "
            "— 'search' and set my wizard free.\"")
    elif stage == "complete":
        say("Merlin (mid-argument with Arthur): \"— and I MEANT to be in "
            "the crystal. Ah, my rescuer! Camelot thanks you.\"")


def talk_lady(p):
    stage = _q(p, "merlins_crystal")
    if stage == "excalibur":
        if p.has("bread"):
            p.take("bread")
            p.add("excalibur")
            p.quests["merlins_crystal"] = "shatter"
            say("A beggar woman asks you for bread. You hand it over — and "
                "she stands transformed, robed in lake-light. \"Kindness "
                "before strength. The sword is yours.\" She lays EXCALIBUR "
                "in your hands.", "bcyan", "bold")
        else:
            say("A beggar woman by the shore asks: \"Spare a loaf of "
                "bread, traveller?\" (You have none. The general store "
                "sells bread.)")
    elif stage == "shatter":
        say("The Lady of the Lake: \"The sword knows its work. To "
            "Camelot.\"")
    else:
        say("A woman watches the water at the shore's edge. Lake-light "
            "clings to her.")


QUEST_TALK["merlins_crystal"] = talk_arthur
QUEST_TALK["lady_lake"] = talk_lady
ROOMS["camelot"]["npc"] = "merlins_crystal"
ROOMS["catherby"]["npc"] = "lady_lake"
ROOMS["catherby"]["desc"] += (" A woman stands at the water's edge, "
                              "watching the lake.")


# ===========================================================================
#  KARAMJA COMPLETION  (the deep jungle, dragon dungeon, and THE INFERNO)
# ===========================================================================
# South of Brimhaven the jungle swallows the road: Tai Bwo Wannai's
# tribesmen poison their spears, Shilo Village mines nothing but gems, and
# Saniboch charges admission to a dungeon full of dragons. Inside the
# volcano, the TzHaar city Mor Ul Rek trades in tokkul — and beneath it
# the INFERNO burns: eight waves, then TzKal-Zuk, then the infernal cape.

# --- red dragonhide line (ranged tier above green) ---------------------------
add_item("red dragonhide", 2600, members=True)
add_item("red dragon leather", 2800, members=True)
add_item("red d'hide body", 10500, members=True,
         equip={"amagic": -15, "arange": 20, "dstab": 24, "dslash": 33,
                "dcrush": 30, "dmagic": 26, "drange": 41, "slot": "body",
                "req": {"ranged": 60, "defence": 40}})
add_item("red d'hide chaps", 7000, members=True,
         equip={"amagic": -8, "arange": 10, "dstab": 12, "dslash": 15,
                "dcrush": 14, "dmagic": 12, "drange": 20, "slot": "legs",
                "req": {"ranged": 60}})
add_item("red d'hide vambraces", 3500, members=True,
         equip={"amagic": -6, "arange": 9, "dstab": 3, "dslash": 3,
                "dcrush": 3, "slot": "gloves", "req": {"ranged": 60}})
TAN_HIDES["red dragonhide"] = ("red dragon leather", 40)
CRAFT_RECIPES.update({
    "red d'hide vambraces": ("red dragon leather", 1, 73, 156),
    "red d'hide chaps": ("red dragon leather", 2, 75, 312),
    "red d'hide body": ("red dragon leather", 3, 77, 468),
})

# --- obsidian gear (tokkul-priced in Mor Ul Rek) ------------------------------
add_item("obsidian cape", 25000, members=True,
         equip={"dstab": 9, "dslash": 9, "dcrush": 9, "dmagic": 9,
                "drange": 9, "slot": "cape"})
add_item("toktz-xil-ak", 40000, members=True,
         equip={"slot": "weapon", "astab": 47, "aslash": 40, "str": 49,
                "req": {"attack": 60}})
add_item("toktz-ket-xil", 35000, members=True,
         equip={"slot": "shield", "dstab": 40, "dslash": 42, "dcrush": 38,
                "drange": 42, "str": 5, "req": {"defence": 60}})
add_item("infernal cape", 200000, members=True,
         equip={"astab": 4, "aslash": 4, "acrush": 4, "amagic": 4,
                "arange": 4, "dstab": 12, "dslash": 12, "dcrush": 12,
                "dmagic": 12, "drange": 12, "str": 6, "prayer": 2,
                "slot": "cape"})
EFFECT_NOTES["infernal cape"] = ("the greatest cape in Gielinor, quenched "
                                 "in TzKal-Zuk's own fire")
TOKKUL_SHOP = {"obsidian cape": 9000, "toktz-ket-xil": 12000,
               "toktz-xil-ak": 15000}


def cmd_redeem(p, arg):
    if p.location != "mor_ul_rek":
        say("Only the TzHaar of Mor Ul Rek trade in tokkul.", "grey")
        return
    want = arg.strip().lower()
    if not want:
        say("The TzHaar armoury (pay in tokkul — 'redeem <item>'):",
            "orange", "bold")
        for it, cost in TOKKUL_SHOP.items():
            say(f"  {it:<16} {cost:,} tokkul", "grey")
        say(f"  (You carry {p.count('tokkul'):,} tokkul.)", "grey")
        return
    match = next((it for it in TOKKUL_SHOP if want in it), None)
    if not match:
        say("The TzHaar shrugs: no such ware. ('redeem' lists the "
            "armoury.)")
        return
    cost = TOKKUL_SHOP[match]
    if p.count("tokkul") < cost:
        say(f"TzHaar-Hur: \"{cost:,} tokkul. You carry "
            f"{p.count('tokkul'):,}. Go fight, JalYt.\"", "byellow")
        return
    p.take("tokkul", cost)
    p.add(match)
    say(f"You trade {cost:,} tokkul for the {match.upper()}.", "bgreen",
        "bold")
    return True


HANDLERS["redeem"] = cmd_redeem
HANDLERS["exchange"] = cmd_redeem

# --- jungle creatures + dragons -----------------------------------------------
def _tribes_poison(p, m, dmg):
    if dmg > 0 and not getattr(p, "poison", 0) and random.random() < 0.4:
        p.poison = 2
        print("  " + paint("The spear's coating burns — you are POISONED!",
                           "green"))


_add_mob("tribesman",
    {"abonus": 10, "atktype": ["stab"], "att": 30, "cb": 32, "dstab": 15,
     "dslash": 15, "dcrush": 15, "dmagic": 5, "drange": 15, "def": 25,
     "hp": 32, "maxhit": 4, "str": 30, "weak": "slash"},
    [("bones", 1, 1, 1.0), ("coins", 5, 60, 0.6),
     ("grimy harralander", 1, 1, 0.15)],
    members=True, rank="medium")
MONSTER_EFFECTS["tribesman"] = _tribes_poison

_DRAGON_KIN = {
    "red dragon": (
        {"abonus": 30, "atktype": ["slash"], "att": 90, "cb": 152,
         "dstab": 50, "dslash": 50, "dcrush": 50, "dmagic": 60,
         "drange": 55, "def": 90, "hp": 140, "maxhit": 13, "str": 95,
         "weak": "stab"},
        [("dragon bones", 1, 1, 1.0), ("red dragonhide", 2, 3, 1.0),
         ("coins", 100, 500, 0.8), ("fire rune", 10, 30, 0.4)]),
    "bronze dragon": (
        {"abonus": 35, "atktype": ["slash"], "att": 100, "cb": 131,
         "dstab": 70, "dslash": 70, "dcrush": 60, "dmagic": 30,
         "drange": 80, "def": 100, "hp": 122, "maxhit": 13, "str": 100,
         "weak": "magic"},
        [("dragon bones", 1, 1, 1.0), ("bronze bar", 2, 4, 1.0),
         ("coins", 200, 800, 0.8), ("adamantite ore", 1, 2, 0.2)]),
    "iron dragon": (
        {"abonus": 40, "atktype": ["slash"], "att": 120, "cb": 189,
         "dstab": 85, "dslash": 85, "dcrush": 70, "dmagic": 35,
         "drange": 95, "def": 110, "hp": 165, "maxhit": 15, "str": 120,
         "weak": "magic"},
        [("dragon bones", 1, 1, 1.0), ("iron bar", 3, 5, 1.0),
         ("coins", 300, 1200, 0.9), ("dragon med helm", 1, 1, 0.015)]),
    "steel dragon": (
        {"abonus": 45, "atktype": ["slash"], "att": 140, "cb": 246,
         "dstab": 100, "dslash": 100, "dcrush": 80, "dmagic": 40,
         "drange": 110, "def": 120, "hp": 190, "maxhit": 17, "str": 140,
         "weak": "magic"},
        [("dragon bones", 1, 1, 1.0), ("steel bar", 3, 6, 1.0),
         ("coins", 500, 2000, 1.0), ("dragon platelegs", 1, 1, 0.012),
         ("dragon dagger", 1, 1, 0.02)]),
}
for _dk, (_st, _drops) in _DRAGON_KIN.items():
    _add_mob(_dk, _st, _drops, members=True, rank="elite")
    MONSTERS[_dk]["dragonfire"] = True
DURADEL_TARGETS.extend(["fire giant", "steel dragon"])

# --- the Inferno roster ---------------------------------------------------------
_INFERNO_MOBS = {
    "jal-nib": ({"abonus": 5, "atktype": ["crush"], "att": 15, "cb": 32,
                 "dstab": 5, "dslash": 5, "dcrush": 5, "dmagic": 5,
                 "drange": 5, "def": 10, "hp": 10, "maxhit": 2, "str": 15,
                 "weak": "crush"},
                [("tokkul", 10, 30, 1.0)], "easy"),
    "jal-mejrah": ({"abonus": 20, "atktype": ["ranged"], "att": 60,
                    "cb": 85, "dstab": 30, "dslash": 30, "dcrush": 30,
                    "dmagic": 30, "drange": 30, "def": 55, "hp": 40,
                    "maxhit": 7, "str": 60, "weak": "crush"},
                   [("tokkul", 20, 60, 1.0)], "hard"),
    "jal-ak": ({"abonus": 30, "atktype": ["magic", "ranged"], "att": 90,
                "cb": 165, "dstab": 45, "dslash": 45, "dcrush": 45,
                "dmagic": 45, "drange": 45, "def": 70, "hp": 70,
                "maxhit": 10, "str": 90, "weak": "crush"},
               [("tokkul", 40, 100, 1.0)], "elite"),
    "jal-imkot": ({"abonus": 40, "atktype": ["crush"], "att": 120,
                   "cb": 240, "dstab": 60, "dslash": 60, "dcrush": 60,
                   "dmagic": 50, "drange": 60, "def": 85, "hp": 100,
                   "maxhit": 14, "str": 130, "weak": "slash"},
                  [("tokkul", 60, 140, 1.0)], "elite"),
    "jal-xil": ({"abonus": 45, "atktype": ["ranged"], "att": 140,
                 "cb": 370, "dstab": 65, "dslash": 65, "dcrush": 65,
                 "dmagic": 55, "drange": 70, "def": 90, "hp": 125,
                 "maxhit": 16, "str": 140, "weak": "crush"},
                [("tokkul", 80, 180, 1.0)], "elite"),
    "jal-zek": ({"abonus": 50, "atktype": ["magic"], "att": 160,
                 "cb": 490, "dstab": 70, "dslash": 70, "dcrush": 70,
                 "dmagic": 70, "drange": 75, "def": 95, "hp": 150,
                 "maxhit": 18, "str": 160, "weak": "crush"},
                [("tokkul", 100, 220, 1.0)], "elite"),
}
for _im, (_st, _drops, _rank) in _INFERNO_MOBS.items():
    _add_mob(_im, _st, _drops, members=True, rank=_rank)
MONSTER_EFFECTS["jal-mejrah"] = MONSTER_EFFECTS["tz-kih"]   # prayer-eater

_add_mob("jaltok-jad",
    {"abonus": 60, "atktype": ["magic", "ranged", "crush"], "att": 200,
     "cb": 900, "dstab": 65, "dslash": 65, "dcrush": 65, "dmagic": 65,
     "drange": 65, "def": 100, "hp": 250, "maxhit": 30, "str": 200,
     "weak": "crush"},
    [("tokkul", 300, 800, 1.0)], members=True)
MONSTERS["jaltok-jad"]["boss"] = True
MONSTERS["jaltok-jad"]["rank"] = "boss"
_BOSSES.add("jaltok-jad")
BOSS_TURN["jaltok-jad"] = _jad_take_turn      # telegraphs like his little kin
BOSS_INTRO["jaltok-jad"] = BOSS_INTRO.get("tztok-jad")
BOSS_DEATH["jaltok-jad"] = BOSS_DEATH.get("tztok-jad")

ZUK_ART = r"""
       \\  |  //        \\  |  //
    ====[#######]====[#######]====
      .-'  ___________________ '-.
     /    /  \   _______   /  \   \
    |    | () |  \     /  | () |   |
     \    \__/    \   /    \__/   /
      '-.          \ /         .-'
         '========= V ========='
"""


def _zuk_intro(name):
    return [_tint(ZUK_ART, "grey"), _tint(ZUK_ART, "orange", "bold"),
            _tint(ZUK_ART, "bred", "bold")]


def _zuk_death(name):
    return [_tint(ZUK_ART, "bred"), _tint(ZUK_ART, "grey", "dim")]


def _zuk_take_turn(p, m):
    """Zuk's barrage burns through prayer; every third turn the obsidian
    shield glides between you and the fire."""
    cyc = m.get("zuk_cycle", 0)
    m["zuk_cycle"] = cyc + 1
    if cyc % 3 == 2:
        say("The obsidian shield glides across — you shelter in its "
            "shadow. TzKal-Zuk's fire breaks around you!", "bcyan")
    else:
        style = "magic" if cyc % 2 else "ranged"
        say(f"TzKal-Zuk hurls a wall of burning {style}!", "bred", "bold")
        dmg = random.randint(10, m["max_hit"])
        if p.prayer_protects(style):
            dmg = int(dmg * 0.85)
            print("  " + paint("Zuk's fury burns THROUGH your prayer — it "
                               "barely softens the blow.", "bmagenta"))
        p.hp -= dmg
        print("  " + paint(f"The fire takes {dmg} from you.", "bred")
              + "  " + paint("HP ", "white")
              + bar_meter(max(p.hp, 0), p.max_hp, 18))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer "
                               "points).", "bmagenta"))
    return "died" if p.hp <= 0 else None


_add_mob("tzkal-zuk",
    {"abonus": 70, "atktype": ["ranged", "magic"], "att": 260, "cb": 1400,
     "dstab": 250, "dslash": 250, "dcrush": 250, "dmagic": 60,
     "drange": 80, "def": 100, "hp": 300, "maxhit": 26, "str": 260,
     "weak": "ranged"},
    [("tokkul", 1000, 3000, 1.0), ("uncut diamond", 1, 3, 0.5)],
    members=True)
MONSTERS["tzkal-zuk"]["boss"] = True
MONSTERS["tzkal-zuk"]["rank"] = "boss"
_BOSSES.add("tzkal-zuk")
BOSS_TURN["tzkal-zuk"] = _zuk_take_turn
BOSS_INTRO["tzkal-zuk"] = _zuk_intro
BOSS_DEATH["tzkal-zuk"] = _zuk_death
MONSTER_ART["tzkal-zuk"] = ZUK_ART

# --- the Inferno machinery -------------------------------------------------------
INFERNO_WAVES = ["jal-nib", "jal-mejrah", "jal-ak", "jal-imkot", "jal-xil",
                 "jal-zek", "jaltok-jad", "tzkal-zuk"]


def _inferno_start_wave(p):
    mon = INFERNO_WAVES[p.inferno_wave - 1]
    say(f"— Inferno wave {p.inferno_wave} of {len(INFERNO_WAVES)} —",
        "bred", "bold")
    _start_combat(p, mon)


def _inferno_challenge(p):
    if getattr(p, "inferno_wave", 0):
        say(f"You're mid-run — wave {p.inferno_wave}/{len(INFERNO_WAVES)}. "
            "Type 'next' to continue.", "byellow")
        return
    banner("THE INFERNO", color="bred", line_color="red")
    say("TzHaar-Ket-Keh: \"The Fight Caves was the door, JalYt. This is "
        "the furnace. Eight waves. ZUK waits at the bottom.\"",
        "orange", "bold")
    p.inferno_wave = 1
    _inferno_start_wave(p)


def _inferno_on_kill(p, target):
    """Advance the Inferno after each wave kill; forge the champion."""
    wave = getattr(p, "inferno_wave", 0)
    if not wave or not ROOMS[p.location].get("inferno") \
            or target != INFERNO_WAVES[wave - 1]:
        return
    if wave < len(INFERNO_WAVES):
        p.inferno_wave += 1
        nxt = INFERNO_WAVES[p.inferno_wave - 1]
        say(f"Wave {wave} survived! Breathe, eat, rethink — then 'next' "
            f"(wave {p.inferno_wave}/{len(INFERNO_WAVES)}: {nxt}).",
            "byellow", "bold")
    else:
        p.inferno_wave = 0
        show_art(ART_QUEST, "gold", center=True)
        banner("THE INFERNO — EXTINGUISHED", color="bred", line_color="red")
        p.add("infernal cape")
        _log_loot(p, "infernal cape", 1, "tzkal-zuk")
        say("TzHaar-Ket-Keh stares into the cooling dark: \"...Zuk is "
            "beaten. Take the cape, JalYt. It is quenched in his fire.\"",
            "orange", "bold")
        say("You receive the INFERNAL CAPE! ('equip infernal cape')",
            "bgreen", "bold")


# --- the region --------------------------------------------------------------------
ROOMS.update({
    "tai_bwo_wannai": dict(name="Tai Bwo Wannai",
        desc="A machete-hacked clearing where the Wannai tribe drums "
             "against the jungle dark. The spears here weep green at the "
             "tip — mind the TRIBESMEN. Shilo's gem road runs south.",
        exits={"north": "brimhaven", "south": "shilo_village"},
        monsters=["tribesman"], shop="tai_bwo", hostile=True,
        members=True),
    "shilo_village": dict(name="Shilo Village",
        desc="A stockaded mining town on the Shilo river. The famous GEM "
             "MINE glitters even in torchlight ('mine gem rock'), and "
             "fly-fishers work the rapids.",
        exits={"north": "tai_bwo_wannai"},
        bank=True, rocks=["gem rock"], fish_tools=["fly", "rod"],
        members=True),
    "brimhaven_dungeon": dict(name="Brimhaven Dungeon",
        desc="Saniboch's damp stairwell opens into a cavern of red "
             "scales and old gold. RED DRAGONS nest here, and an iron "
             "door glows at the deep end ('deeper').",
        exits={"out": "brimhaven", "deeper": "dragon_forge"},
        monsters=["red dragon", "moss giant"], hostile=True, members=True,
        fee=(875, "Saniboch grins: 'The dungeon eats adventurers, "
                  "friend. 875 coins to feed it you.'")),
    "dragon_forge": dict(name="The Dragon Forge",
        desc="A vault of ancient dwarven fire where METAL DRAGONS pace "
             "on iron claws — bronze, iron, steel. Bring an anti-dragon "
             "shield or bring a will.",
        exits={"back": "brimhaven_dungeon"},
        monsters=["bronze dragon", "iron dragon", "steel dragon"],
        hostile=True, members=True),
    "mor_ul_rek": dict(name="Mor Ul Rek",
        desc="The obsidian city of the TzHaar, lit by lava-light. "
             "TzHaar-Hur traders take TOKKUL for obsidian ('redeem'), "
             "and a sealed crack in the floor breathes white heat "
             "('inferno').",
        exits={"out": "karamja_volcano", "inferno": "the_inferno"},
        members=True),
    "the_inferno": dict(name="The Inferno",
        desc="The bottom of the world. Everything here is fire that "
             "learned to want things. ('challenge' — eight waves, then "
             "ZUK)",
        exits={"out": "mor_ul_rek"},
        inferno=True, members=True,
        gear_lock=(["fire cape|infernal cape"],
                   "TzHaar-Ket-Keh bars the crack: 'The furnace is for "
                   "PROVEN JalYt. Wear your fire cape.'")),
})
SHOPS["tai_bwo"] = {"antipoison": 120, "machete": 40, "banana": 3}
add_item("machete", 40, members=True,
         equip={"slot": "weapon", "aslash": 7, "str": 6})
ROOMS["brimhaven"]["exits"]["south"] = "tai_bwo_wannai"
ROOMS["brimhaven"]["exits"]["dungeon"] = "brimhaven_dungeon"
ROOMS["brimhaven"]["desc"] += (" A jungle track vanishes south toward "
                               "Tai Bwo Wannai, and Saniboch loiters by "
                               "a dungeon mouth ('dungeon').")
ROOMS["karamja_volcano"]["exits"]["city"] = "mor_ul_rek"
ROOMS["karamja_volcano"]["desc"] += (" Deeper in the rock, lava-light "
                                     "marks the TzHaar city of Mor Ul Rek "
                                     "('city').")
ROCKS["gem rock"] = ("uncut sapphire", 40, 65)
for _rm in ("tai_bwo_wannai", "shilo_village", "brimhaven_dungeon",
            "dragon_forge", "mor_ul_rek", "the_inferno"):
    REGIONS[_rm] = "Karamja"
TRAVEL_HUBS["shilo"] = "shilo_village"
TRAVEL_NAMES.append("Shilo")


# ===========================================================================
#  FARMING, SECOND PASS: 'farm <seed>', trees, gardeners and Wyson
# ===========================================================================

# Seeds nobody sells. A tree's last number is the XP for the whole tree, where
# a crop's is per item picked. Levels and XP are Old School's.
_NEW_SEEDS = {
    "irit seed": (("herb", 44, 65, "grimy irit", 3, 5, 48.5), 60),
    "kwuarm seed": (("herb", 56, 65, "grimy kwuarm", 3, 5, 78), 200),
    "cadantine seed": (("herb", 67, 70, "grimy cadantine", 3, 5, 120), 300),
    "harralander seed": (("herb", 26, 60, "grimy harralander", 3, 5, 24), 20),
    "toadflax seed": (("herb", 38, 65, "grimy toadflax", 3, 5, 38.5), 60),
    "avantoe seed": (("herb", 50, 65, "grimy avantoe", 3, 5, 61.5), 90),
    "snapdragon seed": (("herb", 62, 70, "grimy snapdragon", 3, 5, 98.5), 500),
    "lantadyme seed": (("herb", 73, 70, "grimy lantadyme", 3, 5, 151.5), 300),
    "dwarf weed seed": (("herb", 79, 75, "grimy dwarf weed", 3, 5, 192), 300),
    "torstol seed": (("herb", 85, 75, "grimy torstol", 3, 5, 224.5), 800),
    "acorn": (("tree", 15, 240, "oak logs", 10, 20, 467.3), 50),
    "willow seed": (("tree", 30, 360, "willow logs", 10, 20, 1456.5), 200),
    "maple seed": (("tree", 45, 480, "maple logs", 10, 20, 3403.4), 1000),
    "yew seed": (("tree", 60, 600, "yew logs", 10, 20, 7069.9), 8000),
    "magic seed": (("tree", 75, 720, "magic logs", 10, 20, 13768.3), 25000),
}
for _s, (_row, _v) in _NEW_SEEDS.items():
    SEEDS[_s] = _row
    add_item(_s, _v, members=True, no_ge=True)
_SEED_ALIAS = {"oak": "acorn", "oak seed": "acorn", "oak tree": "acorn"}
WATER_XP = 0.5              # of the crop's XP per item, for each watering

for _rm in ("lumbridge_farm", "varrock_square", "falador_park", "taverley",
            "tree_gnome_stronghold"):
    ROOMS[_rm].setdefault("patches", [])
    ROOMS[_rm]["patches"] = ROOMS[_rm]["patches"] + ["tree"]
    ROOMS[_rm]["desc"] += " There is room to grow a tree here."

_NEST_LOOT += [("acorn", 10), ("willow seed", 6), ("maple seed", 3),
               ("harralander seed", 5), ("toadflax seed", 3), ("avantoe seed", 2),
               ("snapdragon seed", 1), ("lantadyme seed", 1),
               ("dwarf weed seed", 1), ("torstol seed", 0.5),
               ("irit seed", 3), ("kwuarm seed", 2), ("cadantine seed", 1),
               ("yew seed", 1), ("magic seed", 0.5)]
for _mob, _seed, _ch in (("chaos druid", "irit seed", 0.05),
                         ("aberrant spectre", "irit seed", 0.08),
                         ("aberrant spectre", "kwuarm seed", 0.06),
                         ("aberrant spectre", "cadantine seed", 0.04)):
    MONSTERS[_mob]["drops"].append((_seed, 1, 1, _ch))


def _crop_name(seed):
    return "oak" if seed == "acorn" else seed.replace(" seed", "")


def _plant_xp(seed):
    xp = SEEDS[seed][6]
    return xp / 100 if SEEDS[seed][0] == "tree" else max(4, xp // 2)


def _crop_xp(seed, qty):
    return SEEDS[seed][6] * (1 if SEEDS[seed][0] == "tree" else qty)


def _best_seed(p, ptype, store):
    """The highest-level seed of this kind in a store that the player can plant."""
    own = [s for s in SEEDS if store.get(s, 0) > 0 and SEEDS[s][0] == ptype
           and p.lvl("farming") >= SEEDS[s][1]]
    return max(own, key=lambda s: SEEDS[s][1], default=None)


def _patch_seed(p, ptype):
    """What 'farm <patch>' would sow: the crop in it again, or the best held."""
    crop = getattr(p, "farm", {}).get(f"{p.location}:{ptype}")
    if crop and p.has(crop["seed"]):
        return crop["seed"]
    return _best_seed(p, ptype, p.inventory)


def _find_seed(p, want, patches):
    want = _SEED_ALIAS.get(want, want)
    if want in SEEDS:
        return want
    hits = [s for s in SEEDS if want in s]
    return min(hits, key=lambda s: (SEEDS[s][0] not in patches, not p.has(s),
                                    not s.startswith(want)), default=None)


_farm_list = cmd_farm


def cmd_farm(p, arg):                               # noqa: F811 (wraps prior)
    """One command for a patch: sow it, water it while it grows, and once it is
    ready pick it and sow again."""
    want = " ".join(arg.lower().split())
    if not want:
        _farm_list(p, "")
        if getattr(p, "members", False):
            _gardener_report(p)
        return
    if not _farm_gate(p):
        return
    patches = _room_view(p).get("patches", [])
    if not patches:
        say("There's no farming patch here. ('farm' lists them.)", "grey")
        return
    if want in ("allotment", "herb", "tree"):
        ptype, seed = want, _patch_seed(p, want)
    else:
        seed = _find_seed(p, want, patches)
        if not seed:
            say(f"No such seed: {want}.")
            return
        ptype = SEEDS[seed][0]
    if ptype not in patches:
        say(f"There's no {ptype} patch here. This place has: "
            + ", ".join(patches) + ".", "byellow")
        return
    if seed and p.lvl("farming") < SEEDS[seed][1]:
        say(f"You need farming level {SEEDS[seed][1]} to plant {seed}.", "byellow")
        return
    pid = f"{p.location}:{ptype}"
    crop = p.farm.get(pid)
    if crop and not _patch_state(p, crop)[0]:
        crop["at"] -= 1                 # this action counts twice for it
        left = max(0, _patch_state(p, crop)[1] - 1)
        _STEP_NOTE[0] = f"watered {_crop_name(crop['seed'])}, {left} to go"
        say(f"You water the {_crop_name(crop['seed'])}. (~{left} actions to go)",
            "green")
        if ptype != "tree":
            p.gain_xp("farming", SEEDS[crop["seed"]][6] * WATER_XP)
        return False
    if crop:
        _pick_crop(p, ptype, crop)
    if not seed or not p.has(seed):
        if crop:
            say("You have no more seeds for it.", "grey")
            return True
        say(f"You have no {seed or ptype + ' seeds you can plant'}. Seeds come from "
            "the shop in Falador Park, the Draynor stall, bird's nests, monsters "
            "and Wyson.", "byellow")
        return
    p.take(seed)
    p.farm[pid] = {"seed": seed, "at": getattr(p, "actions", 0)}
    say(f"You plant the {seed}. (~{SEEDS[seed][2]} actions; 'farm {ptype}' again "
        "waters it)", "green")
    p.gain_xp("farming", _plant_xp(seed))
    return True


def _pick_crop(p, ptype, crop):
    _t, _l, _g, product, lo, hi, _x = SEEDS[crop["seed"]]
    qty = random.randint(lo, hi)
    p.add(product, qty)
    del p.farm[f"{p.location}:{ptype}"]
    p.crops = getattr(p, "crops", 0) + (1 if ptype == "tree" else qty)
    say(f"The {_crop_name(crop['seed'])} tree is fully grown. You take {qty} "
        f"{product}." if ptype == "tree" else
        f"You harvest {qty}x {product} from the {ptype} patch!", "bgreen")
    p.gain_xp("farming", _crop_xp(crop["seed"], qty))


HANDLERS["farm"] = HANDLERS["patches"] = cmd_farm
BATCHABLE.add("farm")

# ===========================================================================
#  BANK WORKERS
# ===========================================================================
# People you hire once, who then work from your bank. Each entry in BANK_WORK
# is called once per player action. Gardeners are the first kind.

# place: (name, farming level, fee). They keep beds of their own next to yours,
# one for each crop patch in the place, and leave trees to you.
GARDENERS = {
    "lumbridge_farm": ("Fayeth", 5, 500),
    "falador_park": ("Elstan", 20, 5000),
    "catherby": ("Dantaera", 35, 25000),
    "ardougne": ("Kragen", 50, 75000),
    "canifis": ("Lyra", 65, 200000),
    "your_house": ("Alain", 80, 500000),
}


def _gardener_beds(room):
    kinds = ["allotment", "herb"] if room == "your_house" else ROOMS[room]["patches"]
    return [t for t in kinds if t != "tree"]


def _garden_work(p):
    now = getattr(p, "actions", 0)
    for beds in (getattr(p, "gardeners", None) or {}).values():
        for ptype, crop in beds.items():
            if crop and now - crop["at"] >= SEEDS[crop["seed"]][2]:
                _t, _l, _g, product, lo, hi, _x = SEEDS[crop["seed"]]
                qty = random.randint(lo, hi)
                p.bank[product] = p.bank.get(product, 0) + qty
                p.garden_haul = getattr(p, "garden_haul", None) or {}
                p.garden_haul[product] = p.garden_haul.get(product, 0) + qty
                crop = beds[ptype] = None
            if not crop:
                seed = _best_seed(p, ptype, p.bank)
                if seed:
                    p.bank[seed] -= 1
                    if not p.bank[seed]:
                        del p.bank[seed]
                    beds[ptype] = {"seed": seed, "at": now}


BANK_WORK = [_garden_work]


def _bank_work(p):
    for job in BANK_WORK:
        job(p)


def _gardener_haul(p):
    """Say what came in since the last look."""
    haul = getattr(p, "garden_haul", None)
    if haul:
        say("  Your gardeners put in your bank: "
            + ", ".join(f"{q:,} {i}" for i, q in haul.items()) + ".", "bgreen")
        p.garden_haul = {}


def _gardener_report(p):
    mine = getattr(p, "gardeners", None) or {}
    if not mine:
        say("  Gardeners plant the seeds in your bank and bring the harvest there. "
            "'gardeners' lists who you can hire.", "grey")
        return
    for room, beds in mine.items():
        work = []
        for t, crop in beds.items():
            left = crop and max(0, SEEDS[crop["seed"]][2]
                                - getattr(p, "actions", 0) + crop["at"])
            work.append(f"{_crop_name(crop['seed'])} (~{left})" if crop
                        else f"no {t} seeds")
        print("  " + paint(f"{GARDENERS[room][0]:9}", "bcyan") + paint(
            f"{ROOMS[room]['name']}: " + ", ".join(work), "grey"))
    seeds = sum(q for i, q in p.bank.items() if i in SEEDS and SEEDS[i][0] != "tree")
    say(f"  {seeds:,} seeds left in the bank for them ('deposit seeds' adds yours). "
        "They only plant what you could.", "grey")
    _gardener_haul(p)


def cmd_gardeners(p, _a):
    if not _farm_gate(p):
        return
    banner("Gardeners", color="green", line_color="green")
    mine = getattr(p, "gardeners", None) or {}
    for room, (name, lvl, fee) in GARDENERS.items():
        if room not in mine:
            print("  " + paint(f"{name:9}", "bwhite" if p.lvl("farming") >= lvl
                               else "grey") + paint(
                f"{ROOMS[room]['name']}: farming {lvl}, {fee:,} coins"
                + (" (needs the garden)" if room == "your_house" else ""), "grey"))
    say("  Go there and 'hire gardener'. You pay once.", "grey")
    if mine:
        _gardener_report(p)


def cmd_hire(p, arg):
    if not _farm_gate(p):
        return
    who = GARDENERS.get(p.location)
    if not who or not _room_view(p).get("patches"):
        say("There's no gardener here to hire. 'gardeners' lists them.", "grey")
        return
    name, lvl, fee = who
    p.gardeners = getattr(p, "gardeners", None) or {}
    if p.location in p.gardeners:
        say(f"{name} already works for you.", "grey")
        return
    if not arg.strip():
        say(f"{name}: \"{fee:,} coins, once, and farming {lvl} so you know good "
            "work when you see it. Bank your seeds and I'll plant them in my own "
            f"beds and bank the harvest.\" ('hire gardener')", "bgreen")
        return
    if p.lvl("farming") < lvl:
        say(f"{name} works for farmers of level {lvl} and up.", "byellow")
        return
    if not p.has("coins", fee):
        say(f"{name} asks {fee:,} coins. You have {p.coins:,}.", "byellow")
        return
    p.take("coins", fee)
    p.gardeners[p.location] = {t: None for t in _gardener_beds(p.location)}
    say(f"{name} shakes your hand. Seeds in your bank will now be planted here, "
        "and the harvest goes to your bank.", "bgreen", "bold")
    return True


HANDLERS["hire"] = cmd_hire
HANDLERS["gardeners"] = HANDLERS["gardener"] = cmd_gardeners

# ===========================================================================
#  WYSON: mole parts for seed nests
# ===========================================================================
MOLE_PARTS = ("mole claw", "mole skin")
# seed: (weight, how many)
WYSON_NEST = {
    "sweetcorn seed": (100, 3), "watermelon seed": (120, 3), "acorn": (80, 1),
    "tarromin seed": (60, 2), "ranarr seed": (60, 1), "willow seed": (50, 1),
    "harralander seed": (55, 1), "toadflax seed": (50, 1), "avantoe seed": (40, 1),
    "snapdragon seed": (30, 1), "lantadyme seed": (24, 1),
    "dwarf weed seed": (20, 1), "torstol seed": (15, 1),
    "irit seed": (45, 1), "kwuarm seed": (35, 1), "maple seed": (30, 1),
    "cadantine seed": (25, 1), "yew seed": (14, 1), "magic seed": (6, 1),
}


def talk_wyson(p):
    n = sum(p.count(i) for i in MOLE_PARTS)
    say("Wyson: \"That mole ruined my lawn. Bring me its claws and skins and "
        "I'll give you a nest of seeds for each.\"", "bgreen")
    say(f"  You carry {n:,}. 'wyson all' trades them.", "grey")


def cmd_wyson(p, arg):
    if p.location != "falador_park":
        say("Wyson works in Falador Park.", "grey")
        return
    want, n = _split_count(arg)
    have = sum(p.count(i) for i in MOLE_PARTS)
    if want and not any(want in i for i in MOLE_PARTS):
        say("Wyson only wants mole claws and mole skins.", "grey")
        return
    parts = [i for i in MOLE_PARTS if not want or want in i]
    n = have if n is None else n
    got, used = {}, 0
    for i in parts:
        q = min(p.count(i), n - used)
        if q > 0:
            p.take(i, q)
            used += q
    if not used:
        say("You have no mole parts. The Giant Mole is under the hill ('dig').",
            "byellow")
        return
    for s in random.choices(list(WYSON_NEST), [w for w, _q in WYSON_NEST.values()],
                            k=used):
        got[s] = got.get(s, 0) + WYSON_NEST[s][1]
    for s, q in got.items():
        p.add(s, q)
    p.add("bird's nest", used)
    say(f"Wyson takes {used:,} mole part{'s' if used != 1 else ''}. In the nests: "
        + ", ".join(f"{q:,} {s}" for s, q in sorted(
            got.items(), key=lambda x: -SEEDS[x[0]][1]))
        + f". You keep the empty nest{'s' if used != 1 else ''}.", "bgreen")
    return True


HANDLERS["wyson"] = cmd_wyson
QUEST_TALK["wyson"] = talk_wyson
NPC_NAMES["wyson"] = "Wyson the gardener"
ROOMS["falador_park"]["npc"] = "wyson"
ROOMS["falador_park"]["desc"] += " Wyson, the head gardener, glares at the molehill."


def _farm_actions(p):
    """Page buttons for the patches, the gardener and Wyson."""
    out = []
    for ptype in _room_view(p).get("patches", []):
        crop = getattr(p, "farm", {}).get(f"{p.location}:{ptype}")
        seed = _patch_seed(p, ptype)
        what = f"farm {_crop_name(seed)}" if seed else f"farm {ptype}"
        if crop:
            ready, left = _patch_state(p, crop)
            name = f"{_crop_name(crop['seed'])} " + ("ready" if ready else f"~{left}")
            acts = [("Pick" if ready else "Water", what), ("All", what + " all")]
        elif seed:
            name, acts = f"{ptype} patch", [(f"Plant {_crop_name(seed)}", what),
                                            ("All", what + " all")]
        else:
            name, acts = f"{ptype} patch", [("No seeds", "farm")]
        out.append((name, acts))
    if p.location in GARDENERS and getattr(p, "members", False):
        name, lvl, fee = GARDENERS[p.location]
        hired = p.location in (getattr(p, "gardeners", None) or {})
        can = p.lvl("farming") >= lvl and p.has("coins", fee)
        out.append((name, [("Report", "gardeners") if hired else
                           (f"Hire ({fee:,})", "hire gardener") if can else
                           ("Hire?", "hire")]))
    if p.location == "falador_park" and any(p.has(i) for i in MOLE_PARTS):
        out.append((f"mole parts {sum(p.count(i) for i in MOLE_PARTS)}",
                    [("Trade", "wyson all")]))
    if _room_view(p).get("bank") and getattr(p, "gardeners", None) \
            and any(p.has(s) for s in SEEDS):
        out.append(("seeds", [("Bank them", "deposit seeds")]))
    return [{"name": n, "kind": "gather",
             "actions": [{"label": l, "cmd": c} for l, c in acts]} for n, acts in out]
# ===========================================================================
#  MORYTANIA COMPLETION  (Phasmatys, Fenkenstrain, Mos Le'Harmless, SLEPE)
# ===========================================================================
# East of Canifis the dead do business: Port Phasmatys banks in silence
# and grinds bones at the Ectofuntus, Dr Fenkenstrain stitches in his
# castle, pirates drink off Mos Le'Harmless while CAVE HORRORS wear the
# dark below — and in plague-hushed Slepe, THE NIGHTMARE feeds on sleep.

# --- items -------------------------------------------------------------------
add_item("black mask", 800000, members=True, equip={
    "astab": 1, "aslash": 1, "acrush": 1, "dstab": 6, "dslash": 6,
    "dcrush": 6, "drange": 5, "slot": "head", "req": {"defence": 10}})
EFFECT_NOTES["black mask"] = ("+15% accuracy and damage against your "
                              "slayer task (the slayer helmet's dark "
                              "heart)")
add_item("bottle of rum", 30, heal=5, members=True)
add_item("ring of charos", 1200, members=True,
         equip={"slot": "ring", "dmagic": 2})
EFFECT_NOTES["ring of charos"] = ("Fenkenstrain's payment — a charming "
                                  "little thing")
add_item("nightmare staff", 350000, members=True, equip={
    "amagic": 16, "dmagic": 5, "mdmg": 15, "acrush": 25, "str": 30,
    "slot": "weapon", "req": {"magic": 65, "hitpoints": 50}})
EFFECT_NOTES["nightmare staff"] = ("dreams given heft: +15% magic damage "
                                   "raises your spell cap")
SHOPS["pirate"] = {"bottle of rum": 30, "harpoon": 5, "bread": 10}

# --- ectofuntus ----------------------------------------------------------------
def cmd_worship(p, arg):
    if not ROOMS[p.location].get("ectofuntus"):
        say("There's no Ectofuntus here — the ghosts grind bones at Port "
            "Phasmatys.", "grey")
        return
    bone = arg.strip().lower()
    if not bone:
        bone = next((b for b in ("dragon bones", "dagannoth bones",
                                 "big bones", "bones") if p.has(b)), "")
    if not bone or bone not in ITEMS or "bury" not in ITEMS.get(bone, {}):
        say("Bring bones to grind — the Ectofuntus takes any of them.")
        return None
    if not p.has(bone):
        say(f"You have no {bone}.")
        return None
    p.take(bone)
    skill, xp = ITEMS[bone]["bury"]
    xp = int(xp * 2.5)                  # slime + bonemeal beats a hole
    say(f"You grind the {bone}, add ectoplasm, and pour the mix into the "
        "Ectofuntus. Green fire answers.")
    p.gain_xp(skill, xp)
    return True


HANDLERS["worship"] = cmd_worship

# --- creatures ------------------------------------------------------------------
_add_mob("experiment",
    {"abonus": 0, "atktype": ["crush"], "att": 10, "cb": 25, "dstab": 5,
     "dslash": 5, "dcrush": 5, "dmagic": 5, "drange": 5, "def": 10,
     "hp": 100, "maxhit": 3, "str": 20, "weak": "crush"},
    [("big bones", 1, 1, 1.0), ("coins", 1, 20, 0.3)],
    members=True, rank="easy")
_add_mob("the experiment",
    {"abonus": 15, "atktype": ["crush"], "att": 45, "cb": 51, "dstab": 25,
     "dslash": 25, "dcrush": 20, "dmagic": 15, "drange": 25, "def": 40,
     "hp": 80, "maxhit": 6, "str": 50, "weak": "crush"},
    [("big bones", 1, 1, 1.0)], members=True, rank="hard")
_add_mob("pirate",
    {"abonus": 12, "atktype": ["slash"], "att": 50, "cb": 57, "dstab": 25,
     "dslash": 25, "dcrush": 25, "dmagic": 10, "drange": 25, "def": 45,
     "hp": 60, "maxhit": 7, "str": 52, "weak": "stab"},
    [("bones", 1, 1, 1.0), ("coins", 20, 200, 0.9),
     ("bottle of rum", 1, 1, 0.3)], members=True, rank="hard")
_add_mob("cave horror",
    {"abonus": 25, "atktype": ["crush"], "att": 70, "cb": 80, "dstab": 40,
     "dslash": 40, "dcrush": 35, "dmagic": 30, "drange": 40, "def": 60,
     "hp": 55, "maxhit": 8, "str": 75, "weak": "crush"},
    [("big bones", 1, 1, 1.0), ("coins", 40, 250, 0.7),
     ("black mask", 1, 1, 0.01), ("grimy ranarr", 1, 1, 0.08),
     ("grimy harralander", 1, 2, 0.2)], members=True, rank="elite")
MONSTERS["cave horror"]["slayer_req"] = 58
DURADEL_TARGETS.append("cave horror")

# --- THE NIGHTMARE ----------------------------------------------------------------
NIGHTMARE_ART = r"""
        .-.      _______      .-.
       (   `-._.'       `._.-'   )
        )    ___    _    ___    (
       (    ( o )  (_)  ( o )    )
        )    `-'  _____  `-'    (
       (         (     )        )
        `-.___.-' `---' `-.___.-'
             )_____________(
"""


def _nightmare_intro(name):
    return [_tint(NIGHTMARE_ART, "grey", "dim"),
            _tint(NIGHTMARE_ART, "purple", "bold"),
            _tint(NIGHTMARE_ART, "bmagenta", "bold")]


def _nightmare_death(name):
    return [_tint(NIGHTMARE_ART, "bmagenta"),
            _tint(NIGHTMARE_ART, "grey", "dim")]


def _nightmare_spores(p, m, dmg):
    if random.random() < 0.35 and not p.frozen:
        p.frozen = True
        print("  " + paint("Numbing spores burst around you — your next "
                           "attack will falter! (sleep)", "bmagenta"))


NIGHTMARE_ATTACKS = [
    {"label": "a husk-handed swipe", "verb": "lashes out with",
     "color": ("purple", "bold"),
     "builder": lambda: [_tint(NIGHTMARE_ART, "purple", "bold")],
     "mult": 1.2, "w": 3, "atype": "crush"},
    {"label": "a surge of drowning shadow", "verb": "wills forth",
     "color": ("bmagenta", "bold"),
     "builder": lambda: [_tint(NIGHTMARE_ART, "bmagenta", "bold")],
     "mult": 1.1, "w": 3, "atype": "magic"},
    {"label": "a cloud of grave-spores", "verb": "exhales",
     "color": ("green",),
     "builder": lambda: [_tint(NIGHTMARE_ART, "green")],
     "mult": 0.8, "w": 2, "atype": "magic", "effect": _nightmare_spores},
]


def _nightmare_take_turn(p, m):
    for thr, flag in ((200, "night_p2"), (100, "night_p3")):
        if m["cur"] <= thr and not m.get(flag):
            m[flag] = True
            m["cur"] = min(m["hp"], m["cur"] + 40)
            say("Sleepwalkers shamble from the dark and the Nightmare "
                "DRINKS their dreams — her wounds knit closed! (+40)",
                "bmagenta", "bold")
            return None
    return _boss_take_turn(p, m, NIGHTMARE_ATTACKS)


_add_mob("the nightmare",
    {"abonus": 45, "atktype": ["crush", "magic"], "att": 180, "cb": 814,
     "dstab": 70, "dslash": 70, "dcrush": 55, "dmagic": 70, "drange": 70,
     "def": 100, "hp": 300, "maxhit": 20, "str": 170, "weak": "crush"},
    [("big bones", 1, 1, 1.0), ("coins", 5000, 20000, 1.0),
     ("nightmare staff", 1, 1, 0.01), ("grimy ranarr", 2, 5, 0.4),
     ("uncut diamond", 1, 2, 0.25)], members=True)
MONSTERS["the nightmare"]["boss"] = True
MONSTERS["the nightmare"]["rank"] = "boss"
_BOSSES.add("the nightmare")
BOSS_TURN["the nightmare"] = _nightmare_take_turn
BOSS_INTRO["the nightmare"] = _nightmare_intro
BOSS_DEATH["the nightmare"] = _nightmare_death
MONSTER_ART["the nightmare"] = NIGHTMARE_ART

# --- the region --------------------------------------------------------------------
ROOMS.update({
    "port_phasmatys": dict(name="Port Phasmatys",
        desc="A harbour town of the polite dead: ghost bankers, ghost "
             "dockers, ghost queues. The ECTOFUNTUS burns green over the "
             "town ('worship' your bones for rich prayer xp), and a "
             "charter ship rocks at the quay ('sail').",
        exits={"west": "canifis", "sail": "mos_le_harmless",
               "south": "slepe"},
        bank=True, ectofuntus=True, members=True),
    "fenkenstrain_castle": dict(name="Fenkenstrain's Castle",
        desc="A lightning-rodded pile above a graveyard that won't stay "
             "filled. Dr Fenkenstrain needs a steady hand, and his "
             "escaped EXPERIMENTS lumber harmlessly about — tough as "
             "walls, slow as grief.",
        exits={"south": "canifis"},
        npc="fenkenstrain", monsters=["experiment"], members=True),
    "mos_le_harmless": dict(name="Mos Le'Harmless",
        desc="A pirate haven of rum, dice and regret. The tavern never "
             "shuts, and a cave mouth in the cliffs breathes cold air "
             "('caves').",
        exits={"sail": "port_phasmatys", "caves": "harmless_caves"},
        bank=True, shop="pirate", monsters=["pirate"], members=True),
    "harmless_caves": dict(name="Mos Le'Harmless Caves",
        desc="Wet black tunnels where the dark itself grows faces. CAVE "
             "HORRORS stalk between the stalagmites — slayers prize the "
             "masks they wear.",
        exits={"out": "mos_le_harmless"},
        monsters=["cave horror"], hostile=True, members=True),
    "slepe": dict(name="Slepe",
        desc="A town asleep on its feet: doors ajar, hearths cold, "
             "townsfolk curled where they fell. Something in the "
             "cathedral is EATING their dreams ('cathedral').",
        exits={"north": "port_phasmatys", "cathedral": "nightmare_arena"},
        members=True),
    "nightmare_arena": dict(name="The Sisterhood Sanctuary",
        desc="Beneath Slepe's cathedral, sleepers ring a pit of violet "
             "mist. THE NIGHTMARE hangs in the air above them, vast and "
             "wrong, drinking sleep.",
        exits={"out": "slepe"},
        monsters=["the nightmare"], members=True),
})
ROOMS["canifis"]["exits"]["east"] = "port_phasmatys"
ROOMS["canifis"]["exits"]["north"] = "fenkenstrain_castle"
ROOMS["canifis"]["desc"] += (" The road east runs for Port Phasmatys, and "
                             "Fenkenstrain's castle broods north.")
for _rm in ("port_phasmatys", "fenkenstrain_castle", "mos_le_harmless",
            "harmless_caves", "slepe", "nightmare_arena"):
    REGIONS[_rm] = "Morytania"
TRAVEL_HUBS["phasmatys"] = "port_phasmatys"
TRAVEL_NAMES.append("Phasmatys")

# --- Creature of Fenkenstrain (1 QP) ---------------------------------------------
ALL_QUESTS["fenkenstrain"] = "Creature of Fenkenstrain"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["fenkenstrain"] = 1
NPC_NAMES["fenkenstrain"] = "Dr Fenkenstrain"
QUEST_STARTS["fenkenstrain"] = "Dr Fenkenstrain, his castle north of Canifis"
QUEST_HINTS["fenkenstrain"] = {
    "parts": "bring the doctor 5 big bones, a needle and thread",
    "creature": "his creature broke loose — 'fight the experiment'!",
    "loose": "report the escape to Dr Fenkenstrain",
}


def talk_fenkenstrain(p):
    stage = _q(p, "fenkenstrain")
    if stage == "not_started":
        banner("Quest Start: Creature of Fenkenstrain", color="purple",
               line_color="bmagenta")
        say("Dr Fenkenstrain: \"Science requires MATERIALS. Bring me five "
            "big bones, a needle and thread, and together we shall give "
            "death a stern talking-to.\"")
        p.quests["fenkenstrain"] = "parts"
    elif stage == "parts":
        if p.count("big bones") >= 5 and p.has("needle") and p.has("thread"):
            p.take("big bones", 5)
            p.take("needle")
            p.take("thread")
            p.quests["fenkenstrain"] = "creature"
            say("The doctor stitches, hums, and throws the great switch. "
                "LIGHTNING — and the thing on the slab sits up, looks at "
                "you both... and goes BERSERK! \"Contain it! CONTAIN "
                "IT!\"", "bmagenta", "bold")
        else:
            say("Dr Fenkenstrain: \"Five big bones, a needle, thread! "
                "Graveyards are FULL of donors, none of them using their "
                "bones.\"")
    elif stage == "creature":
        say("Dr Fenkenstrain (from behind a cabinet): \"CONTAIN IT! "
            "'fight the experiment'!\"")
    elif stage == "loose":
        _complete_banner("Creature of Fenkenstrain")
        say("Dr Fenkenstrain mops his brow: \"Science thanks you. Take "
            "this ring — I shan't be needing charm where I'm hiding.\" "
            "4,000 crafting and prayer xp awarded!", "gold", "bold")
        p.add("ring of charos")
        p.gain_xp("crafting", 4000)
        p.gain_xp("prayer", 4000)
        p.quests["fenkenstrain"] = "complete"
    elif stage == "complete":
        say("Dr Fenkenstrain: \"The experiments outside? Harmless. "
            "Mostly. Splendid training, actually.\"")


QUEST_TALK["fenkenstrain"] = talk_fenkenstrain


# ===========================================================================
#  WILDERNESS WARLORDS  (the boss trio, Scorpia, Chaos Ele, Kolodion, CORP)
# ===========================================================================
# West of the deep Wilderness the wastes belong to monsters with names:
# Callisto the bear, Venenatis the weaver, Vet'ion the twice-buried,
# Scorpia in her pit, the Chaos Elemental over the mud — Kolodion's Mage
# Arena where only magic counts — and in a cave of old dark, the
# CORPOREAL BEAST, whose hide only spears pierce.

# --- items -----------------------------------------------------------------
add_item("tyrannical ring", 400000, members=True,
         equip={"slot": "ring", "acrush": 4, "dcrush": 8})
add_item("treasonous ring", 400000, members=True,
         equip={"slot": "ring", "astab": 4, "dstab": 8})
add_item("ring of the gods", 500000, members=True,
         equip={"slot": "ring", "prayer": 4, "dstab": 2, "dslash": 2,
                "dcrush": 2})
add_item("dragon pickaxe", 900000, members=True, tool="pickaxe", tier=7,
         equip={"slot": "weapon", "astab": 28, "acrush": 22, "str": 30,
                "req": {"attack": 60, "mining": 61}})
EFFECT_NOTES["dragon pickaxe"] = ("the miner's dream — its point counts "
                                  "as +3 mining levels while you dig")
add_item("odium shard", 60000, members=True)
add_item("malediction shard", 60000, members=True)
add_item("odium ward", 220000, members=True,
         equip={"slot": "shield", "arange": 12, "drange": 30, "dstab": 20,
                "dslash": 20, "dcrush": 20, "req": {"defence": 60}})
add_item("malediction ward", 220000, members=True,
         equip={"slot": "shield", "amagic": 12, "dmagic": 30, "dstab": 20,
                "dslash": 20, "dcrush": 20, "req": {"defence": 60}})
CRAFT_RECIPES.update({
    "odium ward": ("odium shard", 3, 75, 300),
    "malediction ward": ("malediction shard", 3, 75, 300),
})
add_item("spirit shield", 150000, members=True,
         equip={"slot": "shield", "dstab": 30, "dslash": 30, "dcrush": 30,
                "dmagic": 30, "drange": 30, "req": {"defence": 65}})
add_item("holy elixir", 100000, members=True)
add_item("blessed spirit shield", 600000, members=True,
         equip={"slot": "shield", "dstab": 45, "dslash": 45, "dcrush": 45,
                "dmagic": 45, "drange": 45, "prayer": 3,
                "req": {"defence": 70, "prayer": 60}})
add_item("god cape", 80000, members=True,
         equip={"slot": "cape", "amagic": 10, "dmagic": 10})
EFFECT_NOTES["god cape"] = ("imbued at the Mage Arena by the god you "
                            "chose — the mage's cape")
add_item("god staff", 60000, members=True,
         equip={"slot": "weapon", "amagic": 6, "dmagic": 2,
                "req": {"magic": 60}})


def cmd_bless(p, arg):
    """Spirit shield + holy elixir at an altar -> blessed spirit shield."""
    if not ROOMS[p.location].get("prayer_altar"):
        say("You need an altar to bless anything.")
        return
    if not (p.has("spirit shield") and p.has("holy elixir")):
        say("Blessing takes a spirit shield and a holy elixir — the "
            "Corporeal Beast guards both.")
        return
    if p.lvl("prayer") < 85:
        say("You need prayer level 85 to channel the blessing.")
        return
    p.take("spirit shield")
    p.take("holy elixir")
    p.add("blessed spirit shield")
    p.gain_xp("prayer", 1500)
    say("Light pools in the shield's heart — you raise a BLESSED SPIRIT "
        "SHIELD.", "gold", "bold")
    return True


HANDLERS["bless"] = cmd_bless

# --- the warlords ---------------------------------------------------------------
def _chaos_disrobe(p, m, dmg):
    slots = [s for s, it in p.equipment.items() if it and s != "weapon"]
    if slots and random.random() < 0.4:
        s = random.choice(slots)
        it = p.equipment[s]
        p.equipment[s] = None
        p.add(it)
        print("  " + paint(f"A tendril flicks your {it} into the mud! "
                           "(re-equip it)", "bmagenta"))


def _scorpia_sting(p, m, dmg):
    if dmg > 0 and not getattr(p, "poison", 0) and random.random() < 0.5:
        p.poison = 3
        print("  " + paint("Scorpia's sting pumps venom into you — "
                           "POISONED!", "green"))


def _venenatis_web(p, m, dmg):
    if dmg > 0 and random.random() < 0.3:
        p.run_energy = max(0, getattr(p, "run_energy", 100) - 20)
        print("  " + paint("Sticky silk tangles your legs. (-20 run "
                           "energy)", "grey"))


_WARLORDS = {
    "callisto": (
        {"abonus": 45, "atktype": ["crush"], "att": 180, "cb": 470,
         "dstab": 40, "dslash": 75, "dcrush": 75, "dmagic": 70,
         "drange": 75, "def": 95, "hp": 255, "maxhit": 25, "str": 190,
         "weak": "stab"},
        [("big bones", 1, 1, 1.0), ("coins", 3000, 15000, 1.0),
         ("tyrannical ring", 1, 1, 0.04), ("dragon pickaxe", 1, 1, 0.03),
         ("grimy ranarr", 2, 5, 0.4)],
        [{"label": "a mauling charge", "verb": "barrels in with",
          "color": ("bred", "bold"), "builder": _fx_charge,
          "mult": 1.2, "w": 3, "atype": "crush"},
         {"label": "a ground-shaking roar", "verb": "erupts with",
          "color": ("orange",), "builder": _fx_roar,
          "mult": 0.9, "w": 2, "atype": "crush"}]),
    "venenatis": (
        {"abonus": 40, "atktype": ["magic"], "att": 170, "cb": 464,
         "dstab": 70, "dslash": 70, "dcrush": 40, "dmagic": 70,
         "drange": 70, "def": 90, "hp": 255, "maxhit": 23, "str": 160,
         "weak": "crush"},
        [("big bones", 1, 1, 1.0), ("coins", 3000, 15000, 1.0),
         ("treasonous ring", 1, 1, 0.04), ("dragon pickaxe", 1, 1, 0.03),
         ("grimy ranarr", 2, 5, 0.4)],
        [{"label": "a bolt of woven lightning", "verb": "spits",
          "color": ("bmagenta", "bold"), "builder": _fx_bolt,
          "mult": 1.1, "w": 3, "atype": "magic"},
         {"label": "a cast of clinging web", "verb": "throws",
          "color": ("grey",), "builder": _fx_web,
          "mult": 0.8, "w": 2, "atype": "ranged",
          "effect": _venenatis_web}]),
    "vet'ion": (
        {"abonus": 45, "atktype": ["crush"], "att": 175, "cb": 454,
         "dstab": 70, "dslash": 70, "dcrush": 45, "dmagic": 65,
         "drange": 70, "def": 90, "hp": 220, "maxhit": 24, "str": 180,
         "weak": "crush"},
        [("big bones", 1, 1, 1.0), ("coins", 3000, 15000, 1.0),
         ("ring of the gods", 1, 1, 0.04), ("dragon pickaxe", 1, 1, 0.03),
         ("grimy ranarr", 2, 5, 0.4)],
        [{"label": "a sledge of grave-iron", "verb": "swings",
          "color": ("purple", "bold"), "builder": _fx_smash,
          "mult": 1.15, "w": 3, "atype": "crush"},
         {"label": "a crackle of earth-lightning", "verb": "calls down",
          "color": ("bmagenta",), "builder": _fx_bolt,
          "mult": 1.0, "w": 2, "atype": "magic"}]),
    "scorpia": (
        {"abonus": 35, "atktype": ["stab"], "att": 140, "cb": 225,
         "dstab": 60, "dslash": 60, "dcrush": 40, "dmagic": 55,
         "drange": 60, "def": 80, "hp": 200, "maxhit": 16, "str": 140,
         "weak": "crush"},
        [("big bones", 1, 1, 1.0), ("coins", 2000, 9000, 1.0),
         ("odium shard", 1, 1, 0.2), ("malediction shard", 1, 1, 0.2),
         ("antipoison", 1, 2, 0.4)],
        [{"label": "her barbed tail", "verb": "whips over with",
          "color": ("green", "bold"), "builder": _fx_tail,
          "mult": 1.1, "w": 3, "atype": "stab", "effect": _scorpia_sting},
         {"label": "a crushing pincer", "verb": "snaps",
          "color": ("byellow",), "builder": _fx_smash,
          "mult": 1.0, "w": 2, "atype": "crush"}]),
    "chaos elemental": (
        {"abonus": 40, "atktype": ["magic", "ranged", "crush"], "att": 160,
         "cb": 305, "dstab": 65, "dslash": 45, "dcrush": 65, "dmagic": 65,
         "drange": 65, "def": 90, "hp": 250, "maxhit": 21, "str": 150,
         "weak": "slash"},
        [("coins", 3000, 12000, 1.0), ("dragon pickaxe", 1, 1, 0.03),
         ("uncut ruby", 1, 3, 0.4), ("blood rune", 5, 20, 0.5)],
        [{"label": "a lash of raw chaos", "verb": "whips out",
          "color": ("bmagenta", "bold"), "builder": _fx_bolt,
          "mult": 1.1, "w": 3, "atype": "magic"},
         {"label": "a discombobulating tendril", "verb": "flicks",
          "color": ("purple",), "builder": _fx_lash,
          "mult": 0.7, "w": 2, "atype": "ranged",
          "effect": _chaos_disrobe}]),
    "kolodion": (
        {"abonus": 45, "atktype": ["magic"], "att": 150, "cb": 204,
         "dstab": 80, "dslash": 80, "dcrush": 80, "dmagic": 60,
         "drange": 80, "def": 85, "hp": 170, "maxhit": 18, "str": 140,
         "weak": "magic"},
        [("god cape", 1, 1, 1.0), ("god staff", 1, 1, 1.0),
         ("blood rune", 10, 30, 1.0), ("coins", 1000, 5000, 1.0)],
        [{"label": "a searing bolt of pure magic", "verb": "hurls",
          "color": ("bblue", "bold"), "builder": _fx_bolt_blue,
          "mult": 1.1, "w": 3, "atype": "magic"},
         {"label": "a shapeshifted maul-swing", "verb": "morphs into",
          "color": ("purple",), "builder": _fx_smash,
          "mult": 0.9, "w": 2, "atype": "crush"}]),
    "corporeal beast": (
        {"abonus": 50, "atktype": ["magic", "stab"], "att": 220, "cb": 785,
         "dstab": 65, "dslash": 90, "dcrush": 90, "dmagic": 80,
         "drange": 90, "def": 110, "hp": 320, "maxhit": 26, "str": 220,
         "weak": "stab"},
        [("big bones", 1, 1, 1.0), ("coins", 8000, 25000, 1.0),
         ("spirit shield", 1, 1, 0.06), ("holy elixir", 1, 1, 0.03),
         ("uncut diamond", 2, 4, 0.5)],
        [{"label": "a gore of black horn", "verb": "lowers into",
          "color": ("grey", "bold"), "builder": _fx_charge,
          "mult": 1.15, "w": 3, "atype": "stab"},
         {"label": "a scything blast of dark energy", "verb": "exhales",
          "color": ("bmagenta", "bold"), "builder": _fx_darkness,
          "mult": 1.05, "w": 3, "atype": "magic"}]),
}
for _w, (_st, _drops, _atk) in _WARLORDS.items():
    _add_mob(_w, _st, _drops, members=True)
    MONSTERS[_w]["boss"] = True
    MONSTERS[_w]["rank"] = "boss"
    _BOSSES.add(_w)
    BOSS_TURN[_w] = (lambda atk: (lambda p, m: _boss_take_turn(p, m, atk)))(_atk)
MONSTERS["vet'ion"]["transform"] = True
MONSTERS["vet'ion"]["transform_msg"] = ("VET'ION collapses — and claws "
                                        "straight back out of the mud, "
                                        "wreathed in purple flame. "
                                        "TWICE-BURIED, TWICE-RISEN!")
MONSTERS["kolodion"]["mage_only"] = True
MONSTERS["corporeal beast"]["corporeal"] = True

# --- the wastes -------------------------------------------------------------------
ROOMS.update({
    "wilderness_wastes": dict(name="Western Wastes",
        desc="A mud-flat of old battlefields under a bruised sky. Lairs "
             "pock the wastes: a bear-den ('bear'), a web-choked hollow "
             "('spider'), a burial rift ('skeleton'), a scorpion pit "
             "('scorpion'), churned ground where the air argues with "
             "itself ('chaos'), Kolodion's arena ('arena') and a cave "
             "mouth of utter dark ('beast').",
        exits={"east": "deep_wilderness", "bear": "callisto_den",
               "spider": "venenatis_lair", "skeleton": "vetion_rift",
               "scorpion": "scorpia_pit", "chaos": "chaos_ele_lair",
               "arena": "mage_arena", "beast": "corp_cave"},
        monsters=["dark warrior", "green dragon"], hostile=True,
        members=True),
    "callisto_den": dict(name="Callisto's Den",
        desc="Bones of every size carpet the clearing. CALLISTO rises on "
             "his hind legs — a bear the size of a barn, and angrier.",
        exits={"out": "wilderness_wastes"},
        monsters=["callisto"], members=True),
    "venenatis_lair": dict(name="Venenatis' Hollow",
        desc="Webs thick as ship-rope sag between dead trees. VENENATIS "
             "descends slowly, tasting the air with her forelegs.",
        exits={"out": "wilderness_wastes"},
        monsters=["venenatis"], members=True),
    "vetion_rift": dict(name="Vet'ion's Rift",
        desc="A grave that wouldn't stay shut. VET'ION stands in the "
             "broken earth, purple fire in his empty eyes.",
        exits={"out": "wilderness_wastes"},
        monsters=["vet'ion"], members=True),
    "scorpia_pit": dict(name="Scorpia's Pit",
        desc="A chalk-white pit that clicks and rustles. SCORPIA scuttles "
             "up from the dark, tail curling overhead.",
        exits={"out": "wilderness_wastes"},
        monsters=["scorpia"], members=True),
    "chaos_ele_lair": dict(name="The Churned Ground",
        desc="The mud here is wrong — it flows uphill. THE CHAOS "
             "ELEMENTAL drifts over it, a storm with opinions.",
        exits={"out": "wilderness_wastes"},
        monsters=["chaos elemental"], members=True),
    "mage_arena": dict(name="The Mage Arena",
        desc="A ring of scorched obsidian in the wastes. KOLODION grins: "
             "'Rules are rules — MAGIC ONLY. Beat me and choose your "
             "god.' (his prize: a god cape and staff)",
        exits={"out": "wilderness_wastes"},
        monsters=["kolodion"], members=True),
    "corp_cave": dict(name="Cave of the Corporeal Beast",
        desc="Dark that eats your torchlight. THE CORPOREAL BEAST fills "
             "the cavern wall to wall — bring a SPEAR, or bring regret.",
        exits={"out": "wilderness_wastes"},
        monsters=["corporeal beast"], members=True),
})
ROOMS["deep_wilderness"]["exits"]["wastes"] = "wilderness_wastes"
for _rm in ("wilderness_wastes", "callisto_den", "venenatis_lair",
            "vetion_rift", "scorpia_pit", "chaos_ele_lair", "mage_arena",
            "corp_cave"):
    REGIONS[_rm] = "Wilderness"


# ===========================================================================
#  ITEM GUIDE: where an item comes from, how it is made, what it is for
# ===========================================================================
# Shown by 'examine', by 'use <item>' and in the Look Up panel. Everything that
# has a table is read from it, so new shops, drops and recipes appear by
# themselves. What only exists in code (quests, one-off recipes) is listed here.

_GUIDE = {}


def _quest(key):
    return "quest: " + ALL_QUESTS.get(key, key)


# item: quests that ask for it / hand it out
_QUEST_NEEDS = {
    "cooks_assistant": ["egg", "bucket of milk", "pot of flour"],
    "sheep_shearer": ["ball of wool"],
    "dorics_quest": ["clay", "copper ore", "iron ore"],
    "vampyre_slayer": ["stake"], "restless_ghost": ["ghost's skull"],
    "rune_mysteries": ["air talisman"],
    "imp_catcher": ["red bead", "yellow bead", "black bead", "white bead"],
    "witch_potion": ["raw rat meat", "bucket of milk", "egg"],
    "ernest_chicken": ["oil can", "pressure gauge", "rubber tube"],
    "dragon_slayer": ["melzar's map piece", "lozar's map piece",
                      "wormbrain's map piece", "steel bar", "hammer",
                      "anti-dragon shield"],
    "knights_sword": ["redberry pie", "iron bar", "blurite ore", "knight's sword"],
    "prince_ali": ["ball of wool", "clay", "bronze bar", "blonde wig", "bronze key"],
    "black_knights": ["cabbage", "bronze med helm", "iron chainbody"],
    "waterfall_quest": ["glarial's amulet"],
    "merlins_crystal": ["bread", "excalibur"],
    "fremennik_trials": ["swordfish", "maple logs", "ball of wool", "lyre"],
    "fenkenstrain": ["big bones", "needle", "thread"],
    "desert_treasure": ["blood diamond", "ice diamond", "smoke diamond",
                        "shadow diamond"],
    "animal_magnetism": ["bones", "undead chicken", "iron bar", "bar magnet",
                         "mithril axe", "holy symbol", "blessed axe",
                         "undead twigs", "research notes", "leather"],
    "dragon_slayer_2": ["dragonkin relic"],
    "monkey_madness": ["monkey bones", "monkey greegree"],
    "throne_of_miscellania": ["maple logs", "raw tuna"],
}
_QUEST_GIVES = {
    "cooks_assistant": ["bucket", "pot"],
    "vampyre_slayer": ["stake"], "restless_ghost": ["ghost's skull"],
    "rune_mysteries": ["air talisman"],
    "ernest_chicken": ["oil can", "pressure gauge", "rubber tube"],
    "dragon_slayer": ["melzar's map piece", "lozar's map piece",
                      "wormbrain's map piece", "anti-dragon shield"],
    "knights_sword": ["knight's sword"], "prince_ali": ["blonde wig", "bronze key"],
    "waterfall_quest": ["glarial's amulet"], "merlins_crystal": ["excalibur"],
    "fremennik_trials": ["lyre"], "fenkenstrain": ["ring of charos"],
    "animal_magnetism": ["undead chicken", "bar magnet", "blessed axe",
                         "undead twigs", "research notes", "ava's attractor",
                         "ava's accumulator"],
    "desert_treasure": ["blood diamond", "ice diamond", "smoke diamond",
                        "shadow diamond"],
    "dragon_slayer_2": ["dragonkin relic", "dragon hunter lance"],
    "song_of_the_elves": ["crystal shard"],
    "monkey_madness": ["monkey greegree", "dragon scimitar"],
    "lunar_diplomacy": ["seal of passage", "astral rune", "waterskin"],
    "recipe_for_disaster": ["cooking gauntlets", "barrows gloves"],
    "theatre_of_blood": ["scythe of vitur"],
}
_TOOL_USES = {
    "tinderbox": "light logs", "hammer": "smithing and building",
    "needle": "crafting (keep thread with it)", "chisel": "cut gems",
    "shears": "shear sheep", "knife": "fletch bows from logs",
    "spade": "dig at the Barrows", "rock hammer": "finish off gargoyles",
}
# Gear or items a monster or a place asks for.
_OTHER_USES = {
    "thread": ["crafting: one for each piece you sew"],
    "bucket of water": ["carry it for the fight with Flambeed"],
    "waterskin": ["carry some to cross the desert"],
    "fire cape": ["worn to enter Mor Ul Rek"],
    "infernal cape": ["worn to enter Mor Ul Rek"],
    "monkey greegree": ["worn to walk among the monkeys of Marim"],
}


def _rooms_with(test, most=4):
    names = []
    for r in ROOMS.values():
        if test(r) and r["name"] not in names:
            names.append(r["name"])
    return ", ".join(names[:most]) + (" and more" if len(names) > most else "")


def _recipes():
    """Every recipe: (command, made, how many, {material: n}, 'skill n', where)"""
    anvil = "an anvil"
    for grimy, (leaf, lvl, _x) in HERBS.items():
        yield f"clean {grimy}", leaf, 1, {grimy: 1}, f"herblore {lvl}", ""
    for n, r in POTIONS.items():
        yield (f"brew {n}", n, r.get("makes", 1), _brew_needs(n),
               f"herblore {r['lvl']}", "")
    for raw, (done, _burnt, lvl) in RAW_TO_COOKED.items():
        yield f"cook {raw}", done, 1, {raw: 1}, f"cooking {lvl}", "a range or a fire"
    for bar, (ores, lvl, _x) in SMELT.items():
        yield f"smelt {bar}", bar, 1, ores, f"smithing {lvl}", "a furnace"
    for metal, base in SMITH_METAL_LVL.items():
        for kind, n in SMITH_BARS.items():
            if f"{metal} {kind}" in ITEMS:
                yield (f"smith {metal} {kind}", f"{metal} {kind}", 1,
                       {f"{metal} bar": n}, f"smithing {_smith_level(metal, kind)}", anvil)
    yield ("smith godsword", "godsword blade", 1, {"godsword shard": 3},
           "smithing 80", anvil)
    for god in ("bandos", "armadyl", "zamorak", "saradomin"):
        yield (f"smith {god} godsword", f"{god} godsword", 1,
               {"godsword blade": 1, f"{god} hilt": 1}, "", anvil)
    for hide, (made, fee) in TAN_HIDES.items():
        yield f"tan {hide}", made, 1, {hide: 1, "coins": fee}, "", "a tanner"
    yield "spin wool", "ball of wool", 1, {"wool": 1}, "", "a spinning wheel"
    yield "spin flax", "bow string", 1, {"flax": 1}, "", "a spinning wheel"
    yield "mill", "pot of flour", 1, {"grain": 1, "pot": 1}, "", "the windmill"
    yield "milk", "bucket of milk", 1, {"bucket": 1}, "", "Lumbridge Farm"
    for n, (mat, q, lvl, _x) in CRAFT_RECIPES.items():
        yield (f"craft {n}", n, 1, {mat: q}, f"crafting {lvl}",
               "a needle and thread")
    yield ("craft crystal harpoon", "crystal harpoon", 1, CRYSTAL_HARPOON, "crafting 76", "")
    yield ("craft trident of the swamp", "trident of the swamp", 1,
           {"magic fang": 1, "trident of the seas": 1}, "crafting 59", "")
    for n, (gem, lvl, _x) in JEWELLERY.items():
        yield (f"craft {n}", n, 1, {"gold bar": 1, **({gem: 1} if gem else {})},
               f"crafting {lvl}", "a furnace")
    for ring, (made, lvl, _x, runes) in ENCHANT.items():
        yield f"enchant {ring}", made, 1, {ring: 1, **runes}, f"magic {lvl}", ""
    for uncut, (gem, lvl, _x) in GEM_CUT.items():
        yield f"cut {gem}", gem, 1, {uncut: 1}, f"crafting {lvl}", "a chisel"
    for logs, bows in FLETCH_CUT.items():
        for bow, lvl, _x in bows:
            yield f"fletch {bow}", bow, 1, {logs: 1}, f"fletching {lvl}", "a knife"
    for bare, (bow, lvl, _x) in FLETCH_STRING.items():
        yield (f"string {bow}", bow, 1, {bare: 1, "bow string": 1},
               f"fletching {lvl}", "")
    for ammo, (lvl, _bar, n, _x) in FLETCH_AMMO.items():
        yield (f"fletch {ammo}", ammo, n, _ammo_mats(ammo), f"fletching {lvl}",
               "your fletching bench")
    for logs, (plank, fee) in _SAW.items():
        yield f"saw {logs}", plank, 1, {logs: 1, "coins": fee}, "", "the sawmill"
    for rune, (lvl, _x) in RUNECRAFT.items():
        yield ("craftrune", rune, 1, {"rune essence": 1}, f"runecrafting {lvl}",
               f"the {rune[:-5]} altar")
    for seed, (_patch, lvl, _px, crop, *_r) in SEEDS.items():
        yield (f"farm {_crop_name(seed)}", crop, 0, {seed: 1}, f"farming {lvl}",
               f"{'an' if _patch == 'allotment' else 'a'} {_patch} patch")
    yield ("bless spirit shield", "blessed spirit shield", 1,
           {"spirit shield": 1, "holy elixir": 1}, "prayer 85", "an altar")
    for kind, (lvl, arrow, n, old, coins) in AVA_DEVICES.items():
        mats = {arrow: n} if arrow else {}
        if kind == "assembler":
            mats["vorkath's head"] = 1
        mats[old or "coins"] = 1 if old else coins
        yield (f"ava {kind}", f"ava's {kind}", 1, mats, f"ranged {lvl}",
               "Ava in Draynor Manor")


def _odds(chance):
    return "always" if chance >= 1 else f"1 in {max(2, round(1 / chance)):,}" \
        if chance < 0.67 else "often"


def _build_guide():
    guide = {i: {"get": [], "make": [], "use": []} for i in ITEMS}

    def put(item, part, text):
        if item in guide and text not in guide[item][part]:
            guide[item][part].append(text)

    def mats(d):
        return " + ".join(f"{q:,} {i}" for i, q in d.items())

    smith = {}
    for cmd, made, n, needs, skill, where in _recipes():
        extra = ", ".join(x for x in (skill, where) if x)
        some = f" (makes {n})" if n > 1 else " (makes several)" if not n else ""
        put(made, "make", f"'{cmd}' from {mats(needs)}{some}"
            + (f"; {extra}" if extra else ""))
        for m in needs:
            if m == "coins":
                continue
            if cmd.startswith("smith ") and m.endswith(" bar"):
                smith.setdefault(m, []).append(f"{made.split(' ', 1)[1]} {needs[m]}")
                continue
            rest = mats({i: q for i, q in needs.items() if i != m})
            put(m, "use", f"{made}: '{cmd}'"
                + (f" with {rest}" if rest else "") + (f"; {extra}" if extra else ""))
    for bar, kinds in smith.items():
        put(bar, "use", f"'smith {bar[:-4]} <item>' at an anvil, bars needed: "
            + ", ".join(kinds))

    # --- where it comes from ---
    for key, stock in SHOPS.items():
        where = _rooms_with(lambda r: r.get("shop") == key)
        for i, cost in stock.items():
            if where:
                put(i, "get", f"shop: {where}, {cost:,} coins")
    homes = {}
    for r in ROOMS.values():
        for m in r.get("monsters") or []:
            homes.setdefault(m, r["name"])
    drops = {}
    for m, d in MONSTERS.items():
        for i, _lo, _hi, chance in d.get("drops") or []:
            drops.setdefault(i, []).append((-chance, m))
    for i, by in drops.items():
        best = sorted(by)
        put(i, "get", "dropped by " + ", ".join(
            m + (f" ({homes[m]}, {_odds(-c)})" if m in homes else f" ({_odds(-c)})")
            for c, m in best[:4])
            + (f" and {len(best) - 4} more" if len(best) > 4 else ""))
    for t, (i, lvl, _x) in TREES.items():
        put(i, "get", f"'chop {t}', woodcutting {lvl}: "
            + _rooms_with(lambda r: t in (r.get("trees") or [])))
    for t, (i, lvl, _x) in ROCKS.items():
        put(i, "get", f"'mine {t}', mining {lvl}: "
            + _rooms_with(lambda r: t in (r.get("rocks") or [])))
    gem_rock = _rooms_with(lambda r: "gem rock" in (r.get("rocks") or []))
    for i in GEM_CUT:
        put(i, "get", "a rare find while mining any ore"
            + (f"; often from the gem rock: {gem_rock}" if gem_rock else ""))
    for tool, fish in FISH.items():
        for i, lvl, _x in fish:
            put(i, "get", f"'fish {i.replace('raw ', '')}', fishing {lvl}, {FISH_SPOTS[tool][1]}: "
                + _rooms_with(lambda r: tool in (r.get("fish_tools") or [])))
    for r in ROOMS.values():
        for i in r.get("pick") or []:
            put(i, "get", f"'pick {i}': {r['name']}")
        if r.get("key"):
            put(r["key"], "use", f"opens the way to {r['name']} (used up)")
    for stall, (lvl, _x, loot) in STALLS.items():
        for i, _w in loot:
            put(i, "get", f"'steal {stall}', thieving {lvl}: "
                + _rooms_with(lambda r: stall in (r.get("stalls") or [])))
    for prey, (trap, lvl, _t, _x, loot) in HUNT.items():
        put(trap, "use", f"'settrap {prey}', hunter {lvl}")
        for i in loot:
            put(i, "get", f"'settrap {prey}', hunter {lvl}")
    for i, _w in _NEST_LOOT:
        put(i, "get", "bird's nests, a rare find while chopping trees")
    for i in WYSON_NEST:
        put(i, "get", "Wyson in Falador Park, for mole claws and skins")
    for i in MOLE_PARTS:
        put(i, "use", "'wyson all' in Falador Park: a nest of seeds for each")
    for i, d in SEEDS.items():
        if d[0] != "tree":
            put(i, "use", "'deposit seeds' for your gardeners to plant")
    for i in BARROWS_GEAR:
        put(i, "get", "the Barrows chest ('loot' after all six brothers)")
    for i in DEFENDER_ORDER:
        put(i, "get", "cyclopes in the Warriors' Guild, one tier at a time"
            + (", 1 in 100" if i == "dragon defender" else ", 1 in 5"))
    for i in SLAYER_REWARDS:
        put(i, "get", f"'slayerbuy {i}' in Edgeville, {SLAYER_REWARDS[i][0]} points")
    for i, cost in TOKKUL_SHOP.items():
        put(i, "get", f"'redeem {i}' in Mor Ul Rek, {cost:,} tokkul")
        put("tokkul", "use", f"{i}: 'redeem {i}' in Mor Ul Rek, {cost:,}")
    for job, i in _KINGDOM_YIELD.items():
        put(i, "get", f"your kingdom of Miscellania ('kingdom focus {job}')")
    for s in SKILLS:
        put(f"{s} cape", "get", f"'skillcape {s}' in Draynor Village at level 99, "
            f"{SKILLCAPE_PRICE:,} coins")
    for raw, (_done, burnt, _l) in RAW_TO_COOKED.items():
        put(burnt, "get", "food that burns while you cook")
    for i, text in (
            ("bird's nest", "chopping trees, a rare find"),
            ("bird's nest", "Wyson in Falador Park, one for each mole claw or skin"),
            ("bird's nest", "the bird table at your house"),
            ("egg", "'collect' at Lumbridge Farm"),
            ("wool", "'shear' the sheep at Lumbridge Farm or the cow field"),
            ("fire cape", "win the Fight Caves"),
            ("infernal cape", "win the Inferno"),
            ("pharaoh's sceptre", "'plunder' the last room in Sophanem, rare"),
            ("rotten food", "a ghast's touch spoils the food you carry"),
            ("fused ring", "'fuse <ring> with <ring>' at your ring workbench"),
            ("death rune", "the Barrows chest"), ("chaos rune", "the Barrows chest"),
            ("nature rune", "the Barrows chest")):
        put(i, "get", text)
    p0 = Player("guide")                        # the starting kit
    for i in [*p0.inventory, *filter(None, p0.equipment.values())]:
        put(i, "get", "you start with it")

    # --- what it is for ---
    casts = {}
    for n, s in SPELLS.items():
        for rune in s["runes"]:
            casts.setdefault(rune, []).append(n)
    for rune, spells in casts.items():
        put(rune, "use", "spells: " + ", ".join(spells))
    for table, title in ((FURNITURE, "furniture"), (HOUSE_UPGRADES, "house upgrades")):
        parts = {}
        for n, row in table.items():
            for i, q in (row[1] if table is FURNITURE else row[2]).items():
                parts.setdefault(i, []).append(f"{n} {q}")
        for i, names in parts.items():
            put(i, "use", f"{title} ('build <name>'): " + ", ".join(names))
    for kind, row in CONTRACTS.items():
        put(row[1], "use", f"{kind} carpentry contracts")
    for i, d in ITEMS.items():
        if "log_fm_xp" in d:
            put(i, "use", f"'light {i}' for firemaking XP; 'bonfire {i}' burns "
                f"{BONFIRE_LOGS} for extra hitpoints over {BONFIRE_KILLS[i]} kills")
        if "bury" in d:
            put(i, "use", f"'bury {i}' or 'worship {i}' at the Ectofuntus, for "
                "prayer XP")
        tool = d.get("tool")
        if tool in TOOL_SKILL:
            put(i, "use", TOOL_SKILL[tool])
        elif tool in [k for k, _n in FISH_SPOTS.values()]:
            put(i, "use", "fishing: " + ", ".join(
                f[0] for t, fish in FISH.items() if FISH_SPOTS[t][0] == tool for f in fish))
        elif tool in _TOOL_USES:
            put(i, "use", _TOOL_USES[tool])
        if i in AMMO:
            put(i, "use", "ammunition for " + ("bows" if AMMO[i][0] == "arrow"
                                               else "crossbows"))
        elif d.get("equip"):
            put(i, "use", f"'equip {i}'")
        if i in POTIONS:
            put(i, "use", f"'drink {i}'")
        elif d.get("heal"):
            put(i, "use", f"'eat {i}', heals {d['heal']}")
    for i, uses in _OTHER_USES.items():
        for u in uses:
            put(i, "use", u)
    for table, part in ((_QUEST_NEEDS, "use"), (_QUEST_GIVES, "get")):
        for q, items in table.items():
            for i in items:
                put(i, part, _quest(q))
    for boss, pet in PETS.items():
        put(pet, "get", f"{boss}, about 1 in {round(1 / PET_CHANCE)} kills")
    put("mark of grace", "get", f"one finished rooftop lap in {round(1 / MARK_CHANCE)}")
    for s, (n, _slot) in GRACE.items():
        put(f"graceful {s}", "get", f"Grace in Burthorpe, {n} marks of grace")
    for i, d in ITEMS.items():
        if i != "coins" and not d.get("no_ge"):
            put(i, "get", f"Grand Exchange, {d['value']:,} coins, once you have had one")
    return guide


def _item_guide(item):
    if not _GUIDE:
        _GUIDE.update(_build_guide())
    return _GUIDE.get(item)


_GUIDE_TITLES = (("get", "Get it"), ("make", "Make it"), ("use", "Use it"))


def _guide_lines(item, only=None, most=8):
    """['Get it: ...'] for the panel and for 'examine'."""
    g, out = _item_guide(item), []
    for part, title in _GUIDE_TITLES:
        rows = g[part]
        if only and part != only:
            continue
        if part == "use" and not rows:
            rows = ["nothing but selling it"]
        for row in rows[:most]:
            out.append((title, row))
        if len(rows) > most:
            out.append((title, f"and {len(rows) - most} more"))
    return out


def _say_guide(item, only=None):
    last = None
    for title, row in _guide_lines(item, only):
        if title != last:
            say(f"  {title}:", "gold")
        last = title
        say(f"   - {row}", "white")


def cmd_use(p, arg):
    want = arg.strip().lower()
    if not want:
        say("Use what? 'use <item>' lists what an item is for.", "grey")
        return
    item = want if want in ITEMS else _resolve_named(want, p.inventory)
    if item is _ASKED:
        return
    if not item:
        item = _resolve_named(want, ITEMS)
        if item is _ASKED:
            return
    if not item:
        say(f"No such item: {want}.")
        return
    say(f"{item} (you have {p.count(item):,})", "bwhite")
    _say_guide(item, "use")


HANDLERS["use"] = cmd_use
# ===========================================================================
#  SLAYER SUPERBOSSES  (Kraken, Cerberus, Thermy, the Sire, the Guardians)
# ===========================================================================
# Five lairs open only to master slayers: the Kraken off the Fishing
# Guild's cove (87), Cerberus beneath Taverley (91), the Thermonuclear
# smoke devil under Pollnivneach (93), the Abyssal Sire through a rift in
# the Slayer Tower (85) — and Dusk & Dawn on the tower's roof (75).

# --- spoils -----------------------------------------------------------------
add_item("trident of the seas", 1200000, members=True, equip={
    "slot": "weapon", "amagic": 25, "dmagic": 3, "powered": 22,
    "req": {"magic": 75}})
EFFECT_NOTES["trident of the seas"] = ("a powered staff — casts its own "
                                       "magic, no runes needed (max 22, "
                                       "raised by magic-damage gear)")
add_item("occult necklace", 800000, members=True, equip={
    "slot": "amulet", "amagic": 12, "mdmg": 10, "req": {"magic": 70}})
EFFECT_NOTES["occult necklace"] = ("+10% magic damage — the mage's neck")
add_item("smoke battlestaff", 300000, members=True, equip={
    "slot": "weapon", "amagic": 15, "dmagic": 3, "mdmg": 5,
    "req": {"magic": 60}})
add_item("primordial crystal", 300000, members=True)
add_item("pegasian crystal", 300000, members=True)
add_item("eternal crystal", 300000, members=True)
add_item("primordial boots", 900000, members=True, equip={
    "slot": "boots", "str": 5, "dstab": 12, "dslash": 12, "dcrush": 12,
    "req": {"defence": 75}})
add_item("pegasian boots", 800000, members=True, equip={
    "slot": "boots", "arange": 12, "drange": 12, "dstab": 5, "dslash": 5,
    "req": {"ranged": 75, "defence": 75}})
add_item("eternal boots", 700000, members=True, equip={
    "slot": "boots", "amagic": 8, "dmagic": 8, "dstab": 5, "dslash": 5,
    "req": {"magic": 75, "defence": 75}})
CRAFT_RECIPES.update({
    "primordial boots": ("primordial crystal", 1, 60, 200),
    "pegasian boots": ("pegasian crystal", 1, 60, 200),
    "eternal boots": ("eternal crystal", 1, 60, 200),
})
add_item("abyssal dagger", 1500000, members=True, equip={
    "slot": "weapon", "astab": 75, "aslash": 40, "str": 75,
    "req": {"attack": 70}})
add_item("abyssal bludgeon", 2000000, members=True, equip={
    "slot": "weapon", "acrush": 102, "str": 85,
    "req": {"strength": 70, "attack": 70}})
EFFECT_NOTES["abyssal bludgeon"] = ("two hands of pure crush — the "
                                    "carapace-cracker")
add_item("granite gloves", 120000, members=True, equip={
    "slot": "gloves", "str": 2, "dstab": 8, "dslash": 8, "dcrush": 8,
    "req": {"defence": 50}})
add_item("granite ring", 150000, members=True, equip={
    "slot": "ring", "str": 2, "dcrush": 8, "dstab": 4})
add_item("granite hammer", 400000, members=True, equip={
    "slot": "weapon", "acrush": 57, "str": 56, "req": {"attack": 50,
                                                       "strength": 50}})

# --- the everyday horrors -------------------------------------------------------
_add_mob("hellhound",
    {"abonus": 30, "atktype": ["slash"], "att": 100, "cb": 122,
     "dstab": 30, "dslash": 30, "dcrush": 30, "dmagic": 30, "drange": 30,
     "def": 90, "hp": 116, "maxhit": 11, "str": 100, "weak": "slash"},
    [("bones", 1, 1, 1.0), ("coins", 50, 300, 0.7)],
    members=True, rank="elite")
_add_mob("smoke devil",
    {"abonus": 35, "atktype": ["magic"], "att": 110, "cb": 160,
     "dstab": 45, "dslash": 45, "dcrush": 45, "dmagic": 50, "drange": 50,
     "def": 80, "hp": 90, "maxhit": 12, "str": 110, "weak": "slash"},
    [("bones", 1, 1, 1.0), ("coins", 100, 500, 0.8),
     ("fire rune", 20, 60, 0.5), ("grimy ranarr", 1, 2, 0.15)],
    members=True, rank="elite")
MONSTERS["smoke devil"]["slayer_req"] = 93
ROOMS["taverley_dungeon"]["monsters"].append("hellhound")
DURADEL_TARGETS.extend(["hellhound", "smoke devil"])

# --- the five ---------------------------------------------------------------------
def _cerb_take_turn(p, m):
    cyc = m.get("cerb_cycle", 0)
    m["cerb_cycle"] = cyc + 1
    if cyc % 4 == 3:
        animate(_fx_souls(), delay=0.14, center=True)
        say("CERBERUS howls — three SUMMONED SOULS streak in, sword, bow "
            "and staff!", "bred", "bold")
        total = 0
        for style in ("melee", "ranged", "magic"):
            dmg = random.randint(0, 8)
            if p.prayer_protects(style):
                dmg = 0
            total += dmg
        p.hp -= total
        print("  " + paint(f"The souls tear {total} from you. (each is "
                           "blocked only by its matching prayer)", "bred")
              + "  " + paint("HP ", "white")
              + bar_meter(max(p.hp, 0), p.max_hp, 18))
        if p.active_prayers:
            p.prayer_points -= p.prayer_drain()
        return "died" if p.hp <= 0 else None
    return _boss_take_turn(p, m, CERB_ATTACKS)


def _thermy_take_turn(p, m):
    animate(_fx_smoke(), delay=0.13, center=True)
    say("The smoke itself attacks — there is nowhere it isn't.",
        "grey", "bold")
    dmg = random.randint(2, 16)
    if p.prayer_protects("magic"):
        dmg = int(dmg * 0.5)
    p.hp -= dmg
    print("  " + paint(f"The smoke scours your lungs for {dmg}.", "bred")
          + "  " + paint("HP ", "white")
          + bar_meter(max(p.hp, 0), p.max_hp, 18))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
    return "died" if p.hp <= 0 else None


def _sire_miasma(p, m, dmg):
    if dmg > 0 and not getattr(p, "poison", 0) and random.random() < 0.4:
        p.poison = 3
        print("  " + paint("Miasma seeps into the wound — POISONED!",
                           "green"))


CERB_ATTACKS = [
    {"label": "a lunge of three sets of jaws", "verb": "snaps with",
     "color": ("bred", "bold"), "builder": _fx_jaws,
     "mult": 1.15, "w": 3, "atype": "slash"},
    {"label": "a lash of hellfire", "verb": "breathes",
     "color": ("orange", "bold"), "builder": _fx_hellfire,
     "mult": 1.0, "w": 2, "atype": "magic"},
]
KRAKEN_ATTACKS = [
    {"label": "a pillar of crushing water", "verb": "hurls",
     "color": ("bblue", "bold"), "builder": _fx_pillar,
     "mult": 1.15, "w": 3, "atype": "magic"},
    {"label": "a flailing tentacle", "verb": "sweeps",
     "color": ("teal",), "builder": _fx_tentacle,
     "mult": 0.9, "w": 2, "atype": "crush"},
]
SIRE_ATTACKS = [
    {"label": "a scythe of abyssal tentacles", "verb": "lashes out",
     "color": ("purple", "bold"), "builder": _fx_lash,
     "mult": 1.15, "w": 3, "atype": "crush", "effect": _sire_miasma},
    {"label": "a wave of choking miasma", "verb": "vents",
     "color": ("green",), "builder": _fx_miasma,
     "mult": 0.9, "w": 2, "atype": "magic"},
]
GROTESQUE_ATTACKS = [
    {"label": "a wrecking swing of stone fists", "verb": "hammers down",
     "color": ("grey", "bold"), "builder": _fx_smash,
     "mult": 1.1, "w": 3, "atype": "crush"},
    {"label": "a volley of molten slag", "verb": "rains",
     "color": ("orange",), "builder": _fx_slag,
     "mult": 1.0, "w": 2, "atype": "ranged"},
]

_SUPERBOSSES = {
    "kraken": (87,
        {"abonus": 40, "atktype": ["magic"], "att": 160, "cb": 291,
         "dstab": 220, "dslash": 220, "dcrush": 220, "dmagic": 10,
         "drange": 220, "def": 90, "hp": 255, "maxhit": 20, "str": 150,
         "weak": "magic"},
        [("trident of the seas", 1, 1, 0.04), ("raw shark", 3, 8, 0.8),
         ("coins", 3000, 12000, 1.0), ("blood rune", 10, 30, 0.5)],
        lambda p, m: _boss_take_turn(p, m, KRAKEN_ATTACKS)),
    "cerberus": (91,
        {"abonus": 45, "atktype": ["slash", "magic"], "att": 180,
         "cb": 318, "dstab": 75, "dslash": 60, "dcrush": 75, "dmagic": 75,
         "drange": 75, "def": 100, "hp": 260, "maxhit": 23, "str": 180,
         "weak": "slash"},
        [("primordial crystal", 1, 1, 0.05),
         ("pegasian crystal", 1, 1, 0.05), ("eternal crystal", 1, 1, 0.05),
         ("big bones", 1, 1, 1.0), ("coins", 4000, 15000, 1.0)],
        _cerb_take_turn),
    "thermonuclear smoke devil": (93,
        {"abonus": 40, "atktype": ["magic"], "att": 170, "cb": 301,
         "dstab": 65, "dslash": 50, "dcrush": 65, "dmagic": 70,
         "drange": 70, "def": 95, "hp": 240, "maxhit": 16, "str": 160,
         "weak": "slash"},
        [("occult necklace", 1, 1, 0.04), ("smoke battlestaff", 1, 1, 0.03),
         ("coins", 4000, 15000, 1.0), ("fire rune", 30, 90, 0.8)],
        _thermy_take_turn),
    "abyssal sire": (85,
        {"abonus": 45, "atktype": ["crush", "magic"], "att": 185,
         "cb": 350, "dstab": 60, "dslash": 80, "dcrush": 80, "dmagic": 75,
         "drange": 80, "def": 105, "hp": 280, "maxhit": 24, "str": 190,
         "weak": "stab"},
        [("abyssal whip", 1, 1, 0.04), ("abyssal dagger", 1, 1, 0.03),
         ("abyssal bludgeon", 1, 1, 0.02), ("coins", 5000, 18000, 1.0),
         ("grimy ranarr", 2, 5, 0.4)],
        lambda p, m: _boss_take_turn(p, m, SIRE_ATTACKS)),
    "grotesque guardians": (75,
        {"abonus": 40, "atktype": ["crush", "ranged"], "att": 170,
         "cb": 328, "dstab": 70, "dslash": 70, "dcrush": 50, "dmagic": 70,
         "drange": 70, "def": 95, "hp": 228, "maxhit": 22, "str": 170,
         "weak": "crush"},
        [("granite gloves", 1, 1, 0.06), ("granite ring", 1, 1, 0.05),
         ("granite hammer", 1, 1, 0.04), ("coins", 4000, 14000, 1.0),
         ("big bones", 1, 1, 1.0)],
        lambda p, m: _boss_take_turn(p, m, GROTESQUE_ATTACKS)),
}
for _sb, (_req, _st, _drops, _turn) in _SUPERBOSSES.items():
    _add_mob(_sb, _st, _drops, members=True)
    MONSTERS[_sb]["boss"] = True
    MONSTERS[_sb]["rank"] = "boss"
    MONSTERS[_sb]["slayer_req"] = _req
    _BOSSES.add(_sb)
    BOSS_TURN[_sb] = _turn
MONSTERS["grotesque guardians"]["transform"] = True
MONSTERS["grotesque guardians"]["transform_flies"] = True
MONSTERS["grotesque guardians"]["transform_msg"] = (
    "DUSK shatters — and from the rubble DAWN takes wing, screaming!")

# --- the lairs ---------------------------------------------------------------------
ROOMS.update({
    "kraken_cove": dict(name="Kraken Cove",
        desc="A sea-cave north of the guild where the water is the wrong "
             "kind of calm. Below the surface, something the size of a "
             "chapel unfolds. (magic bites where steel cannot)",
        exits={"out": "fishing_guild"},
        monsters=["kraken"], members=True),
    "cerberus_lair": dict(name="Cerberus' Lair",
        desc="A gate of black iron under Taverley, warm to the touch. "
             "CERBERUS waits behind it, three heads breathing in turn — "
             "and every fourth breath, the souls come.",
        exits={"out": "taverley_dungeon"},
        monsters=["cerberus"], members=True),
    "smoke_dungeon": dict(name="Smoke Devil Dungeon",
        desc="Down Pollnivneach's old well, the air is smoke that thinks. "
             "Devils coil through it — and the THERMONUCLEAR one waits "
             "at the heart, impossible to dodge.",
        exits={"up": "pollnivneach"},
        monsters=["smoke devil", "thermonuclear smoke devil"],
        hostile=True, members=True),
    "abyssal_nexus": dict(name="The Abyssal Nexus",
        desc="A rift off the tower's top floor opens on somewhere that "
             "isn't anywhere. THE ABYSSAL SIRE slumbers at its heart, "
             "tentacles drifting like kelp.",
        exits={"out": "slayer_tower_3"},
        monsters=["abyssal sire"], members=True),
    "tower_roof": dict(name="Slayer Tower Rooftop",
        desc="Wind and gargoyle-grit over Canifis. DUSK and DAWN uncoil "
             "from the parapets — stone that remembered how to hate.",
        exits={"down": "slayer_tower_3"},
        monsters=["grotesque guardians"], members=True),
})
ROOMS["fishing_guild"]["exits"]["cove"] = "kraken_cove"
ROOMS["fishing_guild"]["desc"] += (" North along the rocks, a cove holds "
                                   "the wrong kind of calm ('cove').")
ROOMS["taverley_dungeon"]["exits"]["gate"] = "cerberus_lair"
ROOMS["taverley_dungeon"]["desc"] += (" Hellhounds howl by a black iron "
                                      "gate ('gate').")
ROOMS["pollnivneach"]["exits"]["well"] = "smoke_dungeon"
ROOMS["pollnivneach"]["desc"] += (" The old well breathes smoke "
                                  "('well').")
ROOMS["slayer_tower_3"]["exits"]["rift"] = "abyssal_nexus"
ROOMS["slayer_tower_3"]["exits"]["roof"] = "tower_roof"
ROOMS["slayer_tower_3"]["desc"] += (" A rift hums in the far wall "
                                    "('rift'), and stairs wind to the "
                                    "roof ('roof').")
REGIONS.update({"kraken_cove": "Kandarin", "cerberus_lair": "Asgarnia",
                "smoke_dungeon": "AlKharid", "abyssal_nexus": "Morytania",
                "tower_roof": "Morytania"})


# ===========================================================================
#  AXES AND PICKAXES: two shops, Old School prices, and what each tier does
# ===========================================================================
# The value is the shop price, so the Grand Exchange does not undercut them.
_TOOL_PRICES = {"axe": (16, 56, 200, 520, 1280, 12800),
                "pickaxe": (1, 140, 500, 1300, 3200, 32000)}
for _kind, _prices in _TOOL_PRICES.items():
    SHOPS[_kind + "s"] = {
        f"{_m} {_kind}": _c for _m, _c in zip(
            ("bronze", "iron", "steel", "mithril", "adamant", "rune"), _prices)}
    for _n, _c in SHOPS[_kind + "s"].items():
        ITEMS[_n]["value"] = _c

ROOMS["axe_shop"] = dict(
    name="Lumbridge Axe Shop",
    desc="Axes of every metal hang in rows, from plain bronze to blue-green "
         "rune. The smith sharpens one at the back and nods at the price list. "
         "('shop')",
    exits={"out": "lumbridge_castle"}, shop="axes")
REGIONS["axe_shop"] = "Lumbridge"
ROOMS["lumbridge_castle"]["exits"]["axes"] = "axe_shop"
ROOMS["lumbridge_castle"]["desc"] += " An axe shop stands by the south wall ('axes')."
ROOMS["dwarven_mine"]["shop"] = "pickaxes"
ROOMS["dwarven_mine"]["desc"] += (" A dwarf sells pickaxes from a stall by the "
                                  "shaft ('shop').")

# --- axes and pickaxes say how fast they are ------------------------------------
for _n, _i in ITEMS.items():
    if _i.get("tool") in TOOL_SKILL:
        _t = _i["tier"]
        EFFECT_NOTES[_n] = (
            f"{TOOL_SECONDS[_t]:g}s an action in repeated runs, from "
            f"{TOOL_SKILL[_i['tool']]} level {TOOL_LEVEL[_t]}"
            + ("; " + EFFECT_NOTES[_n] if _n in EFFECT_NOTES else ""))

# ===========================================================================
#  ROOFTOP AGILITY AND RUNITE
# ===========================================================================
# place: (level, XP a lap, obstacles, damage from a fall). One action is one
# obstacle, so a lap's XP is shared out over its obstacles. The numbers are
# Old School's, without the diary bonuses.
ROOFTOPS = {
    "draynor_village": (1, 120, 7, 2), "al_kharid_square": (20, 216, 8, 3),
    "varrock_square": (30, 270, 9, 3), "canifis": (40, 240, 8, 4),
    "falador_square": (50, 586, 13, 4), "seers_village": (60, 570, 6, 5),
    "pollnivneach": (70, 890, 9, 6), "rellekka": (80, 780, 7, 7),
    "ardougne": (90, 889, 7, 8),
}
for _rm, (_lvl, _lap, _n, _dmg) in ROOFTOPS.items():
    ROOMS[_rm]["agility_course"] = (_lvl, _lap / _n, _dmg, _n)
    ROOMS[_rm]["desc"] += " A rooftop course starts at a wall here ('agility')."

add_item("runite ore", 700, members=True, no_ge=True)
ROCKS["runite"] = ("runite ore", 85, 125)
ROCK_CHANCE = {"runite": 0.3}       # of the usual success rate: it is scarce
SMELT["rune bar"] = ({"runite ore": 1, "coal": 8}, 85, 50)
SMITH_METAL_LVL["rune"] = 85
# rune gear spreads over the last levels, as in Old School
SMITH_LEVELS = {"rune dagger": 85, "rune sword": 89, "rune scimitar": 90,
                "rune full helm": 92, "rune kiteshield": 97, "rune platelegs": 99,
                "rune platebody": 99}
for _rm in ("mining_guild", "deep_wilderness"):
    ROOMS[_rm]["rocks"] = ROOMS[_rm].get("rocks", []) + ["runite"]
    ROOMS[_rm]["desc"] += " A vein of blue-green runite shows in the rock."


def _smith_level(metal, kind):
    return SMITH_LEVELS.get(f"{metal} {kind}", SMITH_METAL_LVL[metal] + SMITH_BARS[kind])

# --- blood runes ----------------------------------------------------------------
# Old School's Kourend altar gives 23.8 XP an essence; its Meiyerditch one 10.5.
RUNECRAFT["blood rune"] = (77, 23.8)
ROOMS["blood_altar"] = dict(name="Blood Altar",
    desc="A drained cistern below Slepe. The altar in the middle is wet, though "
         "nothing drips on it. ('craftrune' with rune essence)",
    exits={"up": "slepe"}, altar="blood", members=True)
ROOMS["slepe"]["exits"]["cistern"] = "blood_altar"
ROOMS["slepe"]["desc"] += " Red-stained steps go down to a cistern ('cistern')."
REGIONS["blood_altar"] = "Morytania"

# --- cosmic and astral runes ------------------------------------------------------
RUNECRAFT.update({"cosmic rune": (27, 8), "astral rune": (40, 8.7)})
ROOMS["cosmic_altar"] = dict(name="Cosmic Altar",
    desc="A shed door in the swamp, and behind it far too much sky. An altar stands in "
         "the middle of it. ('craftrune' with rune essence)",
    exits={"out": "swamp"}, altar="cosmic", members=True)
ROOMS["swamp"]["exits"]["shed"] = "cosmic_altar"
ROOMS["swamp"]["desc"] += " A small shed leans among the reeds ('shed')."
REGIONS["cosmic_altar"] = "Lumbridge"
# ===========================================================================
#  DESERT DEEP  (Sophanem, Pyramid Plunder, Desert Treasure -> ANCIENTS)
# ===========================================================================
# South of Nardah the desert ends in Sophanem, city of the dead. Its great
# pyramid is a thieving playground of eight ever-richer rooms — and an
# archaeologist's dig points to four diamonds, four guardians, and the
# pyramid of Jaldraocht, where Azzanadra's ANCIENT MAGICKS wait.

# --- pyramid plunder ---------------------------------------------------------
add_item("pharaoh's sceptre", 250000, members=True,
         equip={"slot": "weapon", "amagic": 5, "dmagic": 3})
EFFECT_NOTES["pharaoh's sceptre"] = ("the golden prize of Pyramid Plunder "
                                     "— proof you robbed the dead blind")
PLUNDER_TIERS = [(21, 60), (31, 90), (41, 125), (51, 165),
                 (61, 215), (71, 275), (81, 350), (91, 450)]


def cmd_plunder(p, arg):
    if p.location != "plunder_pyramid":
        say("The Sophanem pyramid is where the plundering happens.",
            "grey")
        return
    if p.lvl("thieving") < 21:
        say("You need thieving level 21 for even the first room.")
        return None
    tier = min(getattr(p, "plunder_tier", 0) + 1, len(PLUNDER_TIERS))
    while tier > 1 and p.lvl("thieving") < PLUNDER_TIERS[tier - 1][0]:
        tier -= 1
    p.plunder_tier = tier
    req, xp = PLUNDER_TIERS[tier - 1]
    say(f"— Room {tier} of 8 —", "byellow", "bold")
    if random.random() < 0.25:
        dmg = min(random.randint(2, 6), max(0, p.hp - 1))
        p.hp -= dmg
        say(f"A snake strikes from an urn — it bites you for {dmg}!",
            "green")
    coins = random.randint(20 * tier, 90 * tier)
    p.add("coins", coins)
    say(f"You rifle the urns for {coins} coins.")
    if random.random() < 0.10:
        gem = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
        p.add(gem)
        say(f"Something glitters in the dust — an {gem}!", "bcyan")
    if tier == len(PLUNDER_TIERS) and random.random() < 0.04:
        p.add("pharaoh's sceptre")
        _log_loot(p, "pharaoh's sceptre", 1, "pyramid plunder")
        say("Inside the golden sarcophagus lies the PHARAOH'S SCEPTRE!",
            "gold", "bold")
    p.gain_xp("thieving", xp)
    return True


HANDLERS["plunder"] = cmd_plunder
BATCHABLE.add("plunder")

# --- ancient magicks -----------------------------------------------------------
def _anc_ice(p, m, dmg):
    if not m.get("boss") or random.random() < 0.5:
        m["stunned"] = True
        print("  " + paint("Ice locks its limbs — FROZEN for a turn!",
                           "bcyan"))


def _anc_blood(p, m, dmg):
    heal = max(1, dmg // 4)
    p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
    print("  " + paint(f"Blood magic feeds you. (+{heal} hp)", "bred"))


def _anc_shadow(p, m, dmg):
    if m["attack"] > 10:
        m["attack"] = max(10, m["attack"] - 3)
        print("  " + paint("Shadow saps its aim. (-3 attack)", "purple"))


def _anc_smoke(p, m, dmg):
    if m["cur"] > 1:
        extra = min(random.randint(1, 4), m["cur"] - 1)
        m["cur"] -= extra
        print("  " + paint(f"The smoke chokes it for {extra} more.",
                           "grey"))


SPELLS.update({
    "smoke rush":  {"type": "combat", "max": 13, "lvl": 50, "xp": 30,
                    "book": "ancient", "effect": _anc_smoke,
                    "runes": {"fire rune": 1, "air rune": 1,
                              "chaos rune": 2, "death rune": 2}},
    "shadow rush": {"type": "combat", "max": 14, "lvl": 52, "xp": 31,
                    "book": "ancient", "effect": _anc_shadow,
                    "runes": {"earth rune": 1, "chaos rune": 2,
                              "death rune": 2}},
    "blood rush":  {"type": "combat", "max": 15, "lvl": 56, "xp": 33,
                    "book": "ancient", "effect": _anc_blood,
                    "runes": {"chaos rune": 2, "death rune": 2,
                              "blood rune": 1}},
    "ice rush":    {"type": "combat", "max": 16, "lvl": 58, "xp": 34,
                    "book": "ancient", "effect": _anc_ice,
                    "runes": {"water rune": 2, "chaos rune": 2,
                              "death rune": 2}},
    "smoke blitz": {"type": "combat", "max": 23, "lvl": 74, "xp": 42,
                    "book": "ancient", "effect": _anc_smoke,
                    "runes": {"fire rune": 2, "air rune": 2,
                              "death rune": 2, "blood rune": 2}},
    "shadow blitz": {"type": "combat", "max": 24, "lvl": 76, "xp": 43,
                     "book": "ancient", "effect": _anc_shadow,
                     "runes": {"earth rune": 2, "death rune": 2,
                               "blood rune": 2}},
    "blood blitz": {"type": "combat", "max": 25, "lvl": 80, "xp": 45,
                    "book": "ancient", "effect": _anc_blood,
                    "runes": {"death rune": 2, "blood rune": 4}},
    "ice blitz":   {"type": "combat", "max": 26, "lvl": 82, "xp": 46,
                    "book": "ancient", "effect": _anc_ice,
                    "runes": {"water rune": 3, "death rune": 2,
                              "blood rune": 2}},
})


def _jaldraocht_altar(p):
    stage = _q(p, "desert_treasure")
    if stage == "pyramid":
        _complete_banner("Desert Treasure")
        say("You set the four diamonds in the altar's carvings. The "
            "pyramid HUMS — and knowledge older than the gods floods "
            "your mind. ANCIENT MAGICKS unlocked: smoke, shadow, blood "
            "and ICE. ('autocast ice blitz' — the altar swaps your "
            "spellbook any time)", "bmagenta", "bold")
        for gem in ("smoke diamond", "shadow diamond", "blood diamond",
                    "ice diamond"):
            if p.has(gem):
                p.take(gem)
        p.quests["desert_treasure"] = "complete"
        p.spellbook = "ancient"
        p.gain_xp("magic", 20000)
    elif stage == "complete":
        p.spellbook = "ancient" if getattr(p, "spellbook", "standard") \
            == "standard" else "standard"
        say(f"The altar turns its pages through your mind — spellbook "
            f"swapped to {p.spellbook.upper()}.", "bmagenta", "bold")
    else:
        say("The altar's carvings show four empty settings, cut for "
            "diamonds. (Quest: Desert Treasure — the archaeologist at "
            "Sophanem)", "grey")


# --- the four guardians -----------------------------------------------------------
_DT_GUARDIANS = {
    "dessous": ("blood diamond", "mort_myre",
        {"abonus": 30, "atktype": ["slash", "magic"], "att": 120,
         "cb": 139, "dstab": 45, "dslash": 45, "dcrush": 40, "dmagic": 50,
         "drange": 45, "def": 70, "hp": 105, "maxhit": 13, "str": 115,
         "weak": "crush"}),
    "kamil": ("ice diamond", "white_wolf_mountain",
        {"abonus": 32, "atktype": ["magic"], "att": 125, "cb": 154,
         "dstab": 50, "dslash": 50, "dcrush": 45, "dmagic": 55,
         "drange": 50, "def": 75, "hp": 110, "maxhit": 14, "str": 120,
         "weak": "slash"}),
    "fareed": ("smoke diamond", "smoke_dungeon",
        {"abonus": 34, "atktype": ["magic", "crush"], "att": 130,
         "cb": 167, "dstab": 55, "dslash": 55, "dcrush": 50, "dmagic": 55,
         "drange": 55, "def": 78, "hp": 115, "maxhit": 15, "str": 125,
         "weak": "crush"}),
    "damis": ("shadow diamond", "varrock_sewers",
        {"abonus": 36, "atktype": ["crush"], "att": 135, "cb": 174,
         "dstab": 55, "dslash": 55, "dcrush": 50, "dmagic": 60,
         "drange": 55, "def": 80, "hp": 120, "maxhit": 15, "str": 130,
         "weak": "crush"}),
}
def _dt_guardian_alive(gem):
    return lambda p: (_q(p, "desert_treasure") == "diamonds"
                      and not p.has(gem))


for _g, (_gem, _room, _st) in _DT_GUARDIANS.items():
    add_item(_gem, 5000, members=True)
    _add_mob(_g, _st, [("coins", 500, 2000, 1.0)], members=True,
             rank="elite")
    MONSTERS[_g]["boss"] = True
    MONSTERS[_g]["rank"] = "boss"
    _BOSSES.add(_g)
    QUEST_SPAWNS.append((_room, _g, _dt_guardian_alive(_gem)))

# --- the region --------------------------------------------------------------------
ROOMS.update({
    "sophanem": dict(name="Sophanem",
        desc="The city of the dead, half-swallowed by sand. Priests "
             "whisper behind cat-masks, the great plunder pyramid stands "
             "open ('pyramid'), and an ARCHAEOLOGIST waves you over, "
             "dusty with excitement. Jaldraocht rises west ('west').",
        exits={"north": "nardah", "pyramid": "plunder_pyramid",
               "west": "jaldraocht"},
        npc="desert_treasure", desert=True, members=True),
    "plunder_pyramid": dict(name="The Plunder Pyramid",
        desc="Eight chambers of urns, snakes and sarcophagi, each richer "
             "and meaner than the last. ('plunder' — batch it if you "
             "dare; leaving resets your depth)",
        exits={"out": "sophanem"},
        desert=True, members=True),
    "jaldraocht": dict(name="Pyramid of Jaldraocht",
        desc="A black pyramid the sand refuses to touch. At its heart "
             "stands Azzanadra's altar, carved with four empty settings "
             "('pray altar').",
        exits={"east": "sophanem"},
        prayer_altar=True, desert=True, members=True),
})
ROOMS["nardah"]["exits"]["south"] = "sophanem"
ROOMS["nardah"]["desc"] += (" South, the road dies at Sophanem, city of "
                            "the dead.")
REGIONS.update({"sophanem": "AlKharid", "plunder_pyramid": "AlKharid",
                "jaldraocht": "AlKharid"})

# --- Desert Treasure (3 QP) --------------------------------------------------------
ALL_QUESTS["desert_treasure"] = "Desert Treasure"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["desert_treasure"] = 3
NPC_NAMES["desert_treasure"] = "The Archaeologist"
QUEST_STARTS["desert_treasure"] = "the Archaeologist, Sophanem (south of " \
                                  "Nardah)"
QUEST_HINTS["desert_treasure"] = {
    "diamonds": "slay the four guardians: Dessous (Mort Myre), Kamil "
                "(White Wolf Mtn), Fareed (the smoke dungeon), Damis "
                "(Varrock sewers)",
    "pyramid": "carry the four diamonds to Jaldraocht and 'pray altar'",
}


def talk_archaeologist(p):
    stage = _q(p, "desert_treasure")
    if stage == "not_started":
        banner("Quest Start: Desert Treasure", color="purple",
               line_color="bmagenta")
        say("The Archaeologist: \"Four DIAMONDS — blood, ice, smoke, "
            "shadow — each guarded by something that should be dead. "
            "Bring all four to the black pyramid west of here, and the "
            "magic sealed inside is yours. I'd do it myself, but I've "
            "got a trowel.\"")
        p.quests["desert_treasure"] = "diamonds"   # the four guardians wake
    elif stage == "diamonds":
        have = [g for g, (gem, _r, _s) in _DT_GUARDIANS.items()
                if p.has(gem)]
        if len(have) == 4:
            p.quests["desert_treasure"] = "pyramid"
            say("The Archaeologist goes pale: \"All FOUR? Then go — "
                "Jaldraocht, west of the city. Pray at the altar and "
                "take what Azzanadra left.\"", "byellow")
        else:
            say(f"The Archaeologist: \"{len(have)}/4 diamonds. Dessous "
                "haunts Mort Myre, Kamil the white peaks, Fareed the "
                "smoke below Pollnivneach, Damis the sewers of "
                "Varrock.\"")
    elif stage == "pyramid":
        say("The Archaeologist: \"Jaldraocht! West! Pray at the "
            "altar!\"")
    elif stage == "complete":
        say("The Archaeologist: \"Careful with those spells — the last "
            "owner is still technically alive.\"")


QUEST_TALK["desert_treasure"] = talk_archaeologist


# ===========================================================================
#  ZULRAH  (the toxic serpent of Zul-Andra, and the gear it bleeds)
# ===========================================================================
# Up the jungle river from Shilo, the snake-priests of Zul-Andra feed
# their god. ZULRAH rotates through three forms mid-fight — green, red,
# blue — each attacking differently and each soft to a different style.
# Its fangs and scales build the toxic arsenal: blowpipe, serpentine
# helm, swamp trident.

# --- the toxic arsenal --------------------------------------------------------
add_item("tanzanite fang", 800000, members=True)
add_item("magic fang", 800000, members=True)
add_item("serpentine visage", 800000, members=True)
add_item("toxic blowpipe", 2500000, members=True, equip={
    "slot": "weapon", "arange": 60, "rstr": 40, "self_ammo": True,
    "req": {"ranged": 75}})
EFFECT_NOTES["toxic blowpipe"] = ("chews its own scales for darts — "
                                  "ranged with no ammo needed")
add_item("serpentine helm", 1800000, members=True, equip={
    "slot": "head", "dstab": 30, "dslash": 32, "dcrush": 34, "dmagic": 10,
    "drange": 30, "str": 3, "req": {"defence": 75}})
EFFECT_NOTES["serpentine helm"] = ("venom cannot touch you while it "
                                   "watches from your brow")
add_item("trident of the swamp", 3000000, members=True, equip={
    "slot": "weapon", "amagic": 28, "dmagic": 3, "powered": 25,
    "req": {"magic": 78}})
EFFECT_NOTES["trident of the swamp"] = ("the sea trident, envenomed — "
                                        "runeless magic, max 25")
CRAFT_RECIPES.update({
    "toxic blowpipe": ("tanzanite fang", 1, 73, 500),
    "serpentine helm": ("serpentine visage", 1, 52, 400),
})

# --- the serpent ----------------------------------------------------------------
ZULRAH_ART = r"""
              ______
           .-'      '-.
          /   .-""-.   \
         |   /  @@  \   |
          \  \ vvvv /  /
        ~~~\  '----' /~~~
      ~~~~  '-.____.-'  ~~~~
"""

_ZULRAH_FORMS = {
    "green": {"atype": "ranged", "weak": "magic",
              "dbonus": {"stab": 120, "slash": 120, "crush": 120,
                         "magic": 10, "ranged": 120},
              "cry": "ZULRAH surfaces GREEN — scales rattle and venom "
                     "spines fan wide! (magic bites deepest now)"},
    "red": {"atype": "crush", "weak": "slash",
            "dbonus": {"stab": 10, "slash": 10, "crush": 10,
                       "magic": 120, "ranged": 120},
            "cry": "ZULRAH surfaces CRIMSON — it rears to strike with "
                   "its whole body! (steel bites deepest now)"},
    "blue": {"atype": "magic", "weak": "ranged",
             "dbonus": {"stab": 120, "slash": 120, "crush": 120,
                        "magic": 120, "ranged": 10},
             "cry": "ZULRAH surfaces BLUE — sea-magic crackles along "
                    "its hood! (arrows bite deepest now)"},
}
_ZULRAH_ORDER = ["green", "red", "blue"]


def _zulrah_poison(p, m, dmg):
    if dmg > 0 and not getattr(p, "poison", 0) and random.random() < 0.4:
        p.poison = 3
        print("  " + paint("Zulrah's venom takes hold — POISONED!",
                           "green"))


def _zulrah_take_turn(p, m):
    turn = m.get("zul_turn", 0)
    m["zul_turn"] = turn + 1
    if turn % 3 == 0:                    # a new form every three turns
        form = _ZULRAH_ORDER[(turn // 3) % 3]
        f = _ZULRAH_FORMS[form]
        m["zul_form"] = form
        m["dbonus"] = dict(f["dbonus"])
        m["weakness"] = f["weak"]
        say(f["cry"], {"green": "bgreen", "red": "bred",
                       "blue": "bblue"}[form], "bold")
    f = _ZULRAH_FORMS[m.get("zul_form", "green")]
    atype = f["atype"]
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = _player_def_roll(p, atype)
    if random.random() < _accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        prot = "magic" if atype == "magic" else \
            ("ranged" if atype == "ranged" else "melee")
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print("  " + paint(f"Zulrah strikes for {dmg}.", "bred")
              + "  " + paint("HP ", "white")
              + bar_meter(max(p.hp, 0), p.max_hp, 18))
        if dmg > 0 and p.hp > 0:
            _zulrah_poison(p, m, dmg)
    else:
        print("  " + paint("You slip aside from the strike.", "grey"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer "
                               "points).", "bmagenta"))
    return "died" if p.hp <= 0 else None


def _zulrah_intro(name):
    return [_tint(ZULRAH_ART, "grey"), _tint(ZULRAH_ART, "bgreen", "bold")]


def _zulrah_death(name):
    return [_tint(ZULRAH_ART, "bgreen"), _tint(ZULRAH_ART, "grey", "dim")]


_add_mob("zulrah",
    {"abonus": 50, "atktype": ["ranged", "magic"], "att": 190, "cb": 725,
     "dstab": 120, "dslash": 120, "dcrush": 120, "dmagic": 10,
     "drange": 120, "def": 100, "hp": 300, "maxhit": 21, "str": 190,
     "weak": "magic"},
    [("tanzanite fang", 1, 1, 0.03), ("magic fang", 1, 1, 0.03),
     ("serpentine visage", 1, 1, 0.03), ("coins", 8000, 25000, 1.0),
     ("raw shark", 4, 10, 0.8), ("grimy ranarr", 3, 8, 0.5),
     ("antipoison", 2, 4, 0.6)], members=True)
MONSTERS["zulrah"]["boss"] = True
MONSTERS["zulrah"]["rank"] = "boss"
_BOSSES.add("zulrah")
BOSS_TURN["zulrah"] = _zulrah_take_turn
BOSS_INTRO["zulrah"] = _zulrah_intro
BOSS_DEATH["zulrah"] = _zulrah_death
MONSTER_ART["zulrah"] = ZULRAH_ART

# --- zul-andra --------------------------------------------------------------------
ROOMS.update({
    "zul_andra": dict(name="Zul-Andra",
        desc="A stilt-village where the jungle river meets the sea. "
             "Snake-priests chant over a sacrificial pool that breathes "
             "green mist — ZULRAH waits below ('pool').",
        exits={"river": "shilo_village", "pool": "zulrah_shrine"},
        members=True),
    "zulrah_shrine": dict(name="Zulrah's Shrine",
        desc="A drowned altar ringed by offerings. The water heaves — "
             "and the serpent god rises, form flowing into form.",
        exits={"out": "zul_andra"},
        monsters=["zulrah"], members=True),
})
ROOMS["shilo_village"]["exits"]["river"] = "zul_andra"
ROOMS["shilo_village"]["desc"] += (" A reed boat waits on the river, "
                                   "poled by a silent snake-priest "
                                   "('river').")
REGIONS.update({"zul_andra": "Karamja", "zulrah_shrine": "Karamja"})
TRAVEL_HUBS["zul-andra"] = "zul_andra"
TRAVEL_NAMES.append("Zul-Andra")


# ===========================================================================
#  HOUSE UPGRADES: rooms that need other skills to build
# ===========================================================================
# Each is built once with 'build <name>' and joins p.house. Whatever else they
# remember lives in p.home (saved), see _home().

# name: (construction level, {other skill: level}, {material: n}, xp, perk)
# "any" in the skills means: that many OTHER skills at the level given.
HOUSE_UPGRADES = {
    "fire pit": (15, {"firemaking": 15}, {"plank": 10, "steel bar": 4, "coins": 2000},
                 290, "+25% XP for logs you light at home"),
    "bird table": (20, {"hunter": 20}, {"plank": 12, "feather": 20, "coins": 2000},
                   350, "a bird's nest every 60 actions, up to 5 waiting ('nests')"),
    "garden": (28, {"farming": 30}, {"oak plank": 10, "guam seed": 3, "coins": 5000},
               600, "a herb patch and a vegetable patch at home"),
    "fish pond": (35, {"fishing": 40}, {"oak plank": 15, "raw lobster": 10, "coins": 10000},
                  900, "every kind of fishing at home"),
    "brewing bench": (42, {"herblore": 45}, {"oak plank": 15, "vial of water": 10, "coins": 15000},
                      900, "10% chance of an extra potion when you brew at home"),
    "fletching bench": (48, {"fletching": 50, "ranged": 45},
                        {"oak plank": 20, "steel bar": 10, "feather": 50, "coins": 20000}, 1200,
                        "makes arrows and bolts, and 10% of bows cost no materials"),
    "practice beams": (52, {"agility": 50}, {"teak plank": 15, "coins": 30000},
                       1350, "travel costs 25% less energy, everywhere"),
    "vault": (55, {"thieving": 55}, {"teak plank": 20, "gold bar": 5, "coins": 250000},
              1800, "a bank and the Grand Exchange at home"),
    "forge": (58, {"smithing": 60, "mining": 60},
              {"teak plank": 20, "mithril bar": 15, "coal": 50, "coins": 75000}, 1800,
              "a furnace; 10% chance to gain or save a bar at home"),
    "training dummies": (62, {"attack": 60, "strength": 60, "defence": 60},
                         {"teak plank": 20, "leather": 10, "coins": 60000}, 1800,
                         "'dummy <monster>' shows your hit chance and max hit"),
    "jewellery box": (66, {"crafting": 65, "magic": 55},
                      {"mahogany plank": 15, "diamond": 5, "law rune": 100, "coins": 200000},
                      2100, "travel from home to any city is free"),
    "pantry": (70, {"cooking": 70}, {"mahogany plank": 20, "shark": 20, "coins": 100000},
               2800, "'feast' eats one good meal and puts you 10 over full health"),
    "servant": (72, {"woodcutting": 70}, {"mahogany plank": 20, "coins": 150000},
                2800, "'servant' has all your logs sawn, for the sawmill fee plus 10%"),
    "restoration pool": (76, {"herblore": 75, "prayer": 70},
                         {"mahogany plank": 25, "prayer potion": 10, "dragon bones": 10,
                          "coins": 300000}, 3500,
                         "'bathe' restores everything; prayer drains 25% slower for 10 kills"),
    "trophy hall": (80, {"slayer": 78}, {"mahogany plank": 30, "gold bar": 10, "coins": 400000},
                    4200, "'mount' a boss you have beaten 25 times: +3% damage to it"),
    "dungeon": (83, {"hitpoints": 80, "slayer": 80},
                {"mahogany plank": 40, "adamant bar": 20, "coins": 750000}, 5600,
                "keeps three monsters you choose at home ('dungeon')"),
    "rune altar": (86, {"runecrafting": 80},
                   {"mahogany plank": 30, "rune essence": 1000, "coins": 500000}, 4200,
                   "'craftrune <rune>' makes any rune you know, at home"),
    "boss portals": (89, {"magic": 85, "runecrafting": 75},
                     {"mahogany plank": 40, "law rune": 500, "coins": 1500000}, 5600,
                     "'portal <boss>' opens the way to bosses you have beaten 10 times"),
    "ring workbench": (92, {"crafting": 88, "smithing": 85},
                       {"mahogany plank": 40, "diamond": 10, "coins": 2000000}, 5600,
                       "'fuse' two rings into one that does both jobs"),
    "hall of mastery": (95, {"any": 5},
                        {"mahogany plank": 60, "gold bar": 20, "coins": 5000000}, 8400,
                        "+5% XP in every skill, for good"),
}
MASTERY_LEVEL = 90
NEST_ACTIONS, NEST_CAP = 60, 5
MOUNT_KILLS, MOUNT_COST = 25, 50_000
PORTAL_KILLS = 10
DUNGEON_KILLS = 25
DUNGEON_COST = {"easy": 2_000, "medium": 10_000, "hard": 50_000, "elite": 150_000}
FUSE_COST = 100_000

add_item("fused ring", 1, members=True, no_ge=True, equip={"slot": "ring"})
EFFECT_NOTES["fused ring"] = "two rings in one. 'unfuse' at home parts them"


def _has_upgrade(p, name):
    return name in (getattr(p, "house", None) or ())


def _home(p):
    if not getattr(p, "home", None):
        p.home = {"nests_at": 0, "monsters": [], "mounted": [], "fused": []}
    return p.home


def _room_view(p):
    """The room as THIS player finds it: their own house has what they built."""
    r = ROOMS[p.location]
    if p.location != "your_house" or not getattr(p, "house", None):
        return r
    r = dict(r)
    if _has_upgrade(p, "garden"):
        r["patches"] = ["allotment", "herb"]
    if _has_upgrade(p, "fish pond"):
        r["fish_tools"] = ["net", "rod", "fly", "cage", "harpoon", "reef", "vessel",
                           "deep", "dark"]
    if _has_upgrade(p, "vault"):
        r["bank"] = r["ge"] = True
    if _has_upgrade(p, "forge"):
        r["furnace"] = True
    for built, flag in (("workbench", "anvil"), ("kitchen range", "range"),
                        ("chapel altar", "prayer_altar")):
        if built in p.house:
            r[flag] = True
    return r


def _upgrade_short(p, name):
    """What is still missing for an upgrade, as (levels, materials)."""
    lvl, skills, mats, _xp, _perk = HOUSE_UPGRADES[name]
    need = [f"construction {lvl}"] if p.base_lvl("construction") < lvl else []
    for s, n in skills.items():
        if s == "any":
            have = sum(p.base_lvl(k) >= MASTERY_LEVEL for k in SKILLS if k != "construction")
            if have < n:
                need.append(f"{n} other skills at {MASTERY_LEVEL} ({have}/{n})")
        elif p.base_lvl(s) < n:
            need.append(f"{s} {n}")
    return need, [f"{q - p.count(i):,} more {i}" for i, q in mats.items() if not p.has(i, q)]


def cmd_upgrades(p, arg):
    want = arg.strip().lower()
    name = next((n for n in HOUSE_UPGRADES if want and want in n), None)
    if want and not name:
        say("No such upgrade. 'upgrades' lists them.", "grey")
        return
    if name:
        lvl, skills, mats, xp, perk = HOUSE_UPGRADES[name]
        banner(name.title(), color="brown", line_color="brown")
        say(f"  {perk[0].upper() + perk[1:]}.", "bcyan")
        if _has_upgrade(p, name):
            say("  Built.", "bgreen")
            return
        print("  Materials: " + ", ".join(f"{q:,} {i}" for i, q in mats.items()))
        need, short = _upgrade_short(p, name)
        say("  Still needs: " + ", ".join(need + short) + "." if need + short
            else f"  Ready: 'build {name}' at home.", "byellow" if need + short else "bgreen")
        return
    banner("House upgrades", color="brown", line_color="brown")
    for n, (lvl, skills, _m, _x, perk) in HOUSE_UPGRADES.items():
        need, short = _upgrade_short(p, n)
        others = ", ".join(f"{s} {v}" if s != "any" else f"{v} other skills at {MASTERY_LEVEL}"
                           for s, v in skills.items())
        print("  " + (paint("✓ ", "bgreen") if _has_upgrade(p, n) else "  ")
              + paint(n, "grey" if _has_upgrade(p, n) else "bgreen" if not need else "bwhite")
              + paint(f"  {lvl}, {others}", "grey"))
        print("      " + paint(perk, "bcyan"))
    say("  Green names are ones your levels allow. 'upgrades <name>' shows the "
        "cost, 'build <name>' builds it.", "grey")


_build_furniture = cmd_build


def cmd_build(p, arg):                              # noqa: F811 (wraps prior)
    want = arg.strip().lower()
    name = want if want in HOUSE_UPGRADES else None
    if want and not name and not any(want in f for f in FURNITURE):
        name = next((n for n in HOUSE_UPGRADES if want in n), None)
    if not name:
        r = _build_furniture(p, arg)
        if not want and not _QUIET and p.location == "your_house":
            say("  'upgrades' lists twenty bigger projects.", "grey")
        return r
    if not getattr(p, "members", False) or p.location != "your_house":
        return _build_furniture(p, "crude chair")     # says why not
    if _has_upgrade(p, name):
        say(f"You already have the {name}.", "grey")
        return
    need, short = _upgrade_short(p, name)
    if need or short:
        say(f"For the {name} you still need: " + ", ".join(need + short) + ".", "byellow")
        return
    if not p.find_tool("hammer"):
        say("You need a hammer.", "byellow")
        return
    _lvl, _skills, mats, xp, perk = HOUSE_UPGRADES[name]
    for i, q in mats.items():
        p.take(i, q)
    p.house.append(name)
    if name == "bird table":
        _home(p)["nests_at"] = getattr(p, "actions", 0)
    if not _QUIET:
        banner(f"Built: {name}", color="gold", line_color="brown")
    say(f"Now you have: {perk}.", "bgreen")
    p.gain_xp("construction", _plank_xp(p, xp))
    return True


def _need_home(p, upgrade):
    """True (and says why) when an upgrade's command cannot be used here."""
    if not _has_upgrade(p, upgrade):
        say(f"You need the {upgrade} for that ('upgrades {upgrade}').", "byellow")
    elif p.location != "your_house":
        say(f"The {upgrade} is at your house.", "byellow")
    else:
        return False
    return True


# --- bird table, pantry, pool, servant ----------------------------------------
def _nests_ready(p):
    if not _has_upgrade(p, "bird table"):
        return 0
    return min(NEST_CAP, (getattr(p, "actions", 0) - _home(p)["nests_at"]) // NEST_ACTIONS)


def cmd_nests(p, _a):
    if _need_home(p, "bird table"):
        return
    n = _nests_ready(p)
    if not n:
        left = NEST_ACTIONS - (getattr(p, "actions", 0) - _home(p)["nests_at"])
        say(f"No nests yet. The next is about {left} actions away.", "grey")
        return
    _home(p)["nests_at"] = getattr(p, "actions", 0)
    for _ in range(n):
        _birds_nest(p)


def _meals(p):
    return [f for f in _foods(p) if ITEMS[f]["heal"] >= 12 and not ITEMS[f].get("potion")]


def cmd_feast(p, _a):
    if _need_home(p, "pantry"):
        return
    if p.hp >= p.max_hp + 10:
        say("You couldn't eat another bite.", "grey")
        return
    meals = _meals(p)
    if not meals:
        say("You need a proper meal: lobster or better.", "byellow")
        return
    p.take(meals[-1])                       # the plainest meal that will do
    p.hp = p.max_hp + 10
    say(f"You feast on the {meals[-1]}. Health {p.hp}/{p.max_hp}: the extra 10 "
        "lasts until you lose it.", "bgreen")


def cmd_bathe(p, _a):
    if _need_home(p, "restoration pool"):
        return
    p.hp = max(p.hp, p.max_hp)
    p.prayer_points = p.prayer_max()
    p.run_energy = p.spec_energy = 100
    p.stat_drain, p.poison = {}, 0
    p.blessed = 10
    say("The water takes it all: health, prayer, energy, special attack. For "
        "your next 10 kills, prayer drains 25% slower.", "bgreen")


def cmd_servant(p, arg):
    if _need_home(p, "servant"):
        return
    want = arg.strip().lower()
    logs = [l for l in _SAW if p.has(l) and (want in ("", "all") or want in l)]
    if not logs:
        say("Your servant saws: " + ", ".join(_SAW) + ". You have none of those.", "byellow")
        return
    done = False
    for l in logs:
        plank, fee = _SAW[l]
        fee = -(-fee * 11 // 10)
        n = min(p.count(l), p.count("coins") // fee)
        if not n:
            say(f"The servant wants {fee} coins for each of the {l}.", "byellow")
            continue
        p.take(l, n)
        p.take("coins", n * fee)
        p.add(plank, n)
        done = True
        say(f"Your servant returns with {n:,} {plank}s. (-{n * fee:,} coins)", "bgreen")
    return True if done else None


# --- fletching bench ------------------------------------------------------------
# ammo: (level, bar, how many it makes, xp for the lot). Arrows also take one
# log for the shafts; each piece takes a feather. XP is Old School's, with the
# shafts and headless arrows included.
FLETCH_AMMO = {
    "bronze arrow": (1, "bronze bar", 15, 40), "iron arrow": (15, "iron bar", 15, 57.5),
    "steel arrow": (30, "steel bar", 15, 95), "mithril arrow": (45, "mithril bar", 15, 132.5),
    "adamant arrow": (60, "adamant bar", 15, 170), "rune arrow": (75, "rune bar", 15, 207.5),
    "adamant bolts": (61, "adamant bar", 10, 70), "runite bolts": (69, "rune bar", 10, 100),
}


def _ammo_mats(ammo):
    _lvl, bar, n, _xp = FLETCH_AMMO[ammo]
    return {bar: 1, "feather": n, **({"logs": 1} if "arrow" in ammo else {})}


_fletch_bows = cmd_fletch


def cmd_fletch(p, arg):                             # noqa: F811 (wraps prior)
    name = arg.strip().lower()
    name = name[:-1] if name.endswith("arrows") else name
    if name in FLETCH_AMMO:
        if _need_home(p, "fletching bench"):
            return
        lvl, _bar, n, xp = FLETCH_AMMO[name]
        if p.lvl("fletching") < lvl:
            say(f"You need Fletching level {lvl} to make {name}.", "byellow")
            return
        mats = _ammo_mats(name)
        short = [f"{q - p.count(i)} more {i}" for i, q in mats.items() if not p.has(i, q)]
        if short:
            say(f"For {n} {name} you still need: " + ", ".join(short) + ".", "byellow")
            return
        for i, q in mats.items():
            p.take(i, q)
        p.add(name, n)
        say(f"You make {n} {name}.", "bcyan")
        p.gain_xp("fletching", xp)
        return True
    before = dict(p.inventory)
    made = _fletch_bows(p, arg)
    if made and _house_perk(p, "fletching bench") and random.random() < 0.10:
        for i, q in before.items():
            if p.count(i) < q:
                p.add(i, q - p.count(i))
        say("The bench wastes nothing: your materials are intact.", "bgreen")
    if not name and _house_perk(p, "fletching bench"):
        say("At the bench: " + ", ".join(FLETCH_AMMO) + ".", "bcyan")
    return made


# --- training dummies -----------------------------------------------------------
def _hit_odds(p, m):
    """(hit chance, max hit) for the player as they stand, using nothing up."""
    q = copy.copy(p)
    q.inventory, q.equipment, q.skills = dict(p.inventory), dict(p.equipment), dict(p.skills)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        atk = _player_attack(q, m)
    if not atk:
        return None, " ".join(strip_ansi(out.getvalue()).split())
    kind, atype, att, top = atk
    att, top = _attack_mods(q, m, kind, att, top)
    foe = (m["defence"] + 9) * (m.get("dbonus", {}).get(atype, 0) + 64)
    return _accuracy(att, foe), top


def cmd_dummy(p, arg):
    if _need_home(p, "training dummies"):
        return
    want = arg.strip().lower()
    name = want if want in MONSTERS else next((m for m in MONSTERS if want and want in m), None)
    if not name:
        say("'dummy <monster>', for example 'dummy hellhound'.", "grey")
        return
    m = _new_monster(name)
    chance, top = _hit_odds(p, m)
    if chance is None:
        say(top, "byellow")
        return
    each = chance * top / 2
    say(f"Against the {name}, as you are now ({p.style}):", "brown")
    print(f"  Hit chance {chance:.0%}, max hit {top}, about {each:.1f} damage a turn.")
    if each > 0:
        print(f"  It has {m['hp']} health, so about {max(1, round(m['hp'] / each)):,} turns. "
              f"Its max hit is {m['max_hit']}.")


# --- trophy hall, dungeon, boss portals --------------------------------------------
def _pick_boss(want, pool):
    return want if want in pool else next((b for b in pool if want and want in b), None)


def cmd_mount(p, arg):
    if _need_home(p, "trophy hall"):
        return
    mounted = _home(p)["mounted"]
    ready = [b for b in MONSTERS if MONSTERS[b].get("boss")
             and _boss_kills(p, b) >= MOUNT_KILLS and b not in mounted]
    want = arg.strip().lower()
    boss = _pick_boss(want, ready)
    if not boss:
        if want:
            say(f"You need {MOUNT_KILLS} kills of a boss to mount it"
                + (", and that one is up already." if _pick_boss(want, mounted) else "."),
                "byellow")
        say("  Mounted: " + (", ".join(mounted) or "none") + ".", "brown")
        say(f"  Ready to mount, {MOUNT_COST:,} coins each: " + (", ".join(ready) or "none") + ".",
            "grey")
        return
    if not p.has("coins", MOUNT_COST):
        say(f"Mounting a trophy costs {MOUNT_COST:,} coins.", "byellow")
        return
    p.take("coins", MOUNT_COST)
    mounted.append(boss)
    say(f"The {boss} goes up on the wall. +3% damage to it from now on.", "gold", "bold")


def _trophy(p, m):
    return m.get("boss") and _has_upgrade(p, "trophy hall") \
        and m["name"] in _home(p)["mounted"]


def _keepable(p):
    wild = {m for r in ROOMS.values() for m in r.get("monsters", [])}
    log = getattr(p, "kill_log", None) or {}
    return [m for m in sorted(wild) if not MONSTERS[m].get("boss")
            and log.get(m, 0) >= DUNGEON_KILLS and m not in _home(p)["monsters"]]


def cmd_dungeon(p, arg):
    if _need_home(p, "dungeon"):
        return
    kept, want = _home(p)["monsters"], arg.strip().lower()
    if want.startswith(("remove", "free")):
        gone = _pick_boss(want.partition(" ")[2], kept)
        if not gone:
            say("Free which one? You keep: " + (", ".join(kept) or "none") + ".", "grey")
            return
        kept.remove(gone)
        say(f"You let the {gone} go.", "grey")
        return
    can = _keepable(p)
    mon = _pick_boss(want, can)
    if not mon:
        if want:
            say(f"You can keep monsters you have killed {DUNGEON_KILLS} times, but no "
                "bosses.", "byellow")
        say(f"  In your dungeon ({len(kept)}/3): " + (", ".join(kept) or "none") + ".", "brown")
        say("  You could add: " + (", ".join(can) or "nothing yet") + ".", "grey")
        say("  'dungeon <monster>' adds one, 'dungeon remove <monster>' frees one.", "grey")
        return
    cost = DUNGEON_COST.get(MONSTERS[mon].get("rank"), 50_000)
    if len(kept) >= 3:
        say("Your dungeon is full. 'dungeon remove <monster>' makes room.", "byellow")
        return
    if not p.has("coins", cost):
        say(f"Catching a {mon} costs {cost:,} coins.", "byellow")
        return
    p.take("coins", cost)
    kept.append(mon)
    say(f"A {mon} now paces your dungeon. (-{cost:,} coins)", "bgreen")


def _portal_rooms(p):
    """{name: (lair, a room next to it, the exit)} for bosses beaten enough."""
    out = {}
    for room, r in ROOMS.items():
        names = [m for m in r.get("monsters", []) if MONSTERS[m].get("boss")]
        if r.get("barrows"):
            names = ["barrows"] if any(_boss_kills(p, b) >= PORTAL_KILLS for b in BROTHERS) else []
        else:
            names = [m for m in names if _boss_kills(p, m) >= PORTAL_KILLS]
        if not names:
            continue
        door = next(((a, d) for a, x in ROOMS.items() for d, to in x["exits"].items()
                     if to == room), None)
        # a lair you dig or squeeze into has no door: (None, None)
        out.update({n: (room, *(door or (None, None))) for n in names})
    return out


def cmd_portal(p, arg):
    if _need_home(p, "boss portals"):
        return
    ways, want = _portal_rooms(p), arg.strip().lower()
    boss = _pick_boss(want, ways)
    if not boss:
        if want:
            say(f"The portal only finds bosses you have beaten {PORTAL_KILLS} times.", "byellow")
        say("  Open to: " + (", ".join(ways) or "none yet") + ".", "bmagenta")
        return
    lair, beside, way = ways[boss]
    if not beside:
        if not _door_open(p, lair):
            say("The portal shows the lair, but it is closed to you.", "byellow")
            return
        p.location = lair
        cmd_look(p, "")
        return
    p.location = beside               # through the real door: its lock, key,
    cmd_go(p, way)                    # kill count and fee all still apply
    if p.location != lair:
        p.location = "your_house"


# --- ring workbench --------------------------------------------------------------
def _ring(p, name):
    """Is this ring being worn, alone or as half of a fused ring?"""
    worn = p.equipment.get("ring")
    return worn == name or (worn == "fused ring" and name in _home(p)["fused"])


def _spend_ring(p, name):
    """A one-use ring breaks. The other half of a fused ring stays on."""
    worn, p.equipment["ring"] = p.equipment.get("ring"), None
    if worn == "fused ring":
        rest = [r for r in _home(p)["fused"] if r != name]
        _home(p)["fused"] = []
        p.equipment["ring"] = rest[0] if rest else None


def cmd_fuse(p, arg):
    if _need_home(p, "ring workbench"):
        return
    rings = [i for i in p.inventory if i != "fused ring"
             and (ITEMS.get(i, {}).get("equip") or {}).get("slot") == "ring"]
    parts = [x.strip() for x in re.split(r"\s+(?:with|and|to)\s+|\s*[,+]\s*", arg.lower()) if x.strip()]
    picks = [_pick_boss(x, rings) for x in parts]
    if len(picks) != 2 or None in picks or picks[0] == picks[1]:
        say("'fuse <ring> with <ring>': two different rings from your pack, for "
            f"{FUSE_COST:,} coins. You carry: " + (", ".join(rings) or "none") + ".", "grey")
        return
    if _home(p)["fused"]:
        say("You already have a fused ring. 'unfuse' it first.", "byellow")
        return
    if not p.has("coins", FUSE_COST):
        say(f"Fusing costs {FUSE_COST:,} coins.", "byellow")
        return
    p.take("coins", FUSE_COST)
    for i in picks:
        p.take(i)
    _home(p)["fused"] = picks
    p.add("fused ring")
    say(f"The {picks[0]} and the {picks[1]} close into one. 'equip fused ring'.", "gold", "bold")


def cmd_unfuse(p, _a):
    if _need_home(p, "ring workbench"):
        return
    rings = _home(p)["fused"]
    if not rings:
        say("You have no fused ring.", "grey")
        return
    if p.equipment.get("ring") == "fused ring":
        p.equipment["ring"] = None
    p.inventory.pop("fused ring", None)
    p.bank.pop("fused ring", None)
    for i in rings:
        p.add(i)
    _home(p)["fused"] = []
    say("The ring parts into " + " and ".join(rings) + ".", "bgreen")


HANDLERS.update({"upgrades": cmd_upgrades, "upgrade": cmd_upgrades, "build": cmd_build,
                 "nests": cmd_nests, "feast": cmd_feast, "bathe": cmd_bathe,
                 "servant": cmd_servant, "fletch": cmd_fletch, "string": cmd_fletch,
                 "dummy": cmd_dummy, "mount": cmd_mount, "dungeon": cmd_dungeon,
                 "portal": cmd_portal, "fuse": cmd_fuse, "unfuse": cmd_unfuse})
# commands that only list things when typed alone
_HOME_LISTS = ("upgrades", "upgrade", "mount", "dungeon", "portal")


def _home_actions(p):
    """Page buttons for whatever the player has built, one group per room so
    that they wrap on a narrow screen."""
    acts = [("projects", "Upgrades", "upgrades")]
    if _nests_ready(p):
        acts.append(("bird table", f"Nests ({_nests_ready(p)})", "nests"))
    if _has_upgrade(p, "restoration pool"):
        acts.append(("pool", "Bathe", "bathe"))
    if _has_upgrade(p, "pantry") and _meals(p) and p.hp < p.max_hp + 10:
        acts.append(("pantry", "Feast", "feast"))
    if _has_upgrade(p, "servant") and any(p.has(l) for l in _SAW):
        acts.append(("servant", "Saw logs", "servant"))
    if _has_upgrade(p, "rune altar") and p.has("rune essence"):
        acts.append(("rune altar", "Craft", "craftrune all"))
    if _has_upgrade(p, "cape rack"):
        acts.append(("cape rack", "Hang capes" if any(p.has(f"{s} cape") for s in SKILLS)
                     else "Look", "rack all" if any(p.has(f"{s} cape") for s in SKILLS)
                     else "rack"))
    out = [{"name": n, "kind": "service", "actions": [{"label": l, "cmd": c}]}
           for n, l, c in acts]
    if _has_upgrade(p, "boss portals"):
        out += [{"name": b, "kind": "service", "actions": [{"label": "Portal", "cmd": f"portal {b}"}]}
                for b in _portal_rooms(p)]
    return out
# ===========================================================================
#  TWO-HANDED WEAPONS  (both hands or none — no shield alongside these)
# ===========================================================================
_TWO_HANDED = [
    # every bow needs a draw arm (crossbows are one-handed, bar Karil's)
    "shortbow", "longbow", "oak shortbow", "oak longbow", "willow shortbow",
    "willow longbow", "maple shortbow", "maple longbow", "yew shortbow",
    "yew longbow", "magic shortbow", "magic longbow", "karil's crossbow",
    # great weapons
    "bandos godsword", "armadyl godsword", "zamorak godsword",
    "saradomin godsword", "dharok's greataxe", "guthan's warspear",
    "torag's hammers", "verac's flail", "zamorakian spear",
    "saradomin sword", "granite maul", "hill giant club",
    "abyssal bludgeon",
]
for _n in _TWO_HANDED:
    if _n in ITEMS and ITEMS[_n].get("equip"):
        ITEMS[_n]["equip"]["two_handed"] = True


# ===========================================================================
#  DESCRIPTION POLISH  (rooms that accumulated bolted-on hints get rewritten
#  as one clean paragraph — keep every 'keyword' players need)
# ===========================================================================
for _room, _desc in {
    "draynor_village": (
        "A run-down village where willows lean over the riverbank and "
        "fishing spots bubble in the shallows. Morgan looks terrified, "
        "Aggie's cauldron reeks, the Wise Old Man watches from his doorway, "
        "and a seed stall does quiet business in the market. A squat jail "
        "stands at the edge of town ('jail'), and the manor looms north."),
    "falador_square": (
        "The white-walled heart of Asgarnia. Doric the dwarf works his "
        "forge near the square, the White Knights' Castle rises north "
        "('castle'), Falador Park lies just beyond ('park'), and a mine "
        "shaft drops away to the south."),
    "port_sarim": (
        "A busy port smelling of tar and fish. Klarense tends the Lady "
        "Lumbridge at her mooring, boats run south to Karamja, and the "
        "fishing shop serves the docks. Mudskipper Point lies along the "
        "coast ('point')."),
    "edgeville": (
        "A frontier town on the Wilderness' doorstep, with a bank, a "
        "furnace, and old yews south of the wall. Vannaka the Slayer "
        "Master takes names here, Oziach's shabby hut sits by the river "
        "('hut'), and a dungeon mouth gapes below ('down'). North, past "
        "the ditch, the law runs out."),
    "varrock_east_bank": (
        "A bank on Varrock's east side. The road north leads to the Grand "
        "Exchange, standing stones rise to the north-east ('altar'), and "
        "the long road east runs for the River Salve and Paterdomus."),
    "karamja_port": (
        "A tropical island port under swaying banana palms ('pick'). The "
        "dock heaves with lobster pots and harpoon fishers, a volcano "
        "smokes inland ('volcano'), and Brimhaven lies east along the "
        "coast."),
    "rimmington": (
        "A small mining village with Doric's spare anvil and a scatter of "
        "copper, tin, iron and clay rocks. Your house plot sits west of "
        "the village ('house'), and the sealed ruin of Melzar's Maze "
        "stands to the north ('maze')."),
    "grand_exchange": (
        "Traders from across Gielinor shout prices under the great arches. "
        "A bank is on site, and a sawmill creaks just north ('mill')."),
    "monastery": (
        "A peaceful monastery where monks tend the altar — and their "
        "pockets jingle with coin. A path climbs toward the Mind Altar "
        "('altar'), and to the north the Black Knights' Fortress glowers "
        "on Ice Mountain ('fortress')."),
    "deep_wilderness": (
        "The lawless wastes stretch to the horizon. Dark warriors, giants "
        "and green dragons roam the blasted ground, an agility course "
        "sways over a ravine ('course'), the Chaos Temple squats to the "
        "north ('temple'), a frozen chasm yawns where the God Wars rage "
        "below ('chasm') — and west, the warlords keep their lairs "
        "('wastes')."),
    "ardougne": (
        "A grand split city. Market stalls line the square — baked goods, "
        "silk, glittering gems — pickpockets work the crowds, and paladins "
        "patrol the palace walls. Tilled farming patches sit north of the "
        "market, and hunting grounds stretch south. Baxtorian Falls "
        "thunders upriver ('falls'), the Tree Gnome Stronghold rises west "
        "('gnome'), and walled Yanille guards the far road ('yanille'). "
        "(members)"),
    "lumbridge_church": (
        "A quiet stone church where Father Aereck tends the altar and "
        "prayers are restored. Ancient yews shade the graveyard out back."),
}.items():
    ROOMS[_room]["desc"] = _desc


if __name__ == "__main__":
    main()
# ===========================================================================
#  ANIMAL MAGNETISM: Ava's ammo-saving backpacks
# ===========================================================================
# Requirements, stats and upgrade costs follow Old School RuneScape. A few of
# the original quest's errands are shortened.

# device: (ranged level, share of ammo saved)
add_item("ava's attractor", 999, members=True, no_ge=True, equip={
    "slot": "cape", "arange": 2, "ammo_save": 0.60,
    "req": {"ranged": 30}, "quest": "animal_magnetism"})
add_item("ava's accumulator", 999, members=True, no_ge=True, equip={
    "slot": "cape", "arange": 4, "dslash": 1, "dmagic": 4, "ammo_save": 0.72,
    "req": {"ranged": 50}, "quest": "animal_magnetism"})
add_item("ava's assembler", 4999, members=True, no_ge=True, equip={
    "slot": "cape", "arange": 8, "rstr": 2, "dstab": 1, "dslash": 1,
    "dcrush": 1, "dmagic": 8, "drange": 2, "ammo_save": 0.80,
    "req": {"ranged": 70}, "quest": "animal_magnetism"})
for _i in ("ava's attractor", "ava's accumulator", "ava's assembler"):
    EFFECT_NOTES[_i] = (f"keeps {ITEMS[_i]['equip']['ammo_save']:.0%} of the "
                        "arrows and bolts you fire")
for _i, _note in {
        "undead chicken": "it glares. Ava wants two",
        "bar magnet": "five iron bars, all pointing the same way",
        "blessed axe": "cuts wood that will not stay dead",
        "undead twigs": "they wriggle",
        "research notes": "a grid of nine buttons, A to I. 'translate' reads it"}.items():
    add_item(_i, 1, no_ge=True)
    EFFECT_NOTES[_i] = _note

ALL_QUESTS["animal_magnetism"] = "Animal Magnetism"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["animal_magnetism"] = 1
QUEST_STARTS["animal_magnetism"] = "Ava, Draynor Manor"
NPC_NAMES.update({"animal_magnetism": "Ava", "am_malcolm": "Malcolm",
                  "am_witch": "the Witch"})
QUEST_HINTS["animal_magnetism"] = {
    "chickens": "Ava needs 2 undead chickens. Malcolm keeps them near Port "
                "Phasmatys, and wants 4 bones",
    "magnet": "bring the Witch in Draynor Manor 5 iron bars and a hammer",
    "axe": "Turael in Taverley can bless a mithril axe. Bring a holy symbol",
    "twigs": "chop the undead tree at Draynor Manor ('chop undead tree') and "
             "take the twigs to Ava",
    "notes": "work out Ava's notes ('translate' reads them)",
    "pattern": "bring Ava 1 leather for the harness",
}


def _npcs(room):
    now = ROOMS[room].get("npc") or []
    return now if isinstance(now, list) else [now]


ROOMS["draynor_manor"]["npc"] = _npcs("draynor_manor") + ["animal_magnetism", "am_witch"]
ROOMS["port_phasmatys"]["npc"] = _npcs("port_phasmatys") + ["am_malcolm"]

_AM_SKILLS = {"slayer": 18, "crafting": 19, "ranged": 30, "woodcutting": 35}
_AM_QUESTS = ("restless_ghost", "ernest_chicken", "priest_in_peril")


def _am_stage(p, stage=None):
    if stage:
        p.quests["animal_magnetism"] = stage
        say("  (Next: " + QUEST_HINTS["animal_magnetism"][stage] + ".)", "grey")
    return _q(p, "animal_magnetism")


def talk_ava(p):
    stage = _am_stage(p)
    if stage == "complete":
        return cmd_ava(p, "")
    if stage == "not_started":
        if not getattr(p, "members", False):
            say("Ava: \"Members only, I'm afraid. ('membership' unlocks it.)\"", "bmagenta")
            return
        short = [f"{s} {n}" for s, n in _AM_SKILLS.items() if p.base_lvl(s) < n] \
            + [ALL_QUESTS[q] for q in _AM_QUESTS if _q(p, q) != "complete"]
        if short:
            say("Ava: \"I have an idea for something wonderful, but not for a "
                "beginner. Come back with: " + ", ".join(short) + ".\"", "bmagenta")
            return
        banner("Quest Start: Animal Magnetism", color="purple", line_color="bmagenta")
        say("Ava: \"Picture a backpack that catches your arrows after you "
            "fire them. I need something undead to power it. Chickens are "
            "small. Bring me two.\"")
        _am_stage(p, "chickens")
    elif stage == "chickens" and p.has("undead chicken", 2):
        p.take("undead chicken", 2)
        say("Ava: \"Perfectly horrid! Now a magnet. The Witch next door knows "
            "how to make one.\"")
        _am_stage(p, "magnet")
    elif stage == "magnet" and p.has("bar magnet"):
        p.take("bar magnet")
        say("Ava: \"Strong. Next I want wood from the undead tree outside, but "
            "no normal axe will hold its edge. Turael could bless one.\"")
        _am_stage(p, "axe")
    elif stage == "twigs" and p.has("undead twigs"):
        p.take("undead twigs")
        p.add("research notes")
        say("Ava: \"Still moving, good. These notes say which buttons to press "
            "on the device. I can't make sense of them. Can you?\"")
        _am_stage(p, "notes")
    elif stage == "pattern" and p.has("leather"):
        p.take("leather")
        if p.has("blessed axe"):
            p.take("blessed axe")
        p.quests["animal_magnetism"] = "complete"
        gift = "ava's accumulator" if p.base_lvl("ranged") >= 50 else "ava's attractor"
        p.add(gift)
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Animal Magnetism", color="byellow", line_color="gold")
        say(f"Ava straps the clucking device to your back. You receive {gift}: "
            f"{EFFECT_NOTES[gift]}. 'equip {gift}' wears it.", "bgreen")
        for skill, xp in (("crafting", 1000), ("fletching", 1000),
                          ("slayer", 1000), ("woodcutting", 2500)):
            p.gain_xp(skill, xp)
    else:
        say("Ava: \"Not yet: " + QUEST_HINTS["animal_magnetism"][stage] + ".\"")


def talk_malcolm(p):
    if _am_stage(p) != "chickens" or p.has("undead chicken", 2):
        say("Malcolm: \"Mind the chickens. They're dead, but they still peck.\"")
    elif not p.has("bones", 4):
        say(f"Malcolm: \"Two chickens? Four bones, for the Ectofuntus.\" "
            f"({p.count('bones')}/4 bones)")
    else:
        p.take("bones", 4)
        p.add("undead chicken", 2)
        say("Malcolm stuffs two undead chickens into your pack. They object. "
            "(-4 bones)", "bgreen")


def talk_am_witch(p):
    if _am_stage(p) != "magnet" or p.has("bar magnet"):
        say("The Witch: \"Experiments, dear. Don't touch anything.\"")
    elif not p.has("iron bar", 5) or not p.find_tool("hammer"):
        say("The Witch: \"For a magnet I need five iron bars and a hammer.\" "
            f"({p.count('iron bar')}/5 iron bars)")
    else:
        p.take("iron bar", 5)
        p.add("bar magnet")
        say("The Witch lines the bars up with north and you hammer until they "
            "pull at your buckles. You have a bar magnet.", "bgreen")


_turael_tasks = QUEST_TALK["turael"]


def talk_turael_axe(p):
    if _am_stage(p) != "axe":
        return _turael_tasks(p)
    if not p.has("mithril axe") or not (
            p.has("holy symbol") or p.equipment.get("amulet") == "holy symbol"):
        say("Turael: \"Ava's tree? Bring me a mithril axe, and a holy symbol "
            "to bless it with. Meanwhile...\"")
        return _turael_tasks(p)
    p.take("mithril axe")
    p.add("blessed axe")
    say("Turael murmurs over the axe until it glows. The holy symbol is yours "
        "to keep. (-1 mithril axe, +1 blessed axe)", "bgreen")
    _am_stage(p, "twigs")


QUEST_TALK.update({"animal_magnetism": talk_ava, "am_malcolm": talk_malcolm,
                   "am_witch": talk_am_witch, "turael": talk_turael_axe})

_chop_living = cmd_chop


def cmd_chop(p, arg):                               # noqa: F811 (wraps prior)
    if p.location != "draynor_manor" or "undead" not in (arg.lower() or "undead"):
        return _chop_living(p, arg)
    if _am_stage(p) != "twigs" or p.has("undead twigs"):
        say("The undead tree creaks. You have no reason to cut it.", "grey")
        return
    if not p.has("blessed axe"):
        say("Your axe bounces off. Only a blessed axe will bite.", "byellow")
        return
    p.add("undead twigs")
    say("The blessed axe bites. You gather some undead twigs.", "bgreen")
    p.gain_xp("woodcutting", 25)
    return True


HANDLERS["chop"] = cmd_chop

# --- Ava's notes: three of nine buttons ----------------------------------------
_AM_ANSWER = frozenset("BFG")


def cmd_translate(p, arg):
    if _am_stage(p) != "notes" or not p.has("research notes"):
        say("You have nothing to translate.", "grey")
        return
    guess = [c for c in arg.upper() if c.isalpha()]
    if not guess:
        banner("Ava's research notes", color="purple", line_color="bmagenta")
        for row in ("A B C", "D E F", "G H I"):
            print("      " + paint(row, "byellow"))
        say("  Press exactly three buttons.")
        say("  One in every row, and one in every column.")
        say("  Exactly one of the three is a corner, and it is in the bottom row.")
        say("  D stays up.")
        say("  'translate ABC' presses A, B and C.", "grey")
        return
    if frozenset(guess) != _AM_ANSWER or len(guess) != 3:
        say("The device clucks and spits the buttons back out. That isn't it.", "byellow")
        return
    p.take("research notes")
    say("The buttons stay down and the device hums. Ava claps. \"Now it only "
        "needs a harness.\"", "bgreen")
    _am_stage(p, "pattern")
    return True


HANDLERS["translate"] = cmd_translate

# --- the devices, once the quest is done -----------------------------------------
# device: (ranged level, arrows, how many, older device, coins instead of it)
AVA_DEVICES = {
    "attractor": (30, None, 0, None, 999),
    "accumulator": (50, "steel arrow", 75, "ava's attractor", 999),
    "assembler": (70, "mithril arrow", 75, "ava's accumulator", 4999),
}


def _ava_short(p, which):
    """What is still missing for a device, as a list."""
    lvl, arrow, n, old, coins = AVA_DEVICES[which]
    short = [f"ranged {lvl}"] if p.base_lvl("ranged") < lvl else []
    if arrow and not p.has(arrow, n):
        short.append(f"{n - p.count(arrow)} more {arrow}s")
    if which == "assembler":
        if _q(p, "dragon_slayer_2") != "complete":
            short.append("Dragon Slayer II")
        if not p.has("vorkath's head"):
            short.append("Vorkath's head")
    if not (old and (p.has(old) or p.equipment.get("cape") == old)) \
            and not p.has("coins", coins):
        short.append(f"{coins:,} coins" + (f" or {old}" if old else ""))
    return short


def cmd_ava(p, arg):
    if p.location != "draynor_manor":
        say("Ava works in Draynor Manor.", "grey")
        return
    if _am_stage(p) != "complete":
        return talk_ava(p)
    which = next((d for d in AVA_DEVICES if arg.strip() and
                  arg.lower().replace("ava's", "").strip() in d), None)
    if not which:
        say("Ava: \"What can I build you?\"")
        for d in AVA_DEVICES:
            lvl, arrow, n, old, coins = AVA_DEVICES[d]
            cost = (["Vorkath's head"] if d == "assembler" else []) \
                + ([f"{n} {arrow}s"] if arrow else []) \
                + [f"{old} or {coins:,} coins" if old else f"{coins:,} coins"]
            keeps = ITEMS["ava's " + d]["equip"]["ammo_save"]
            print("  " + paint(f"{d:12}", "bwhite") + paint(
                f"ranged {lvl}, keeps {keeps:.0%}", "bcyan") + "  " + paint(" + ".join(cost), "grey"))
        say("  'ava accumulator' or 'ava assembler' makes one.", "grey")
        return
    short = _ava_short(p, which)
    if short:
        say(f"Ava: \"For the {which} I still need: " + ", ".join(short) + ".\"", "byellow")
        return
    _lvl, arrow, n, old, coins = AVA_DEVICES[which]
    if arrow:
        p.take(arrow, n)
    if which == "assembler":
        p.take("vorkath's head")
    worn = old and p.equipment.get("cape") == old
    if old and p.has(old):
        p.take(old)
        worn = False
    elif not worn:
        p.take("coins", coins)
    new = f"ava's {which}"
    if worn:
        p.equipment["cape"] = new
    else:
        p.add(new)
    say(f"Ava hands you {new}: {EFFECT_NOTES[new]}."
        + (" It goes straight on your back." if worn else ""), "bgreen")


HANDLERS["ava"] = cmd_ava


def _ava_actions(p):
    """Page buttons for the undead tree, the notes and the upgrades."""
    if p.location != "draynor_manor":
        return []
    stage, acts = _am_stage(p), []
    if stage == "twigs" and not p.has("undead twigs"):
        acts = [("Chop undead tree", "chop undead tree")]
    elif stage == "notes":
        acts = [("Read notes", "translate")]
    elif stage == "complete":
        acts = [(f"Make {d}", f"ava {d}") for d in ("accumulator", "assembler")
                if not _ava_short(p, d)]
    return [{"name": "Ava's workshop", "kind": "gather", "actions": [
        {"label": l, "cmd": c} for l, c in acts]}] if acts else []

# ===========================================================================
#  PRAYERS ABOVE 43, AND THE ANCIENT CURSES
# ===========================================================================
# The regular prayers follow Old School. The curses, and the quest that opens
# them, come from RuneScape (The Temple at Senntisten), shortened; their levels
# are RuneScape's, their strength is set for this game.
# name: (level, drain a round, {boost}, protects against)
PRAYERS.update({
    "hawk eye": (26, 0.30, {"ranged": 0.10}, None),
    "mystic lore": (27, 0.30, {"magic": 0.10, "mdmg": 0.01}, None),
    "eagle eye": (44, 0.60, {"ranged": 0.15}, None),
    "mystic might": (45, 0.60, {"magic": 0.15, "mdmg": 0.02}, None),
    "redemption": (49, 0.30, {}, None),
    "chivalry": (60, 0.60, {"attack": 0.15, "strength": 0.18, "defence": 0.20}, None),
    "piety": (70, 1.20, {"attack": 0.20, "strength": 0.23, "defence": 0.25}, None),
    "rigour": (74, 1.20, {"ranged": 0.20, "rstr": 0.23, "defence": 0.25}, None),
    "augury": (77, 1.20, {"magic": 0.25, "mdmg": 0.04, "defence": 0.25}, None),
})
_REGULAR = sorted(PRAYERS, key=lambda n: PRAYERS[n][0])
_CURSES = {
    "sap warrior": (50, 0.30, {}, None),
    "sap ranger": (52, 0.30, {}, None),
    "sap mage": (54, 0.30, {}, None),
    "sap defence": (57, 0.30, {}, None),
    "deflect magic": (65, 0.80, {}, "magic"),
    "deflect missiles": (68, 0.80, {}, "ranged"),
    "deflect melee": (71, 0.80, {}, "melee"),
    "leech attack": (74, 0.60, {"attack": 0.05}, None),
    "leech ranged": (76, 0.60, {"ranged": 0.05}, None),
    "leech magic": (78, 0.60, {"magic": 0.05}, None),
    "leech defence": (80, 0.60, {"defence": 0.05}, None),
    "leech strength": (82, 0.60, {"strength": 0.05}, None),
    "leech energy": (84, 0.60, {}, None),
    "leech special": (86, 0.60, {}, None),
    "soul split": (92, 0.80, {}, None),
    "turmoil": (95, 1.40, {"attack": 0.22, "strength": 0.26, "defence": 0.20}, None),
    "anguish": (95, 1.40, {"ranged": 0.22, "rstr": 0.26, "defence": 0.20}, None),
    "torment": (95, 1.40, {"magic": 0.28, "mdmg": 0.06, "defence": 0.20}, None),
}
_BOOKS = {**{n: PRAYERS[n] for n in _REGULAR}, **_CURSES}
PRAYERS.clear()
PRAYERS.update(_BOOKS)
# what each one takes from the monster: up to 10%, 1% more every hit you land
_FOE = {"sap warrior": "melee", "sap ranger": "ranged", "sap mage": "magic",
        "sap defence": "defence", "leech attack": "attack", "leech ranged": "attack",
        "leech magic": "attack", "leech defence": "defence",
        "leech strength": "max_hit", "turmoil": "defence", "anguish": "defence",
        "torment": "defence"}
_OVERHEAD = {n for n, v in PRAYERS.items() if v[3]} | {"redemption", "soul split"}
_BIG = {"turmoil", "anguish", "torment"}
_PRAYER_WORDS = {
    "redemption": "below 10% health, heals and uses all your prayer points",
    "sap warrior": "melee monsters lose up to 10% accuracy",
    "sap ranger": "ranged monsters lose up to 10% accuracy",
    "sap mage": "magic monsters lose up to 10% accuracy",
    "sap defence": "the monster loses up to 10% defence",
    "leech energy": "each hit gives 1 run energy",
    "leech special": "each hit gives 2 special energy",
    "soul split": "heals a quarter of the damage you deal",
}


def _prayer_book(p):
    return getattr(p, "prayer_book", "normal")


def _in_book(p, name):
    return (name in _CURSES) == (_prayer_book(p) == "curses")


def _prayer_words(name):
    _lvl, _drain, boost, prot = PRAYERS[name]
    words = [f"+{v * 100:.0f}% " + {"rstr": "ranged damage", "mdmg": "magic damage",
                                    "ranged": "ranged" if "rstr" in boost else
                                    "ranged and its damage"}.get(k, k)
             for k, v in boost.items()]
    if prot:
        words.append(f"halves {prot} damage" + (", and sends a tenth of it back"
                                                if name in _CURSES else ""))
    if name.startswith("leech") and boost:
        words.append("grows to +10% as you hit, and takes 10% from the monster")
    if name in _BIG:
        words.append("the monster loses up to 10% defence")
    return ", ".join(words) or _PRAYER_WORDS[name]


def _prayers_clash(a, b):
    """Two prayers that cannot run together: the newer one wins."""
    kind = lambda n: "big" if n in _BIG else n.split()[0]
    return (a in _OVERHEAD and b in _OVERHEAD) \
        or bool(set(PRAYERS[a][2]) & set(PRAYERS[b][2])) \
        or (kind(a) != kind(b) and {kind(a), kind(b)} <= {"sap", "leech", "big"})


def _swap_prayer_book(p, want):
    if _q(p, "temple_senntisten") != "complete":
        say("You only know the regular prayers. (Quest: The Temple at Senntisten, "
            "Ali the Wise in Nardah)", "byellow")
        return
    if want == _prayer_book(p):
        say(f"You are already using {'the curses' if want == 'curses' else 'regular prayers'}.",
            "grey")
        return
    if p.location != "senntisten" and not _house_perk(p, "chapel altar"):
        say("You can change prayer books at the altar of Senntisten, or at your own "
            "chapel altar.", "byellow")
        return
    p.prayer_book, p.active_prayers = want, []
    say("You turn to " + ("the ANCIENT CURSES." if want == "curses" else "the regular prayers.")
        + " ('pray' lists them)", "bmagenta", "bold")
    return True


# --- in a fight ---------------------------------------------------------------
def _foe_cut(p, m, key):
    """The share of one of the monster's stats your curses have taken."""
    on = any(_FOE.get(n) == key for n in p.active_prayers)
    return min(0.10, 0.01 * m.get("cursed", 0)) if on else 0


_hit_plain = _resolve_player_hit


def _resolve_player_hit(p, m, acc_mult=1.0, dmg_mult=1.0):  # noqa: F811 (wraps prior)
    if _prayer_book(p) != "curses" or not p.active_prayers:
        return _hit_plain(p, m, acc_mult, dmg_mult)
    p.leeched = min(5, m.get("cursed", 0)) / 100
    guard, before = m["defence"], m["cur"]
    m["defence"] = low = int(guard * (1 - _foe_cut(p, m, "defence")))
    r = _hit_plain(p, m, acc_mult, dmg_mult)
    if m["defence"] == low:             # a boss that changes form keeps its new one
        m["defence"] = guard
    dealt = min(before, before - m["cur"])
    if dealt > 0:
        m["cursed"] = m.get("cursed", 0) + 1
        if "soul split" in p.active_prayers and 0 < p.hp < p.max_hp:
            heal = min(p.max_hp - p.hp, max(1, dealt // 4))
            p.hp += heal
            print("  " + paint(f"Soul Split heals you for {heal}.", "bmagenta"))
        if "leech energy" in p.active_prayers:
            p.run_energy = min(100, getattr(p, "run_energy", 100) + 1)
        if "leech special" in p.active_prayers:
            p.spec_energy = min(100, getattr(p, "spec_energy", 100) + 2)
    return r


_struck_plain = _resolve_monster_hit


def _resolve_monster_hit(p, m):                     # noqa: F811 (wraps prior)
    if not p.active_prayers:
        return _struck_plain(p, m)
    p.leeched = min(5, m.get("cursed", 0)) / 100
    was, hp, on = (m["attack"], m["max_hit"]), p.hp, list(p.active_prayers)
    cut = max(_foe_cut(p, m, "attack"), _foe_cut(p, m, _threat(m)))
    now = (int(was[0] * (1 - cut)), int(was[1] * (1 - _foe_cut(p, m, "max_hit"))))
    m["attack"], m["max_hit"] = now
    r = _struck_plain(p, m)
    if (m["attack"], m["max_hit"]) == now:
        m["attack"], m["max_hit"] = was
    lost = hp - p.hp
    if lost >= 5 and m["cur"] > 1 and any(
            n in _CURSES and PRAYERS[n][3] == _threat(m) for n in on):
        back = min(m["cur"] - 1, lost // 5)     # a tenth, before it was halved
        m["cur"] -= back
        print("  " + paint(f"Your curse sends {back} back.", "bmagenta"))
    if "redemption" in p.active_prayers and 0 < p.hp < p.max_hp * 0.10:
        heal = p.base_lvl("prayer") // 4
        p.hp = min(p.max_hp, p.hp + heal)
        p.prayer_points, p.active_prayers = 0, []
        print("  " + paint(f"Redemption heals you for {heal}. Your prayer is spent.",
                           "bmagenta", "bold"))
    return r


# ===========================================================================
#  THE TEMPLE AT SENNTISTEN (2 QP)
# ===========================================================================
for _i, _note in {"barrows icon": "taken from the last of the six brothers. It is cold",
                  "frostenhorn": "a horn of ice that does not melt"}.items():
    add_item(_i, 1, members=True, no_ge=True)
    EFFECT_NOTES[_i] = _note
_add_mob("ice demon", {"abonus": 30, "atktype": ["magic", "crush"], "att": 95, "cb": 98,
                       "dstab": 45, "dslash": 45, "dcrush": 40, "dmagic": 5, "drange": 45,
                       "def": 80, "hp": 120, "maxhit": 13, "str": 95, "weak": "magic"},
         [("coins", 500, 2000, 1.0)], members=True, rank="elite")
ROOMS.update({
    "digsite": dict(name="The Digsite",
        desc="Ropes, trenches and careful labels, east of Varrock. DR NABANIK "
             "watches one shaft and nothing else ('talk'). It goes down to a buried "
             "temple ('temple').",
        exits={"west": "varrock_east_bank", "temple": "senntisten"},
        npc="ts_nabanik", members=True),
    "senntisten": dict(name="Temple of Senntisten",
        desc="A temple under the trenches, older than Varrock. Four seals surround "
             "an altar that casts no shadow.",
        exits={"up": "digsite"}, prayer_altar=True, members=True),
    "ghorrock": dict(name="Ghorrock Fortress",
        desc="A fortress in the northern ice. A wall of ice fills the gatehouse.",
        exits={"south": "trollheim"}, members=True),
})
ROOMS["senntisten"]["qlock"] = ("temple_senntisten", ("relics", "thawed", "complete"),
                                "Dr Nabanik steps in front of the shaft. (Quest: The "
                                "Temple at Senntisten, Ali the Wise in Nardah)")
ROOMS["varrock_east_bank"]["exits"]["digsite"] = "digsite"
ROOMS["varrock_east_bank"]["desc"] += " A path leads to an excavation ('digsite')."
ROOMS["trollheim"]["exits"]["north"] = "ghorrock"
ROOMS["trollheim"]["desc"] += " A frozen road goes north to Ghorrock."
REGIONS.update({"digsite": "Varrock", "senntisten": "Varrock", "ghorrock": "Asgarnia"})
ROOMS["nardah"]["npc"] = "temple_senntisten"
ROOMS["nardah"]["desc"] += " ALI THE WISE reads in the northern house."

ALL_QUESTS["temple_senntisten"] = "The Temple at Senntisten"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["temple_senntisten"] = 2
QUEST_STARTS["temple_senntisten"] = "Ali the Wise, Nardah"
NPC_NAMES.update({"temple_senntisten": "Ali the Wise", "ts_nabanik": "Dr Nabanik"})
QUEST_HINTS["temple_senntisten"] = {
    "nabanik": "see Dr Nabanik at the Digsite, east of Varrock",
    "relics": "bring two relics to the temple below the Digsite: an icon from the "
              "Barrows brothers (defeat all six), and the Frostenhorn from Ghorrock, "
              "north of Trollheim. Ghorrock's ice needs a very hot fire",
}
QUEST_HINTS["temple_senntisten"]["thawed"] = (
    "take the Barrows icon (defeat all six brothers) and the Frostenhorn (the ice "
    "demon at Ghorrock has it) to the temple below the Digsite, then 'ritual'")
_QUEST_NEEDS["temple_senntisten"] = ["barrows icon", "frostenhorn", "yew logs"]
_QUEST_GIVES["temple_senntisten"] = ["barrows icon", "frostenhorn"]
QUEST_SPAWNS.append(("ghorrock", "ice demon",
                     lambda p: _q(p, "temple_senntisten") == "thawed"
                     and not p.has("frostenhorn")))


def talk_ali_wise(p):
    stage = _q(p, "temple_senntisten")
    if stage == "not_started":
        short = (["prayer 50"] if p.base_lvl("prayer") < 50 else []) \
            + (["Desert Treasure"] if _q(p, "desert_treasure") != "complete" else [])
        if not getattr(p, "members", False):
            say("Ali the Wise: \"Members only. ('membership' unlocks it.)\"", "bmagenta")
        elif short:
            say("Ali the Wise: \"There is an old faith under this sand. You are not "
                "ready to hear about it. Come back with: " + ", ".join(short) + ".\"",
                "bmagenta")
        else:
            banner("Quest Start: The Temple at Senntisten", color="purple",
                   line_color="bmagenta")
            say("Ali the Wise: \"You opened the black pyramid. Something left it. A man "
                "calling himself Dr Nabanik has since bought every map of a buried "
                "temple near Varrock. Ask him what he is digging for.\"")
            p.quests["temple_senntisten"] = "nabanik"
        return
    if stage == "complete":
        say("Ali the Wise: \"You found out. Did it answer?\"")
        return
    say("Ali the Wise: \"Next: " + QUEST_HINTS["temple_senntisten"][stage] + ".\"")


def talk_nabanik(p):
    stage = _q(p, "temple_senntisten")
    if stage == "not_started":
        say("Dr Nabanik: \"The excavation is closed. Good day.\"")
    elif stage == "nabanik":
        say("Dr Nabanik: \"You know me already. You set four diamonds in my prison. I "
            "am AZZANADRA. My god is far away, and this temple can reach him, but its "
            "altar needs two relics. An icon, split between the six Barrows brothers. "
            "And the Frostenhorn, behind the ice of Ghorrock.\"")
        p.quests["temple_senntisten"] = "relics"
        say("  (Next: " + QUEST_HINTS["temple_senntisten"]["relics"] + ".)", "grey")
    elif stage == "complete":
        say("Azzanadra: \"He heard us. Use what he gave you.\"")
    else:
        say("Azzanadra: \"Still missing: " + (", ".join(
            i for i in ("barrows icon", "frostenhorn") if not p.has(i))
            or "nothing. Go down and begin the ritual ('ritual')") + ".\"")


QUEST_TALK.update({"temple_senntisten": talk_ali_wise, "ts_nabanik": talk_nabanik})

_quest_kill_plain = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _quest_kill_plain(p, target)
    if _q(p, "temple_senntisten") not in ("relics", "thawed"):
        return
    if target == "ice demon" and not p.has("frostenhorn"):
        p.add("frostenhorn")
        say("The demon breaks apart. The FROSTENHORN lies in the pieces.", "bcyan", "bold")
    if target in BROTHERS and not p.has("barrows icon") \
            and len(set(p.barrows) | {target}) == len(BROTHERS):
        p.add("barrows icon")
        say("With all six down, six splinters join in your hand: the BARROWS ICON.",
            "bmagenta", "bold")


_light_plain = cmd_light


def cmd_light(p, arg):                              # noqa: F811 (wraps prior)
    logs = arg.strip().lower() or "logs"
    if p.location != "ghorrock" or _q(p, "temple_senntisten") != "relics" \
            or "log_fm_xp" not in ITEMS.get(logs, {}):
        return _light_plain(p, arg)
    if FIRE_LEVELS.get(logs, 1) < 60:
        say(f"The ice drinks the heat of the {logs}. Only yew or magic logs burn hot "
            "enough.", "byellow")
        return
    if p.count(logs) < 5:
        say(f"You need a bigger fire: 5 {logs}. You have {p.count(logs)}.", "byellow")
        return
    if not _light_plain(p, logs):
        return
    p.take(logs, 4)
    p.gain_xp("firemaking", 4 * ITEMS[logs]["log_fm_xp"])
    p.quests["temple_senntisten"] = "thawed"
    say("The fire roars and the wall of ice comes down. Something behind it was "
        "waiting: an ICE DEMON. ('fight ice demon')", "bcyan", "bold")
    return True


HANDLERS["light"] = cmd_light

_SEALS = ("shadow", "blood", "ice", "smoke")


def cmd_ritual(p, arg):
    if p.location != "senntisten":
        say("There is no ritual to perform here.", "grey")
        return
    if _q(p, "temple_senntisten") == "complete":
        say("The seals are open. ('pray curses' and 'pray normal' change your prayer "
            "book here)", "grey")
        return
    short = [i for i in ("barrows icon", "frostenhorn") if not p.has(i)]
    if short:
        say("The altar needs two relics. Still missing: " + ", ".join(short) + ".", "byellow")
        return
    order = arg.lower().replace(",", " ").split()
    if not order:
        banner("The four seals", color="purple", line_color="bmagenta")
        say("  Touch the seals of blood, ice, shadow and smoke, each once.")
        say("  Blood follows directly after shadow.")
        say("  Ice is neither first nor last.")
        say("  Smoke is not first.")
        say("  'ritual blood ice shadow smoke' touches them in that order.", "grey")
        return
    if tuple(order) != _SEALS:
        say("The seals go dark. That is not the order.", "byellow")
        return
    for i in ("barrows icon", "frostenhorn"):
        p.take(i)
    p.quests["temple_senntisten"] = "complete"
    _complete_banner("The Temple at Senntisten")
    say("The altar opens onto somewhere without light, and something there looks back. "
        "You have learned the ANCIENT CURSES. 'pray curses' here, or at your own chapel "
        "altar, changes to them. 'pray normal' changes back.", "bmagenta", "bold")
    p.gain_xp("prayer", 10000)
    return True


HANDLERS["ritual"] = cmd_ritual


# ===========================================================================
#  FOSSIL ISLAND, DRAGON SLAYER II & VORKATH  (the undead dragon of Ungael)
# ===========================================================================
# Sail from Port Phasmatys to Fossil Island, where Dallas Jones digs up the
# Dragonkin plot. DRAGON SLAYER II (grandmaster): hunt the metal dragons of
# the Lithkren vault for three relics, then face GALVEK on the shore of
# Ungael. Completing it opens the crater where VORKATH sleeps — the marquee
# solo boss, felled fastest by dragon-hunter gear and a dragonfire ward.

# --- dragon-hunter arsenal ----------------------------------------------------
add_item("superior dragon bones", 200, members=True, bury=("prayer", 150))
add_item("dragon bolts", 400, members=True,
         equip={"slot": "ammo", "rstr": 122, "req": {"ranged": 64}})
EFFECT_NOTES["dragon bolts"] = "heavy dragon-tipped bolts for a crossbow"
add_item("draconic visage", 5000000, members=True)
EFFECT_NOTES["draconic visage"] = ("an ancient dragon mask — a smith can "
                                   "beat it into a dragonfire ward")
add_item("dragonfire ward", 4000000, members=True, equip={
    "slot": "shield", "dstab": 20, "dslash": 20, "dcrush": 20,
    "dmagic": 25, "drange": 22, "req": {"defence": 70, "smithing": 90}})
EFFECT_NOTES["dragonfire ward"] = ("soaks dragonfire like an anti-dragon "
                                   "shield, and guards your magic besides")
add_item("dragon hunter lance", 3600000, members=True, equip={
    "slot": "weapon", "astab": 85, "aslash": 55, "acrush": 55, "str": 78,
    "dragon_bane": True, "req": {"attack": 78}})
EFFECT_NOTES["dragon hunter lance"] = ("forged to butcher dragons — +25% "
                                       "against anything draconic")
add_item("dragon hunter crossbow", 4200000, members=True, equip={
    "slot": "weapon", "arange": 95, "two_handed": True,
    "dragon_bane": True, "req": {"ranged": 65}})
EFFECT_NOTES["dragon hunter crossbow"] = ("a dragonbone crossbow — tears "
                                          "into dragons, +25% draconic")
add_item("vorkath's head", 1000000, members=True, no_ge=True)
EFFECT_NOTES["vorkath's head"] = ("the trophy skull of the undead dragon — "
                                  "Ava in Draynor Manor would like to see it")
add_item("jar of decay", 2000000, members=True)
EFFECT_NOTES["jar of decay"] = "a jar of Ungael's rot — a collector's prize"

# smith the visage into a ward (needs the smithing an anti-dragon ward demands)
CRAFT_RECIPES["dragonfire ward"] = ("draconic visage", 1, 90, 2000)

# --- the metal dragons of Lithkren -------------------------------------------
# Regular (non-boss) dragons: dragon flag (dragon-hunter bonus applies),
# dragonfire flag (they breathe through the generic 30%/turn path). Their
# portraits come free from the "dragon" family silhouette.
_METAL_DRAGONS = {
    "adamant dragon": (
        {"abonus": 0, "atktype": ["slash", "dragonfire"], "att": 210,
         "cb": 338, "dstab": 90, "dslash": 90, "dcrush": 88, "dmagic": 80,
         "drange": 88, "def": 130, "hp": 240, "maxhit": 24, "str": 200,
         "weak": "stab"},
        [("adamant bar", 1, 2, 0.6), ("dragon bones", 1, 1, 1.0),
         ("dragon bolts", 8, 20, 0.4), ("coins", 3000, 9000, 1.0),
         ("grimy ranarr", 2, 5, 0.3)]),
    "rune dragon": (
        {"abonus": 0, "atktype": ["slash", "dragonfire", "ranged"],
         "att": 240, "cb": 380, "dstab": 100, "dslash": 100, "dcrush": 95,
         "dmagic": 90, "drange": 95, "def": 150, "hp": 255, "maxhit": 27,
         "str": 220, "weak": "stab"},
        [("rune bar", 1, 2, 0.5), ("dragon bones", 1, 1, 1.0),
         ("dragon bolts", 12, 30, 0.5), ("draconic visage", 1, 1, 0.02),
         ("coins", 5000, 14000, 1.0), ("grimy ranarr", 2, 6, 0.3)]),
    "mithril dragon": (
        {"abonus": 0, "atktype": ["slash", "dragonfire", "magic"],
         "att": 200, "cb": 304, "dstab": 85, "dslash": 85, "dcrush": 82,
         "dmagic": 78, "drange": 82, "def": 120, "hp": 220, "maxhit": 23,
         "str": 190, "weak": "stab"},
        [("mithril bar", 1, 3, 0.6), ("dragon bones", 1, 1, 1.0),
         ("dragon bolts", 8, 24, 0.4), ("draconic visage", 1, 1, 0.02),
         ("coins", 4000, 11000, 1.0)]),
}
for _d, (_st, _drops) in _METAL_DRAGONS.items():
    _add_mob(_d, _st, _drops, members=True, rank="elite")
    MONSTERS[_d]["dragon"] = True
    MONSTERS[_d]["dragonfire"] = True

# make sure the metal bars they drop exist (bronze/iron/steel already do)
for _bar in ("mithril bar", "adamant bar", "rune bar"):
    if _bar not in ITEMS:
        add_item(_bar, {"mithril bar": 420, "adamant bar": 1600,
                        "rune bar": 1200}[_bar], no_ge=_bar == "rune bar")

# --- GALVEK  (Dragon Slayer II final boss) -----------------------------------
GALVEK_ART = r"""
        \___/                     \___/
     /\_(o o)_/\   ~ GALVEK ~   ___
    /  =\_v_/=  \  the Dragonkin's  \
   //    ) (    \\   last dragon    /
  ~~    /   \    ~~___          ___/
        ^^^^^     /  ~~~~~~~~~~~~
"""


def _galvek_bomb(p, m, dmg):
    if dmg > 0 and random.random() < 0.35:
        extra = min(random.randint(3, 8), max(0, p.hp - 1))
        if extra:
            p.hp -= extra
            print("  " + paint(f"A firebomb bursts at your feet for {extra} "
                               "more!", "orange"))


GALVEK_ATTACKS = [
    {"label": "a torrent of dragonfire", "verb": "breathes",
     "color": ("orange", "bold"), "builder": _fx_hellfire,
     "mult": 1.1, "w": 3, "atype": "magic", "dragonfire": True},
    {"label": "a barbed tail-lash", "verb": "sweeps",
     "color": ("bred", "bold"), "builder": _fx_charge,
     "mult": 1.0, "w": 2, "atype": "crush"},
    {"label": "a volley of firebombs", "verb": "hurls",
     "color": ("byellow", "bold"), "builder": _fx_slag,
     "mult": 0.9, "w": 2, "atype": "ranged", "effect": _galvek_bomb},
]


def _galvek_intro(name):
    return _fx((GALVEK_ART, "grey"), (GALVEK_ART, "bred", "bold"),
               (GALVEK_ART, "orange", "bold"))


def _galvek_death(name):
    return _fx((GALVEK_ART, "bred"), (GALVEK_ART, "grey", "dim"))


_add_mob("galvek",
    {"abonus": 40, "atktype": ["magic", "ranged", "crush"], "att": 260,
     "cb": 608, "dstab": 110, "dslash": 110, "dcrush": 105, "dmagic": 100,
     "drange": 105, "def": 160, "hp": 300, "maxhit": 28, "str": 230,
     "weak": "stab"},
    [("coins", 10000, 30000, 1.0), ("dragon bones", 2, 4, 1.0),
     ("draconic visage", 1, 1, 0.05)], members=True)
MONSTERS["galvek"]["boss"] = True
MONSTERS["galvek"]["rank"] = "boss"
MONSTERS["galvek"]["dragon"] = True
_BOSSES.add("galvek")
BOSS_TURN["galvek"] = lambda p, m: _boss_take_turn(p, m, GALVEK_ATTACKS)
BOSS_INTRO["galvek"] = _galvek_intro
BOSS_DEATH["galvek"] = _galvek_death
MONSTER_ART["galvek"] = GALVEK_ART

# --- VORKATH  (the undead dragon of Ungael) ----------------------------------
VORKATH_ART = r"""
          .====.        .====.
         / ^  ^ \      / (**) \
        | (xx)(xx)|===| ~~~~~~ |     V O R K A T H
         \  vvvv /     \  __  /   the undead dragon
      ___/`----'\___   /`----'\
     /  //|    |\\  \ //       \\
    ~~~ ` |    | ` ~~~~   acid  ~~~
          w    w
"""


def _vork_ice(p, m, dmg):
    if dmg > 0 and not getattr(p, "frozen", False) and random.random() < 0.5:
        p.frozen = True
        print("  " + paint("Vorkath's frostbreath freezes you solid — your "
                           "next action fails!", "bcyan"))


def _vork_venom(p, m, dmg):
    if dmg > 0 and getattr(p, "poison", 0) < 4 and random.random() < 0.5:
        p.poison = 4
        print("  " + paint("Acid spatters over you — VENOM courses in!",
                           "green"))


VORKATH_ATTACKS = [
    {"label": "a gout of undead dragonfire", "verb": "breathes",
     "color": ("orange", "bold"), "builder": _fx_hellfire,
     "mult": 1.1, "w": 3, "atype": "magic", "dragonfire": True},
    {"label": "a lash of frostbreath", "verb": "exhales",
     "color": ("bcyan", "bold"), "builder": _fx_bolt_blue,
     "mult": 0.9, "w": 2, "atype": "magic", "effect": _vork_ice},
    {"label": "a spray of acid", "verb": "vomits",
     "color": ("green", "bold"), "builder": _fx_miasma,
     "mult": 0.9, "w": 2, "atype": "ranged", "effect": _vork_venom},
    {"label": "a raking bite", "verb": "snaps with",
     "color": ("bred", "bold"), "builder": _fx_jaws,
     "mult": 1.0, "w": 2, "atype": "stab"},
]


def _vorkath_take_turn(p, m):
    t = m.get("vork_turn", 0)
    m["vork_turn"] = t + 1
    # every seventh turn a ZOMBIFIED SPAWN erupts and snuffs your prayers
    if t and t % 7 == 6:
        animate(_fx((FX_BILLOW1, "bmagenta"), (FX_BILLOW2, "green", "bold")),
                delay=0.13, center=True)
        say("Vorkath spits a ZOMBIFIED SPAWN — it shrieks, and your prayers "
            "gutter out! (kill it fast — keep attacking)", "bmagenta",
            "bold")
        if p.active_prayers or getattr(p, "prayer_points", 0) > 0:
            p.prayer_points = 0
            p.active_prayers = []
        dmg = min(random.randint(4, 11), max(0, p.hp - 1))
        if dmg:
            p.hp -= dmg
            print("  " + paint(f"The spawn savages you for {dmg} before you "
                               "cut it down.", "bred") + "  "
                  + paint("HP ", "white")
                  + bar_meter(max(p.hp, 0), p.max_hp, 18))
        return "died" if p.hp <= 0 else None
    return _boss_take_turn(p, m, VORKATH_ATTACKS)


def _vorkath_intro(name):
    return _fx((VORKATH_ART, "grey", "dim"), (VORKATH_ART, "green"),
               (VORKATH_ART, "bcyan", "bold"), (VORKATH_ART, "bred", "bold"))


def _vorkath_death(name):
    return _fx((VORKATH_ART, "bred"), (VORKATH_ART, "green", "dim"),
               (VORKATH_ART, "grey", "dim"))


_add_mob("vorkath",
    {"abonus": 50, "atktype": ["magic", "ranged", "stab"], "att": 280,
     "cb": 732, "dstab": 130, "dslash": 130, "dcrush": 125, "dmagic": 110,
     "drange": 125, "def": 214, "hp": 360, "maxhit": 30, "str": 250,
     "weak": "stab"},
    [("superior dragon bones", 1, 2, 1.0), ("dragon bolts", 20, 50, 0.6),
     ("coins", 12000, 40000, 1.0), ("vorkath's head", 1, 1, 0.03),
     ("draconic visage", 1, 1, 0.03),
     ("dragon hunter crossbow", 1, 1, 0.02), ("jar of decay", 1, 1, 0.01),
     ("grimy ranarr", 3, 8, 0.4)], members=True)
MONSTERS["vorkath"]["boss"] = True
MONSTERS["vorkath"]["rank"] = "boss"
MONSTERS["vorkath"]["dragon"] = True
_BOSSES.add("vorkath")
BOSS_TURN["vorkath"] = _vorkath_take_turn
BOSS_INTRO["vorkath"] = _vorkath_intro
BOSS_DEATH["vorkath"] = _vorkath_death
MONSTER_ART["vorkath"] = VORKATH_ART

# --- the region: Fossil Island, Lithkren, Ungael -----------------------------
ROOMS.update({
    "fossil_island": dict(name="Fossil Island",
        desc="A wild green island of tar swamps and birdhouse marshes. At "
             "the Museum Camp, DALLAS JONES pores over dragonkin bones and "
             "waves you over ('talk'). A flooded vault gapes to the north "
             "('vault'), and a longship rides the surf, bound for the "
             "frozen isle of Ungael ('ungael').",
        exits={"sail": "port_phasmatys", "vault": "lithkren_vault",
               "ungael": "ungael_shore"},
        npc="dragon_slayer_2", members=True),
    "lithkren_vault": dict(name="The Lithkren Vault",
        desc="A drowned Dragonkin laboratory under the waves. Metal dragons "
             "— mithril, adamant, rune — stalk the flooded halls, guarding "
             "relics of their makers.",
        exits={"out": "fossil_island"},
        monsters=["mithril dragon", "adamant dragon", "rune dragon"],
        members=True),
    "ungael_shore": dict(name="Ungael Shore",
        desc="A black volcanic beach under a bruised sky. The Dragonkin's "
             "ruined tower leans over a crater to the north ('crater'), "
             "where something vast and cold still breathes.",
        exits={"boat": "fossil_island", "crater": "vorkath_crater"},
        members=True),
    "vorkath_crater": dict(name="Vorkath's Crater",
        desc="A frozen crater strewn with dragon bones and the shells of "
             "old spawn. VORKATH uncoils from the ice — six eyes opening, "
             "one by one.",
        exits={"out": "ungael_shore"},
        monsters=["vorkath"], members=True,
        qlock=("dragon_slayer_2", ["complete"],
               "The Dragonkin ward seals the crater — only one who has "
               "finished DRAGON SLAYER II may enter.")),
})
ROOMS["port_phasmatys"]["exits"]["fossil"] = "fossil_island"
ROOMS["port_phasmatys"]["desc"] += (" A barge creaks at the pier, chartered "
                                    "for Fossil Island ('fossil').")
REGIONS.update({"fossil_island": "Morytania", "lithkren_vault": "Morytania",
                "ungael_shore": "Morytania", "vorkath_crater": "Morytania"})
TRAVEL_HUBS["fossil island"] = "fossil_island"
TRAVEL_HUBS["fossil"] = "fossil_island"
TRAVEL_NAMES.append("Fossil Island")

# --- Dragon Slayer II (5 QP) --------------------------------------------------
ALL_QUESTS["dragon_slayer_2"] = "Dragon Slayer II"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["dragon_slayer_2"] = 5
NPC_NAMES["dragon_slayer_2"] = "Dallas Jones"
QUEST_STARTS["dragon_slayer_2"] = "Dallas Jones, Fossil Island (sail from " \
                                  "Port Phasmatys)"
QUEST_HINTS["dragon_slayer_2"] = {
    "relics": "slay the metal dragons in the Lithkren vault ('vault') "
              "until you hold 3 dragonkin relics, then see Dallas",
    "galvek": "face GALVEK on the shore of Ungael ('ungael')",
}


def talk_dallas(p):
    stage = _q(p, "dragon_slayer_2")
    if stage == "not_started":
        if _q(p, "dragon_slayer") != "complete":
            say("Dallas Jones: \"You slew Elvarg? No? Come back when you've "
                "finished DRAGON SLAYER — a novice has no business with the "
                "Dragonkin.\"", "byellow")
            return
        banner("Quest Start: Dragon Slayer II", color="purple",
               line_color="bmagenta")
        say("Dallas Jones: \"The Dragonkin built dragons to end us — and "
            "Galvek, their last, still sails the northern sea. His metal "
            "brood guards three RELICS in the vault below. Bring me three, "
            "and I'll show you how to sink him.\"")
        p.quests["dragon_slayer_2"] = "relics"
    elif stage == "relics":
        relics = p.count("dragonkin relic")
        if relics >= 3:
            p.take("dragonkin relic", 3)
            p.quests["dragon_slayer_2"] = "galvek"
            say("Dallas fits the relics together: \"There! Galvek's binding "
                "— it'll draw him to the surface off Ungael. Go, slayer. "
                "End what the Dragonkin began.\"", "byellow")
        else:
            say(f"Dallas Jones: \"{relics}/3 relics. The metal dragons of "
                "the vault ('vault') still hold the rest.\"")
    elif stage == "galvek":
        say("Dallas Jones: \"Galvek waits off the shore of Ungael "
            "('ungael'). Anti-dragon protection and a dragon-hunter weapon, "
            "if you have them.\"")
    elif stage == "complete":
        say("Dallas Jones: \"Vorkath sleeps in the crater on Ungael now the "
            "ward is down — and the undead thing drops treasures worth the "
            "terror. Mind the zombified spawn.\"")


QUEST_TALK["dragon_slayer_2"] = talk_dallas

# Galvek only breaches while the quest is at its final stage
QUEST_SPAWNS.append(("ungael_shore", "galvek",
                     lambda pl: _q(pl, "dragon_slayer_2") == "galvek"))


# --- quest-on-kill: relic drops, Galvek's fall, Vorkath's trophy --------------
_prev_quest_on_kill_ds2 = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811  (wraps prior)
    _prev_quest_on_kill_ds2(p, target)
    if _q(p, "dragon_slayer_2") == "relics" and target in _METAL_DRAGONS \
            and p.count("dragonkin relic") < 3:
        p.add("dragonkin relic")
        say(f"The {target} was clutching a DRAGONKIN RELIC! "
            f"({p.count('dragonkin relic')}/3)", "bmagenta", "bold")
    if target == "galvek" and _q(p, "dragon_slayer_2") == "galvek":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Dragon Slayer II", color="byellow",
               line_color="gold")
        say("Galvek sinks beneath the waves at last. Dallas was right — the "
            "Dragonkin ward over Ungael's crater fades, and something old "
            "stirs within. 25,000 attack and 25,000 defence xp awarded, and "
            "Dallas presses the DRAGON HUNTER LANCE into your hands.",
            "bgreen")
        p.gain_xp("attack", 25000)
        p.gain_xp("defence", 25000)
        p.add("dragon hunter lance")
        p.quests["dragon_slayer_2"] = "complete"


# relic item (quest token)
add_item("dragonkin relic", 0, members=True)
EFFECT_NOTES["dragonkin relic"] = ("a shard of Dragonkin work — Dallas "
                                   "Jones wants three")


# ===========================================================================
#  TIRANNWN  (the Underground Pass, Song of the Elves, Prifddinas,
#             the Gauntlet, and Zalcano)
# ===========================================================================
# West of Ardougne a tunnel swallows the light: the Underground Pass opens
# onto Isafdar, the elven forest, where Eluned begins SONG OF THE ELVES —
# slay the Fragment of Seren at the gates and the crystal city of
# PRIFDDINAS opens: a bank amid singing towers, THE GAUNTLET (Crystalline
# Hunllef, source of the crystal armoury) and Zalcano's mine (the skilling
# boss only a pickaxe can crack).

# --- the crystal armoury -------------------------------------------------------
add_item("crystal shard", 1200, members=True)
EFFECT_NOTES["crystal shard"] = ("a splinter of living crystal — Prifddinas "
                                 "hums with them")
add_item("crystal armour seed", 800000, members=True)
EFFECT_NOTES["crystal armour seed"] = ("sing it into crystal armour "
                                       "('craft crystal body' / 'legs')")
add_item("enhanced crystal weapon seed", 4500000, members=True)
EFFECT_NOTES["enhanced crystal weapon seed"] = ("the rarest song of the "
                                                "Gauntlet — becomes the "
                                                "blade of saeldor")
add_item("blade of saeldor", 5200000, members=True, equip={
    "slot": "weapon", "astab": 55, "aslash": 94, "acrush": 40, "str": 89,
    "req": {"attack": 80}})
EFFECT_NOTES["blade of saeldor"] = ("a sword sung from crystal — the "
                                    "sharpest slash in Gielinor")
add_item("crystal body", 1500000, members=True, equip={
    "slot": "body", "arange": 14, "amagic": 10, "dstab": 70, "dslash": 78,
    "dcrush": 72, "dmagic": 55, "drange": 80,
    "req": {"defence": 70, "crafting": 72}})
add_item("crystal legs", 1100000, members=True, equip={
    "slot": "legs", "arange": 9, "amagic": 6, "dstab": 45, "dslash": 50,
    "dcrush": 47, "dmagic": 35, "drange": 52,
    "req": {"defence": 70, "crafting": 72}})
EFFECT_NOTES["crystal body"] = ("hybrid crystal plate — arrows and spells "
                                "both fly truer")
CRAFT_RECIPES.update({
    "blade of saeldor": ("enhanced crystal weapon seed", 1, 82, 1500),
    "crystal body": ("crystal armour seed", 1, 74, 900),
    "crystal legs": ("crystal armour seed", 1, 72, 700),
})

# --- the elves of Isafdar --------------------------------------------------------
_add_mob("elf warrior",
    {"abonus": 20, "atktype": ["stab", "ranged"], "att": 90, "cb": 108,
     "dstab": 35, "dslash": 40, "dcrush": 35, "dmagic": 40, "drange": 45,
     "def": 80, "hp": 105, "maxhit": 11, "str": 90, "weak": "crush"},
    [("coins", 200, 900, 1.0), ("crystal shard", 1, 2, 0.15),
     ("grimy ranarr", 1, 3, 0.2)], members=True, rank="hard")

# --- Fragment of Seren (Song of the Elves finale) --------------------------------
SEREN_ART = r"""
          .    /\    .
         / \  /  \  / \
        <   \/ () \/   >     the FRAGMENT OF SEREN —
         \   |    |   /       grief given crystal form
        < \  |    |  / >
         \ \_|____|_/ /
          '   \  /   '
               \/
"""


def _seren_heal(p, m, dmg):
    if m["cur"] > 0 and m["cur"] < m["hp"] and random.random() < 0.35:
        heal = min(random.randint(4, 10), m["hp"] - m["cur"])
        m["cur"] += heal
        print("  " + paint(f"Shards sing themselves whole again. "
                           f"(+{heal})", "bcyan"))


SEREN_ATTACKS = [
    {"label": "a lance of crystal light", "verb": "focuses",
     "color": ("bcyan", "bold"), "builder": _fx_bolt_blue,
     "mult": 1.1, "w": 3, "atype": "magic"},
    {"label": "a storm of singing shards", "verb": "scatters",
     "color": ("bwhite", "bold"), "builder": _fx_slag,
     "mult": 0.9, "w": 2, "atype": "ranged", "effect": _seren_heal},
]


def _seren_intro(name):
    return _fx((SEREN_ART, "grey", "dim"), (SEREN_ART, "bcyan"),
               (SEREN_ART, "bwhite", "bold"))


def _seren_death(name):
    return _fx((SEREN_ART, "bcyan"), (SEREN_ART, "grey", "dim"))


_add_mob("fragment of seren",
    {"abonus": 40, "atktype": ["magic", "ranged"], "att": 200, "cb": 494,
     "dstab": 90, "dslash": 90, "dcrush": 60, "dmagic": 95, "drange": 90,
     "def": 130, "hp": 250, "maxhit": 22, "str": 170, "weak": "crush"},
    [("crystal shard", 6, 14, 1.0), ("coins", 6000, 18000, 1.0)],
    members=True)
MONSTERS["fragment of seren"]["boss"] = True
MONSTERS["fragment of seren"]["rank"] = "boss"
_BOSSES.add("fragment of seren")
BOSS_TURN["fragment of seren"] = \
    lambda p, m: _boss_take_turn(p, m, SEREN_ATTACKS)
BOSS_INTRO["fragment of seren"] = _seren_intro
BOSS_DEATH["fragment of seren"] = _seren_death
MONSTER_ART["fragment of seren"] = SEREN_ART

# --- the Crystalline Hunllef (the Gauntlet) ---------------------------------------
HUNLLEF_ART = r"""
        /\_/\ ______ /\_/\
       ( >< )/      \( >< )
        \  /| (^^) |\  /       the CRYSTALLINE HUNLLEF
         \/ |  --  | \/         stalks the Gauntlet!
        /|  '------'  |\
       ' |  |  ||  |  | '
         w  w  ww  w  w
"""

_HUNLLEF_STYLES = {
    "magic": ("bblue", "the Hunllef's horns crackle — CRYSTAL MAGIC "
                       "incoming! (protect from magic)"),
    "ranged": ("bgreen", "the Hunllef rears — CRYSTAL SPINES incoming! "
                         "(protect from missiles)"),
}


def _hunllef_take_turn(p, m):
    t = m.get("hun_turn", 0)
    m["hun_turn"] = t + 1
    if t % 4 == 0:                       # swap attack style every 4 turns
        style = "magic" if (t // 4) % 2 == 0 else "ranged"
        m["hun_style"] = style
        color, cry = _HUNLLEF_STYLES[style]
        say(cry, color, "bold")
    if t % 5 == 4:                       # crystal tornadoes sweep the floor
        animate(_fx((FX_SMASH1, "bcyan"), (FX_SMASH2, "bwhite", "bold")),
                delay=0.13, center=True)
        dmg = min(random.randint(4, 12), max(0, p.hp - 1))
        if dmg:
            p.hp -= dmg
            print("  " + paint(f"Crystal tornadoes rake you for {dmg} — "
                               "keep moving!", "bcyan") + "  "
                  + paint("HP ", "white")
                  + bar_meter(max(p.hp, 0), p.max_hp, 18))
        return "died" if p.hp <= 0 else None
    atype = m.get("hun_style", "magic")
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = _player_def_roll(p, atype)
    if random.random() < _accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        if p.prayer_protects(atype):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print("  " + paint(f"The Hunllef strikes for {dmg}.", "bred")
              + "  " + paint("HP ", "white")
              + bar_meter(max(p.hp, 0), p.max_hp, 18))
    else:
        print("  " + paint("You weave between the crystal bolts.", "grey"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer "
                               "points).", "bmagenta"))
    return "died" if p.hp <= 0 else None


def _hunllef_intro(name):
    return _fx((HUNLLEF_ART, "grey", "dim"), (HUNLLEF_ART, "bcyan"),
               (HUNLLEF_ART, "bwhite", "bold"), (HUNLLEF_ART, "bcyan", "bold"))


def _hunllef_death(name):
    return _fx((HUNLLEF_ART, "bred"), (HUNLLEF_ART, "bcyan", "dim"),
               (HUNLLEF_ART, "grey", "dim"))


_add_mob("crystalline hunllef",
    {"abonus": 45, "atktype": ["magic", "ranged"], "att": 240, "cb": 674,
     "dstab": 60, "dslash": 95, "dcrush": 95, "dmagic": 95, "drange": 95,
     "def": 150, "hp": 300, "maxhit": 24, "str": 200, "weak": "stab"},
    [("crystal shard", 8, 20, 1.0), ("crystal armour seed", 1, 1, 0.08),
     ("enhanced crystal weapon seed", 1, 1, 0.02),
     ("coins", 8000, 24000, 1.0), ("grimy ranarr", 2, 6, 0.4)],
    members=True)
MONSTERS["crystalline hunllef"]["boss"] = True
MONSTERS["crystalline hunllef"]["rank"] = "boss"
_BOSSES.add("crystalline hunllef")
BOSS_TURN["crystalline hunllef"] = _hunllef_take_turn
BOSS_INTRO["crystalline hunllef"] = _hunllef_intro
BOSS_DEATH["crystalline hunllef"] = _hunllef_death
MONSTER_ART["crystalline hunllef"] = HUNLLEF_ART

# --- Zalcano (the skilling boss — pickaxes only) -----------------------------------
ZALCANO_ART = r"""
           _____________
          /  (o)   (o)  \
         |   _________   |     ZALCANO — a demon
        /|  |  ##### |   |\     bound in stone.
       ( |  |__#####_|   | )
        \|_____________ /|/     (only a PICKAXE
         //  ||    ||  \\        cracks her!)
        ^^   ||    ||   ^^
"""


def _zalcano_rocks(p, m, dmg):
    if dmg > 0 and random.random() < 0.35:
        extra = min(random.randint(2, 7), max(0, p.hp - 1))
        if extra:
            p.hp -= extra
            print("  " + paint(f"Falling rubble batters you for {extra} "
                               "more!", "brown"))


ZALCANO_ATTACKS = [
    {"label": "a hail of molten stone", "verb": "hurls",
     "color": ("orange", "bold"), "builder": _fx_slag,
     "mult": 1.0, "w": 3, "atype": "ranged", "effect": _zalcano_rocks},
    {"label": "a shockwave through the floor", "verb": "slams",
     "color": ("brown", "bold"), "builder": _fx_smash,
     "mult": 0.9, "w": 2, "atype": "crush"},
]


def _zalcano_intro(name):
    return _fx((ZALCANO_ART, "grey", "dim"), (ZALCANO_ART, "brown"),
               (ZALCANO_ART, "orange", "bold"))


def _zalcano_death(name):
    return _fx((ZALCANO_ART, "orange"), (ZALCANO_ART, "grey", "dim"))


_add_mob("zalcano",
    {"abonus": 35, "atktype": ["ranged", "crush"], "att": 180, "cb": 336,
     "dstab": 100, "dslash": 100, "dcrush": 40, "dmagic": 100,
     "drange": 100, "def": 140, "hp": 300, "maxhit": 18, "str": 160,
     "weak": "crush"},
    [("crystal shard", 4, 10, 1.0), ("gold ore", 3, 10, 0.7),
     ("uncut ruby", 1, 3, 0.4), ("adamant bar", 1, 3, 0.4),
     ("coins", 5000, 16000, 1.0), ("crystal armour seed", 1, 1, 0.04)],
    members=True)
MONSTERS["zalcano"]["boss"] = True
MONSTERS["zalcano"]["rank"] = "boss"
MONSTERS["zalcano"]["pick_only"] = True
_BOSSES.add("zalcano")
BOSS_TURN["zalcano"] = lambda p, m: _boss_take_turn(p, m, ZALCANO_ATTACKS)
BOSS_INTRO["zalcano"] = _zalcano_intro
BOSS_DEATH["zalcano"] = _zalcano_death
MONSTER_ART["zalcano"] = ZALCANO_ART

# --- the region --------------------------------------------------------------------
ROOMS.update({
    "underground_pass": dict(name="The Underground Pass",
        desc="A tunnel of rope bridges and old traps under the mountains, "
             "lit by guttering torches. Something skitters in the dark. "
             "Daylight glimmers far to the west.",
        exits={"east": "ardougne", "west": "isafdar"},
        monsters=["skeleton", "giant spider", "dark wizard"],
        hostile=True, members=True),
    "isafdar": dict(name="Isafdar",
        desc="An ancient elven forest, deep-shadowed and trapped. Elf "
             "warriors watch from the leaves — and ELUNED, a priestess of "
             "Seren, beckons urgently ('talk'). Crystal spires glitter "
             "north at the city gates ('gates').",
        exits={"east": "underground_pass", "gates": "prifddinas_gates"},
        monsters=["elf warrior"], npc="song_of_the_elves",
        hostile=True, members=True),
    "prifddinas_gates": dict(name="The Gates of Prifddinas",
        desc="Towering crystal gates, sealed for an age. The city hums "
             "behind them like a struck chord.",
        exits={"south": "isafdar", "city": "prifddinas"},
        members=True),
    "prifddinas": dict(name="Prifddinas",
        desc="The crystal city, singing softly. Elves work looms and "
             "forges of light between towers grown from seed. A bank "
             "shines like cut glass; below, the GAUNTLET's maw glows "
             "('gauntlet'), and Zalcano rages in her mine ('mine').",
        exits={"gates": "prifddinas_gates", "gauntlet": "the_gauntlet",
               "mine": "zalcano_chamber"},
        bank=True, ge=True, prayer_altar=True, members=True,
        qlock=("song_of_the_elves", ["complete"],
               "The crystal gates are sealed — the Fragment of Seren bars "
               "the way. (Quest: Song of the Elves — Eluned in Isafdar)")),
    "the_gauntlet": dict(name="The Gauntlet",
        desc="A shifting maze of crystal where the city sends its "
             "champions. At its heart, the CRYSTALLINE HUNLLEF paces — "
             "its armoury is the finest crystal in the world.",
        exits={"out": "prifddinas"},
        monsters=["crystalline hunllef"], members=True),
    "zalcano_chamber": dict(name="Zalcano's Mine",
        desc="A gutted mine glowing furnace-red. ZALCANO, a demon bound "
             "into living stone, tears ore from the walls and hurls it "
             "molten. Steel means nothing here — bring a pickaxe.",
        exits={"out": "prifddinas"},
        monsters=["zalcano"], members=True),
})
ROOMS["ardougne"]["exits"]["pass"] = "underground_pass"
ROOMS["ardougne"]["desc"] += (" West of the city, a dark tunnel mouth opens "
                              "under the mountains ('pass').")
REGIONS.update({"underground_pass": "Kandarin", "isafdar": "Tirannwn",
                "prifddinas_gates": "Tirannwn", "prifddinas": "Tirannwn",
                "the_gauntlet": "Tirannwn", "zalcano_chamber": "Tirannwn"})
TRAVEL_HUBS["prifddinas"] = "prifddinas"
TRAVEL_NAMES.append("Prifddinas")

# --- Song of the Elves (5 QP) ---------------------------------------------------
ALL_QUESTS["song_of_the_elves"] = "Song of the Elves"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["song_of_the_elves"] = 5
NPC_NAMES["song_of_the_elves"] = "Eluned"
QUEST_STARTS["song_of_the_elves"] = "Eluned, Isafdar (through the " \
                                    "Underground Pass west of Ardougne)"
QUEST_HINTS["song_of_the_elves"] = {
    "seren": "slay the FRAGMENT OF SEREN at the gates of Prifddinas "
             "('gates' from Isafdar)",
}


def talk_eluned(p):
    stage = _q(p, "song_of_the_elves")
    if stage == "not_started":
        banner("Quest Start: Song of the Elves", color="purple",
               line_color="bmagenta")
        say("Eluned: \"Prifddinas has been sealed for an age — and what "
            "seals it is no gate. A FRAGMENT OF SEREN, our own goddess's "
            "grief, stands vigil and strikes down all who approach. End "
            "her sorrow at the gates, and the city will sing again.\"")
        p.quests["song_of_the_elves"] = "seren"
    elif stage == "seren":
        say("Eluned: \"The Fragment waits at the gates ('gates'). Crush "
            "weapons shatter crystal best — and go blessed, her light "
            "burns.\"")
    elif stage == "complete":
        say("Eluned: \"The city sings because of you. The Gauntlet and "
            "Zalcano's mine test even heroes — go well.\"")


QUEST_TALK["song_of_the_elves"] = talk_eluned

# the Fragment stands vigil only while the quest demands it
QUEST_SPAWNS.append(("prifddinas_gates", "fragment of seren",
                     lambda pl: _q(pl, "song_of_the_elves") == "seren"))


# --- kill hooks: Seren's fall opens the city; Zalcano pays in xp ------------------
_prev_quest_on_kill_sote = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811  (wraps prior)
    _prev_quest_on_kill_sote(p, target)
    if target == "fragment of seren" and \
            _q(p, "song_of_the_elves") == "seren":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Song of the Elves", color="byellow",
               line_color="gold")
        say("The Fragment sighs into a rain of gentle light, and the "
            "gates of Prifddinas swing wide for the first time in an age. "
            "20,000 agility and 20,000 crafting xp awarded — and the "
            "elves press CRYSTAL SHARDS into your hands.", "bgreen")
        p.gain_xp("agility", 20000)
        p.gain_xp("crafting", 20000)
        p.add("crystal shard", 20)
        p.quests["song_of_the_elves"] = "complete"
    if target == "zalcano":
        mxp, sxp = 1500, 1000
        p.gain_xp("mining", mxp)
        p.gain_xp("smithing", sxp)
        say("Prospecting her shattered core pays in kind.", "brown")


# ===========================================================================
#  APE ATOLL  (Monkey Madness: the 10th squad, the greegree, and the
#              Jungle Demon)
# ===========================================================================
# King Narnode's 10th gnome squad vanished over the sea. The trail ends on
# Ape Atoll — an island of armed monkeys where humans are shot on sight.
# Garkor of the 10th squad can carve you a MONKEY GREEGREE (wear it and the
# guards see just another monkey), opening Marim and its rooftop agility
# course — and beneath the temple, the JUNGLE DEMON the squad came to stop.

# --- items ---------------------------------------------------------------------
add_item("monkey bones", 40, members=True, bury=("prayer", 18))
add_item("monkey greegree", 30000, members=True,
         equip={"slot": "amulet"})
EFFECT_NOTES["monkey greegree"] = ("carved monkey bone and old magic — "
                                   "wear it and monkeys see a monkey")
if "banana" not in ITEMS:
    add_item("banana", 8, heal=2)

# --- the monkeys ------------------------------------------------------------------
_add_mob("monkey",
    {"abonus": 5, "atktype": ["crush"], "att": 30, "cb": 32,
     "dstab": 10, "dslash": 12, "dcrush": 10, "dmagic": 15, "drange": 14,
     "def": 30, "hp": 40, "maxhit": 4, "str": 30, "weak": "slash"},
    [("monkey bones", 1, 1, 1.0), ("banana", 1, 3, 0.7),
     ("coins", 20, 120, 0.8)], members=True, rank="easy")
_add_mob("monkey archer",
    {"abonus": 25, "atktype": ["ranged"], "att": 110, "cb": 86,
     "dstab": 40, "dslash": 45, "dcrush": 40, "dmagic": 40, "drange": 50,
     "def": 70, "hp": 90, "maxhit": 10, "str": 95, "weak": "crush"},
    [("monkey bones", 1, 1, 1.0), ("iron arrow", 4, 12, 0.6),
     ("coins", 150, 700, 1.0)], members=True, rank="hard")

# --- the Jungle Demon ---------------------------------------------------------------
JUNGLE_DEMON_ART = r"""
         \  \      /  /
         (\_\O----O/_/)
          \ ( o  o ) /        the JUNGLE DEMON
           \| \^^/ |/          tears free of its circle!
         ___|______|___
        /   |  ||  |   \
       ~~   ^^    ^^   ~~
"""


def _jdemon_quake(p, m, dmg):
    if dmg > 0 and random.random() < 0.3:
        p.run_energy = max(0, getattr(p, "run_energy", 100) - 15)
        print("  " + paint("The island itself bucks underfoot. (-15 run "
                           "energy)", "brown"))


JUNGLE_DEMON_ATTACKS = [
    {"label": "a fistful of jungle-fire", "verb": "hurls",
     "color": ("orange", "bold"), "builder": _fx_hellfire,
     "mult": 1.1, "w": 3, "atype": "magic"},
    {"label": "a temple-cracking slam", "verb": "brings down",
     "color": ("brown", "bold"), "builder": _fx_smash,
     "mult": 1.0, "w": 2, "atype": "crush", "effect": _jdemon_quake},
]


def _jdemon_intro(name):
    return _fx((JUNGLE_DEMON_ART, "grey", "dim"),
               (JUNGLE_DEMON_ART, "green"),
               (JUNGLE_DEMON_ART, "bred", "bold"))


def _jdemon_death(name):
    return _fx((JUNGLE_DEMON_ART, "bred"),
               (JUNGLE_DEMON_ART, "grey", "dim"))


_add_mob("jungle demon",
    {"abonus": 35, "atktype": ["magic", "crush"], "att": 170, "cb": 412,
     "dstab": 75, "dslash": 75, "dcrush": 55, "dmagic": 80, "drange": 75,
     "def": 110, "hp": 260, "maxhit": 20, "str": 160, "weak": "crush"},
    [("coins", 5000, 15000, 1.0), ("monkey bones", 2, 4, 1.0),
     ("uncut ruby", 1, 2, 0.4)], members=True)
MONSTERS["jungle demon"]["boss"] = True
MONSTERS["jungle demon"]["rank"] = "boss"
_BOSSES.add("jungle demon")
BOSS_TURN["jungle demon"] = \
    lambda p, m: _boss_take_turn(p, m, JUNGLE_DEMON_ATTACKS)
BOSS_INTRO["jungle demon"] = _jdemon_intro
BOSS_DEATH["jungle demon"] = _jdemon_death
MONSTER_ART["jungle demon"] = JUNGLE_DEMON_ART

# --- the island -----------------------------------------------------------------------
ROOMS.update({
    "ape_atoll_beach": dict(name="Ape Atoll Beach",
        desc="A white-sand shore under screaming jungle. Monkeys pelt "
             "intruders from the treeline, and a ragged gnome — GARKOR of "
             "the 10th squad — waves you into cover ('talk'). The walled "
             "monkey city of Marim drums to the north ('marim').",
        exits={"sail": "tree_gnome_stronghold", "marim": "marim"},
        monsters=["monkey"], npc="mm_garkor", hostile=True, members=True),
    "marim": dict(name="Marim",
        desc="The monkey capital — thatched roofs, banana stores, and "
             "archers on every wall who see everything. A rooftop course "
             "circles the city ('agility'), and stairs descend beneath "
             "the temple ('temple').",
        exits={"beach": "ape_atoll_beach", "temple": "jungle_demon_lair"},
        monsters=["monkey archer"], agility_course=(48, 580 / 6, 6, 6),
        members=True,
        gear_lock=(["monkey greegree"],
                   "The wall-archers screech and draw — no HUMAN sets foot "
                   "in Marim alive.")),
    "jungle_demon_lair": dict(name="Beneath the Temple",
        desc="A ritual cavern scarred by claws, the summoning circle at "
             "its heart burnt black. This is what the 10th squad came to "
             "stop.",
        exits={"up": "marim"},
        members=True,
        qlock=("monkey_madness", ["demon", "complete"],
               "The temple stairs are sealed with gnome-wards — Garkor on "
               "the beach knows the way in. (Quest: Monkey Madness)")),
})
ROOMS["tree_gnome_stronghold"]["exits"]["sail"] = "ape_atoll_beach"
ROOMS["tree_gnome_stronghold"]["npc"] = "monkey_madness"
ROOMS["tree_gnome_stronghold"]["desc"] = (
    ROOMS["tree_gnome_stronghold"].get("desc", "") +
    " KING NARNODE paces the grand tree's roots, sick with worry "
    "('talk'), and a gnome ship rides at anchor ('sail').")
REGIONS.update({"ape_atoll_beach": "ApeAtoll", "marim": "ApeAtoll",
                "jungle_demon_lair": "ApeAtoll"})

# --- Monkey Madness (3 QP) -----------------------------------------------------------
ALL_QUESTS["monkey_madness"] = "Monkey Madness"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["monkey_madness"] = 3
NPC_NAMES["monkey_madness"] = "King Narnode"
NPC_NAMES["mm_garkor"] = "Garkor"
QUEST_STARTS["monkey_madness"] = "King Narnode, Tree Gnome Stronghold " \
                                 "(west of Ardougne, 'gnome')"
QUEST_HINTS["monkey_madness"] = {
    "squad": "sail from the Stronghold to Ape Atoll and find Garkor "
             "('talk' on the beach)",
    "bones": "bring Garkor MONKEY BONES (the beach monkeys drop them)",
    "demon": "wear the greegree, enter Marim, and slay the JUNGLE DEMON "
             "beneath the temple",
}


def talk_narnode(p):
    stage = _q(p, "monkey_madness")
    if stage == "not_started":
        banner("Quest Start: Monkey Madness", color="purple",
               line_color="bmagenta")
        say("King Narnode: \"My 10th squad flew east and never returned. "
            "The wreckage points to APE ATOLL — an island that kills "
            "humans on principle. Take my ship ('sail'). Find my "
            "gnomes.\"")
        p.quests["monkey_madness"] = "squad"
    elif stage in ("squad", "bones"):
        say("King Narnode: \"The ship waits ('sail'). Find the 10th "
            "squad!\"")
    elif stage == "demon":
        say("King Narnode: \"Garkor lives? Then finish what they "
            "started — the demon beneath the temple!\"")
    elif stage == "complete":
        say("King Narnode: \"The Stronghold owes you everything. Wear "
            "that greegree with pride, friend of gnomes.\"")


def talk_garkor(p):
    stage = _q(p, "monkey_madness")
    if stage == "not_started":
        say("The ragged gnome waves you off: \"Get down! If you want to "
            "help, King Narnode sent you — didn't he? Talk to him "
            "first.\"")
        return
    if stage == "squad":
        p.quests["monkey_madness"] = "bones"
        say("Garkor: \"You made it! Listen — the monkeys summoned "
            "something under their temple, and my squad is scattered or "
            "worse. I can carve you a GREEGREE to walk among them, but I "
            "need MONKEY BONES. The beach monkeys have plenty. Grim "
            "work. Do it anyway.\"", "byellow")
        return
    if stage == "bones":
        if p.has("monkey bones"):
            p.take("monkey bones")
            p.add("monkey greegree")
            p.quests["monkey_madness"] = "demon"
            say("Garkor whittles fast, whispering gnome-words over the "
                "bone. \"Done — the MONKEY GREEGREE. Wear it and Marim "
                "will see a monkey. The temple stairs lead down to the "
                "thing they summoned. End it.\"", "bgreen")
        else:
            say("Garkor: \"Monkey bones, friend — the beach monkeys "
                "drop them. I'll do the carving.\"")
        return
    if stage == "demon":
        say("Garkor: \"Wear the greegree, walk into Marim ('marim'), "
            "and take the temple stairs. The JUNGLE DEMON dies today.\"")
        return
    say("Garkor salutes, gnome-style: \"The 10th squad won't forget "
        "you.\"")


QUEST_TALK["monkey_madness"] = talk_narnode
QUEST_TALK["mm_garkor"] = talk_garkor

# the demon is bound beneath the temple only while the quest rages
QUEST_SPAWNS.append(("jungle_demon_lair", "jungle demon",
                     lambda pl: _q(pl, "monkey_madness") == "demon"))


# --- kill hook: the demon falls, the squad is avenged --------------------------------
_prev_quest_on_kill_mm = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811  (wraps prior)
    _prev_quest_on_kill_mm(p, target)
    if target == "jungle demon" and _q(p, "monkey_madness") == "demon":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Monkey Madness", color="byellow",
               line_color="gold")
        say("The Jungle Demon collapses into the circle that birthed it, "
            "and somewhere above, monkey drums fall silent. 20,000 attack "
            "and 20,000 strength xp awarded — and Garkor presses a DRAGON "
            "SCIMITAR into your hands: \"Gnome-forged. Squad's thanks.\"",
            "bgreen")
        p.gain_xp("attack", 20000)
        p.gain_xp("strength", 20000)
        p.add("dragon scimitar")
        p.quests["monkey_madness"] = "complete"


# ===========================================================================
#  THE NORTHERN ISLES  (Miscellania's kingdom & Lunar Isle's dream magic)
# ===========================================================================
# Two ships leave Rellekka's docks. One sails to MISCELLANIA, where ailing
# King Vargas will crown a helpful adventurer regent — and a regent can run
# the kingdom: fill the coffers, set the workers, and collect what the
# island produces while you adventure elsewhere. The other sails to LUNAR
# ISLE, where the Moonclan dream in shifts: pass their dream trial (a fight
# against yourself) and their ASTRAL ALTAR opens the LUNAR SPELLBOOK —
# Vengeance, Cure Me, Humidify, and the moonclan teleport.

# --- items -----------------------------------------------------------------------
add_item("astral rune", 120, members=True)
EFFECT_NOTES["astral rune"] = ("moonclan rune — fuels the lunar spellbook")
add_item("seal of passage", 2000, members=True)
EFFECT_NOTES["seal of passage"] = ("the Oneiromancer's mark — proof the "
                                   "dream did not keep you")

# --- Miscellania ---------------------------------------------------------------------
ROOMS.update({
    "miscellania": dict(name="Miscellania",
        desc="A green island kingdom of maple groves and fishing jetties. "
             "Subjects bustle about the little castle where KING VARGAS "
             "slumps on his throne, buried in paperwork ('talk'). Maples "
             "line the shore and tuna run deep off the jetty.",
        exits={"sail": "rellekka"},
        trees=["maple"], fish_tools=["harpoon"],
        npc="throne_of_miscellania", members=True),
})
ROOMS["rellekka"]["exits"]["misc"] = "miscellania"
ROOMS["rellekka"]["exits"]["moon"] = "lunar_isle"
ROOMS["rellekka"]["desc"] += (" Two ships ride at the dock: one flies "
                              "Miscellania's colours ('misc'), the other "
                              "the moon-sail of Lunar Isle ('moon').")
REGIONS.update({"miscellania": "Fremennik", "lunar_isle": "Fremennik",
                "dream_world": "Fremennik"})
TRAVEL_HUBS["miscellania"] = "miscellania"
TRAVEL_NAMES.append("Miscellania")

# --- Throne of Miscellania (2 QP) ----------------------------------------------------
ALL_QUESTS["throne_of_miscellania"] = "Throne of Miscellania"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["throne_of_miscellania"] = 2
NPC_NAMES["throne_of_miscellania"] = "King Vargas"
QUEST_STARTS["throne_of_miscellania"] = "King Vargas, Miscellania (sail " \
                                        "'misc' from Rellekka)"
QUEST_HINTS["throne_of_miscellania"] = {
    "favor": "win the islanders' favor: bring King Vargas 10 maple logs "
             "and 10 raw tuna (both from the island itself)",
}


def talk_vargas(p):
    stage = _q(p, "throne_of_miscellania")
    if stage == "not_started":
        banner("Quest Start: Throne of Miscellania", color="purple",
               line_color="bmagenta")
        say("King Vargas: \"I am unwell, adventurer, and my kingdom "
            "drifts. Show my people you can provide — TEN MAPLE LOGS and "
            "TEN RAW TUNA, from our own shores — and I will name you "
            "REGENT, with the kingdom's coffers at your command.\"")
        p.quests["throne_of_miscellania"] = "favor"
    elif stage == "favor":
        if p.has("maple logs", 10) and p.has("raw tuna", 10):
            p.take("maple logs", 10)
            p.take("raw tuna", 10)
            p.quests["throne_of_miscellania"] = "complete"
            p.kingdom = {"coffers": 0, "focus": "wood",
                         "at": getattr(p, "actions", 0)}
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Throne of Miscellania",
                   color="byellow", line_color="gold")
            say("The islanders cheer as Vargas names you REGENT OF "
                "MISCELLANIA. 10,000 woodcutting and 10,000 fishing xp "
                "awarded. The kingdom now works for you: 'kingdom' to "
                "rule it — deposit coins, set the focus, and 'collect' "
                "here for what your subjects gather while you're away.",
                "bgreen")
            p.gain_xp("woodcutting", 10000)
            p.gain_xp("fishing", 10000)
        else:
            say(f"King Vargas: \"Maple logs {p.count('maple logs')}/10, "
                f"raw tuna {p.count('raw tuna')}/10. The groves and the "
                "jetty are right outside, regent-to-be.\"")
    else:
        say("King Vargas: \"The kingdom prospers under your regency — "
            "'kingdom' to rule, 'collect' for the stores.\"")


QUEST_TALK["throne_of_miscellania"] = talk_vargas

# --- the kingdom: passive production on the action clock ----------------------------
_KINGDOM_YIELD = {"wood": "maple logs", "fish": "raw tuna",
                  "mining": "coal", "herbs": "grimy ranarr"}
_KINGDOM_COST = 75          # coins per work unit
_KINGDOM_RATE = 8           # actions per work unit
_KINGDOM_MAX_UNITS = 30     # stockpile cap per collection


def _kingdom_pending(p):
    k = getattr(p, "kingdom", None)
    if not k:
        return 0
    elapsed = max(0, getattr(p, "actions", 0) - k.get("at", 0))
    return min(elapsed // _KINGDOM_RATE, _KINGDOM_MAX_UNITS,
               k.get("coffers", 0) // _KINGDOM_COST)


def cmd_kingdom(p, arg):
    if _q(p, "throne_of_miscellania") != "complete" or \
            getattr(p, "kingdom", None) is None:
        say("You rule nothing — yet. King Vargas of Miscellania is "
            "looking for a regent. (sail 'misc' from Rellekka)", "grey")
        return
    k = p.kingdom
    a = arg.strip().lower().split()
    if a and a[0] == "deposit":
        amt = 0
        if len(a) > 1 and a[1].isdigit():
            amt = min(int(a[1]), p.count("coins"), 500_000 - k["coffers"])
        if amt <= 0:
            say("Deposit how much? 'kingdom deposit 5000' (coffers cap "
                "500,000).", "grey")
            return
        p.take("coins", amt)
        k["coffers"] += amt
        say(f"You fund the coffers with {amt:,} coins "
            f"(now {k['coffers']:,}).", "gold")
        return
    if a and a[0] in ("focus", "assign") and len(a) > 1 \
            and a[1] in _KINGDOM_YIELD:
        k["focus"] = a[1]
        say(f"The workers turn to {a[1]} — they'll gather "
            f"{_KINGDOM_YIELD[a[1]]}.", "bgreen")
        return
    pend = _kingdom_pending(p)
    banner("The Kingdom of Miscellania", color="gold", line_color="brown")
    print("  " + paint(f"Coffers: {k['coffers']:,} coins", "gold")
          + paint(f"   Focus: {k['focus']} ({_KINGDOM_YIELD[k['focus']]})",
                  "bgreen"))
    print("  " + paint(f"Ready to collect: {pend} load"
                       f"{'s' if pend != 1 else ''}", "bcyan")
          + paint("  ('collect' on Miscellania)", "grey"))
    say("Rule with: kingdom deposit <coins> | kingdom focus "
        "wood/fish/mining/herbs", "grey")


HANDLERS["kingdom"] = cmd_kingdom
HANDLERS["rule"] = cmd_kingdom

_prev_cmd_collect_misc = cmd_collect


def cmd_collect(p, _a):                              # noqa: F811 (wraps prior)
    if p.location == "miscellania" and \
            _q(p, "throne_of_miscellania") == "complete" and \
            getattr(p, "kingdom", None):
        k = p.kingdom
        units = _kingdom_pending(p)
        if units <= 0:
            say("The stores are bare — fund the coffers ('kingdom "
                "deposit'), then adventure a while: your subjects work "
                "as you do.", "grey")
            return
        item = _KINGDOM_YIELD[k["focus"]]
        qty = units * 2
        cost = units * _KINGDOM_COST
        k["coffers"] -= cost
        k["at"] = getattr(p, "actions", 0)
        p.add(item, qty)
        say(f"Your subjects present the harvest: {qty}x {item} "
            f"(wages: {cost:,} coins from the coffers).", "bgreen")
        if random.random() < 0.25:
            gem = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
            p.add(gem)
            say(f"A grateful islander adds an {gem} to the pile.", "bcyan")
        return
    _prev_cmd_collect_misc(p, _a)


HANDLERS["collect"] = cmd_collect

# --- Lunar Isle -------------------------------------------------------------------------
ROOMS.update({
    "lunar_isle": dict(name="Lunar Isle",
        desc="A pale island under a moon that never quite sets. The "
             "Moonclan drift between houses inlaid with astral script; "
             "the ONEIROMANCER studies you with eyes full of sleep "
             "('talk'). Their bank vault hums, their store sells starlit "
             "runes, and the ASTRAL ALTAR glows at the isle's heart "
             "('pray altar', or 'craftrune' with rune essence).",
        exits={"sail": "rellekka", "dream": "dream_world"},
        bank=True, shop="moonclan", prayer_altar=True, altar="astral",
        npc="lunar_diplomacy", members=True),
    "dream_world": dict(name="The Dream World",
        desc="A shifting nowhere of moonlit water and doorways that open "
             "onto themselves. Something waits in the middle distance, "
             "wearing your face.",
        exits={"wake": "lunar_isle"},
        members=True,
        qlock=("lunar_diplomacy", ["dream", "complete"],
               "Only those the Oneiromancer has steeped in dream-potion "
               "may sleep this deep. (Quest: Lunar Diplomacy)")),
})
SHOPS["moonclan"] = {"astral rune": 120, "law rune": 240,
                     "earth rune": 8, "water rune": 8, "cosmic rune": 150,
                     "death rune": 310}

# --- Lunar Diplomacy (2 QP) --------------------------------------------------------------
ALL_QUESTS["lunar_diplomacy"] = "Lunar Diplomacy"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["lunar_diplomacy"] = 2
NPC_NAMES["lunar_diplomacy"] = "the Oneiromancer"
QUEST_STARTS["lunar_diplomacy"] = "the Oneiromancer, Lunar Isle (sail " \
                                  "'moon' from Rellekka)"
QUEST_HINTS["lunar_diplomacy"] = {
    "dream": "enter the Dream World ('dream') and defeat the one who "
             "wears your face",
}


def talk_oneiromancer(p):
    stage = _q(p, "lunar_diplomacy")
    if stage == "not_started":
        banner("Quest Start: Lunar Diplomacy", color="purple",
               line_color="bmagenta")
        say("The Oneiromancer: \"Outsider. Our magic is dreamt, not "
            "memorised — and no one wields it who has not faced the "
            "dreamer's trial. Sleep, and beat the only opponent who "
            "knows your every move: YOURSELF.\" She presses a warm "
            "potion into your hands and points to the dream door "
            "('dream').")
        p.quests["lunar_diplomacy"] = "dream"
    elif stage == "dream":
        say("The Oneiromancer: \"The dream waits ('dream'). You will "
            "know the opponent when you see them.\"")
    elif stage == "complete":
        say("The Oneiromancer: \"You out-dreamt yourself. The astral "
            "altar is open to you ('pray altar') — Vengeance suits you, "
            "I think.\"")


QUEST_TALK["lunar_diplomacy"] = talk_oneiromancer

# --- 'Me': the dream trial ------------------------------------------------------------
ME_ART = r"""
        .-''''''-.
       /  ______  \
      | |( .  . )| |       ME — it has your stance,
      | |   ..   | |        your scars, your grin.
      | | '----' | |
       \ \______/ /
        |_|    |_|
"""

ME_ATTACKS = [
    {"label": "your own favourite feint", "verb": "opens with",
     "color": ("bwhite", "bold"), "builder": _fx_jaws,
     "mult": 1.05, "w": 3, "atype": "slash"},
    {"label": "the spell you'd have cast", "verb": "counters with",
     "color": ("bmagenta", "bold"), "builder": _fx_bolt,
     "mult": 1.0, "w": 2, "atype": "magic"},
    {"label": "the arrow you didn't see", "verb": "looses",
     "color": ("bgreen", "bold"), "builder": _fx_bolt_blue,
     "mult": 0.95, "w": 2, "atype": "ranged"},
]


def _me_intro(name):
    return _fx((ME_ART, "grey", "dim"), (ME_ART, "bwhite"),
               (ME_ART, "bmagenta", "bold"))


def _me_death(name):
    return _fx((ME_ART, "bmagenta"), (ME_ART, "grey", "dim"))


_add_mob("me",
    {"abonus": 30, "atktype": ["slash", "magic", "ranged"], "att": 160,
     "cb": 314, "dstab": 70, "dslash": 70, "dcrush": 70, "dmagic": 70,
     "drange": 70, "def": 100, "hp": 220, "maxhit": 18, "str": 150,
     "weak": "crush"},
    [("astral rune", 10, 30, 1.0), ("coins", 4000, 12000, 1.0),
     ("grimy ranarr", 1, 4, 0.5)], members=True)
MONSTERS["me"]["boss"] = True
MONSTERS["me"]["rank"] = "boss"
_BOSSES.add("me")
BOSS_TURN["me"] = lambda p, m: _boss_take_turn(p, m, ME_ATTACKS)
BOSS_INTRO["me"] = _me_intro
BOSS_DEATH["me"] = _me_death
MONSTER_ART["me"] = ME_ART

QUEST_SPAWNS.append(("dream_world", "me",
                     lambda pl: _q(pl, "lunar_diplomacy") == "dream"))

# --- the lunar spellbook -------------------------------------------------------------
def _lunar_venge(p):
    if getattr(p, "venge", False):
        say("Vengeance already crackles around you.", "grey")
        return
    p.venge = True
    say("You raise your hand: the next blow that lands will REBOUND. "
        "\"Taste vengeance\" waits on your lips.", "bmagenta", "bold")


def _lunar_cure(p):
    if getattr(p, "poison", 0) > 0:
        p.poison = 0
        say("Moonlight washes the venom from your blood — cured.",
            "bcyan")
    else:
        say("Your blood is already clean.", "grey")


def _lunar_humidify(p):
    if p.count("waterskin") >= 12:
        say("You can't carry more water than that.", "grey")
        return
    p.add("waterskin", 4)
    say("Dew gathers from nothing — 4 waterskins condense into your "
        f"pack ({p.count('waterskin')} held).", "bblue")


SPELLS.update({
    "moonclan teleport": {"type": "tele", "dest": "lunar_isle", "lvl": 69,
                          "xp": 66, "book": "lunar",
                          "runes": {"astral rune": 2, "law rune": 1,
                                    "earth rune": 2}},
    "vengeance":  {"type": "lunar", "lvl": 62, "xp": 112, "book": "lunar",
                   "effect": _lunar_venge,
                   "runes": {"astral rune": 4, "death rune": 2,
                             "earth rune": 10}},
    "cure me":    {"type": "lunar", "lvl": 71, "xp": 69, "book": "lunar",
                   "effect": _lunar_cure,
                   "runes": {"astral rune": 2, "cosmic rune": 2}},
    "humidify":   {"type": "lunar", "lvl": 68, "xp": 65, "book": "lunar",
                   "effect": _lunar_humidify,
                   "runes": {"astral rune": 1, "water rune": 3,
                             "fire rune": 1}},
})


def _astral_altar(p):
    """Praying at Lunar Isle's altar swaps lunar <-> standard (post-quest)."""
    if _q(p, "lunar_diplomacy") != "complete":
        say("The astral altar hums, indifferent — the Moonclan do not "
            "share their dreams with strangers. (Quest: Lunar Diplomacy)",
            "grey")
        return
    book = getattr(p, "spellbook", "standard")
    p.spellbook = "lunar" if book != "lunar" else "standard"
    if p.spellbook == "lunar":
        say("The altar fills your mind with moonlit patterns — the LUNAR "
            "SPELLBOOK is yours (vengeance, cure me, humidify, moonclan "
            "teleport).", "bmagenta", "bold")
    else:
        say("The dream recedes; your STANDARD spellbook returns.",
            "bmagenta")


# --- kill hook: out-dream yourself ---------------------------------------------------
_prev_quest_on_kill_lunar = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _prev_quest_on_kill_lunar(p, target)
    if target == "me" and _q(p, "lunar_diplomacy") == "dream":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Lunar Diplomacy", color="byellow",
               line_color="gold")
        say("Your double smiles your smile, bows your bow, and comes "
            "apart into moonlight. You wake holding a SEAL OF PASSAGE — "
            "and the astral altar's patterns suddenly make sense. "
            "15,000 magic xp awarded. ('pray altar' on Lunar Isle to "
            "take up the lunar spellbook.)", "bgreen")
        p.gain_xp("magic", 15000)
        p.add("seal of passage")
        p.add("astral rune", 30)
        p.quests["lunar_diplomacy"] = "complete"


# ===========================================================================
#  RECIPE FOR DISASTER  (the Culinaromancer, the frozen banquet, and the
#                        BARROWS GLOVES)
# ===========================================================================
# The Duke's centenary banquet goes horribly wrong: the CULINAROMANCER, a
# chef-mage older than kingdoms, crashes the feast. Gypsy Aris freezes the
# hall in a bubble of stopped time — and only a hero seasoned by many
# quests (40 QP) can step inside and fight the courses he sends, one dish
# at a time, before facing the chef himself. His larder chest holds the
# finest gloves ever stitched.

# --- items ---------------------------------------------------------------------
add_item("bucket of water", 8)
SHOPS["general"]["bucket of water"] = 8
add_item("cooking gauntlets", 30000, members=True,
         equip={"slot": "gloves", "dstab": 2, "dslash": 2, "dcrush": 2})
EFFECT_NOTES["cooking gauntlets"] = ("heatproof chef's gauntlets — food "
                                     "burns far less often on your watch")
add_item("barrows gloves", 1500000, members=True, equip={
    "slot": "gloves", "astab": 12, "aslash": 12, "acrush": 12,
    "arange": 12, "amagic": 6, "str": 12, "dstab": 12, "dslash": 12,
    "dcrush": 12, "dmagic": 12, "drange": 12,
    "req": {"defence": 40}})
EFFECT_NOTES["barrows gloves"] = ("the Culinaromancer's masterwork — the "
                                  "finest gloves ever stitched, for any "
                                  "style of fight")

# --- the courses ------------------------------------------------------------------
AGRITH_ART = r"""
        \    _____    /
        (\ /     \ /)
         ( o     o )        AGRITH-NA-NA —
         /|  ___  |\         a demon of boiling banana!
        ( | (___) | )
         \|_______|/
          )/     \(
"""
FLAMBEED_ART = r"""
        (  )  (   )  (
       ) ____________ (
      ( /  (o)  (o)  \ )      FLAMBEED — a giant
       |     ____     |        served flambé!
      /|    (____)    |\
     ( |______________| )
        //    ||    \\
"""
KARAMEL_ART = r"""
         *   /\   *
          __/  \__
         | (o  o) |   *       KARAMEL — the ice
       * |   ..   |            queen of dessert!
         |  '--'  |  *
        /|________|\
       * _|_    _|_  *
"""
CULINAROMANCER_ART = r"""
           _______
          (  ___  )
          | (o o) |          the CULINAROMANCER —
         /|  \_/  |\          chef of the last supper!
        / |_______| \
       (__|  ) (  |__)
          |__| |__|
"""


def _karamel_freeze(p, m, dmg):
    if dmg > 0 and not getattr(p, "frozen", False) and random.random() < 0.4:
        p.frozen = True
        print("  " + paint("Caramel hardens around your legs — FROZEN "
                           "solid!", "bcyan"))


AGRITH_ATTACKS = [
    {"label": "a jet of boiling banana", "verb": "spews",
     "color": ("byellow", "bold"), "builder": _fx_miasma,
     "mult": 1.05, "w": 3, "atype": "magic"},
    {"label": "a peel-slick haymaker", "verb": "swings",
     "color": ("bred", "bold"), "builder": _fx_smash,
     "mult": 1.0, "w": 2, "atype": "crush"},
]
FLAMBEED_ATTACKS = [
    {"label": "a wave of kitchen-fire", "verb": "breathes",
     "color": ("orange", "bold"), "builder": _fx_hellfire,
     "mult": 1.1, "w": 3, "atype": "magic"},
    {"label": "a white-hot fist", "verb": "brings down",
     "color": ("bred", "bold"), "builder": _fx_smash,
     "mult": 1.0, "w": 2, "atype": "crush"},
]
KARAMEL_ATTACKS = [
    {"label": "a lance of frozen sugar", "verb": "hurls",
     "color": ("bcyan", "bold"), "builder": _fx_bolt_blue,
     "mult": 1.05, "w": 3, "atype": "magic", "effect": _karamel_freeze},
    {"label": "a brittle shriek", "verb": "lets out",
     "color": ("bwhite",), "builder": _fx_roar,
     "mult": 0.85, "w": 2, "atype": "ranged"},
]
CULINAROMANCER_ATTACKS = [
    {"label": "a volley of enchanted cutlery", "verb": "conjures",
     "color": ("bwhite", "bold"), "builder": _fx_bolt,
     "mult": 1.1, "w": 3, "atype": "ranged"},
    {"label": "a pot of scalding stew", "verb": "upends",
     "color": ("orange", "bold"), "builder": _fx_slag,
     "mult": 1.0, "w": 2, "atype": "magic"},
    {"label": "time itself, briefly", "verb": "pinches",
     "color": ("bmagenta", "bold"), "builder": _fx_bolt_blue,
     "mult": 0.9, "w": 1, "atype": "magic", "effect": _karamel_freeze},
]

_RFD_BOSSES = {
    "agrith-na-na": (AGRITH_ART, AGRITH_ATTACKS,
        {"abonus": 30, "atktype": ["magic", "crush"], "att": 150,
         "cb": 146, "dstab": 60, "dslash": 60, "dcrush": 45, "dmagic": 65,
         "drange": 60, "def": 90, "hp": 180, "maxhit": 15, "str": 130,
         "weak": "crush"},
        [("banana", 3, 8, 1.0), ("coins", 2000, 6000, 1.0)]),
    "flambeed": (FLAMBEED_ART, FLAMBEED_ATTACKS,
        {"abonus": 34, "atktype": ["magic", "crush"], "att": 160,
         "cb": 149, "dstab": 70, "dslash": 70, "dcrush": 50, "dmagic": 70,
         "drange": 70, "def": 100, "hp": 200, "maxhit": 17, "str": 150,
         "weak": "crush"},
        [("coins", 2500, 8000, 1.0), ("uncut ruby", 1, 2, 0.4)]),
    "karamel": (KARAMEL_ART, KARAMEL_ATTACKS,
        {"abonus": 36, "atktype": ["magic", "ranged"], "att": 170,
         "cb": 170, "dstab": 75, "dslash": 75, "dcrush": 55, "dmagic": 80,
         "drange": 75, "def": 105, "hp": 210, "maxhit": 18, "str": 150,
         "weak": "crush"},
        [("coins", 3000, 9000, 1.0), ("uncut diamond", 1, 1, 0.3)]),
    "culinaromancer": (CULINAROMANCER_ART, CULINAROMANCER_ATTACKS,
        {"abonus": 42, "atktype": ["ranged", "magic"], "att": 210,
         "cb": 510, "dstab": 90, "dslash": 90, "dcrush": 70, "dmagic": 95,
         "drange": 90, "def": 130, "hp": 280, "maxhit": 22, "str": 180,
         "weak": "crush"},
        [("coins", 10000, 30000, 1.0), ("uncut diamond", 1, 2, 0.5)]),
}
for _b, (_art, _atk, _st, _drops) in _RFD_BOSSES.items():
    _add_mob(_b, _st, _drops, members=True)
    MONSTERS[_b]["boss"] = True
    MONSTERS[_b]["rank"] = "boss"
    _BOSSES.add(_b)
    BOSS_TURN[_b] = (lambda atk: (lambda p, m:
                                  _boss_take_turn(p, m, atk)))(_atk)
    MONSTER_ART[_b] = _art
MONSTERS["flambeed"]["needs_water"] = True

# --- the frozen banquet --------------------------------------------------------------
ROOMS.update({
    "banquet_hall": dict(name="The Frozen Banquet",
        desc="The Duke's great hall, stopped mid-toast: goblets hang in "
             "the air, laughter frozen on a hundred faces. In the bubble "
             "of stopped time, something the Culinaromancer sent is "
             "moving — and it smells like dinner gone very wrong.",
        exits={"out": "lumbridge_castle"},
        members=True,
        qlock=("recipe_for_disaster",
               ["agrith", "flambeed", "karamel", "culinaromancer",
                "complete"],
               "The castle doors are sealed inside a shimmer of stopped "
               "time. Gypsy Aris beckons urgently ('talk gypsy'). "
               "(Quest: Recipe for Disaster)")),
})
ROOMS["lumbridge_castle"]["exits"]["banquet"] = "banquet_hall"
_castle_npc = ROOMS["lumbridge_castle"].get("npc")
ROOMS["lumbridge_castle"]["npc"] = (
    [_castle_npc, "recipe_for_disaster"] if isinstance(_castle_npc, str)
    else (_castle_npc or []) + ["recipe_for_disaster"])
ROOMS["lumbridge_castle"]["desc"] += (" Today the great hall glimmers "
                                      "strangely — GYPSY ARIS wrings her "
                                      "hands outside it ('talk gypsy').")
REGIONS["banquet_hall"] = "Lumbridge"

# --- Recipe for Disaster (6 QP, 40 QP to start) ---------------------------------------
ALL_QUESTS["recipe_for_disaster"] = "Recipe for Disaster"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["recipe_for_disaster"] = 6
NPC_NAMES["recipe_for_disaster"] = "Gypsy Aris"
QUEST_STARTS["recipe_for_disaster"] = "Gypsy Aris, Lumbridge Castle " \
                                      "(requires 40 quest points)"
QUEST_HINTS["recipe_for_disaster"] = {
    "agrith": "enter the frozen banquet ('banquet') and defeat "
              "AGRITH-NA-NA, the banana demon",
    "flambeed": "defeat FLAMBEED — carry a BUCKET OF WATER or his heat "
                "will soften your blade",
    "karamel": "defeat KARAMEL, the ice queen of dessert (she freezes)",
    "culinaromancer": "face the CULINAROMANCER himself",
}

_RFD_ORDER = ["agrith-na-na", "flambeed", "karamel", "culinaromancer"]
_RFD_STAGE = {"agrith-na-na": "agrith", "flambeed": "flambeed",
              "karamel": "karamel", "culinaromancer": "culinaromancer"}


def talk_gypsy(p):
    stage = _q(p, "recipe_for_disaster")
    if stage == "not_started":
        qp = quest_points(p)
        if qp < 40:
            say(f"Gypsy Aris: \"The magic sealing that hall would unmake "
                f"a novice. Come back a HERO — forty quest points, no "
                f"less. (You have {qp}.)\"", "byellow")
            return
        banner("Quest Start: Recipe for Disaster", color="purple",
               line_color="bmagenta")
        say("Gypsy Aris: \"The CULINAROMANCER crashed the Duke's banquet "
            "— a chef-mage old as hunger itself. I froze the hall around "
            "him, but my magic is a cork in a flood. He is sending his "
            "COURSES through, one dish at a time. Fight them in the "
            "frozen hall ('banquet') — and gods help you at dessert.\"")
        p.quests["recipe_for_disaster"] = "agrith"
    elif stage in ("agrith", "flambeed", "karamel", "culinaromancer"):
        hint = QUEST_HINTS["recipe_for_disaster"].get(stage, "")
        say(f"Gypsy Aris: \"The hall holds — barely. {hint.capitalize()}!\"")
    elif stage == "complete":
        say("Gypsy Aris: \"The banquet resumed as if nothing happened — "
            "nobody but us remembers. Wear those gloves well, hero.\"")


QUEST_TALK["recipe_for_disaster"] = talk_gypsy


def _rfd_alive(boss):
    return lambda pl: _q(pl, "recipe_for_disaster") == _RFD_STAGE[boss]


for _b in _RFD_ORDER:
    QUEST_SPAWNS.append(("banquet_hall", _b, _rfd_alive(_b)))


# --- kill hook: course by course, then the chef ---------------------------------------
_prev_quest_on_kill_rfd = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _prev_quest_on_kill_rfd(p, target)
    stage = _q(p, "recipe_for_disaster")
    if target == "agrith-na-na" and stage == "agrith":
        p.quests["recipe_for_disaster"] = "flambeed"
        say("The banana demon splatters — and the air shimmers as the "
            "next course arrives: FLAMBEED, wreathed in kitchen-fire. "
            "(Carry a bucket of water!)", "byellow", "bold")
    elif target == "flambeed" and stage == "flambeed":
        p.quests["recipe_for_disaster"] = "karamel"
        p.add("cooking gauntlets")
        say("Flambeed gutters out. In the hiss of steam you find COOKING "
            "GAUNTLETS, forge-cooled and perfect — and the hall grows "
            "suddenly, sweetly COLD. KARAMEL is served.", "byellow",
            "bold")
    elif target == "karamel" and stage == "karamel":
        p.quests["recipe_for_disaster"] = "culinaromancer"
        say("The ice queen shatters into sugar-glass — and the frozen "
            "feast falls silent. HE steps through the shimmer himself: "
            "the CULINAROMANCER.", "byellow", "bold")
    elif target == "culinaromancer" and stage == "culinaromancer":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Recipe for Disaster", color="byellow",
               line_color="gold")
        say("The Culinaromancer comes apart into spilt flour and old "
            "hunger, and time snaps back — the banquet resumes "
            "mid-toast, none the wiser. In his larder chest you find his "
            "masterwork: the BARROWS GLOVES, the finest ever stitched. "
            "25,000 cooking and 15,000 defence xp awarded.", "bgreen")
        p.gain_xp("cooking", 25000)
        p.gain_xp("defence", 15000)
        p.add("barrows gloves")
        p.quests["recipe_for_disaster"] = "complete"


# ===========================================================================
#  NEX & THE THEATRE OF BLOOD  (the pre-ToA apex)
# ===========================================================================
# Two of Gielinor's hardest doors. In the frozen heart of the God Wars
# Dungeon a fifth prison holds NEX, the Zarosian angel of death, four
# phases of shifting elements behind a 40-kill frozen door. And beneath
# Ver Sinhaza in Morytania, the vampyre matriarch VERZIK VITUR runs her
# THEATRE OF BLOOD — three acts of blood magic that end with the scythe
# of vitur, the deadliest weapon in the world.

# --- the ancient (Zarosian) armoury ------------------------------------------------
for _piece, _slot, _stats, _val in [
    ("torva full helm", "head",
     {"dstab": 59, "dslash": 61, "dcrush": 58, "dmagic": -3, "drange": 60,
      "str": 4}, 6_000_000),
    ("torva platebody", "body",
     {"dstab": 111, "dslash": 106, "dcrush": 118, "dmagic": -14,
      "drange": 113, "str": 6}, 12_000_000),
    ("torva platelegs", "legs",
     {"dstab": 87, "dslash": 84, "dcrush": 92, "dmagic": -11, "drange": 89,
      "str": 4}, 10_000_000),
]:
    _eq = {"slot": _slot, "req": {"defence": 80}}
    _eq.update(_stats)
    add_item(_piece, _val, members=True, equip=_eq)
EFFECT_NOTES["torva platebody"] = ("ancient Zarosian plate torn from Nex — "
                                   "the finest melee body in Gielinor")
add_item("nexling", 800000, members=True)
EFFECT_NOTES["nexling"] = "a tiny shadow that followed you out of Nex's prison"
add_item("zaryte crossbow", 8_000_000, members=True, equip={
    "slot": "weapon", "arange": 110, "two_handed": True,
    "req": {"ranged": 80}})
EFFECT_NOTES["zaryte crossbow"] = ("Nex's own crossbow, the most accurate "
                                   "there is. Fires every bolt")
for _a, (_kind, _lvl) in AMMO.items():
    EFFECT_NOTES[_a] = (f"fired from a {'crossbow' if _kind == 'bolt' else 'bow'} "
                        f"of level {_lvl} or more")

# --- NEX (four phases behind the frozen door) --------------------------------------
NEX_ART = r"""
        __/\  /\__
       /  o \/ o  \       N E X —
      |    /\/\    |       Angel of Death,
      |   ( <> )   |        Zaros's blade.
       \___\  /___/
      __/ | \/ | \__
     /   /|    |\   \
    ~   ' '    ' '   ~
"""

_NEX_PHASES = {
    "smoke": ("bwhite", "\"Fear the shadow!\" — NEX drapes herself in "
                        "SMOKE, and her strikes choke. (magic)"),
    "shadow": ("purple", "\"Embrace the SHADOW!\" — NEX drinks the light "
                         "and darkens. (magic, drains your stats)"),
    "blood": ("bred", "\"Flee, before I bleed you dry!\" — NEX turns to "
                      "BLOOD, healing on every hit. (ranged)"),
    "ice": ("bcyan", "\"Die now, in a prison of ICE!\" — NEX freezes the "
                     "chamber. (ranged, freezes)"),
}
_NEX_ORDER = ["smoke", "shadow", "blood", "ice"]


def _nex_take_turn(p, m):
    hp_frac = m["cur"] / m["hp"] if m["hp"] else 0
    phase_idx = min(3, int((1 - hp_frac) * 4))       # a phase per quarter hp
    phase = _NEX_ORDER[phase_idx]
    if m.get("nex_phase") != phase:
        m["nex_phase"] = phase
        color, cry = _NEX_PHASES[phase]
        say(cry, color, "bold")
        animate(_fx((NEX_ART, "grey"), (NEX_ART, color, "bold")),
                delay=0.12, center=True)
    atype = "magic" if phase in ("smoke", "shadow") else "ranged"
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    p_def_roll = _player_def_roll(p, atype)
    if random.random() < _accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, m["max_hit"])
        if p.prayer_protects(atype):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print("  " + paint(f"Nex strikes for {dmg}.", "bred") + "  "
              + paint("HP ", "white")
              + bar_meter(max(p.hp, 0), p.max_hp, 18))
        if dmg > 0 and p.hp > 0:
            if phase == "blood":                    # siphons your blood
                heal = min(max(1, dmg // 4), m["hp"] - m["cur"])
                m["cur"] += heal
                print("  " + paint(f"She drinks it in — Nex heals {heal}.",
                                   "bred"))
            elif phase == "shadow":                 # shadow saps your stats
                sd = getattr(p, "stat_drain", None) or {}
                p.stat_drain = sd
                for s in ("attack", "strength", "defence"):
                    sd[s] = sd.get(s, 0) + 1
                print("  " + paint("Shadow drains your strength. (-1 combat "
                                   "stats)", "purple"))
            elif phase == "ice" and not getattr(p, "frozen", False) \
                    and random.random() < 0.4:
                p.frozen = True
                print("  " + paint("A prison of ice locks around you — "
                                   "FROZEN!", "bcyan"))
    else:
        print("  " + paint("You throw yourself clear of the blow.", "grey"))
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
        if p.prayer_points <= 0:
            p.prayer_points = 0
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer "
                               "points).", "bmagenta"))
    return "died" if p.hp <= 0 else None


def _nex_intro(name):
    return _fx((NEX_ART, "grey", "dim"), (NEX_ART, "bwhite"),
               (NEX_ART, "purple", "bold"), (NEX_ART, "bred", "bold"))


def _nex_death(name):
    return _fx((NEX_ART, "bred"), (NEX_ART, "bcyan", "dim"),
               (NEX_ART, "grey", "dim"))


_add_mob("nex",
    {"abonus": 55, "atktype": ["magic", "ranged"], "att": 300, "cb": 1001,
     "dstab": 130, "dslash": 130, "dcrush": 130, "dmagic": 130,
     "drange": 130, "def": 140, "hp": 400, "maxhit": 26, "str": 250,
     "weak": "stab"},
    [("torva full helm", 1, 1, 0.03), ("torva platebody", 1, 1, 0.02),
     ("torva platelegs", 1, 1, 0.02), ("zaryte crossbow", 1, 1, 0.02),
     ("nexling", 1, 1, 0.1), ("blood rune", 30, 90, 1.0),
     ("death rune", 30, 90, 1.0), ("coins", 20000, 60000, 1.0)],
    members=True)
MONSTERS["nex"]["boss"] = True
MONSTERS["nex"]["rank"] = "boss"
_BOSSES.add("nex")
BOSS_TURN["nex"] = _nex_take_turn
BOSS_INTRO["nex"] = _nex_intro
BOSS_DEATH["nex"] = _nex_death
MONSTER_ART["nex"] = NEX_ART

# Nex's frozen prison, off the God Wars entrance, behind a 40-kill door.
ROOMS.update({
    "ancient_prison": dict(name="The Ancient Prison",
        desc="A vault older than the gods' war, sealed in black ice. "
             "Zarosian followers — the last of the Ancients — stand "
             "eternal guard, and behind a frozen door of forty locks, "
             "something with wings waits to wake.",
        exits={"out": "gwd_entrance", "frozen door": "nex_lair"},
        monsters=["spiritual warrior"], gwd=True, hostile=True,
        members=True),
    "nex_lair": dict(name="Nex's Lair",
        desc="A cathedral of ice around a single throne. NEX opens four "
             "eyes — smoke, shadow, blood and ice — and rises. \"There "
             "is no escape.\"",
        exits={"out": "ancient_prison"},
        monsters=["nex"], members=True,
        kc_lock=("ancient", 40)),
})
ROOMS["gwd_entrance"]["exits"]["prison"] = "ancient_prison"
ROOMS["gwd_entrance"]["desc"] += (" A side-passage of black ice descends to "
                                  "an ANCIENT PRISON ('prison') — colder "
                                  "than the war above.")
REGIONS.update({"ancient_prison": "Wilderness", "nex_lair": "Wilderness"})

# spiritual warriors here feed the 'ancient' kill count that opens Nex's door
_prev_victory_nex = _victory


def _victory(p, m):                                 # noqa: F811 (wraps prior)
    _prev_victory_nex(p, m)
    if m["name"] == "spiritual warrior" and p.location == "ancient_prison":
        kc = getattr(p, "gwd_kc", None)
        if kc is None:
            kc = p.gwd_kc = {}
        kc["ancient"] = kc.get("ancient", 0) + 1
        say(f"  Ancient kill count: {kc['ancient']}/40 "
            "(the frozen door listens).", "bcyan")


# ===========================================================================
#  THE THEATRE OF BLOOD  (Ver Sinhaza — three acts to Verzik Vitur)
# ===========================================================================
# --- the scythe & vampyric arsenal -------------------------------------------------
add_item("scythe of vitur", 15_000_000, members=True, equip={
    "slot": "weapon", "astab": 30, "aslash": 110, "acrush": 70, "str": 105,
    "two_handed": True, "req": {"attack": 80, "strength": 80}})
EFFECT_NOTES["scythe of vitur"] = ("a vampyre matriarch's scythe — it "
                                   "reaps in a wide arc, the deadliest "
                                   "slash ever forged")
add_item("justiciar faceguard", 5_000_000, members=True, equip={
    "slot": "head", "dstab": 65, "dslash": 68, "dcrush": 71, "dmagic": 5,
    "drange": 70, "req": {"defence": 75}})
EFFECT_NOTES["justiciar faceguard"] = ("saradomin justiciar plate, recovered "
                                       "from the Theatre — a wall of defence")
add_item("avernic defender", 4_000_000, members=True, equip={
    "slot": "shield", "astab": 30, "aslash": 30, "acrush": 30, "str": 8,
    "dstab": 65, "dslash": 68, "dcrush": 71, "req": {"defence": 70}})
EFFECT_NOTES["avernic defender"] = ("the finest defender in Gielinor — "
                                    "offhand offence and defence both")

# --- the three acts ------------------------------------------------------------------
MAIDEN_ART = r"""
        .-=========-.
       / (o)     (o) \      THE MAIDEN OF
      |    \  ^  /    |       SUGADINTI —
       \    '---'    /        blood boils up!
        './|_____|\.'
      ~~~ (  ) (  ) ~~~
"""
XARPUS_ART = r"""
         ___________
        /  \_/ \_/  \       XARPUS —
       | (o)  .  (o) |       the acid-spitter
        \  '-----'  /         drags itself close.
       __\_|_|_|_/__
      /  //     \\  \
"""
VERZIK_ART = r"""
        __/VVVV\__
       / (O)  (O) \        VERZIK VITUR —
      |  \  ||  /  |        matriarch of Ver Sinhaza,
      |   '-VV-'   |         mistress of the Theatre.
       \__|    |__/
      __/  \  /  \__
     /   \  ||  /   \
    ~     ''    ''    ~
"""


def _maiden_bloodspawn(p, m, dmg):
    if dmg > 0 and random.random() < 0.4:
        extra = min(random.randint(3, 8), max(0, p.hp - 1))
        if extra:
            p.hp -= extra
            m["cur"] = min(m["hp"], m["cur"] + extra)
            print("  " + paint(f"Blood-spawn skitter in — {extra} more, and "
                               "the Maiden drinks it.", "bred"))


def _xarpus_venom(p, m, dmg):
    if dmg > 0 and getattr(p, "poison", 0) < 4 and random.random() < 0.5:
        p.poison = 4
        print("  " + paint("Xarpus spits acid — VENOM burns in.", "green"))


def _verzik_web(p, m, dmg):
    if dmg > 0 and not getattr(p, "frozen", False) and random.random() < 0.35:
        p.frozen = True
        print("  " + paint("Verzik's web pins you fast — FROZEN!", "purple"))


MAIDEN_ATTACKS = [
    {"label": "a tide of boiling blood", "verb": "raises",
     "color": ("bred", "bold"), "builder": _fx_hellfire,
     "mult": 1.1, "w": 3, "atype": "magic", "effect": _maiden_bloodspawn},
    {"label": "a raking claw", "verb": "lashes with",
     "color": ("bred",), "builder": _fx_jaws,
     "mult": 0.95, "w": 2, "atype": "slash"},
]
XARPUS_ATTACKS = [
    {"label": "a mouthful of acid", "verb": "spits",
     "color": ("green", "bold"), "builder": _fx_miasma,
     "mult": 1.05, "w": 3, "atype": "ranged", "effect": _xarpus_venom},
    {"label": "a sweep of barbed legs", "verb": "scythes with",
     "color": ("bgreen",), "builder": _fx_tail,
     "mult": 0.95, "w": 2, "atype": "stab"},
]
VERZIK_ATTACKS = [
    {"label": "a bolt of raw blood-magic", "verb": "hurls",
     "color": ("bred", "bold"), "builder": _fx_bolt,
     "mult": 1.15, "w": 3, "atype": "magic"},
    {"label": "a cage of crimson web", "verb": "weaves",
     "color": ("purple", "bold"), "builder": _fx_web,
     "mult": 0.9, "w": 2, "atype": "ranged", "effect": _verzik_web},
    {"label": "a matriarch's lunge", "verb": "strikes with",
     "color": ("bmagenta", "bold"), "builder": _fx_charge,
     "mult": 1.05, "w": 2, "atype": "stab"},
]

_TOB = {
    "the maiden": (MAIDEN_ART, MAIDEN_ATTACKS,
        {"abonus": 45, "atktype": ["magic", "slash"], "att": 200,
         "cb": 560, "dstab": 100, "dslash": 100, "dcrush": 80,
         "dmagic": 100, "drange": 100, "def": 150, "hp": 280,
         "maxhit": 22, "str": 190, "weak": "crush"},
        [("coins", 8000, 20000, 1.0), ("blood rune", 20, 60, 0.8)]),
    "xarpus": (XARPUS_ART, XARPUS_ATTACKS,
        {"abonus": 47, "atktype": ["ranged", "stab"], "att": 210,
         "cb": 580, "dstab": 105, "dslash": 105, "dcrush": 90,
         "dmagic": 100, "drange": 105, "def": 160, "hp": 300,
         "maxhit": 23, "str": 195, "weak": "crush"},
        [("coins", 9000, 22000, 1.0), ("uncut diamond", 1, 3, 0.5)]),
    "verzik vitur": (VERZIK_ART, VERZIK_ATTACKS,
        {"abonus": 55, "atktype": ["magic", "ranged", "stab"], "att": 260,
         "cb": 1040, "dstab": 130, "dslash": 130, "dcrush": 110,
         "dmagic": 130, "drange": 130, "def": 220, "hp": 420,
         "maxhit": 27, "str": 240, "weak": "crush"},
        [("scythe of vitur", 1, 1, 0.02),
         ("justiciar faceguard", 1, 1, 0.03),
         ("avernic defender", 1, 1, 0.05), ("blood rune", 40, 120, 1.0),
         ("coins", 25000, 70000, 1.0)]),
}
for _b, (_art, _atk, _st, _drops) in _TOB.items():
    _add_mob(_b, _st, _drops, members=True)
    MONSTERS[_b]["boss"] = True
    MONSTERS[_b]["rank"] = "boss"
    _BOSSES.add(_b)
    BOSS_TURN[_b] = (lambda atk: (lambda p, m:
                                  _boss_take_turn(p, m, atk)))(_atk)
    MONSTER_ART[_b] = _art

# --- the theatre --------------------------------------------------------------------
ROOMS.update({
    "ver_sinhaza": dict(name="Ver Sinhaza",
        desc="A drowned vampyre town on Morytania's east coast, every "
             "window lit red. At its heart looms the THEATRE OF BLOOD — "
             "and the vampyre LADY who runs the door studies you like "
             "a ticket-holder ('talk'). The theatre gapes within "
             "('theatre').",
        exits={"west": "port_phasmatys", "theatre": "tob_maiden"},
        npc="theatre_of_blood", members=True),
    "tob_maiden": dict(name="Theatre of Blood — Act I",
        desc="The first stage: a pit of rising blood where the MAIDEN OF "
             "SUGADINTI holds court. A blood-slick exit leads back to the "
             "lobby ('leave').",
        exits={"leave": "ver_sinhaza"}, members=True,
        qlock=("theatre_of_blood", ["maiden", "xarpus", "verzik",
                                    "complete"],
               "The Theatre admits no one who hasn't paid the Lady's "
               "price. (speak to her at Ver Sinhaza)")),
    "tob_xarpus": dict(name="Theatre of Blood — Act II",
        desc="The stage shifts: a sunken arena of acid and bone where "
             "XARPUS, all eyes and venom, waits to be entertained "
             "('leave' quits the raid).",
        exits={"leave": "ver_sinhaza"}, members=True, quest_entry=True),
    "tob_verzik": dict(name="Theatre of Blood — Finale",
        desc="The grand stage, red-curtained and roaring. VERZIK VITUR "
             "descends from her throne to a standing ovation of the "
             "damned. \"Let us give them a SHOW.\" ('leave' quits)",
        exits={"leave": "ver_sinhaza"}, members=True, quest_entry=True),
})
ROOMS["port_phasmatys"]["exits"]["coast"] = "ver_sinhaza"
ROOMS["port_phasmatys"]["desc"] += (" The red lights of Ver Sinhaza burn "
                                    "along the coast east ('coast').")
REGIONS.update({"ver_sinhaza": "Morytania", "tob_maiden": "Morytania",
                "tob_xarpus": "Morytania", "tob_verzik": "Morytania"})
TRAVEL_HUBS["ver sinhaza"] = "ver_sinhaza"
TRAVEL_NAMES.append("Ver Sinhaza")

# --- The Theatre of Blood (quest-as-raid, 4 QP) ----------------------------------------
ALL_QUESTS["theatre_of_blood"] = "The Theatre of Blood"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["theatre_of_blood"] = 4
NPC_NAMES["theatre_of_blood"] = "the Lady of Ver Sinhaza"
QUEST_STARTS["theatre_of_blood"] = "the Lady of Ver Sinhaza (sail 'coast' " \
                                   "east of Port Phasmatys)"
QUEST_HINTS["theatre_of_blood"] = {
    "maiden": "enter the theatre and best the Maiden of Sugadinti (Act I)",
    "xarpus": "survive Xarpus, the acid-spitter (Act II)",
    "verzik": "face VERZIK VITUR herself for the scythe (Finale)",
}


def talk_tob_lady(p):
    stage = _q(p, "theatre_of_blood")
    if stage == "not_started":
        banner("Quest Start: The Theatre of Blood", color="purple",
               line_color="bmagenta")
        say("The Lady smiles, all teeth: \"An outsider, seeking the "
            "stage? How BRAVE. Three acts, adventurer — the Maiden, "
            "Xarpus, and my mistress VERZIK VITUR at the finale. Survive "
            "them and the scythe is yours. Die, and you were only ever "
            "the warm-up.\" She waves you through ('theatre').")
        p.quests["theatre_of_blood"] = "maiden"
    elif stage in ("maiden", "xarpus", "verzik"):
        hint = QUEST_HINTS["theatre_of_blood"].get(stage, "")
        say(f"The Lady: \"The show must go on. {hint.capitalize()}.\"")
    elif stage == "complete":
        say("The Lady inclines her head: \"You gave them a SHOW. Ver "
            "Sinhaza will speak of it for a century. Come back anytime — "
            "the theatre is always hungry.\"")


QUEST_TALK["theatre_of_blood"] = talk_tob_lady

# each act's boss is present only during its stage
for _b, _room, _stg in [("the maiden", "tob_maiden", "maiden"),
                        ("xarpus", "tob_xarpus", "xarpus"),
                        ("verzik vitur", "tob_verzik", "verzik")]:
    QUEST_SPAWNS.append(
        (_room, _b,
         (lambda s: lambda pl: _q(pl, "theatre_of_blood") == s)(_stg)))


# --- kill hook: act by act, then the matriarch ----------------------------------------
_prev_quest_on_kill_tob = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _prev_quest_on_kill_tob(p, target)
    stage = _q(p, "theatre_of_blood")
    if target == "the maiden" and stage == "maiden":
        p.quests["theatre_of_blood"] = "xarpus"
        p.location = "tob_xarpus"
        say("The Maiden bursts like a struck vein — and the stage sinks, "
            "carrying you to Act II. XARPUS is already watching.",
            "bred", "bold")
        cmd_look(p, "")
    elif target == "xarpus" and stage == "xarpus":
        p.quests["theatre_of_blood"] = "verzik"
        p.location = "tob_verzik"
        say("Xarpus folds up, still hissing, and the red curtain rises on "
            "the FINALE. VERZIK VITUR takes the stage.", "bred", "bold")
        cmd_look(p, "")
    elif target == "verzik vitur" and stage == "verzik":
        show_art(ART_QUEST, "gold", center=True)
        banner("THEATRE COMPLETE: VERZIK VITUR SLAIN", color="byellow",
               line_color="gold")
        say("Verzik Vitur falls from her own stage to silence, then to a "
            "roar — and the SCYTHE OF VITUR is yours, still warm. The "
            "deadliest weapon in Gielinor. 40,000 attack and 40,000 "
            "strength xp awarded. The Lady says the theatre is always "
            "open ('theatre' from Ver Sinhaza).", "bgreen")
        p.gain_xp("attack", 40000)
        p.gain_xp("strength", 40000)
        p.add("scythe of vitur")
        _log_loot(p, "scythe of vitur", 1, "verzik vitur")
        p.quests["theatre_of_blood"] = "complete"
        p.location = "ver_sinhaza"
# ===========================================================================
#  SLAYER UNLOCKS: auto-fight upgrades and the slayer ring
# ===========================================================================
# Bought once with slayer points ('slayerbuy') and kept in the save as
# p.unlocks. 'auto' lists them and switches the helpers on and off.

SLAYER_UNLOCKS = {
    "auto boss": (60, "auto-fight any boss you have beaten "
                      f"{BOSS_AUTO_KILLS} times"),
    "auto prayer": (60, "auto-fights use the right protection prayer"),
    "slayer ring": (75, "'task go' teleports to your task, 'task new' gets "
                        "one from anywhere"),
    "auto gear": (40, "swaps in carried gear that suits the monster"),
    "auto potions": (30, "auto-fights drink the boosts, prayer potions, "
                         "restores, antifire and antipoison you carry"),
}
SLAYER_REWARDS.update(SLAYER_UNLOCKS)
AUTO_BOSS_DRAIN = 2         # prayers drain this much faster in auto boss fights
_AUTO_TOGGLES = {"prayer": "auto prayer", "potions": "auto potions",
                 "gear": "auto gear"}

# The dragon-hunter weapons promise a bonus against anything draconic; these
# older dragons were missing the flag that grants it.
for _d in ("green dragon", "red dragon", "bronze dragon", "iron dragon",
           "steel dragon", "king black dragon", "elvarg"):
    MONSTERS[_d]["dragon"] = True
_FIRE_BREATHERS = {n for n, _m in MONSTERS.items() if _m.get("dragonfire")} \
    | {"king black dragon", "elvarg", "galvek", "vorkath"}
AUTO_RESTORE_AT = 10        # levels drained before an auto-fight spends a restore
for _d in _FIRE_BREATHERS:
    MONSTERS[_d]["drops"].append(("dragon scale dust", 1, 3, 1.0))


def _owns(p, unlock):
    return unlock in (getattr(p, "unlocks", None) or [])


def _auto_on(p, unlock):
    """Bought, and not switched off."""
    return _owns(p, unlock) and unlock not in (getattr(p, "auto_off", None) or [])


def _boss_auto_block(p, boss):
    """Why this boss cannot be auto-fought yet, or None."""
    kc = _boss_kills(p, boss)
    if kc < BOSS_AUTO_KILLS:
        return (f"it can't be auto-fought until you have beaten it "
                f"{BOSS_AUTO_KILLS} times ({kc}/{BOSS_AUTO_KILLS})")
    if not _owns(p, "auto boss"):
        return ("it can't be auto-fought without the AUTO BOSS unlock "
                f"({SLAYER_UNLOCKS['auto boss'][0]} slayer points, from "
                "Vannaka in Edgeville)")
    return None


def cmd_auto(p, arg):
    """'auto' lists the auto-fight unlocks; 'auto prayer off' switches one."""
    parts = arg.lower().split()
    if parts:
        name = next((k for k in _AUTO_TOGGLES
                     if k.startswith(parts[0].rstrip("s"))), None)
        if not name or parts[1:] not in ([], ["on"], ["off"]):
            say("'auto prayer off', 'auto potions on', 'auto gear off'... "
                "'auto' alone lists them.", "grey")
            return False
        unlock = _AUTO_TOGGLES[name]
        if not _owns(p, unlock):
            say(f"You need the {unlock} unlock first "
                f"({SLAYER_UNLOCKS[unlock][0]} slayer points, from Vannaka in "
                "Edgeville).", "byellow")
            return False
        off = [u for u in (getattr(p, "auto_off", None) or []) if u != unlock]
        on = parts[1] == "on" if parts[1:] else not _auto_on(p, unlock)
        p.auto_off = off if on else off + [unlock]
        say(f"{unlock.capitalize()} is {'ON' if on else 'OFF'}.", "bcyan")
        return
    banner("Slayer unlocks", color="teal", line_color="teal")
    print("  " + paint(f"Your points: {p.slayer_points}", "white"))
    for name, (cost, desc) in SLAYER_UNLOCKS.items():
        state = (f"{cost} pts" if not _owns(p, name) else
                 "on" if _auto_on(p, name) else "off")
        print(f"  {name:13} " + paint(f"{state:>6}", "bgreen" if state == "on"
                                      else "teal") + "  " + paint(desc, "grey"))
    say("  Buy them from Vannaka in Edgeville: 'slayerbuy <name>'. Switch one "
        "with 'auto prayer off'.", "grey")
    say(f"  Prayers drain {AUTO_BOSS_DRAIN}x as fast when auto-fighting "
        "bosses.", "grey")


_buy_other_reward = cmd_slayerbuy


def cmd_slayerbuy(p, arg):                          # noqa: F811 (wraps prior)
    want = arg.strip().lower()
    hits = [want] if want in SLAYER_REWARDS else \
        [n for n in SLAYER_REWARDS if want and want in n]
    if len(hits) > 1 and p.location == "edgeville":
        say("Which one? " + ", ".join(hits), "grey")
        return False
    if not hits or hits[0] not in SLAYER_UNLOCKS or p.location != "edgeville" \
            or not getattr(p, "members", False):
        return _buy_other_reward(p, hits[0] if hits else arg)
    name = hits[0]
    if _owns(p, name):
        say(f"You already have the {name} unlock.", "grey")
        return False
    cost = SLAYER_UNLOCKS[name][0]
    if p.slayer_points < cost:
        say(f"You need {cost} slayer points ({p.slayer_points} held). "
            "Complete tasks to earn more.", "byellow")
        return False
    p.slayer_points -= cost
    p.unlocks = list(getattr(p, "unlocks", None) or []) + [name]
    say(f"UNLOCKED: {name.upper()} — {SLAYER_UNLOCKS[name][1]}.", "teal", "bold")
    say(f"  {p.slayer_points} points left. 'auto' lists your unlocks.", "grey")


HANDLERS["auto"] = cmd_auto
HANDLERS["slayerbuy"] = HANDLERS["rewards"] = cmd_slayerbuy


# --- auto prayer and auto potions (called from _fight_auto) -----------------
def _worth_it(p, m):
    """Weak monsters are not worth prayer points or potions."""
    return m.get("boss") or m["max_hit"] * 10 >= p.max_hp


def _note_threat(m, kind, weight):
    """Remember which attack styles a boss has shown in this fight."""
    seen = m.setdefault("threat", {})
    seen[kind] = seen.get(kind, 0) + weight


def _threat(m):
    """The attack style to protect against, from what a player could see."""
    if m["name"].startswith("verac"):
        return None                       # his flail goes through prayer
    if m["name"] in BROTHERS:
        t = BROTHERS[m["name"]]
    elif m.get("zul_form"):
        t = _ZULRAH_FORMS[m["zul_form"]]["atype"]
    elif m.get("nex_phase"):
        t = "magic" if m["nex_phase"] in ("smoke", "shadow") else "ranged"
    elif m.get("threat"):
        t = max(m["threat"], key=m["threat"].get)
    else:
        t = m.get("hun_style") or _monster_atk_type(m)
    return t if t in ("magic", "ranged") else "melee"


def _auto_pray(p, m):
    if not _auto_on(p, "auto prayer") or p.prayer_points <= 0 \
            or not _worth_it(p, m):
        return
    want = next((n for n, (lvl, _d, _b, prot) in PRAYERS.items()
                 if prot and prot == _threat(m) and p.lvl("prayer") >= lvl
                 and _in_book(p, n)), None)
    if "soul split" in p.active_prayers:    # your choice over a deflect curse
        return
    keep = [n for n in p.active_prayers if n not in _OVERHEAD or not want]
    keep = [n for n in keep if not PRAYERS[n][3]]
    p.active_prayers = keep + ([want] if want else [])


def _auto_drink(p, pot):
    cmd_drink(p, pot)
    drank = getattr(p, "auto_drank", None)
    if drank is not None:
        drank[pot] = drank.get(pot, 0) + 1


def _auto_boost(p, m):
    """Before the fight: one boost per combat skill that has none."""
    if not _auto_on(p, "auto potions"):
        return
    if m["name"] in _FIRE_BREATHERS and not _potion_on(p, "fire") \
            and not _potion_on(p, "superfire"):
        pot = next((n for n in ("super antifire", "antifire") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
    if not _worth_it(p, m):
        return
    skills = {"ranged": ("ranged", "defence"), "magic": ("magic", "defence")}.get(
        p.style, ("attack", "strength", "defence"))
    if p.stat_boost.get(skills[0], 0) <= 0:
        pot = next((n for n in ("overload", "super combat") if p.has(n)
                    and skills[0] in POTIONS[n]["effect"][1]), None)
        if pot:
            _auto_drink(p, pot)
    for skill in skills:
        if p.stat_boost.get(skill, 0) <= 0:
            pot = next((n for n in (f"super {skill}", f"{skill} potion", {
                "ranged": "ranging potion"}.get(skill, "")) if p.has(n)), None)
            if pot:
                _auto_drink(p, pot)


def _auto_sip(p, m):
    """During the fight. True if the turn went on a drink, as it does when you
    drink by hand."""
    if not _auto_on(p, "auto potions"):
        return False
    praying = p.active_prayers or (_auto_on(p, "auto prayer") and _worth_it(p, m)
                                   and _threat(m) and p.lvl("prayer") >= 37)
    if praying and p.prayer_points <= p.prayer_max() * 0.25 \
            and (p.has("prayer potion") or p.has("super restore")):
        _auto_drink(p, "prayer potion" if p.has("prayer potion") else "super restore")
        return True
    if max((p.stat_drain or {}).values(), default=0) >= AUTO_RESTORE_AT:
        pot = next((n for n in ("restore potion", "super restore") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
            return True
    if getattr(p, "poison", 0) >= 4:
        pot = next((n for n in ("superantipoison", "antipoison") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
            return True
    return False


# --- auto gear --------------------------------------------------------------
def _can_wear(p, item):
    info = ITEMS.get(item, {})
    eq = info.get("equip")
    return bool(eq) and not (info.get("members") and not getattr(p, "members", False)) \
        and all(p.lvl(s) >= n for s, n in eq.get("req", {}).items()) \
        and (not eq.get("quest") or p.quests.get(eq["quest"]) == "complete")


def _two_handed(item):
    return bool(item and ITEMS[item]["equip"].get("two_handed"))


def _melee_value(p, m, weapon):
    """(average damage per swing before misses are rolled, best stance)"""
    worn, stance = p.equipment, getattr(p, "attack_type", "slash")
    p.equipment = dict(worn, weapon=weapon)
    best = (-1, stance)
    for t in ("stab", "slash", "crush"):
        p.attack_type = t
        _k, _t, att, hit = _player_attack(p, m)
        if m.get("dragon") and weapon and ITEMS[weapon]["equip"].get("dragon_bane"):
            att, hit = att * 1.2, hit * 1.25
        if m.get("carapace") and t != "crush":
            hit /= 2
        if m.get("corporeal") and "spear" not in (weapon or ""):
            hit /= 2
        foe = (m["defence"] + 9) * (m.get("dbonus", {}).get(t, 0) + 64)
        best = max(best, (_accuracy(att, foe) * hit, t), key=lambda b: b[0])
    p.equipment, p.attack_type = worn, stance
    return best


def _suited_gear(p, m, base, stance):
    """The base outfit with pieces swapped for this monster, and the stance."""
    want = dict(base)
    pool = [i for i in set(p.inventory) | set(filter(None, p.equipment.values()))
            if _can_wear(p, i)]
    have = lambda *names: next((n for n in names if n in pool), None)
    slot_of = lambda i: ITEMS[i]["equip"]["slot"]
    name = m["name"]
    task = getattr(p, "slayer_task", None) or {}
    on_task = task.get("remaining", 0) > 0 and task.get("monster") == name
    helm = None
    if name in ("banshee", "aberrant spectre") or on_task:
        helm = have("slayer helmet")
    if not helm and name == "banshee":
        helm = have("earmuffs")
    if not helm and on_task:
        helm = have("black mask")
    if helm:
        want["head"] = helm
    shield = have("dragonfire ward", "anti-dragon shield") \
        if name in _FIRE_BREATHERS else \
        have("mirror shield") if name == "basilisk" else None
    if p.style == "melee":
        def value(w):
            return _melee_value(p, m, w)[0]
        arms = [i for i in pool if slot_of(i) == "weapon"
                and "arange" not in ITEMS[i]["equip"]]
        special = [w for w in arms
                   if (m.get("dragon") and ITEMS[w]["equip"].get("dragon_bane"))
                   or (m.get("corporeal") and "spear" in w) or m.get("carapace")]
        now = want.get("weapon")
        best = max([now] + special, key=value)
        if shield and _two_handed(best):    # is a free hand worth the swap?
            one = max((w for w in arms if not _two_handed(w)), key=value,
                      default=None)
            if one and value(one) >= value(best) * 0.6:
                best = one
        if best != now or m.get("carapace"):
            want["weapon"], stance = best, _melee_value(p, m, best)[1]
    elif p.style == "ranged" and m.get("dragon"):
        bow = next((i for i in pool if slot_of(i) == "weapon"
                    and "arange" in ITEMS[i]["equip"]
                    and ITEMS[i]["equip"].get("dragon_bane")
                    and _best_ammo(p, i)), None)
        want["weapon"] = bow or want.get("weapon")
    if _two_handed(want.get("weapon")):
        want["shield"] = None
    elif shield:
        want["shield"] = shield
    return want, stance


def _auto_kit(p, m):
    """Before a fight: undo the last swap, then swap for this monster. Your own
    outfit is remembered, so it comes back at the next fight."""
    if not _auto_on(p, "auto gear") or getattr(p, "duel", None):
        return
    worn, stance = dict(p.equipment), getattr(p, "attack_type", "slash")
    base = dict(worn)
    last = getattr(p, "kit_base", None) or {}
    for slot, (mine, swapped) in last.get("slots", {}).items():
        # a slot you changed yourself since then is left alone
        if worn.get(slot) == swapped and (mine is None or p.has(mine)):
            base[slot] = mine
            if slot == "weapon":
                stance = last["stance"]
    if _two_handed(base.get("weapon")) and base.get("shield"):
        base["shield"] = None
    want, new_stance = _suited_gear(p, m, base, stance)
    p.kit_base = {"stance": stance, "slots": {
        s: [base.get(s), want.get(s)] for s in want if want.get(s) != base.get(s)}}
    changed = [s for s in want if want.get(s) != worn.get(s)]
    for s in changed:
        if worn.get(s):
            p.add(worn[s])
    for s in changed:
        if want.get(s):
            p.take(want[s])
        p.equipment[s] = want.get(s)
    p.attack_type = new_stance
    if changed:
        say("  (auto gear: " + (", ".join(want[s] for s in changed if want[s])
                                or "back to your own kit") + ")", "teal")


# --- Barrows: 'dig auto' ------------------------------------------------------
def _brothers_left(p):
    return [b for b in BROTHERS if b not in set(getattr(p, "barrows", []))]


_dig_by_hand = cmd_dig


def cmd_dig(p, arg):                                # noqa: F811 (wraps prior)
    words = arg.lower().split()
    if p.location != "barrows_mounds" or not (set(words) & {"auto", "all"}):
        return _dig_by_hand(p, arg)
    left = _brothers_left(p)
    if not left:
        return _dig_by_hand(p, "")
    if not p.find_tool("spade"):
        say("You need a spade (general store).", "byellow")
        return False
    for b in left:
        why = _boss_auto_block(p, b)
        if why:
            say(f"You can't auto-fight the brothers yet. {b.title()}: {why}.",
                "bmagenta")
            return False
    _start_auto(p, left[0], len(left), barrows=True)


HANDLERS["dig"] = cmd_dig


# --- the slayer ring: 'task go' and 'task new' --------------------------------
_MASTERS = {"turael": talk_turael, "vannaka": talk_slayer_master,
            "duradel": talk_duradel}


def _door_open(p, room):
    """Could this player walk through the door? Doors that take a key or a
    god's kill count must be opened by hand."""
    r = ROOMS[room]
    ql, sl, gl = r.get("qlock"), r.get("stat_lock"), r.get("gear_lock")
    worn = set(filter(None, p.equipment.values()))
    return not (r.get("key") or r.get("kc_lock")
                or (r.get("members") and not getattr(p, "members", False))
                or (ql and _q(p, ql[0]) not in ql[1])
                or (sl and sum(p.lvl(s) for s in sl[0]) < sl[1])
                or (gl and any(not any(a in worn for a in i.split("|"))
                               for i in gl[0])))


def _reachable(p):
    """{room: entry fees on the way} for every room you could walk to."""
    todo = ["lumbridge_castle"] + [r for r in TRAVEL_HUBS.values()
                                   if _door_open(p, r)]
    fees = {r: 0 for r in todo}
    for room in todo:
        for to in ROOMS[room]["exits"].values():
            if to in ROOMS and to not in fees and _door_open(p, to):
                fees[to] = fees[room] + (ROOMS[to].get("fee") or (0,))[0]
                todo.append(to)
    return fees


def _task_places(p, mon):
    """[(room, fee)] where the monster lives and you may go, calmest first."""
    fees = _reachable(p)
    seen = getattr(p, "seen", None) or set()
    rooms = [r for r in ROOMS if r in fees and mon in _room_monsters(p, r)]
    return [(r, fees[r]) for r in sorted(rooms, key=lambda r: (
        REGIONS.get(r) == "Wilderness", bool(ROOMS[r].get("hostile")), fees[r],
        r not in seen, ROOMS[r]["name"]))]


def _task_go(p, where):
    t = getattr(p, "slayer_task", None)
    if not t or t["remaining"] <= 0:
        say("You have no slayer task. 'task new' gets one.", "byellow")
        return False
    mon = t["monster"]
    places = _task_places(p, mon)
    if not places:
        homes = sorted({r["name"] for r in ROOMS.values()
                        if mon in r.get("monsters", [])})
        say(f"The ring can't take you to a {mon} yet: {', '.join(homes[:4])} "
            "is behind a quest, level or gear requirement you don't meet.",
            "byellow")
        return False
    picks = [x for x in places if where in ROOMS[x[0]]["name"].lower()]
    if not picks:
        say(f"No {mon}s there. Try: "
            + ", ".join(ROOMS[r]["name"] for r, _f in places), "grey")
        return False
    if any(r == p.location for r, _f in picks):
        say(f"You are already among the {mon}s.", "grey")
        return
    room, fee = picks[0]
    if fee and not p.has("coins", fee):
        say(f"Entry to {ROOMS[room]['name']} costs {fee} coins — you can't "
            "pay.", "byellow")
        return False
    if fee:
        p.take("coins", fee)
        say(f"You pay the {fee} coin entry fee.", "grey")
    if getattr(p, "cave_wave", 0) or getattr(p, "inferno_wave", 0):
        p.cave_wave = p.inferno_wave = 0
        say("You leave — your run is abandoned.", "byellow")
    if getattr(p, "plunder_tier", 0):
        p.plunder_tier = 0
    p.location = room
    getattr(p, "seen", set()).add(room)
    say(f"The slayer ring flares, and you land among the {mon}s.", "teal", "bold")
    others = [ROOMS[r]["name"] for r, _f in places if r != room]
    if others:
        say("  (Also at: " + ", ".join(others[:4])
            + ". 'task go <place>' picks one.)", "grey")
    cmd_look(p, "")
    _maybe_ambush(p)


def _task_new(p, who):
    t = getattr(p, "slayer_task", None)
    busy = t and t["remaining"] > 0
    master = next((m for m in _MASTERS if who and m.startswith(who)), None)
    if who and not master:
        say("Masters: Turael, Vannaka, Duradel.", "grey")
        return False
    if not master:
        master = "duradel" if p.combat_level() >= 100 and p.lvl("slayer") >= 50 \
            else "vannaka"
    _MASTERS[master](p)
    return False if busy or p.slayer_task is t else None


def cmd_task_ring(p, arg):
    parts = arg.strip().lower().split(maxsplit=1)
    if not parts:
        cmd_task(p, "")
        if _owns(p, "slayer ring"):
            say("  Slayer ring: 'task go' teleports to your task, 'task new' "
                "gets one. 'fight task all' fights it.", "teal")
        return
    act, rest = parts[0], parts[1] if parts[1:] else ""
    if act not in ("go", "new"):
        say("'task', 'task go [place]' or 'task new [master]'.", "grey")
        return False
    if not _owns(p, "slayer ring"):
        say("You need the SLAYER RING unlock "
            f"({SLAYER_UNLOCKS['slayer ring'][0]} slayer points, from Vannaka "
            "in Edgeville).", "byellow")
        return False
    return _task_go(p, rest) if act == "go" else _task_new(p, rest)


HANDLERS["task"] = cmd_task_ring
# ===========================================================================
#  LOOK UP  (item, monster and training reference for the browser panel)
# ===========================================================================
# Built from the live tables, so new content shows up without extra work.

_ATTACK_LABELS = [("astab", "stab"), ("aslash", "slash"), ("acrush", "crush"),
                  ("arange", "ranged"), ("amagic", "magic")]
_DEFENCE_LABELS = [("dstab", "stab"), ("dslash", "slash"), ("dcrush", "crush"),
                   ("drange", "ranged"), ("dmagic", "magic")]
_BONUS_LABELS = [("str", "strength"), ("rstr", "ranged strength"),
                 ("mdmg", "magic damage"), ("prayer", "prayer")]


def _lookup_places():
    """{monster: [room names]} for everything that lives in a room. Monsters
    that only appear in quests and scripted fights are left out on purpose."""
    places = {}
    for r in ROOMS.values():
        for m in r.get("monsters") or []:
            if m in MONSTERS and r["name"] not in places.setdefault(m, []):
                places[m].append(r["name"])
    return places


def _lookup_items(places):
    """[name, value, category, members only, details]"""
    out = []
    for name, it in sorted(ITEMS.items()):
        if name == "coins":
            continue
        eq = it.get("equip") or {}
        slot = eq.get("slot", "")
        info = []
        if it.get("heal"):
            info.append(f"Heals {it['heal']}")
        if eq:
            info.append(slot.capitalize()
                        + (" (two-handed)" if eq.get("two_handed") else ""))
            for title, labels in (("Attack", _ATTACK_LABELS),
                                  ("Defence", _DEFENCE_LABELS),
                                  ("Bonus", _BONUS_LABELS)):
                bits = [f"{lbl} {eq[k]:+d}" for k, lbl in labels if eq.get(k)]
                if bits:
                    info.append(f"{title}: " + ", ".join(bits))
            if eq.get("req"):
                info.append("Needs " + ", ".join(
                    f"{n} {s}" for s, n in eq["req"].items()))
            if eq.get("quest"):
                info.append("Quest-locked: "
                            + ALL_QUESTS.get(eq["quest"], eq["quest"]))
        sp = SPECIAL_ATTACKS.get(name)
        if sp:
            info.append(f"Special: {sp['name']} ({sp['cost']}%), {sp['desc']}")
        if name in EFFECT_NOTES:
            info.append("Effect: " + EFFECT_NOTES[name])
        for title, row in _guide_lines(name):
            info.append(f"{title}: {row}")
        if slot in ("weapon", "ammo"):
            cat = "w"
        elif eq and not it.get("tool"):
            cat = "a"
        elif it.get("heal") or it.get("potion"):
            cat = "f"
        elif name.endswith(" rune"):
            cat = "r"
        elif it.get("tool"):
            cat = "t"
        elif name.endswith("seed"):
            cat = "s"
        else:
            cat = "m"
        out.append([name, it["value"], cat, int(bool(it.get("members"))),
                    "|".join(info)])
    return out


def _lookup_monsters(places):
    """[name, level, slayer masters (t, v, d) and boss (b), members only,
    details]"""
    out = []
    for name, rooms in places.items():
        m = MONSTERS[name]
        tags = "".join(c for c, pool in (("t", TURAEL_TARGETS),
                                         ("v", SLAYER_TARGETS),
                                         ("d", DURADEL_TARGETS)) if name in pool)
        info = [f"Hitpoints {m['hp']}, max hit {m['max_hit']}, attacks with "
                + "/".join(m.get("atktype", ["crush"]))]
        weak = m.get("weakness") or m.get("weak")
        if weak:
            info.append(f"Weak to {weak}")
        if m.get("slayer_req"):
            info.append(f"Needs slayer {m['slayer_req']}")
        info.append("Found at: " + ", ".join(rooms))
        drops = []
        for item, lo, hi, chance in sorted(m["drops"], key=lambda d: -d[3]):
            qty = f" {lo}-{hi}" if hi > lo else f" x{lo}" if lo > 1 else ""
            drops.append(f"{item}{qty} ({_drop_rarity(chance)[0]})")
        if drops:
            info.append("Drops: " + ", ".join(drops))
        out.append([name, m.get("level", 0), tags + ("b" if m.get("boss") else ""),
                    int(bool(m.get("members"))), "|".join(info)])
    return sorted(out, key=lambda x: (x[1], x[0]))


def _slayer_rate(pool, lo, hi, level):
    """Average slayer xp per kill for a master, with points spent on tomes."""
    pool = [m for m in pool if MONSTERS[m].get("slayer_req", 0) <= level]
    kills = (lo + hi) / 2
    hp = sum(MONSTERS[m]["hp"] for m in pool) / len(pool)
    pts = sum(SLAYER_POINTS.get(MONSTERS[m].get("rank"), 5)
              for m in pool) / len(pool) * 1.6       # streak: x3 5th, x5 10th
    tome = pts / SLAYER_REWARDS["slayer tome"][0] * 2500
    return int(round((hp + tome / kills) * XP_RATE, -1))


def _lookup_skills():
    """{skill: [notes, [[level, command, xp per action, details], ...]]}"""
    out = {}

    def where(key, val):
        found = []
        for r in ROOMS.values():
            v = r.get(key)
            if (v is True and val is True) or \
                    (isinstance(v, (list, tuple)) and val in v):
                if r["name"] not in found:
                    found.append(r["name"])
        return ", ".join(found)

    def add(skill, notes, rows=()):
        out[skill] = [notes, [[lv, cmd, round(xp * XP_RATE), more]
                              for lv, cmd, xp, more
                              in sorted(rows, key=lambda x: (x[0], x[2]))]]

    def mats(d):
        return ", ".join(f"{q} {i}" for i, q in d.items())

    members = "Members skill. Membership is free: type membership."
    by_level = lambda pool: ", ".join(
        sorted(pool, key=lambda m: MONSTERS[m].get("level", 0)))
    add("slayer", [
        members,
        "Three slayer masters give tasks. Talk to one to start. All three "
        "share one task, so finish it before taking another.",
        "Turael, Taverley: 8 to 15 kills of " + by_level(TURAEL_TARGETS) + ".",
        "Vannaka, Edgeville: 10 to 25 kills of " + by_level(SLAYER_TARGETS) + ".",
        "Duradel, Brimhaven: 15 to 35 kills, needs combat 100 and slayer 50. "
        + ", ".join(m + (f" (slayer {MONSTERS[m]['slayer_req']})"
                         if MONSTERS[m].get("slayer_req") else "")
                    for m in sorted(DURADEL_TARGETS, key=lambda m:
                                    MONSTERS[m].get("slayer_req", 0))) + ".",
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
        "Turael's monsters have the fewest hitpoints."])
    add("attack, strength, defence", [
        f"Each melee kill gives {4 * XP_RATE} times the monster's hitpoints "
        "as XP, split across the three skills.",
        "train attack, train strength or train defence puts all of it in one "
        "skill.",
        "Every kill also trains hitpoints, at a third of that amount."])
    add("ranged", [
        f"Each kill with a bow gives {4 * XP_RATE} times the monster's "
        "hitpoints as XP.", "Use style ranged or gear ranged."])
    rows = []
    for n, s in SPELLS.items():
        if s["type"] == "combat":
            rows.append((s["lvl"], "autocast " + n, int(max(1, s["xp"] // 2)),
                         f"Per cast, plus {round(s['xp'] * 2 * XP_RATE):,} per "
                         f"kill. Max hit {s['max']}. " + mats(s["runes"])
                         + (" (ancient spellbook)" if s.get("book") else "")))
        else:
            rows.append((s["lvl"], n + " (lunar spellbook)" if s.get("book")
                         else "cast " + n, s["xp"], mats(s["runes"])))
    for n, (made, lv, xp, runes) in ENCHANT.items():
        rows.append((lv, "enchant " + n, xp, f"Makes a {made}. " + mats(runes)))
    add("magic", ["Combat spells give XP for each cast and again for the kill."],
        rows)
    add("prayer", [
        "The Ectofuntus in Port Phasmatys (worship) gives 2.5 times this XP. "
        "Burying at the Wilderness Chaos Temple gives 1.5 times.",
        "Prayers: " + "; ".join(f"{n} {PRAYERS[n][0]}" for n in _REGULAR) + ".",
        "Curses, after The Temple at Senntisten: "
        + "; ".join(f"{n} {v[0]}" for n, v in _CURSES.items()) + "."],
        [(1, "bury " + n, it["bury"][1], "") for n, it in ITEMS.items()
         if "bury" in it])
    add("woodcutting", ["XP is per log cut. Better axes chop faster in repeated runs."],
        [(lv, "chop " + t, xp, where("trees", t))
         for t, (_i, lv, xp) in TREES.items()])
    add("mining", ["XP is per ore. Better pickaxes mine faster in repeated runs."],
        [(lv, "mine " + t, xp, where("rocks", t))
         for t, (_i, lv, xp) in ROCKS.items()])
    add("fishing", ["Each fish needs the tool shown in brackets. 'fish <name>' picks one.",
                    "A dragon harpoon (61) or crystal harpoon (71) catches faster at "
                    "harpoon spots."],
        [(lv, f"fish {f.replace('raw ', '')} ({FISH_SPOTS[tool][1]})", xp,
          where("fish_tools", tool))
         for tool, fish in FISH.items() for f, lv, xp in fish])
    add("cooking", ["Use a range or a fire. Burnt food gives no cooked item.",
                    "Ranges: " + where("range", True) + "."],
        [(RAW_TO_COOKED[n][2], "cook " + n, xp, "")
         for n, xp in COOK_XP.items()])
    add("firemaking", ["Needs a tinderbox.",
                       f"'bonfire <logs>' burns {BONFIRE_LOGS} logs for more maximum hitpoints, "
                       "up to 5.6%. Your level sets how much, the logs set how many kills: "
                       + ", ".join(f"{i} {n}" for i, n in BONFIRE_KILLS.items()) + "."],
        [(FIRE_LEVELS.get(n, 1), "light " + n, it["log_fm_xp"], "") for n, it in ITEMS.items()
         if "log_fm_xp" in it])
    rows = [(lv, "smelt " + bar, xp, mats(ores) + (
        ". Half are ruined without a ring of forging" if bar == "iron bar"
        else ""))
            for bar, (ores, lv, xp) in SMELT.items()]
    for metal, base in SMITH_METAL_LVL.items():
        for kind, nbars in SMITH_BARS.items():
            if f"{metal} {kind}" in ITEMS:
                rows.append((_smith_level(metal, kind), f"smith {metal} {kind}",
                             nbars * (12 + base // 3), f"{nbars} {metal} bar"
                             + ("s" if nbars > 1 else "")))
    add("smithing", [
        "Smelt at a furnace: " + where("furnace", True) + ".",
        "Smith at an anvil with a hammer: " + where("anvil", True) + ".",
        "Add all to make as many as you can, for example smith bronze dagger "
        "all.",
        "Every item of one metal gives the same XP per bar."], rows)
    rows = [(lv, "craft " + n, xp, f"{q} {mat}")
            for n, (mat, q, lv, xp) in CRAFT_RECIPES.items()
            if mat.endswith("leather")]
    rows += [(lv, "craft " + n, xp, "gold bar" + (f" and {gem}" if gem else "")
              + ", at a furnace") for n, (gem, lv, xp) in JEWELLERY.items()]
    rows += [(lv, "cut " + n.replace("uncut ", ""), xp, n)
             for n, (_g, lv, xp) in GEM_CUT.items()]
    add("crafting", ["Some rare monster drops can also be crafted. They are "
                     "left out here."], rows)
    add("herblore", [],
        [(lv, "clean " + n, xp, "") for n, (_c, lv, xp) in HERBS.items()]
        + [(r["lvl"], "brew " + n, r["xp"], mats({i: q for i, q in _brew_needs(n).items() if i != "vial of water"}))
           for n, r in POTIONS.items()])
    add("fletching", ["Bow strings are spun from flax, which grows at "
                      + where("pick", "flax") + "."],
        [(lv, "fletch " + bow, xp, logs) for logs, bows in FLETCH_CUT.items()
         for bow, lv, xp in bows]
        + [(lv, "string " + bow, xp, f"{un} and a bow string")
           for un, (bow, lv, xp) in FLETCH_STRING.items()])
    altars = {r["altar"]: r["name"] for r in ROOMS.values() if r.get("altar")}
    add("runecrafting", [
        "XP is per essence. Each 'craftrune' uses up to 28.",
        "Mine essence at " + where("rocks", "rune essence") + ". Each swing gives 1, "
        "plus 1 more for every 10 Mining levels."],
        [(lv, n, xp, altars.get(n.replace(" rune", ""), ""))
         for n, (lv, xp) in RUNECRAFT.items()])
    add("thieving", [members, "Plunder moves up a room each time, as far as "
                     "your level allows."],
        [(v[0], "pickpocket " + n, v[1], where("pickpocket", n))
         for n, v in PICKPOCKET.items()]
        + [(v[0], "steal " + n, v[1], where("stalls", n))
           for n, v in STALLS.items()]
        + [(lv, f"plunder, room {i}", xp, ROOMS["plunder_pyramid"]["name"])
           for i, (lv, xp) in enumerate(PLUNDER_TIERS, 1)])
    rows = []
    for r in ROOMS.values():
        course = r.get("agility_course")
        if course:
            lv, xp, _dmg, *n = AGILITY_COURSE if course is True else course
            rows.append((lv, "agility at " + r["name"], xp,
                         f"{n[0]} obstacles a lap" if n else ""))
    add("agility", [members, "XP is per obstacle. A fall gives half.",
                    "Agility makes each room you run cost less energy, from 8 to 3, "
                    "and brings energy back up to three times as fast.",
                    f"One finished rooftop lap in {round(1 / MARK_CHANCE)} gives a mark of grace. "
                    "Grace in Burthorpe trades them for graceful clothes."], rows)
    add("farming", [
        members, "'farm <seed>' plants, waters and picks. XP is per harvest; "
        "watering a crop adds more, and makes it grow twice as fast.",
        "Trees grow slowly by themselves. The XP is for the grown tree.",
        "Gardeners plant the seeds in your bank and bank the harvest, with no XP "
        "for you: " + ", ".join(f"{ROOMS[r]['name']} (level {lv}, {fee:,} coins)"
                                for r, (_n, lv, fee) in GARDENERS.items()) + ".",
        "Wyson in Falador Park trades mole claws and skins for seeds."],
        [(s[1], "farm " + _crop_name(n), _crop_xp(n, (s[4] + s[5]) / 2), where("patches", s[0]))
         for n, s in SEEDS.items()])
    add("construction", [
        members, "Build in your house, reached from Rimmington. Build a piece "
        "again as often as you like, for example build oak larder all.",
        "Planks come from the sawmill north of the Grand Exchange. Teak and "
        "mahogany grow at Tai Bwo Wannai.",
        "Contracts give more XP per plank. Get one in Varrock, Falador or "
        "Ardougne with contract new, then contract go and contract fix. "
        + " ".join(f"{t.capitalize()}, level {d[0]}: {d[3]} to {d[4]} {d[1]}s, "
                   f"{d[5] * XP_RATE:,} bonus XP." for t, d in CONTRACTS.items())],
        [(f[0], "build " + n, f[2], mats(f[1])) for n, f in FURNITURE.items()])
    add("hunter", [members, "Set traps at Feldip Hunting Grounds, then check "
                   "them after a few actions."],
        [(h[1], "settrap " + n, h[3], f"{h[0]}, ready after {h[2]} actions")
         for n, h in HUNT.items()])
    return out


def web_lookup():
    """Everything the browser's Look Up panel shows, as one JSON object."""
    places = _lookup_places()
    return json.dumps({"items": _lookup_items(places),
                       "monsters": _lookup_monsters(places),
                       "skills": _lookup_skills()})
# ===========================================================================
#  COMMAND BOX  (coloring, suggestions and a preview while you type)
# ===========================================================================
# web_suggest() reads the half-typed command and says what each part means.
# A pool lists what can follow a verb: [(name, note, usable now), ...].

_VERB_HELP = {
    "look": "Describe where you are", "go": "Walk one step: go north",
    "goto": "Walk to a place you know: goto bank",
    "travel": "Go to a city", "stats": "Your skills",
    "inventory": "What you carry. Add a word to filter: inventory bar",
    "equipment": "What you wear", "equip": "Wear or wield an item",
    "unequip": "Take off an item", "drop": "Drop an item",
    "gear": "Wear your best kit for a style",
    "style": "Set your combat style", "autocast": "Pick a combat spell",
    "train": "Choose which melee skill gets the XP",
    "fight": "Attack something here. Add a number or all to keep fighting",
    "spec": "Use your weapon's special attack",
    "eat": "Eat food", "drink": "Drink a potion", "pray": "Use a prayer",
    "autoeat": "Eat automatically when badly hurt", "cast": "Cast a spell",
    "chop": "Cut a tree", "mine": "Mine a rock", "fish": "Fish here",
    "cook": "Cook raw food", "light": "Light a fire", "bonfire": "Burn 5 logs for extra hitpoints",
    "rack": "Hang skill capes at home", "unrack": "Take a cape down",
    "grace": "Marks of grace for graceful clothes", "pet": "Choose who follows you", "bury": "Bury bones",
    "smelt": "Turn ore into bars", "smith": "Make metal items from bars",
    "craft": "Make leather and jewellery", "cut": "Cut a gem or a tree",
    "fletch": "Make a bow", "string": "String a bow", "spin": "Spin wool or flax",
    "tan": "Tan hides", "clean": "Clean a herb", "brew": "Mix a potion",
    "enchant": "Enchant a ring or amulet", "craftrune": "Turn essence into runes",
    "bank": "See your bank", "deposit": "Put items in the bank",
    "withdraw": "Take items from the bank", "shop": "See what the shop sells",
    "buy": "Buy from the shop", "sell": "Sell to the shop at 40% of value",
    "ge": "Buy what you have had before, or sell for 40% of value",
    "alch": "Turn an item into coins: 60% of value with high alchemy",
    "talk": "Talk to someone here", "examine": "Details of an item or monster",
    "use": "What an item is for", "log": "Your collection log",
    "quests": "Your quest journal", "goal": "What to do next",
    "task": "Your slayer task", "auto": "Your slayer unlocks, on or off", "slayerbuy": "Spend slayer points",
    "pickpocket": "Pick a pocket", "steal": "Steal from a stall",
    "plant": "Plant a seed", "harvest": "Harvest a patch",
    "farm": "Plant, water or pick a patch; alone, lists yours",
    "hire": "Hire the gardener here", "gardeners": "Who plants from your bank",
    "wyson": "Trade mole parts for seeds", "saw": "Saw logs into planks",
    "build": "Build furniture at home", "contract": "Carpentry jobs in three towns",
    "ava": "Make an ammo-saving backpack", "translate": "Work out Ava's notes",
    "upgrades": "Big projects for your house", "nests": "Empty the bird table",
    "feast": "Eat to 10 over full health", "bathe": "Use the restoration pool",
    "servant": "Have your logs sawn", "dummy": "Your odds against a monster",
    "mount": "Hang a boss trophy", "dungeon": "Keep monsters at home",
    "portal": "Go to a boss", "fuse": "Join two rings", "unfuse": "Part a fused ring", "settrap": "Set a hunting trap",
    "check": "Check your traps", "rest": "Recover in a city",
    "map": "World map", "help": "All commands", "me": "Your character",
    "bestiary": "What you have killed", "agility": "Run a lap",
    "ritual": "Touch the four seals",
    "membership": "Unlock members content, free",
}

# commands that need something in the room: (test, what is missing)
_VERB_PLACE = {
    "smelt": (lambda p, r: r.get("furnace"), "furnace"),
    "smith": (lambda p, r: r.get("anvil") or _house_perk(p, "workbench"),
              "anvil"),
    "deposit": (lambda p, r: r.get("bank"), "bank"),
    "withdraw": (lambda p, r: r.get("bank"), "bank"),
    "bank": (lambda p, r: r.get("bank"), "bank"),
    "buy": (lambda p, r: r.get("shop"), "shop"),
    "sell": (lambda p, r: r.get("shop"), "shop"),
    "shop": (lambda p, r: r.get("shop"), "shop"),
    "ge": (lambda p, r: r.get("ge"), "Grand Exchange"),
    "tan": (lambda p, r: r.get("tanner"), "tanner"),
    "agility": (lambda p, r: r.get("agility_course"), "agility course"),
    "cook": (lambda p, r: r.get("range") or _house_perk(p, "kitchen range")
             or ((getattr(p, "fire", None) or {}).get("room") == p.location),
             "range or fire"),
    "spin": (lambda p, r: r.get("spinning_wheel"), "spinning wheel"),
    "plant": (lambda p, r: r.get("patches"), "farming patch"),
    "harvest": (lambda p, r: r.get("patches"), "farming patch"),
    "saw": (lambda p, r: p.location == "sawmill", "sawmill"),
    "build": (lambda p, r: p.location == "your_house", "house of yours"),
    "settrap": (lambda p, r: p.location == "feldip_hills", "hunting ground"),
    "slayerbuy": (lambda p, r: p.location == "edgeville", "Vannaka"),
    "worship": (lambda p, r: r.get("ectofuntus"), "Ectofuntus"),
}

_COMBAT_VERBS = ["attack", "spec", "eat", "drink", "pray", "flee", "style",
                 "gear", "autocast", "examine", "inventory", "stats"]


def _canonical_verb(verb):
    """The first name a handler was registered under: 'inv' -> 'inventory'."""
    if verb in ("chop", "cut", "fletch", "string"):   # same code, other pools
        return verb
    fn = HANDLERS.get(verb)
    return next((v for v, f in HANDLERS.items() if f is fn), verb)


def _recipe(p, skill, level, mats, xp):
    """(note, usable) for something made from materials you carry."""
    if p.lvl(skill) < level:
        return f"Needs {skill} {level}", False
    short = [f"{q - p.count(i):,} more {i}" for i, q in mats.items()
             if p.count(i) < q]
    if short:
        return "Needs " + ", ".join(short), False
    times = min(p.count(i) // q for i, q in mats.items())
    uses = ", ".join(f"{q} {i}" for i, q in mats.items())
    return (f"Uses {uses}. You can make {times:,}. "
            f"{int(xp * XP_RATE):,} XP each", True)


def _have(p, names, note=None):
    return [(i, note(i) if note else f"You have {p.count(i):,}", True)
            for i in sorted(names) if p.count(i)]


def _alch_pool(p, name=None):
    """What you could turn into coins, and for how much each."""
    s = SPELLS[name or ("high alchemy" if p.lvl("magic") >= 55 else "low alchemy")]
    return [(f"{name} {i}" if name else i, f"{max(1, int(ITEMS[i]['value'] * s['ratio'])):,}"
             f" coins each. You have {p.count(i):,}", p.lvl("magic") >= s["lvl"])
            for i in sorted(p.inventory) if i != "coins" and i in ITEMS]


def _spell_pool(p, combat_only):
    out = []
    for n, s in SPELLS.items():
        if s.get("book", "standard") != getattr(p, "spellbook", "standard") \
                or (combat_only and s["type"] != "combat"):
            continue
        ok = p.lvl("magic") >= s["lvl"]
        runes = ", ".join(f"{q} {r}" for r, q in s["runes"].items())
        if s["type"] == "alch":         # needs an item: offer the ones you hold
            out += _alch_pool(p, n)
            continue
        out.append((n, runes if ok else f"Needs magic {s['lvl']}", ok))
    return out


def _monster_note(m):
    d = MONSTERS[m]
    weak = d.get("weakness") or d.get("weak")
    return (f"Level {d.get('level', '?')}, {d['hp']} hitpoints, max hit "
            f"{d['max_hit']}" + (f", weak to {weak}" if weak else ""))


def _command_pool(p, verb):
    """What can follow this verb, or None if it takes nothing."""
    r = _room_view(p)
    inv = p.inventory
    lv = p.lvl
    if verb == "go":
        return [(d, ROOMS[t]["name"], True) for d, t in r["exits"].items()
                if t in ROOMS]
    if verb == "goto":
        seen = (getattr(p, "seen", None) or set()) | {p.location}
        names = {ROOMS[k]["name"].lower() for k in seen if k in ROOMS}
        return [(s, "The nearest one you know", True) for s in _GOTO_SERVICES] \
            + [(n, "You have been there", True) for n in sorted(names)]
    if verb == "travel":
        out = []
        for n in TRAVEL_NAMES:
            to = ROOMS.get(TRAVEL_HUBS.get(n.lower()))
            if not to:
                continue
            lock = to.get("qlock")
            shut = "Needs membership" if to.get("members") and not p.members \
                else "Locked by a quest" \
                if lock and _q(p, lock[0]) not in lock[1] else ""
            out.append((n.lower(), shut, not shut))
        return out
    if verb == "stats":
        return [(s, f"Level {lv(s)}", True) for s in SKILLS]
    if verb in ("inventory", "drop", "deposit"):
        return ([("seeds", "All your seeds, for the gardeners", True)]
                if verb == "deposit" and any(i in SEEDS for i in inv) else []) + _have(p, inv, lambda i: f"You have {p.count(i):,}, worth "
                     f"{ITEMS.get(i, {}).get('value', 0) * p.count(i):,}")
    if verb == "sell":
        return _have(p, [i for i in inv if i != "coins"], lambda i:
                     f"The shop pays {max(1, int(ITEMS.get(i, {}).get('value', 1) * 0.4)):,}"
                     f" each. You have {p.count(i):,}")
    if verb == "withdraw":
        return [(i, f"{q:,} in the bank", True)
                for i, q in sorted(p.bank.items()) if q > 0]
    if verb == "buy":
        stock = SHOPS.get(r.get("shop"), {})
        return [(i, f"Costs {c:,}", p.coins >= c) for i, c in stock.items()]
    if verb == "ge":
        return [("buy", "ge buy <item> [n]", True),
                ("sell", "ge sell <item> [n|all]", True)]
    if verb == "ge buy":
        return [(i, f"Costs {d['value']:,}", p.coins >= d["value"])
                for i, d in sorted(ITEMS.items())
                if i in p.owned and i != "coins" and not d.get("no_ge")]
    if verb == "alch":
        return _alch_pool(p)
    if verb == "ge sell":
        return _have(p, [i for i in inv if i != "coins" and i in ITEMS],
                     lambda i: f"Sells for {_resale(i):,} each. "
                     f"You have {p.count(i):,}")
    if verb == "log":
        done = lambda items: f"{_log_count(p, items)}/{len(items)} found"
        return [(s, done({i for g in _log_pages().values() if g["section"] == s
                          for i in g["items"]}), True) for s in LOG_SECTIONS] \
            + [("missing", "Pages closest to done", True),
               ("recent", "Your latest finds", True)] \
            + [(n, done(g["items"]), True) for n, g in _log_pages().items()]
    if verb == "use":
        return _have(p, inv)
    if verb == "examine":
        near = [m for m in _room_monsters(p) if m in MONSTERS]
        return [(m, _monster_note(m), True) for m in near] + _have(p, inv) \
            + [(i, f"Worth {d['value']:,}", True)
               for i, d in sorted(ITEMS.items()) if i not in inv]
    if verb == "equip":
        out = []
        for i in sorted(inv):
            eq = ITEMS.get(i, {}).get("equip")
            if eq:
                need = [f"{n} {s}" for s, n in (eq.get("req") or {}).items()
                        if lv(s) < n]
                out.append((i, "Needs " + ", ".join(need) if need
                            else f"Goes in your {eq['slot']} slot", not need))
        return out
    if verb == "unequip":
        return [(s, i, True) for s, i in p.equipment.items() if i]
    if verb == "eat":
        full = p.hp >= p.max_hp
        return [(i, "You are at full health" if full else
                 f"Heals {ITEMS[i]['heal']}. You have {p.count(i):,}", not full)
                for i in _foods(p)]
    if verb == "drink":
        return _have(p, [i for i in inv if ITEMS.get(i, {}).get("potion")],
                     lambda i: f"You have {p.count(i):,}"
                     + (f": {EFFECT_NOTES[i]}" if i in EFFECT_NOTES else ""))
    if verb == "style":
        return [(s, "", True) for s in ("melee", "ranged", "magic", "stab",
                                        "slash", "crush")]
    if verb == "gear":
        return [(s, "", True) for s in ("melee", "ranged", "magic")]
    if verb == "train":
        return [(s, "", True) for s in ("attack", "strength", "defence",
                                        "shared")]
    if verb == "autoeat":
        return [("on", "", True), ("off", "", True)]
    if verb == "automap":
        return [("off", "", True), ("compass", "", True), ("full", "", True)]
    if verb == "pray":
        altar = bool(r.get("prayer_altar"))
        return [("recharge", "" if altar else "No altar here", altar)] + \
            [(n, f"Prayer {v[0]}: {_prayer_words(n)}", lv("prayer") >= v[0])
             for n, v in PRAYERS.items() if _in_book(p, n)] + \
            [(b, "Change prayer book", p.location == "senntisten"
              or _house_perk(p, "chapel altar")) for b in ("curses", "normal")
             if _q(p, "temple_senntisten") == "complete"
             and b != _prayer_book(p)]
    if verb == "ritual":
        return []
    if verb == "cast":
        return _spell_pool(p, False)
    if verb == "autocast":
        return _spell_pool(p, True)
    if verb == "dig" and p.location == "barrows_mounds":
        return [("auto", "Fight every brother left", not any(
            _boss_auto_block(p, b) for b in _brothers_left(p)))] + \
            [(b.split()[0], "", True) for b in _brothers_left(p)]
    if verb == "fight":
        return [(m, _monster_note(m), True) for m in _room_monsters(p)
                if m in MONSTERS]
    if verb == "talk":
        npc = r.get("npc") or []
        return [(NPC_NAMES[k].lower(), "", True)
                for k in (npc if isinstance(npc, list) else [npc])
                if k in NPC_NAMES]
    if verb == "task":
        ring = _owns(p, "slayer ring")
        return [("go", "Teleport to your task" if ring else "Needs the slayer ring", ring),
                ("new", "Get a new task" if ring else "Needs the slayer ring", ring)]
    if verb == "auto":
        return [(f"{k} {s}", "" if _owns(p, u) else "Not unlocked yet", _owns(p, u))
                for k, u in _AUTO_TOGGLES.items() for s in ("on", "off")]
    if verb == "slayerbuy":
        return [(n, "Already yours" if _owns(p, n) else f"{c} points: {d}",
                 p.slayer_points >= c and not _owns(p, n))
                for n, (c, d) in SLAYER_REWARDS.items()]

    def gather(rows, skill):
        return [(n, f"{int(xp * XP_RATE):,} {skill} XP" if lv(skill) >= need
                 else f"Needs {skill} {need}", lv(skill) >= need)
                for n, need, xp in rows]
    trees = [(t, TREES[t][1], TREES[t][2]) for t in r.get("trees", [])]
    if verb == "chop":
        return gather(trees, "woodcutting")
    if verb == "cut":
        return gather(trees, "woodcutting") + \
            [(g, *_recipe(p, "crafting", need, {un: 1}, xp))
             for un, (g, need, xp) in GEM_CUT.items()]
    if verb == "mine":
        return gather([(k, ROCKS[k][1], ROCKS[k][2])
                       for k in r.get("rocks", [])], "mining")
    if verb == "fish":
        return gather([(f.replace("raw ", ""), need, xp)
                       for t in r.get("fish_tools", [])
                       for f, need, xp in FISH[t]], "fishing")
    if verb == "pickpocket":
        return gather([(t, *PICKPOCKET[t][:2]) for t in r.get("pickpocket", [])
                       if t in PICKPOCKET], "thieving")
    if verb == "steal":
        return gather([(t, *STALLS[t][:2]) for t in r.get("stalls", [])
                       if t in STALLS], "thieving")
    if verb == "pick":
        return [(i, "", True) for i in r.get("pick", [])]
    if verb == "harvest":
        out = []
        for t in r.get("patches", []):
            crop = getattr(p, "farm", {}).get(f"{p.location}:{t}")
            ready = bool(crop) and _patch_state(p, crop)[0]
            out.append((t, "Ready" if ready else "Still growing" if crop
                        else "Nothing planted", ready))
        return out
    if verb == "cook":
        return [(i, *_recipe(p, "cooking", RAW_TO_COOKED[i][2], {i: 1}, xp))
                for i, xp in COOK_XP.items() if i in RAW_TO_COOKED]
    if verb == "rack":
        return [("all", "Every skill cape you carry", True)] + [
            (s, CAPE_PERKS[s], True) for s in SKILLS if p.has(f"{s} cape")]
    if verb == "unrack":
        return [(s, CAPE_PERKS[s], True) for s in _racked(p)]
    if verb == "grace":
        return [(s, f"{n} marks. You have {p.count('mark of grace')}",
                 p.has("mark of grace", n)) for s, (n, _slot) in GRACE.items()]
    if verb == "pet":
        return [("off", "Walk alone", True)] + [
            (i, "", True) for i in PETS.values() if p.has(i) or p.bank.get(i)]
    if verb == "bonfire":
        return [(i, *_recipe(p, "firemaking", FIRE_LEVELS.get(i, 1), {i: BONFIRE_LOGS},
                             BONFIRE_LOGS * ITEMS[i]["log_fm_xp"])) for i in BONFIRE_KILLS]
    if verb == "light":
        return [(i, *_recipe(p, "firemaking", FIRE_LEVELS.get(i, 1), {i: 1}, d["log_fm_xp"]))
                for i, d in ITEMS.items() if "log_fm_xp" in d]
    if verb in ("bury", "worship"):
        return [(i, *_recipe(p, "prayer", 1, {i: 1}, d["bury"][1]
                             * (2.5 if verb == "worship" else 1)))
                for i, d in ITEMS.items() if "bury" in d]
    if verb == "smelt":
        return [(b, *_recipe(p, "smithing", need, _smelt_needs(p, b), xp))
                for b, (_o, need, xp) in SMELT.items()]
    if verb == "smith":
        return [(f"{m} {k}", *_recipe(p, "smithing", _smith_level(m, k),
                                      {f"{m} bar": n}, n * (12 + base // 3)))
                for m, base in SMITH_METAL_LVL.items()
                for k, n in SMITH_BARS.items() if f"{m} {k}" in ITEMS]
    if verb == "craft":
        return [(n, *_recipe(p, "crafting", need, {mat: q}, xp))
                for n, (mat, q, need, xp) in CRAFT_RECIPES.items()] + \
            [(n, *_recipe(p, "crafting", need,
                          {"gold bar": 1, **({gem: 1} if gem else {})}, xp))
             for n, (gem, need, xp) in JEWELLERY.items() if r.get("furnace")]
    if verb == "fletch":
        return [(b, *_recipe(p, "fletching", need, {logs: 1}, xp))
                for logs, bows in FLETCH_CUT.items() for b, need, xp in bows] + (
            [(n, *_recipe(p, "fletching", d[0], _ammo_mats(n), d[3]))
             for n, d in FLETCH_AMMO.items()] if _house_perk(p, "fletching bench") else [])
    if verb == "string":
        return [(b, *_recipe(p, "fletching", need, {un: 1, "bow string": 1}, xp))
                for un, (b, need, xp) in FLETCH_STRING.items()]
    if verb == "spin":
        return _have(p, ["wool", "flax"])
    if verb == "tan":
        return _have(p, TAN_HIDES, lambda i: f"{TAN_HIDES[i][1]} coins each. "
                     f"You have {p.count(i):,}")
    if verb == "clean":
        return [(g, *_recipe(p, "herblore", need, {g: 1}, xp))
                for g, (_h, need, xp) in HERBS.items()]
    if verb == "brew":
        return [(n, *_recipe(p, "herblore", d["lvl"],
                             _brew_needs(n), d["xp"]))
                for n, d in POTIONS.items()]
    if verb == "enchant":
        return [(b, *_recipe(p, "magic", need, {b: 1, **runes}, xp))
                for b, (_m, need, xp, runes) in ENCHANT.items()]
    if verb in ("plant", "farm"):
        here = r.get("patches", [])
        return ([(t, "Plant, water or pick this patch", True) for t in here]
                if verb == "farm" else []) \
            + [(i if verb == "plant" else _crop_name(i),
                *_recipe(p, "farming", d[1], {i: 1}, _plant_xp(i)))
               for i, d in SEEDS.items()]
    if verb == "hire":
        who = GARDENERS.get(p.location)
        return [("gardener", f"{who[0]}: farming {who[1]}, {who[2]:,} coins",
                 lv("farming") >= who[1] and p.coins >= who[2])] if who else []
    if verb == "wyson":
        return [("all", "Trade every mole part you carry", True)]
    if verb == "saw":
        return _have(p, _SAW, lambda i: f"{_SAW[i][1]} coins each. "
                     f"You have {p.count(i):,}")
    if verb == "build":
        return [(n, *_recipe(p, "construction", need, mats, xp))
                for n, (need, mats, xp, _d) in FURNITURE.items()] + [
            (n, "Needs " + ", ".join(sum(short, [])) if any(short) else d[4],
             not any(short)) for n, d in HOUSE_UPGRADES.items()
            if n not in p.house for short in [_upgrade_short(p, n)]]
    if verb in ("upgrades", "upgrade"):
        return [(n, "Built" if n in p.house else d[4], True)
                for n, d in HOUSE_UPGRADES.items()]
    if verb == "dummy":
        return [(m, "", True) for m in (getattr(p, "kill_log", None) or MONSTERS)]
    if verb == "portal":
        return [(b, "", True) for b in _portal_rooms(p)]
    if verb == "mount":
        return [(b, "Up already" if b in _home(p)["mounted"] else f"{MOUNT_COST:,} coins",
                 b not in _home(p)["mounted"]) for b in MONSTERS
                if MONSTERS[b].get("boss") and _boss_kills(p, b) >= MOUNT_KILLS]
    if verb == "dungeon":
        return [(m, "", True) for m in _keepable(p)] + \
            [(f"remove {m}", "Let it go", True) for m in _home(p)["monsters"]]
    if verb == "fuse":
        rings = [i for i in p.inventory if i != "fused ring"
                 and (ITEMS.get(i, {}).get("equip") or {}).get("slot") == "ring"]
        return [(f"{x} with {y}", "", True) for n, x in enumerate(rings) for y in rings[n + 1:]]
    if verb == "craftrune" and _house_perk(p, "rune altar"):
        return [(n[:-5], "" if p.lvl("runecrafting") >= d[0] else f"Needs runecrafting {d[0]}",
                 p.lvl("runecrafting") >= d[0]) for n, d in RUNECRAFT.items()]
    if verb == "ava":
        return [(d, "Needs " + ", ".join(short) if short else "Ready to make",
                 not short) for d in AVA_DEVICES for short in [_ava_short(p, d)]]
    if verb == "contract":
        job = _carpentry(p)["job"]
        office = p.location in CARPENTERS
        return [("new", "Get a job", office and not job)] + \
            [(f"new {t}", f"{d[1]}s" if p.lvl("construction") >= d[0]
              else f"Needs construction {d[0]}",
              office and not job and p.lvl("construction") >= d[0])
             for t, d in CONTRACTS.items()] + [
            ("go", _job_text(job) if job else "No job yet", bool(job)),
            ("fix", _job_text(job) if job else "No job yet",
             bool(job) and job["town"] == p.location),
            ("drop", "Give up the job", bool(job)),
            ("shop", "Spend carpenter points", True)] + [
            (f"buy {i}", f"{c} points: {d}", office and _carpentry(p)["points"] >= c)
            for i, (c, d) in CARPENTER_SHOP.items()]
    if verb == "settrap":
        return [(n, *_recipe(p, "hunter", h[1], {h[0]: 1}, h[3]))
                for n, h in HUNT.items()]
    return None


def _amounts_for(verb):
    """(takes a number, takes 'all', amount may come first)"""
    if verb in BATCHABLE:
        return True, True, True
    if verb == "ge sell":
        return True, True, False
    if verb in ("drop", "deposit", "withdraw", "fight"):
        return True, True, False
    return verb in ("ge buy", "buy", "sell"), False, False


def _suggest(p, text):
    spans, out = [], {"spans": [], "suggest": [], "hint": "", "ghost": ""}
    whole = " ".join(text.lower().split())
    if " " in whole and whole in ROOMS[p.location]["exits"]:   # 'frozen door'
        out["spans"] = [[text, "verb"]]
        out["hint"] = "Go to " + ROOMS[ROOMS[p.location]["exits"][whole]]["name"]
        return out
    low = text.lower()
    lead = len(low) - len(low.lstrip())
    body = low[lead:]
    if not body:
        return out

    def finish(cands, base, hint, more="", ghost=True):
        """cands: [(name, note, ok)]; base: the text they replace."""
        out["spans"] = [[text[a:b], k] for a, b, k in spans if b > a]
        out["hint"] = hint
        out["suggest"] = [[base + n + more, n, bool(ok)]
                          for n, _note, ok in cands[:8]]
        first = out["suggest"][0][0] if out["suggest"] else ""
        if ghost and not low[-1:].isspace() and first.startswith(low) \
                and first.strip() != low.strip():
            out["ghost"] = first[len(low):].rstrip()
        return out

    if lead:
        spans.append((0, lead, ""))
    fighting = getattr(p, "combat", None) is not None
    exits = ROOMS[p.location]["exits"]
    verb = body.split()[0]
    vend = lead + len(verb)
    if fighting:
        known = verb in _COMBAT_VERBS or verb in HANDLERS
        verbs = [(v, _VERB_HELP.get(v, ""), True) for v in _COMBAT_VERBS]
    else:
        known = verb in HANDLERS or verb in DIRECTIONS or verb in exits
        first_names = [v for v in _VERB_HELP if v in HANDLERS]
        others = sorted(set(HANDLERS) - _HIDDEN_VERBS - set(first_names)
                        - {"?"})
        verbs = [(e, "Go to " + ROOMS[t]["name"], True)
                 for e, t in exits.items() if t in ROOMS] + \
            [(v, _VERB_HELP[v], True) for v in first_names] + \
            [(v, "", True) for v in others]
    base_verb = _canonical_verb(verb)

    # --- still typing the verb ---
    if len(body) == len(verb):
        hits = [v for v in verbs if v[0].startswith(verb) and v[0] != verb]
        # an alias suggests its main name only once ('inv' -> inventory)
        seen, short = set(), []
        for v in hits:
            key = v[0] if fighting else _canonical_verb(v[0])
            if key not in seen:
                seen.add(key)
                short.append(v)
        place = _VERB_PLACE.get(base_verb) if known else None
        missing = place and not fighting \
            and not place[0](p, _room_view(p))
        spans.append((lead, vend, "warn" if missing else "verb" if known
                      else "part" if hits else "bad"))
        if known:
            if verb in exits and exits[verb] in ROOMS and not fighting:
                hint = "Go to " + ROOMS[exits[verb]]["name"]
            elif missing:
                hint = f"No {place[1]} here"
            else:
                hint = _VERB_HELP.get(base_verb, "")
        elif short:
            hint = short[0][1] if len(short) == 1 else ""
        else:
            close = difflib.get_close_matches(
                verb, [v[0] for v in verbs], 1, 0.65)
            short = [v for v in verbs if v[0] in close][:1]
            hint = "Not a command" + (f". Did you mean {close[0]}?"
                                      if close else "")
        if known and len(verb) > 1 and base_verb != "inventory" \
                and verb not in DIRECTIONS and verb not in exits:
            # a complete verb: show what can follow it
            nexts = sorted(_command_pool(p, base_verb) or [],
                           key=lambda c: not c[2])[:6]
            finish(nexts, low.rstrip() + " ", hint, ghost=False)
            out["suggest"] += [[low[:lead] + v[0], v[0], True]
                               for v in short][:8 - len(nexts)]
            return out
        return finish(short, low[:lead], hint, ghost=not known)

    # --- the rest of the command ---
    place = _VERB_PLACE.get(base_verb)
    missing = place and not fighting and not place[0](p, _room_view(p))
    spans.append((lead, vend, "warn" if missing else
                  "verb" if known else "bad"))
    if not known:
        spans.append((vend, len(text), ""))
        return finish([], "", "Not a command")
    pos = vend
    if base_verb == "ge":
        rest = low[pos:]
        word = rest.split()[0] if rest.split() else ""
        start = pos + (len(rest) - len(rest.lstrip()))
        if word in ("buy", "sell") and len(low) > start + len(word):
            spans.append((pos, start, ""))
            spans.append((start, start + len(word), "key"))
            pos = start + len(word)
            base_verb = "ge " + word
        else:
            hits = [c for c in _command_pool(p, "ge") if c[0].startswith(word)]
            spans.append((pos, start, ""))
            spans.append((start, len(text), "key" if word in ("buy", "sell")
                          else "part" if hits else "bad"))
            return finish([c for c in hits if c[0] != word],
                          low[:start] if word else low[:pos] + " ",
                          "No Grand Exchange here" if missing else
                          "ge buy <item> [n]  or  ge sell <item> [n|all]", " ")

    pool = _command_pool(p, base_verb)
    if pool is None:
        spans.append((pos, len(text), ""))
        return finish([], "", _VERB_HELP.get(base_verb, ""))
    number, everything, leading = _amounts_for(base_verb)

    def amount(w):
        return (number and w.isdigit()) or (everything and w == "all")
    rest = low[pos:]
    words = [(m.start() + pos, m.end() + pos)
             for m in re.finditer(r"\S+", rest)]
    qty, qspan = None, None
    if words and amount(low[slice(*words[0])]) and (
            leading or (base_verb == "ge sell"
                        and low[slice(*words[0])] == "all")):
        qspan = words.pop(0)
    elif len(words) > 1 and amount(low[slice(*words[-1])]) \
            and " ".join(low[slice(*w)] for w in words) not in \
            {n for n, _x, _o in pool}:
        qspan = words.pop()
    if qspan:
        qty = low[slice(*qspan)]
    if words:
        ostart, oend = words[0][0], words[-1][1]
    else:
        ostart = oend = len(low) if not qspan or qspan[1] < len(low) \
            else qspan[1]
    obj = " ".join(low[ostart:oend].split())
    exact = next((c for c in pool if c[0] == obj), None)
    if base_verb == "inventory":        # a filter: every word must match
        hits = [c for c in pool if all(w in c[0] for w in obj.split())]
        kind = "ok" if hits else "bad"
        hint = (f"{len(hits)} matching item type" + "s" * (len(hits) != 1)
                if hits else "Nothing you carry matches")
        exact = None
    else:
        hits = [c for c in pool if obj in c[0]] if obj else list(pool)
        kind = "ok" if exact and exact[2] else "warn" if exact \
            else "part" if hits else "bad"
        hint = ""
    hits.sort(key=lambda c: (not c[2], not c[0].startswith(obj)))
    cur = vend if base_verb[:3] != "ge " else pos
    for a, b, k in sorted(([(ostart, oend, kind)] if obj else [])
                          + ([(*qspan, "num")] if qspan else [])):
        spans.append((cur, a, ""))
        spans.append((a, b, k))
        cur = b
    spans.append((cur, len(text), ""))

    one = exact or (hits[0] if obj and len(hits) == 1 else None)
    if hint:
        pass
    elif one:
        hint = one[1]
        n = None
        if qty and base_verb in ("ge buy", "ge sell", "buy", "sell"):
            held = p.count(one[0])
            n = held if qty == "all" else int(qty)
            if base_verb == "buy":
                each = SHOPS.get(ROOMS[p.location].get("shop"), {}).get(one[0], 0)
            elif base_verb == "sell":
                each = max(1, int(ITEMS.get(one[0], {}).get("value", 1) * 0.4))
            elif base_verb == "ge sell":
                each = _resale(one[0])
            else:
                each = ITEMS[one[0]]["value"]
            total = each * n
            if base_verb in ("buy", "ge buy"):
                hint = f"Costs {total:,}. You have {p.coins:,} coins"
                short = total > p.coins
            else:
                hint = f"Sells {n:,} for {total:,}"
                short = n > held
                if short:
                    hint = f"You only have {held:,}"
            if short:
                spans[:] = [(a, b, "warn" if k == "num" else k)
                            for a, b, k in spans]
        if not exact and hint:
            hint = f"{one[0]}: {hint}"
    elif not hits and obj in ITEMS and base_verb in (
            "ge sell", "sell", "drop", "deposit", "equip", "eat", "drink"):
        hint = f"You don't have any {obj}" if not p.count(obj) \
            else f"You can't {base_verb} that"
    elif not pool:
        hint = "Nothing here for that"
    elif not hits:
        hint = "No match"
    elif obj:
        hint = f"{len(hits)} matches"
    else:
        hint = _VERB_HELP.get(base_verb.split()[0], "")
    if missing:
        hint = f"No {place[1]} here" + (f". {hint}" if hint else "")

    if exact:                           # the name is complete: offer amounts
        if qty or not number:
            return finish([], "", hint)
        opts = (["all"] if everything else []) + ["5", "10"]
        if base_verb in ("ge buy", "buy"):
            opts = ["5", "10", "100"]
        return finish([(o, "", True) for o in opts],
                      low[:oend].rstrip() + " ", hint, ghost=False)
    before = low[:ostart] if obj else low.rstrip() + " "
    if qspan and qspan[0] > ostart:     # keep an amount typed after the name
        return finish(hits, before, hint, " " + qty, ghost=False)
    return finish(hits, before, hint,
                  ghost=bool(obj) and base_verb != "inventory")


def _after_step(p, line):
    """(a stand-in player placed where a movement command would lead, True),
    or (p, False) for any other command. Only for reading, never for saving."""
    words = line.lower().split()
    if not words:
        return p, True
    exits = ROOMS[p.location]["exits"]
    verb, arg = words[0], " ".join(words[1:])
    if " ".join(words) in exits:
        verb, arg = " ".join(words), ""
    base = _canonical_verb(verb)
    to = None
    if verb in DIRECTIONS or verb in exits:
        to = exits.get(DIRECTIONS.get(verb, verb))
    elif base == "travel":
        to = TRAVEL_HUBS.get(arg)
    elif base in ("go", "goto"):
        to = exits.get(DIRECTIONS.get(arg, arg)) if base == "go" else None
        svc = _GOTO_SERVICES.get(arg)
        if not to and svc:
            path = _bfs_path(p, lambda room: ROOMS[room].get(svc))
            if path is not None:
                to = path[-1] if path else p.location
                to = to if to in ROOMS else None
        elif not to:
            to = next((k for k in ROOMS if ROOMS[k]["name"].lower() == arg
                       or k.replace("_", " ") == arg), TRAVEL_HUBS.get(arg))
    else:
        return p, base in _READ_ONLY
    if to not in ROOMS:
        return p, True
    ghost = copy.copy(p)
    ghost.location = to
    return ghost, True


def _suggest_chain(p, text):
    """Like _suggest, for 'one command; then another'. Each command is read
    where the ones before it would leave you."""
    parts = text.split(";")
    if len(parts) == 1:
        return _suggest(p, text)
    spans, sure, done = [], True, ""
    for i, part in enumerate(parts):
        r = _suggest(p, part)
        here = r["spans"] or ([[part, ""]] if part else [])
        if not sure:        # an earlier step changes things we cannot foresee
            verb_at = next((j for j, (t, _k) in enumerate(here) if t.strip()), 0)
            here = [[t, "part" if k in ("bad", "warn") and j > verb_at else k]
                    for j, (t, k) in enumerate(here)]
        spans += here
        if i < len(parts) - 1:
            spans.append([";", "sep"])
            done += part + ";"
            p, moved = _after_step(p, part)
            sure = sure and moved
    if not parts[-1].strip():
        r = {"suggest": [], "hint": "Add another command", "ghost": ""}
    return {"spans": spans, "hint": r["hint"], "ghost": r["ghost"],
            "suggest": [[done + (" " if not s[0].startswith(" ") else "") + s[0],
                         s[1], s[2]] for s in r["suggest"]]}


def web_macros(player, new=None):
    """The player's own buttons as JSON; pass JSON to replace them."""
    if new is not None:
        player.macros = clean_macros(json.loads(new))
    return json.dumps(getattr(player, "macros", []))


def web_suggest(player, text):
    """JSON for the command box: {spans, suggest, hint, ghost}. spans always
    join back to the exact text; suggest rows are [full command, label, usable]."""
    try:
        return json.dumps(_suggest_chain(player, text))
    except Exception:                   # typing must never break the game
        return json.dumps({"spans": [[text, ""]], "suggest": [], "hint": "",
                           "ghost": ""})


# --- did that command work? ----------------------------------------------------
# The box keeps your text when a command fails. Most handlers do not report
# failure, so: a command that should do something and changed nothing failed.
_READ_ONLY = {"look", "stats", "inventory", "equipment", "quests",
              "achievements", "examine", "use", "log", "bestiary", "map", "automap", "rest",
              "task", "save", "load", "tutorial", "feedback", "help", "stop",
              "goal", "me", "farm", "gardeners", "kingdom", "membership", "talk", "search",
              "check", "bank", "shop"}
_SETTINGS = {"style", "autocast", "train", "gear", "autoeat"}
_REFUSAL = re.compile(r"\s*(There's no |No such |No one by that name"
                      r"|Nothing you carry matches|Examine what)")


def _progress(p):
    """What a successful command changes, without what time changes."""
    d = serialize(p)
    for k in ("actions", "hp", "run_energy", "spec_energy", "achievements",
              "tips_seen", "seen", "owned"):
        d.pop(k, None)
    foe = getattr(p, "combat", None)
    return json.dumps([d, foe is not None, getattr(p, "auto", None) is not None,
                       getattr(p, "poison", 0)], sort_keys=True, default=str)


def _command_failed(p, line, before, hp, fighting, attempted, text):
    parts = line.split()
    if not parts:
        return False
    verb = parts[0].lower()
    if fighting:
        if verb in ("eat", "pray", "drink"):
            return _progress(p) == before and len(parts) > 1
        return verb not in _COMBAT_VERBS and verb not in HANDLERS \
            and not verb.isdigit() and verb not in ("a", "hit", "run", "escape")
    if verb in ROOMS[p.location]["exits"] and _progress(p) != before:
        return False
    base = _canonical_verb(verb)
    if verb == "task" and len(parts) > 1:
        return _progress(p) == before and "already among" not in text
    if verb in ("ava", "translate") and len(parts) == 1:
        return bool(_REFUSAL.match(strip_ansi(text).strip())) \
            or "nothing to translate" in text
    if verb in _HOME_LISTS and (len(parts) == 1 or verb.startswith("upgrade")):
        return bool(_REFUSAL.match(strip_ansi(text).strip())) or "No such" in text
    if base == "farm" and len(parts) > 1:
        return not attempted and _progress(p) == before
    if verb == "hire" and len(parts) == 1:
        return "asks" not in text and "coins, once" not in text
    if verb == "ge" and len(parts) == 1:
        return not _room_view(p).get("ge")
    if verb == "dummy":
        return "Hit chance" not in text
    if verb == "build" and len(parts) == 1:
        return p.location != "your_house"
    if verb in ("contract", "contracts"):
        return len(parts) > 1 and parts[1] != "shop" \
            and _progress(p) == before and "already" not in text
    if verb == "auto":
        return len(parts) > 1 and not re.search(r" is (ON|OFF)", strip_ansi(text))
    if verb in ("slayerbuy", "rewards") and len(parts) == 1:
        return p.location != "edgeville"
    if verb in HANDLERS and base in _READ_ONLY:
        lines = [x for x in strip_ansi(text).split("\n")
                 if x.strip() and "===" not in x][:3]
        return any(_REFUSAL.match(x) for x in lines)
    if attempted or p.hp < hp or _progress(p) != before \
            or "You equip the " in strip_ansi(text):    # already worn
        return False
    if base in _SETTINGS and len(parts) > 1:    # already set that way
        return " ".join(parts[1:]).lower() not in \
            {n for n, _note, ok in _command_pool(p, base) if ok}
    return True
# ===========================================================================
#  CONSTRUCTION TRAINING: hardwoods, and contracts for the carpenters
# ===========================================================================
# Levels and XP follow Old School RuneScape. Sawmill fees keep this game's
# scale, a quarter of the original price.

add_item("teak logs", 80, log_fm_xp=105)
add_item("mahogany logs", 150, log_fm_xp=157)
add_item("teak plank", 240)
add_item("mahogany plank", 575)
TREES["teak"] = ("teak logs", 35, 85)
TREES["mahogany"] = ("mahogany logs", 50, 125)
for _r in ("tai_bwo_wannai", "ape_atoll_beach"):
    ROOMS[_r]["trees"] = ROOMS[_r].get("trees", []) + ["teak", "mahogany"]
    ROOMS[_r]["desc"] += " Teak and mahogany trees grow here."
_SAW["teak logs"] = ("teak plank", 125)
_SAW["mahogany logs"] = ("mahogany plank", 375)

# --- contracts ----------------------------------------------------------------
# tier: (level, plank, xp per plank, fewest, most, completion xp, points)
CONTRACTS = {
    "beginner": (1, "plank", 29, 8, 12, 500, 2),
    "novice": (20, "oak plank", 60, 8, 12, 1250, 3),
    "adept": (50, "teak plank", 90, 9, 14, 2250, 4),
    "expert": (70, "mahogany plank", 140, 11, 15, 2750, 5),
}
# office town: (hub name for 'travel', contractor, the clients there)
CARPENTERS = {
    "varrock_square": ("varrock", "Marlo", ("Bob", "Jeff", "Sarah")),
    "falador_square": ("falador", "Amy", ("Larry", "Norman", "Tau")),
    "ardougne": ("ardougne", "Ellie", ("Jess", "Noella", "Ross")),
}
CARPENTER_SHOP = {
    "supply crate": (25, "planks for the best contract you can take, and 2 steel bars"),
    "carpenter's outfit": (500, "+5% Construction XP from planks, always"),
}
for _r, (_h, _who, _c) in CARPENTERS.items():
    ROOMS[_r]["desc"] += f" {_who} hires carpenters here. ('contract')"


def _carpentry(p):
    if not getattr(p, "carpentry", None):
        p.carpentry = {"job": None, "points": 0, "done": 0, "outfit": False}
    return p.carpentry


def _plank_xp(p, xp):
    return xp * 1.05 if _carpentry(p)["outfit"] else xp


def _best_contract(p):
    return [t for t, d in CONTRACTS.items() if p.lvl("construction") >= d[0]][-1]


def _job_text(job):
    return (f"{job['client']} in {ROOMS[job['town']]['name']} needs "
            f"{job['planks']} {CONTRACTS[job['tier']][1]}s"
            + (" and a steel bar" if job["bars"] else ""))


def _contract_status(p):
    c = _carpentry(p)
    banner("Carpentry contracts", color="brown", line_color="brown")
    if c["job"]:
        say(f"  {c['job']['tier'].capitalize()} job: {_job_text(c['job'])}.", "bwhite")
        say("  'contract go' travels there, 'contract fix' does the work, "
            "'contract drop' gives it up.", "grey")
    else:
        say("  No job. 'contract new' gets one from Marlo (Varrock), Amy "
            "(Falador) or Ellie (Ardougne).", "grey")
    for tier, (lvl, plank, each, _lo, _hi, bonus, pts) in CONTRACTS.items():
        ok = p.lvl("construction") >= lvl
        print("  " + paint(f"{tier:9} lvl {lvl:<3}", "bgreen" if ok else "grey")
              + f"{plank + 's':16} " + paint(f"+{bonus * XP_RATE:,} xp bonus, "
                                             f"{pts} points", "bcyan"))
    say(f"  {c['done']} finished, {c['points']} points. "
        "'contract shop' spends them.", "grey")


def _contract_new(p, want):
    c = _carpentry(p)
    if c["job"]:
        say(f"You already have a job: {_job_text(c['job'])}.", "byellow")
        return
    if p.location not in CARPENTERS:
        say("See Marlo (Varrock), Amy (Falador) or Ellie (Ardougne) for work.",
            "byellow")
        return
    tier = next((t for t in CONTRACTS if want and t.startswith(want)), None)
    if want and not tier:
        say("Contracts: " + ", ".join(CONTRACTS), "grey")
        return
    tier = tier or _best_contract(p)
    lvl, _plank, _xp, lo, hi, _bonus, _pts = CONTRACTS[tier]
    if p.lvl("construction") < lvl:
        say(f"You need construction level {lvl} for {tier} work.", "byellow")
        return
    town = random.choice([t for t in CARPENTERS if t != p.location])
    c["job"] = {"tier": tier, "town": town, "planks": random.randint(lo, hi),
                "bars": int(random.random() < 0.45),
                "client": random.choice(CARPENTERS[town][2])}
    say(f"{CARPENTERS[p.location][1]}: \"{_job_text(c['job'])}.\"", "brown")
    say("  'contract go' travels there, then 'contract fix'.", "grey")


def _contract_fix(p):
    c = _carpentry(p)
    job = c["job"]
    if not job:
        say("You have no job. 'contract new' gets one.", "byellow")
        return
    if p.location != job["town"]:
        say(f"The job is in {ROOMS[job['town']]['name']}. 'contract go' "
            "travels there.", "byellow")
        return
    if not p.find_tool("hammer"):
        say("You need a hammer.", "byellow")
        return
    _lvl, plank, each, _lo, _hi, bonus, pts = CONTRACTS[job["tier"]]
    mats = {plank: job["planks"]}
    if job["bars"]:
        mats["steel bar"] = 1
    short = [f"{q - p.count(i)} more {i}" for i, q in mats.items() if not p.has(i, q)]
    if short:
        say("You still need: " + ", ".join(short) + ".", "byellow")
        return
    for i, q in mats.items():
        p.take(i, q)
    c["job"] = None
    c["done"] += 1
    c["points"] += pts
    say(f"You put {job['client']}'s home back together. "
        f"(-{', '.join(f'{q} {i}' for i, q in mats.items())})", "bgreen")
    p.gain_xp("construction", _plank_xp(p, each * job["planks"]) + bonus)
    say(f"  {job['client']} pours you a tea: run energy restored. +{pts} "
        f"carpenter points ({c['points']}).", "brown")
    p.run_energy = 100


def _contract_shop(p, want):
    c = _carpentry(p)
    item = next((i for i in CARPENTER_SHOP if want and want in i), None)
    if not item:
        for name, (cost, what) in CARPENTER_SHOP.items():
            print(f"  {name:20} " + paint(f"{cost} points", "teal")
                  + "  " + paint(what, "grey"))
        say(f"  You have {c['points']}. 'contract buy <item>'.", "grey")
        return
    if p.location not in CARPENTERS:
        say("The carpenters sell this in Varrock, Falador and Ardougne.", "byellow")
        return
    cost = CARPENTER_SHOP[item][0]
    if item == "carpenter's outfit" and c["outfit"]:
        say("You own the carpenter's outfit.", "grey")
        return
    if c["points"] < cost:
        say(f"You need {cost} points ({c['points']} held).", "byellow")
        return
    c["points"] -= cost
    if item == "supply crate":
        plank, n = CONTRACTS[_best_contract(p)][1], random.randint(8, 12)
        p.add(plank, n)
        p.add("steel bar", 2)
        say(f"The crate holds {n} {plank}s and 2 steel bars.", "bgreen")
    else:
        c["outfit"] = True
        say("The outfit is yours: +5% Construction XP from planks.", "bgreen")


def cmd_contract(p, arg):
    if not getattr(p, "members", False):
        say("Construction is a members skill. Type 'membership' to unlock "
            "it.", "bmagenta")
        return
    parts = arg.strip().lower().split(maxsplit=1)
    act, rest = (parts + ["", ""])[:2]
    if not act:
        return _contract_status(p)
    if act in ("new", "get"):
        return _contract_new(p, rest)
    if act in ("fix", "finish", "repair"):
        return _contract_fix(p)
    if act in ("shop", "buy"):
        return _contract_shop(p, rest if act == "buy" else "")
    c = _carpentry(p)
    if act in ("go", "drop") and not c["job"]:
        say("You have no job. 'contract new' gets one.", "byellow")
    elif act == "go":
        cmd_travel(p, CARPENTERS[c["job"]["town"]][0])
    elif act == "drop":
        c["job"] = None
        say("You give up the job.", "grey")
    else:
        say("'contract', 'contract new [tier]', 'contract go', 'contract fix', "
            "'contract drop' or 'contract shop'.", "grey")


HANDLERS["contract"] = HANDLERS["contracts"] = cmd_contract

# ===========================================================================
#  TRADE: the Grand Exchange sells you only what you have had before
# ===========================================================================
# Herbs, potions, seeds and ore can be bought again once you have had one. Unique
# rewards and quest items still cannot.
def _open_trade():
    for i, d in ITEMS.items():
        if d.get("no_ge") and d["value"] > 1 and i not in (
                "dragon defender", "ava's attractor", "ava's accumulator",
                "ava's assembler", "vorkath's head"):
            del d["no_ge"]


_open_trade()

# ===========================================================================
#  BURSTS AND BARRAGES, AND SOUL RUNES
# ===========================================================================
# Old School's levels, damage and runes. There they hit an area; fights here have
# one target, so they are simply the strongest ancient spells.
add_item("soul rune", 500, members=True)
RUNECRAFT["soul rune"] = (90, 29.7)
ROOMS["soul_altar"] = dict(name="Soul Altar",
    desc="A cellar below Port Phasmatys where the ghosts will not go. The altar is "
         "warm. ('craftrune' with rune essence)",
    exits={"up": "port_phasmatys"}, altar="soul", members=True)
ROOMS["port_phasmatys"]["exits"]["cellar"] = "soul_altar"
ROOMS["port_phasmatys"]["desc"] += " A cellar door stands open ('cellar')."
REGIONS["soul_altar"] = "Morytania"
for _m, _lo, _hi, _c in (("the nightmare", 10, 30, 0.5), ("vet'ion", 5, 20, 0.4),
                         ("nex", 10, 40, 0.8), ("aberrant spectre", 1, 3, 0.1)):
    MONSTERS[_m]["drops"].append(("soul rune", _lo, _hi, _c))


def _twice(effect):
    """A barrage's effect lands twice as hard as a blitz's."""
    def both(p, m, dmg):
        effect(p, m, dmg)
        effect(p, m, dmg)
    return both


def _add_barrages():
    for name, lvl, top, xp, effect, runes in (
            ("smoke burst", 62, 17, 36, _anc_smoke, {"air": 2, "fire": 2, "chaos": 4, "death": 2}),
            ("shadow burst", 64, 18, 37, _anc_shadow, {"air": 1, "chaos": 4, "death": 2, "soul": 2}),
            ("blood burst", 68, 21, 39, _anc_blood, {"blood": 2, "chaos": 4, "death": 2}),
            ("ice burst", 70, 22, 40, _anc_ice, {"water": 4, "chaos": 4, "death": 2}),
            ("smoke barrage", 86, 27, 48, _twice(_anc_smoke), {"air": 4, "fire": 4, "blood": 2, "death": 4}),
            ("shadow barrage", 88, 28, 49, _twice(_anc_shadow), {"air": 4, "blood": 2, "death": 4, "soul": 3}),
            ("blood barrage", 92, 29, 51, _anc_blood, {"blood": 4, "death": 4, "soul": 1}),
            ("ice barrage", 94, 30, 52, _anc_ice, {"water": 6, "blood": 2, "death": 4})):
        SPELLS[name] = {"type": "combat", "max": top, "lvl": lvl, "xp": xp, "book": "ancient",
                        "effect": effect, "runes": {f"{r} rune": q for r, q in runes.items()}}


_add_barrages()

# ===========================================================================
#  NEW FISH, BETTER HARPOONS, AND BONFIRES
# ===========================================================================
# Levels, XP and healing are Old School's. Bait is left out.
# spot: (kind of tool, the tool's name)
FISH_SPOTS = {"net": ("net", "small fishing net"), "rod": ("rod", "fishing rod"),
              "fly": ("fly", "fly fishing rod"), "harpoon": ("harpoon", "harpoon"),
              "cage": ("cage", "lobster pot"), "reef": ("net", "small fishing net"),
              "vessel": ("vessel", "karambwan vessel"), "deep": ("rod", "fishing rod"),
              "dark": ("cage", "lobster pot")}


def _add_fish():
    for name, spot, lvl, xp, cook, cook_xp, heal, value, room in (
            ("monkfish", "reef", 62, 120, 62, 150, 16, 220, "fishing_guild"),
            ("karambwan", "vessel", 65, 50, 30, 190, 18, 260, "tai_bwo_wannai"),
            ("anglerfish", "deep", 82, 120, 84, 230, 22, 600, "mos_le_harmless"),
            ("dark crab", "dark", 85, 130, 90, 215, 22, 550, "wilderness_wastes")):
        add_item("raw " + name, value, members=True)
        add_item(name, int(value * 1.4), heal=heal, members=True)
        FISH[spot] = [("raw " + name, lvl, xp)]
        RAW_TO_COOKED["raw " + name] = (name, "burnt fish", cook)
        COOK_XP["raw " + name] = cook_xp
        ROOMS[room]["fish_tools"] = ROOMS[room].get("fish_tools", []) + [spot]
    EFFECT_NOTES["anglerfish"] = "can take you over your maximum hitpoints"


_add_fish()
add_item("karambwan vessel", 50, members=True, tool="vessel")
SHOPS["tai_bwo"]["karambwan vessel"] = 50
ROOMS["fishing_guild"]["desc"] += " Monkfish gather by a reef."
ROOMS["tai_bwo_wannai"]["desc"] += " Karambwan hide off the shore; the shop has vessels."
ROOMS["mos_le_harmless"]["desc"] += " Anglerfish live in the deep water off the pier."
ROOMS["wilderness_wastes"]["desc"] += " Dark crabs pick over a black shore."


def _fish_pick(p, want):
    """(spot, (fish, level, xp)) for 'fish <want>' here, or a refusal as text."""
    spots = _room_view(p).get("fish_tools", [])
    if not spots:
        return "No fishing spot here."
    usable = [t for t in spots if p.find_tool(FISH_SPOTS[t][0])]
    if not usable:
        return "You need: " + " or ".join(dict.fromkeys(FISH_SPOTS[t][1] for t in spots))
    if want:
        named = [(t, o) for t in usable for o in FISH[t] if want in o[0]]
        if named and want not in usable:        # a fish by name
            spot, fish = min(named, key=lambda n: (n[1][0] != "raw " + want, n[1][1]))
            if p.lvl("fishing") < fish[1]:
                return f"You need fishing level {fish[1]} to catch {fish[0]}."
            return spot, fish
        by_tool = next((t for t in usable if want in t), None)
        if not by_tool:
            return f"You can't fish '{want}' here. Spots: " + ", ".join(
                f"{t} ({', '.join(o[0].replace('raw ', '') for o in FISH[t])})" for t in usable)
        usable = [by_tool]
    able = [(t, o) for t in usable for o in FISH[t] if p.lvl("fishing") >= o[1]]
    able = [x for x in able if x[0] == able[0][0]]
    if not able:
        return f"You need fishing level {FISH[usable[0]][0][1]} to fish here."
    return max(able, key=lambda x: x[1][1])


def cmd_fish(p, arg):                               # noqa: F811 (replaces prior)
    pick = _fish_pick(p, arg.strip().lower())
    if isinstance(pick, str):
        say(pick)
        return
    fish, lvl, xp = pick[1]
    say("You cast out your line...")
    if random.random() < gather_chance(p.lvl("fishing"), lvl):
        p.add(fish)
        say(f"You catch some {fish}.")
        p.gain_xp("fishing", xp)
        return True
    say("You fail to catch anything.")
    return False


HANDLERS["fish"] = cmd_fish

# --- harpoons ------------------------------------------------------------------
# harpoon: (fishing level, seconds a catch). Old School: 20% and 35% faster.
HARPOONS = {"dragon harpoon": (61, REPEAT_SECONDS / 1.2),
            "crystal harpoon": (71, REPEAT_SECONDS / 1.35)}
add_item("dragon harpoon", 90000, members=True, tool="harpoon")
add_item("crystal harpoon", 250000, members=True, tool="harpoon")
EFFECT_NOTES["dragon harpoon"] = "catches 20% faster at harpoon spots, from Fishing 61"
EFFECT_NOTES["crystal harpoon"] = "catches 35% faster at harpoon spots, from Fishing 71"
MONSTERS["kraken"]["drops"].append(("dragon harpoon", 1, 1, 0.02))
MONSTERS["dagannoth supreme"]["drops"].append(("dragon harpoon", 1, 1, 0.01))


def _harpoon_seconds(p, arg):
    pick = _fish_pick(p, arg)
    if isinstance(pick, str) or pick[0] != "harpoon":
        return REPEAT_SECONDS
    return min([s for h, (lvl, s) in HARPOONS.items()
                if p.has(h) and p.lvl("fishing") >= lvl], default=REPEAT_SECONDS)


CRYSTAL_HARPOON = {"dragon harpoon": 1, "crystal shard": 40}
_craft_rest = cmd_craft


def cmd_craft(p, arg):                              # noqa: F811 (wraps prior)
    if "harpoon" not in arg.lower():
        return _craft_rest(p, arg)
    if p.lvl("crafting") < 76:
        say("You need crafting level 76 to sing a crystal harpoon.", "byellow")
        return
    short = [f"{q - p.count(i)} more {i}" for i, q in CRYSTAL_HARPOON.items() if not p.has(i, q)]
    if short:
        say("For a crystal harpoon you still need: " + ", ".join(short) + ".", "byellow")
        return
    for i, q in CRYSTAL_HARPOON.items():
        p.take(i, q)
    p.add("crystal harpoon")
    say("The shards climb the dragon harpoon and close over it: CRYSTAL HARPOON.",
        "bcyan", "bold")
    p.gain_xp("crafting", 1000)
    return True


HANDLERS["craft"] = cmd_craft

# --- bonfires --------------------------------------------------------------------
# RuneScape's formula: half your Firemaking level, in tenths of a percent, up to
# 5.6% more hitpoints. The logs decide how many kills it lasts.
BONFIRE_LOGS = 5
BONFIRE_KILLS = {"logs": 5, "oak logs": 10, "willow logs": 15, "teak logs": 20,
                 "maple logs": 30, "mahogany logs": 35, "yew logs": 45, "magic logs": 60}


def _bonfire_hp(p):
    return max(1, math.ceil(p.base_lvl("hitpoints") * min(
        5.6, math.ceil((p.lvl("firemaking") + 1) / 2) / 10) / 100))


def cmd_bonfire(p, arg):
    fire = getattr(p, "bonfire", None)
    logs = arg.strip().lower()
    if not logs:
        if fire:
            say(f"Warmed by a bonfire: +{fire['hp']} maximum hitpoints for {fire['left']} "
                "more kills.", "orange")
        say(f"'bonfire <logs>' burns {BONFIRE_LOGS} logs for +{_bonfire_hp(p)} maximum "
            "hitpoints. How many kills it lasts: "
            + ", ".join(f"{i} {n}" for i, n in BONFIRE_KILLS.items()) + ".", "grey")
        return
    if logs not in BONFIRE_KILLS:
        logs = next((i for i in BONFIRE_KILLS if i.startswith(logs)), logs)
    if logs not in BONFIRE_KILLS:
        say("You can't make a bonfire of that.")
        return
    if not p.find_tool("tinderbox"):
        say("You need a tinderbox.")
        return
    if p.lvl("firemaking") < FIRE_LEVELS.get(logs, 1):
        say(f"You need firemaking level {FIRE_LEVELS[logs]} to light {logs}.", "byellow")
        return
    if not p.take(logs, BONFIRE_LOGS):
        say(f"A bonfire takes {BONFIRE_LOGS} {logs}. You have {p.count(logs)}.", "byellow")
        return
    p.bonfire = None
    more = _bonfire_hp(p)
    p.bonfire = {"hp": more, "left": _bonfire_kills(p, logs)}
    p.hp = min(p.max_hp, p.hp + more)
    p.fire = {"room": p.location, "left": 25}
    say(f"The bonfire warms you through: +{more} maximum hitpoints for "
        f"{p.bonfire['left']} kills.", "orange", "bold")
    p.gain_xp("firemaking", BONFIRE_LOGS * ITEMS[logs]["log_fm_xp"]
              * (1.25 if _house_perk(p, "fire pit") else 1))
    return True


def _bonfire_kills(p, logs):
    return int(BONFIRE_KILLS[logs] * (1.5 if _cape(p, "firemaking") else 1))


def _bonfire_burns(p):
    """Called once per kill."""
    fire = getattr(p, "bonfire", None)
    if fire:
        fire["left"] -= 1
        if fire["left"] <= 0:
            p.bonfire = None
            p.hp = min(p.hp, p.max_hp)
            print("  " + paint("The warmth of the bonfire is gone.", "grey"))


HANDLERS["bonfire"] = cmd_bonfire

# ===========================================================================
#  SKILL CAPE PERKS AND THE CAPE RACK
# ===========================================================================
# A perk works while the cape is worn, or from anywhere once it hangs on the rack
# in your house.
CAPE_PERKS = {
    "attack": "special attacks cost 10% less energy",
    "strength": "+1 max melee hit",
    "defence": "works as a ring of life that does not break",
    "hitpoints": "each kill heals twice as much",
    "ranged": "works as Ava's accumulator",
    "prayer": "prayers drain 10% slower",
    "magic": "10% chance to keep the runes",
    "cooking": "you never burn food",
    "woodcutting": "10% chance of an extra log",
    "fishing": "10% chance of an extra fish",
    "firemaking": "bonfires last 50% longer",
    "crafting": "10% chance to keep the materials",
    "smithing": "smelting uses half the coal",
    "mining": "10% chance of an extra ore",
    "runecrafting": "10% more runes",
    "agility": "running costs 25% less energy",
    "herblore": "10% chance of an extra potion",
    "thieving": "10% better chance to succeed",
    "slayer": "10% more Slayer points",
    "farming": "10% more from every harvest",
    "fletching": "10% chance of double ammo",
    "construction": "10% chance to keep the planks",
    "hunter": "one more trap",
}
for _s, _perk in CAPE_PERKS.items():
    EFFECT_NOTES[f"{_s} cape"] = _perk + ", while worn or on your cape rack"
HOUSE_UPGRADES["cape rack"] = (78, {"any": 1}, {"mahogany plank": 25, "gold bar": 10, "coins": 250000},
                               3500, "skill capes on it work everywhere, all at once ('rack')")


def _racked(p):
    return (getattr(p, "home", None) or {}).get("capes") or []


def _cape(p, skill):
    """Is this skill cape's perk working?"""
    return p.equipment.get("cape") == f"{skill} cape" or skill in _racked(p)


def _some_more(n, share=0.10):
    """A share of n, with the fraction as a chance."""
    whole = int(n * share + 1e-9)
    return whole + (random.random() < n * share - whole)


def cmd_rack(p, arg):
    if not _has_upgrade(p, "cape rack"):
        say("You need a cape rack in your house. ('upgrades cape rack' shows the cost)", "byellow")
        return
    want = arg.strip().lower().replace(" cape", "")
    if not want:
        banner("Cape rack", color="gold", line_color="brown")
        for s in SKILLS:
            up = s in _racked(p)
            print("  " + paint(("✓ " if up else "  ") + f"{s:13}", "bgreen" if up else "grey")
                  + paint(CAPE_PERKS[s], "bcyan" if up else "grey"))
        say("  'rack all' hangs every skill cape you carry. 'unrack <skill>' takes one "
            "down.", "grey")
        return
    if p.location != "your_house":
        say("Your cape rack is at home.", "byellow")
        return
    held = [s for s in SKILLS if p.has(f"{s} cape") and s not in _racked(p)
            and (want == "all" or want in s)]
    if not held:
        say("You carry no skill cape to hang" + ("" if want == "all" else f" for '{want}'") + ".",
            "byellow")
        return
    for s in held:
        p.take(f"{s} cape")
    _home(p)["capes"] = [*_racked(p), *held]
    say("On the rack: " + ", ".join(f"{s} ({CAPE_PERKS[s]})" for s in held) + ".", "gold")
    return True


def cmd_unrack(p, arg):
    want = arg.strip().lower().replace(" cape", "")
    if p.location != "your_house" or want not in _racked(p):
        say("Take down which cape? On the rack at home: " + (", ".join(_racked(p)) or "none") + ".",
            "byellow")
        return
    _home(p)["capes"] = [s for s in _racked(p) if s != want]
    p.add(f"{want} cape")
    say(f"You take the {want} cape down.")
    return True


HANDLERS.update({"rack": cmd_rack, "unrack": cmd_unrack})


def _gathered(skill, item):
    if skill == "woodcutting":
        return item.endswith("logs")
    if skill == "fishing":
        return item.startswith("raw ")
    if skill == "mining":
        return item in {v[0] for v in ROCKS.values()} or item in GEM_CUT
    if skill == "runecrafting":
        return item in RUNECRAFT
    if skill == "herblore":
        return item in POTIONS
    if skill == "fletching":
        return item in FLETCH_AMMO
    return skill == "farming" and "seed" not in item and item not in ("acorn", "coins")


def _with_cape(skill, plain):
    """The command with its cape perk: a little more made, or materials kept."""
    def command(p, arg):
        if not _cape(p, skill):
            return plain(p, arg)
        before = dict(p.inventory)
        r = plain(p, arg)
        used, made = _changes(p, before)
        if skill in ("crafting", "construction"):
            keep = {i: q for i, q in used.items() if ITEMS[i]["value"] <= 5000 and i != "coins"
                    and (skill == "crafting" or i.endswith("plank"))}
            if r and keep and random.random() < 0.10:
                for i, q in keep.items():
                    p.add(i, q)
                say(f"Your {skill} cape saves the materials.", "bgreen")
            return r
        for i, q in made.items():
            if _gathered(skill, i):
                more = q * (random.random() < 0.10) if skill == "fletching" else _some_more(q)
                if more:
                    p.add(i, more)
                    say(f"Your {skill} cape gives {more} more {i}.", "bgreen")
        return r
    return command


def _dress_commands():
    for skill, verb in (("woodcutting", "chop"), ("fishing", "fish"), ("mining", "mine"),
                        ("runecrafting", "craftrune"), ("herblore", "brew"),
                        ("fletching", "fletch"), ("crafting", "craft"), ("crafting", "cut"),
                        ("farming", "farm"), ("farming", "harvest"), ("construction", "build")):
        plain = HANDLERS[verb]
        new = _with_cape(skill, plain)
        for v in [v for v, f in HANDLERS.items() if f is plain]:
            HANDLERS[v] = new


_dress_commands()

# ===========================================================================
#  MARKS OF GRACE AND GRACEFUL CLOTHES
# ===========================================================================
# Old School's prices and its 30% faster energy. Here the full set also makes each
# room cost 30% less, since clothes have no weight in this game.
GRACE = {"hood": (35, "head"), "top": (55, "body"), "legs": (60, "legs"),
         "gloves": (30, "gloves"), "boots": (40, "boots"), "cape": (40, "cape")}
MARK_CHANCE = 0.20
add_item("mark of grace", 1, members=True, no_ge=True)
EFFECT_NOTES["mark of grace"] = "from finished rooftop laps. Grace in Burthorpe takes them"
for _s, (_n, _slot) in GRACE.items():
    add_item(f"graceful {_s}", 1, members=True, no_ge=True, equip={"slot": _slot})
    EFFECT_NOTES[f"graceful {_s}"] = "the full set makes running 30% cheaper and energy return 30% faster"


def _graceful(p):
    """The share of the graceful bonus worn: 0 to 0.30, a third of it for the set."""
    n = sum(p.equipment.get(slot) == f"graceful {s}" for s, (_n, slot) in GRACE.items())
    return n / len(GRACE) * 0.20 + (0.10 if n == len(GRACE) else 0)


def cmd_grace(p, arg):
    if p.location != "burthorpe":
        say("Grace trades graceful clothes for marks of grace in Burthorpe. Finished "
            "rooftop laps give marks.", "grey")
        return
    want = arg.strip().lower().replace("graceful ", "")
    if want not in GRACE:
        say(f"Grace: \"Marks for clothes, dear.\" You have {p.count('mark of grace')}. "
            + ", ".join(f"{s} {n}" for s, (n, _x) in GRACE.items())
            + ". ('grace hood' buys one)", "bcyan")
        return
    cost = GRACE[want][0]
    if not p.take("mark of grace", cost):
        say(f"Grace: \"That is {cost} marks. You have {p.count('mark of grace')}.\"", "byellow")
        return
    p.add(f"graceful {want}")
    say(f"Grace hands you the graceful {want}. ('equip graceful' puts all of it on)", "bgreen")
    return True


HANDLERS["grace"] = cmd_grace
QUEST_TALK["grace"] = lambda p: cmd_grace(p, "")
NPC_NAMES["grace"] = "Grace"
ROOMS["burthorpe"]["npc"] = _npcs("burthorpe") + ["grace"]
ROOMS["burthorpe"]["desc"] += " GRACE sits on a roof, buying marks."

_lap_plain = cmd_agility


def cmd_agility(p, arg):                            # noqa: F811 (wraps prior)
    r = _lap_plain(p, arg)
    if r and p.location in ROOFTOPS and getattr(p, "lap", ("", 1))[1] == 0 \
            and p.location == p.lap[0] and random.random() < MARK_CHANCE:
        p.add("mark of grace")
        say("A mark of grace glints on the last ledge.", "byellow")
    return r


for _v in [v for v, f in HANDLERS.items() if f is _lap_plain]:
    HANDLERS[_v] = cmd_agility

_equip_one = cmd_equip


def cmd_equip(p, arg):                              # noqa: F811 (wraps prior)
    if arg.strip().lower() != "graceful":
        return _equip_one(p, arg)
    own = [f"graceful {s}" for s in GRACE if p.has(f"graceful {s}")]
    if not own:
        say("You carry no graceful clothes. (Grace in Burthorpe has them)", "byellow")
        return
    for i in own:
        p.equip_item(i, silent=True)
    say("You put on: " + ", ".join(own) + ".", "bgreen")


for _v in [v for v, f in HANDLERS.items() if f is _equip_one]:
    HANDLERS[_v] = cmd_equip

# ===========================================================================
#  BOSS PETS
# ===========================================================================
PET_CHANCE = 1 / 500
PETS = {
    "king black dragon": "prince black dragon", "obor": "little obor",
    "giant mole": "baby mole", "general graardor": "general graardor jr",
    "kree'arra": "kree'arra jr", "k'ril tsutsaroth": "k'ril tsutsaroth jr",
    "commander zilyana": "zilyana jr", "kalphite queen": "kalphite princess",
    "dagannoth rex": "dagannoth rex jr", "dagannoth prime": "dagannoth prime jr",
    "dagannoth supreme": "dagannoth supreme jr", "the nightmare": "little nightmare",
    "callisto": "callisto cub", "venenatis": "venenatis spiderling",
    "vet'ion": "vet'ion jr", "scorpia": "scorpia's offspring",
    "chaos elemental": "chaos elemental jr", "corporeal beast": "pet dark core",
    "kraken": "pet kraken", "cerberus": "hellpuppy",
    "thermonuclear smoke devil": "pet smoke devil", "abyssal sire": "abyssal orphan",
    "grotesque guardians": "noon", "zulrah": "pet snakeling", "vorkath": "vorki",
    "crystalline hunllef": "youngllef", "zalcano": "smolcano", "verzik vitur": "lil' zik",
    "tztok-jad": "tzrek-jad", "tzkal-zuk": "jal-nib-rek", "nex": "nexling",
}
for _boss, _pet in PETS.items():
    if _pet not in ITEMS:
        add_item(_pet, 1, members=True, no_ge=True)
    ITEMS[_pet]["no_ge"] = True
    EFFECT_NOTES[_pet] = f"a pet from {_boss}. 'pet {_pet}' lets it follow you"
MONSTERS["nex"]["drops"] = [d for d in MONSTERS["nex"]["drops"] if d[0] != "nexling"]
_quest_kill_petless = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _quest_kill_petless(p, target)
    pet = PETS.get(target)
    if pet and pet not in p.owned and random.random() < PET_CHANCE:
        p.add(pet)
        _log_loot(p, pet, 1, target)
        say(f"Something small is following you: {pet.upper()}! ('pet {pet}')", "gold", "bold")


def cmd_pet(p, arg):
    want = arg.strip().lower()
    own = [i for i in PETS.values() if p.has(i) or p.bank.get(i)]
    if want in ("off", "none"):
        p.pet = None
        say("You walk alone.", "grey")
        return
    pet = next((i for i in own if want and want in i), None)
    if not pet:
        say((f"'{want}' is not a pet of yours. " if want else "")
            + "Your pets: " + (", ".join(own) or "none. Each boss has one, about 1 in "
                               f"{round(1 / PET_CHANCE)} kills") + ".", "bcyan")
        return
    p.pet = pet
    say(f"{pet[0].upper() + pet[1:]} follows you.", "bgreen")


HANDLERS["pet"] = HANDLERS["pets"] = cmd_pet
_look_petless = cmd_look


def cmd_look(p, arg):                               # noqa: F811 (wraps prior)
    r = _look_petless(p, arg)
    pet = getattr(p, "pet", None)
    if pet:
        say(f"  {pet[0].upper() + pet[1:]} is with you.", "grey")
    return r


for _v in [v for v, f in HANDLERS.items() if f is _look_petless]:
    HANDLERS[_v] = cmd_look
_log_pages_petless = _log_pages


def _log_pages():                                   # noqa: F811 (wraps prior)
    if not _LOG_PAGES:
        _log_pages_petless()
        # last, so that a boss's own page is found first
        _LOG_PAGES["boss pets"] = {"section": "bosses", "from": list(PETS), "items": {
            pet: [(boss, PET_CHANCE)] for boss, pet in PETS.items()}}
    return _LOG_PAGES

# ===========================================================================
#  EVERY ITEM HAS A FIRST SOURCE
# ===========================================================================
# The Grand Exchange sells you only what you have had before, so nothing may come
# from there alone.
def _stock(shop, *items, room=None, note=""):
    if room:
        ROOMS[room]["shop"] = shop
        ROOMS[room]["desc"] += note
    SHOPS.setdefault(shop, {}).update({i: ITEMS[i]["value"] for i in items})


_stock("staves and clothes", "staff of air", "staff of water", "staff of earth",
       "staff of fire", "wizard hat", "wizard robe", "blue cape", "black cape", "red cape",
       "green cape", "yellow cape", "purple cape", room="varrock_square",
       note=" A shop sells staves and clothes ('shop').")
_stock("black armour", "black sword", "black scimitar", "black med helm", "black full helm",
       "black chainbody", "black platelegs", "black platebody", room="falador_square",
       note=" An armourer sells black steel ('shop').")
_stock("champions", "rune med helm", "rune chainbody", "rune crossbow", "coif",
       "hardleather gloves", "team cape", "cape of legends", room="champions_guild",
       note=" The guild shop is open to members of the guild ('shop').")
_stock("monastery", "holy symbol", room="monastery", note=" A monk sells holy symbols ('shop').")
_stock("burthorpe", "climbing boots", room="burthorpe", note=" A climber sells boots ('shop').")
_stock("chainmail", "mithril med helm", "mithril chainbody", "adamant med helm",
       "adamant chainbody")
_stock("general", "garlic", "chef's hat")
_stock("neitiznot", "berserker helm")
_stock("tai_bwo", "snakeskin body")
_stock("magic_guild", "mystic robe top", "mystic robe bottom", "mystic gloves", "mystic boots")


def _new_drops():
    for foe, item, chance in (
            ("giant rat", "raw rat meat", 1.0), ("imp", "amulet of accuracy", 0.05),
            ("fire giant", "dragon longsword", 0.01), ("mithril dragon", "dragon boots", 0.03),
            ("adamant dragon", "amulet of glory", 0.04),
            ("rune dragon", "dragon kiteshield", 0.01)):
        MONSTERS[foe]["drops"].append((item, 1, 1, chance))


_new_drops()
# gem amulets take the same enchantments as the rings, as in Old School
for _gem, _made in (("sapphire", "amulet of magic"), ("emerald", "amulet of defence"),
                    ("ruby", "amulet of strength"), ("diamond", "amulet of power")):
    ENCHANT[f"{_gem} amulet"] = (_made, *ENCHANT[f"{_gem} ring"][1:])

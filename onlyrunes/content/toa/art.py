"""Tombs of amascut: art and animations."""

from __future__ import annotations

import re
from typing import Any

from onlyrunes.content.art.superbosses import fx
from onlyrunes.core.animation import animate

# Drawn for this game, at most 42 columns wide so that a phone shows them whole.
KEPHRI_ART = r"""
           \\   //
         ___\\_//___
     .-./  (o)_(o)  \.-.
   _/ /'\____\_/____/'\ \_
  /  |   |    |    |   |  \
 /_/\|   |    |    |   |/\_\
   __|   |    |    |   |__
  /  \   \    |    /   /  \
 /_/\ '.  \   |   /  .' /\_\
     \/ '-.\__|__/.-' \/
"""
KEPHRI_WINGS = r"""
 .-=~~=-.   \\   //   .-=~~=-.
( \  \   '.__\\_//__.'   /  / )
 \ \  \   / (o)_(o) \   /  / /
  \ \  \  \___\_/___/  /  / /
   '.\__\_/   |    \__/_/.'
    __|   |   |   |   |__
   /  \   \   |   /   /  \
  /_/\ '.  \  |  /  .' /\_\
      \/ '-.\_|_/.-' \/
"""
KEPHRI_BROOD = r"""
    .       . o .      .
  o    ,_,    |    ,_,   o
     >(o o)<  .  >(o o)<
   .  /'-'\  \|/  /'-'\  .
      ,_,  \\ | //  ,_,
    >(o o)<=( # )=>(o o)<
     /'-'\ // | \\ /'-'\
   o    .    /|\    .   o
"""
KEPHRI_DEAD = r"""
      _/\_        _/\_
        \ \______/ /
     ____\/  |   \/____
    /  /  \__|__/  \   \
 __/__/____(x)(x)___\___\__
"""
EGGS_ART = r"""
     .-.         .-.
    /###\  .-.  (   )  .-.
   |#####| ( )  |   | /###\
    \###/  '-'   '-' |#####|
     '-'              \###/
"""
FIREBALL1 = r"""
              .
             (*)
              '

"""
FIREBALL2 = r"""
             \|/
            -(#)-
             /|\
              .
"""
FIREBALL3 = r"""
         .  \ | /  .
       '  .-(###)-.  '
      ---(#########)---
       .  '-(###)-'  .
"""
ZEBAK_ART = r"""
                      _._
     ____________.--'' o '-._
    /vVvVvVvVvVv'            '-.
   <________________            '-._
    \^v^v^v^v^v^v^v^\_              \
     '---------------'\  _   _   __ /~~
                       |/_\ /_\ |/_\
"""
ZEBAK_OPEN = r"""
                  __.--'' o '-._
      __.-vVvVvVv'              '-.
    <'                             '-._
       ___________                     \
     <^v^v^v^v^v^v'-._                  |
       '-------------'\  _   _   __ /~~
                       |/_\ /_\ |/_\
"""
ZEBAK_ROAR = r"""
 )  )              __.--'' O '-._
  )  )  __.-vVvVvV'              '-.
 )  ) <'     )  )                   '-._
  )  )    )  )                          \
 )  ) <^v^v^v^v^v'-._                    |
  )  )  '-----------'\  _   _   __ /~~
 )  )                 |/_\ /_\ |/_\
"""
ZEBAK_DEAD = r"""

     ____________.--'' x '-._
    /vVvVvVvVvVv'            '-.____
~~~<________________________________~~~
 ~~  ~~~   ~~  ~~~~   ~~~  ~~  ~~~
"""
BABA_ART = r"""
           .-'''''-.
         .'  _   _  '.
     .--|   (o) (o)   |--.
    /    \    .-.    /    \
   /  /\  '. (   ) .'  /\  \
  /  /  \  /'VvvvV'\  /  \  \
 (  (    \|         |/    )  )
  \  \    |   ___   |    /  /
  (___)   |__|   |__|   (___)
"""
BABA_RAISED = r"""
  (###)                 (###)
   \  \    .-'''''-.    /  /
    \  \ .'  \   /  '. /  /
     \  '|  (O) (O)  |'  /
      \   \   .-.   /   /
       '.  '.(   ).'  .'
         \  /'VVVV'\ /
          \|       |/
           |  ___  |
           |_|   |_|
"""
BABA_SLAM = r"""
           .-'''''-.
         .'  \   /  '.
     .--|   (O) (O)   |--.
    /    \    .-.    /    \
   /  /\  '. (   ) .'  /\  \
   \  \ \  /'VVVVV'\  / /  /
   (###)  |  ___  |  (###)
 ==#####==|_|   |_|==#####==
 \_/\__/\_/\_/\_/\_/\__/\_/\
"""
BABA_THROW = r"""
              .---.
             ( ### )
           .-'''-'''-.
         .'  _   _    \\
     .--|   (o) (o)   |\\
    /    \    .-.    /  ||
   /  /\  '. (   ) .'  //
  /  /  \  /'VvvvV'\__//
 (  (    \|         |
  \__\    |__|   |__|
"""
BABA_DEAD = r"""

        _____.-'''''-.
   ____/    /  x   x  \___
  (___     |    .-.    |  \__
 _____\_____\_ '---' _/______)_
"""
AKH_ART = r"""
          .-'""'-.
         /  _  _  \
        |  (.)(.)  |
         \   /\   /
      .-~~\_\/\_/~~-.
     /  /| |==| |\  \
    (  / | |==| | \  )
     \_\ | |==| | /_/
         ) |==| (
        (  |  |  )
         '. ~~ .'
           '~~'
"""
SARCOPHAGUS_ART = r"""
      ______        ,-.
     /  __  \      (o o)
    |  /''\  |  __ / v \
    |  \__/  | <__(     )
    |  |##|  |     \ | /
    |  |##|  |     /_|_\
    |__|##|__|
"""
AKKHA_BODY = [
    r"             \  |  /          ",
    r"            --(   )--         ",
    r"              /^^^\           ",
    r"             | o o |          ",
    r"         .----\ - /----.      ",
    r"        /  |   |=|   |  \     ",
    r"       /  /|   |=|   |\  \    ",
    r"      (__/ |___|_|___| \__)   ",
    r"           /   |   \          ",
    r"          /   / \   \         ",
    r"         /___/   \___\        ",
]
AKKHA_ARMS = {  # what he holds, drawn at the right
    "melee": [
        r"   /\ ",
        r"  /  \ ",
        r"  \  / ",
        r"   || ",
        r"   || ",
        r"   || ",
        r"   || ",
        r"---++ ",
        r"   || ",
        r"   || ",
        r"   || ",
    ],
    "ranged": [
        r"      ",
        r"  \\  ",
        r"   \\ ",
        r"    |\ ",
        r"    | |",
        r"----+-|>",
        r"    | |",
        r"    |/ ",
        r"   // ",
        r"  //  ",
        r"      ",
    ],
    "magic": [
        r"      ",
        r"  . ' .",
        r" ' .-. '",
        r" .( * ).",
        r" ' '-' '",
        r"  ' | '",
        r"    |  ",
        r"  --+  ",
        r"    |  ",
        r"    |  ",
        r"    |  ",
    ],
}


def akkha_art(style: str = "melee") -> str:
    return "\n".join((a + b).rstrip() for a, b in zip(AKKHA_BODY, AKKHA_ARMS[style]))


AKKHA_SHADOW = "\n".join(re.sub(r"[^\s]", ":", ln) for ln in akkha_art("melee").split("\n"))
AKKHA_DEAD = r"""

              .  '  .
          '   ______   '
     ____.---(  x x )---.____
    (____|===|______|===|____)
"""
ORBS1 = r"""
      o
          o          @
      o
"""
ORBS2 = r"""
              O
           O     O   @
              O
"""
ORBS3 = r"""
                   \ | /
               O -- (#) -- O
                   / | \
"""
OBELISK_ART = r"""
               /\
              /  \
             | <> |
             | || |
             | <> |
     _____   | || |   _____
    | - - |~~| <> |~~| - - |
    |  ^  |  | || |  |  ^  |
    |_---_|~~| <> |~~|_---_|
    /_____\ /______\ /_____\
"""
WARDEN_ART = r"""
          _____________
         /  ___________\
        |  |  -     -  |
        |  |     ^     |
        |__|  \_____/  |
     ___/   \_________/ \___
    /   |   |  (   )  |  |   \
   | |  |   |   '-'   |  |  | |
   | |  |___|_________|__|  | |
   |_|    |____| |____|     |_|
  (###)                    (###)
"""
WARDEN_LEFT = r"""
  (###)
   | |    _____________
   | |   /  ___________\
   | |  |  |  O     O  |
   | |  |  |     ^     |
   | |  |__|  \_____/  |
    \ \_/   \_________/ \___
     \__|   |  (   )  |  |   \
        |   |   '-'   |  |  | |
        |___|_________|__|  | |
          |____| |____|    (###)
"""
WARDEN_RIGHT = r"""
                            (###)
          _____________      | |
         /  ___________\     | |
        |  |  O     O  |     | |
        |  |     ^     |     | |
        |__|  \_____/  |     | |
     ___/   \_________/ \___/ /
    /   |   |  (   )  |  |___/
   | |  |   |   '-'   |  |
   | |  |___|_________|__|
  (###)   |____| |____|
"""
WARDEN_BOTH = r"""
  (###)                     (###)
   | |    _____________      | |
   | |   /  ___________\     | |
   | |  |  |  O     O  |     | |
   | |  |  |     ^     |     | |
    \ \ |__|  \_____/  |    / /
     \ \/   \_________/ \__/ /
      \_|   |  (   )  |  |__/
        |   |   '-'   |  |
        |___|_________|__|
          |____| |____|
"""
WARDEN_CORE = r"""
          _____________
         /  ___________\
        |  |  -     -  |
        |__|     ^     |        \ | /
     ___/   \_________/ \___   -- O --
    /   |   |  |   |  |  |   \  / | \
   | |  |   |  |___|  |  |  | |
   |_|  |___|_________|__|  |_|
  (###)   |____| |____|    (###)
"""
WARDEN_DEAD = r"""

      ____      /\        __
   __/ -  \__  /  \   ___/  \_
  /  |  ^   /_/____\_/ -   ^  \
 /___|_____/__________\________\
"""
SIPHON_ART = r"""
    .-.      .-.      .-.
   (o o)    (o o)    (o o)
    |=|      |=|      |=|
     '        '        '
      \       |       /
       '--.   |   .--'
           '-.|.-'
"""
CHEST_SHUT = r"""
        ________________
       /  ____________  \
      |  /  .-""-.    \  |
      |  | (  oo  )   |  |
      |  |  '-__-'    |  |
      |  |   |##|     |  |
      |  \___|##|_____/  |
      '------------------'
"""
CHEST_OPEN = r"""
        .   *    .    *   .
      *   \   |    |   /   *
        ________________
       /   * . * . * .  \
      |  .   *   .   *   |
      |  *  .  *  .  *   |
      |  .  *  .  *  .   |
      '------------------'
"""


def layer_frames(*pairs: Any, delay: float = 0.14, still: str | None = None) -> None:
    animate(fx(*pairs), delay=delay, center=True, still=still)


SECTIONS = ("hawk", "eye", "asp", "lotus")


def section_frame(lit: str | None = None) -> str:
    """Akkha's floor: four sections, one of them alight."""

    def cell(name: str) -> list[str]:
        on = name == lit
        fill = "#" * 14 if on else " " * 14
        word = f" {name.upper()} ".center(14, "#" if on else " ")
        return [fill, word, fill]

    rows = []
    for left, right in (SECTIONS[:2], SECTIONS[2:]):
        rows.append("+" + "-" * 14 + "+" + "-" * 14 + "+")
        rows += [f"|{a}|{b}|" for a, b in zip(cell(left), cell(right))]
    return "\n".join([*rows, rows[0]])


def lane_frames(lanes: int, open_lane: int, thing: str) -> list[str]:
    """Something rolling down every lane but one. The last frame still shows it."""
    solid, gap = {
        "boulder": ("(####)", "      "),
        "wave": ("~^~^~^", "      "),
        "bolt": (" \\/\\/ ", "      "),
    }[thing]
    row = "|" + "|".join(f" {gap if n == open_lane else solid} " for n in range(1, lanes + 1)) + "|"
    blank = "|" + "|".join([" " * 8] * lanes) + "|"
    feet = "|" + "|".join(f"   {n}    " for n in range(1, lanes + 1)) + "|"
    return ["\n".join([row if y == at else blank for y in range(4)] + [feet]) for at in range(3)]

"""Portraits: small monsters, superbosses, Wilderness bosses and the Desert Treasure guardians."""

from __future__ import annotations

from onlyrunes.core.tables import MONSTER_ART

# Small per-monster art shown at the start of a fight.
MONSTER_ART.update(
    {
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
      """
        + '"""'
        + r"""
""",
    }
)
# The late-game rogues' gallery: superbosses, warlords and quest guardians.
# The generic boss intro/death animations flash whichever of these exists,
# so a new boss only ever needs one piece of art here.
MONSTER_ART.update(
    {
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
    }
)

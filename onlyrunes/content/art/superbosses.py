"""Boss spectacle — multi-frame entrances, signature attacks, death throes (the kbd treatment, rolled out to the whole endgame rogues' gallery)."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.animation import tint
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, MONSTER_ART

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


def fx(*pairs: Any) -> list[str]:
    """Build an animation from (art, styles...) tuples."""
    return [tint(art, *styles) for art, *styles in pairs]


# intro/death builders: stage frames climax on the boss's own portrait
def _kraken_intro(name: str) -> list[str]:
    return fx(
        (KRAKEN_SEA, "bblue", "dim"),
        (KRAKEN_BREACH, "bblue"),
        (MONSTER_ART["kraken"], "teal", "bold"),
        (MONSTER_ART["kraken"], "bcyan", "bold"),
    )


def _kraken_death(name: str) -> list[str]:
    return fx(
        (MONSTER_ART["kraken"], "bred"),
        (KRAKEN_BREACH, "bblue", "dim"),
        (KRAKEN_SEA, "grey", "dim"),
    )


def _cerb_intro(name: str) -> list[str]:
    return fx(
        (CERB_DARK, "grey", "dim"),
        (CERB_EMBER, "red"),
        (MONSTER_ART["cerberus"], "bred", "bold"),
        (MONSTER_ART["cerberus"], "orange", "bold"),
    )


def _cerb_death(name: str) -> list[str]:
    return fx((MONSTER_ART["cerberus"], "bred"), (CERB_SLUMP, "grey"), (CERB_SLUMP, "grey", "dim"))


def _thermy_intro(name: str) -> list[str]:
    return fx(
        (THERMY_WISP, "grey", "dim"),
        (THERMY_GATHER, "grey"),
        (MONSTER_ART["thermonuclear smoke devil"], "bwhite", "bold"),
        (MONSTER_ART["thermonuclear smoke devil"], "bmagenta", "bold"),
    )


def _thermy_death(name: str) -> list[str]:
    return fx(
        (MONSTER_ART["thermonuclear smoke devil"], "bred"),
        (THERMY_SCATTER, "grey"),
        (THERMY_WISP, "grey", "dim"),
    )


def _sire_intro(name: str) -> list[str]:
    return fx(
        (SIRE_FOG, "green", "dim"),
        (SIRE_LOOM, "green"),
        (MONSTER_ART["abyssal sire"], "purple", "bold"),
        (MONSTER_ART["abyssal sire"], "bmagenta", "bold"),
    )


def _sire_death(name: str) -> list[str]:
    return fx(
        (MONSTER_ART["abyssal sire"], "bred"), (SIRE_SLUMP, "green"), (SIRE_FOG, "grey", "dim")
    )


def _grot_intro(name: str) -> list[str]:
    return fx(
        (GROT_STILL, "grey", "dim"),
        (GROT_CRACK, "grey"),
        (MONSTER_ART["grotesque guardians"], "byellow", "bold"),
        (MONSTER_ART["grotesque guardians"], "bwhite", "bold"),
    )


def _grot_death(name: str) -> list[str]:
    return fx(
        (MONSTER_ART["grotesque guardians"], "bred"),
        (GROT_RUBBLE, "grey"),
        (GROT_RUBBLE, "grey", "dim"),
    )


def _corp_intro(name: str) -> list[str]:
    return fx(
        (CORP_MIST, "grey", "dim"),
        (CORP_EYES, "bred"),
        (MONSTER_ART["corporeal beast"], "grey", "bold"),
        (MONSTER_ART["corporeal beast"], "bred", "bold"),
    )


def _corp_death(name: str) -> list[str]:
    return fx(
        (MONSTER_ART["corporeal beast"], "bred"), (CORP_EYES, "grey"), (CORP_MIST, "grey", "dim")
    )


def _callisto_intro(name: str) -> list[str]:
    return fx(
        (CALL_PROWL, "grey"),
        (MONSTER_ART["callisto"], "brown", "bold"),
        (MONSTER_ART["callisto"], "bred", "bold"),
    )


def _callisto_death(name: str) -> list[str]:
    return fx((MONSTER_ART["callisto"], "bred"), (CALL_PROWL, "grey"), (CALL_PROWL, "grey", "dim"))


def _venenatis_intro(name: str) -> list[str]:
    return fx(
        (VEN_STRAND, "grey"),
        (MONSTER_ART["venenatis"], "purple", "bold"),
        (MONSTER_ART["venenatis"], "bmagenta", "bold"),
    )


def _venenatis_death(name: str) -> list[str]:
    return fx((MONSTER_ART["venenatis"], "bred"), (VEN_CURL, "grey"), (VEN_CURL, "grey", "dim"))


def _vetion_intro(name: str) -> list[str]:
    return fx(
        (VET_GRAVE, "grey", "dim"),
        (VET_HALF, "purple"),
        (MONSTER_ART["vet'ion"], "bmagenta", "bold"),
        (MONSTER_ART["vet'ion"], "bwhite", "bold"),
    )


def _vetion_death(name: str) -> list[str]:
    return fx((MONSTER_ART["vet'ion"], "bred"), (VET_BONES, "grey"), (VET_BONES, "grey", "dim"))


def _chaosele_intro(name: str) -> list[str]:
    return fx(
        (CHAOS_SPARK, "bmagenta", "dim"),
        (CHAOS_SPARK, "bmagenta"),
        (MONSTER_ART["chaos elemental"], "bmagenta", "bold"),
        (MONSTER_ART["chaos elemental"], "bcyan", "bold"),
    )


def _chaosele_death(name: str) -> list[str]:
    return fx(
        (MONSTER_ART["chaos elemental"], "bred"),
        (CHAOS_SPARK, "bmagenta"),
        (CHAOS_SPARK, "grey", "dim"),
    )


def _scorpia_intro(name: str) -> list[str]:
    return fx(
        (SCORP_MOUND, "brown", "dim"),
        (SCORP_MOUND, "brown"),
        (MONSTER_ART["scorpia"], "green", "bold"),
        (MONSTER_ART["scorpia"], "bgreen", "bold"),
    )


def _scorpia_death(name: str) -> list[str]:
    return fx((MONSTER_ART["scorpia"], "bred"), (SCORP_CURL, "green"), (SCORP_CURL, "grey", "dim"))


BOSS_INTRO.update(
    {
        "kraken": _kraken_intro,
        "cerberus": _cerb_intro,
        "thermonuclear smoke devil": _thermy_intro,
        "abyssal sire": _sire_intro,
        "grotesque guardians": _grot_intro,
        "corporeal beast": _corp_intro,
        "callisto": _callisto_intro,
        "venenatis": _venenatis_intro,
        "vet'ion": _vetion_intro,
        "chaos elemental": _chaosele_intro,
        "scorpia": _scorpia_intro,
    }
)
BOSS_DEATH.update(
    {
        "kraken": _kraken_death,
        "cerberus": _cerb_death,
        "thermonuclear smoke devil": _thermy_death,
        "abyssal sire": _sire_death,
        "grotesque guardians": _grot_death,
        "corporeal beast": _corp_death,
        "callisto": _callisto_death,
        "venenatis": _venenatis_death,
        "vet'ion": _vetion_death,
        "chaos elemental": _chaosele_death,
        "scorpia": _scorpia_death,
    }
)


# attack-fx builders (wired into the boss attack tables)
def fx_pillar() -> list[str]:
    return fx((FX_PILLAR1, "bblue"), (FX_PILLAR2, "bcyan", "bold"))


def fx_tentacle() -> list[str]:
    return fx((FX_TENTACLE1, "teal"), (FX_TENTACLE2, "teal", "bold"))


def fx_jaws() -> list[str]:
    return fx((FX_JAWS1, "bred"), (FX_JAWS2, "bred", "bold"))


def fx_hellfire() -> list[str]:
    return fx((FX_BILLOW1, "orange"), (FX_BILLOW2, "bred", "bold"))


def fx_souls() -> list[str]:
    return fx((FX_SOULS, "grey"), (FX_SOULS, "bcyan", "bold"))


def fx_smoke() -> list[str]:
    return fx((FX_BILLOW1, "grey"), (FX_BILLOW2, "grey", "bold"))


def fx_lash() -> list[str]:
    return fx((FX_TENTACLE1, "purple"), (FX_TENTACLE2, "bmagenta", "bold"))


def fx_miasma() -> list[str]:
    return fx((FX_BILLOW1, "green"), (FX_BILLOW2, "bgreen", "bold"))


def fx_darkness() -> list[str]:
    return fx((FX_BILLOW1, "purple"), (FX_BILLOW2, "bmagenta", "bold"))


def fx_smash() -> list[str]:
    return fx((FX_SMASH1, "grey"), (FX_SMASH2, "byellow", "bold"))


def fx_slag() -> list[str]:
    return fx((FX_SMASH1, "orange"), (FX_SMASH2, "bred", "bold"))


def fx_bolt() -> list[str]:
    return fx((FX_BOLT1, "bmagenta"), (FX_BOLT2, "bmagenta", "bold"))


def fx_bolt_blue() -> list[str]:
    return fx((FX_BOLT1, "bblue"), (FX_BOLT2, "bcyan", "bold"))


def fx_web() -> list[str]:
    return fx((FX_WEB, "grey"), (FX_WEB, "bwhite", "bold"))


def fx_charge() -> list[str]:
    return fx((FX_CHARGE1, "brown"), (FX_CHARGE2, "bred", "bold"))


def fx_roar() -> list[str]:
    return fx((FX_ROAR1, "orange"), (FX_ROAR2, "bred", "bold"))


def fx_tail() -> list[str]:
    return fx((FX_TAIL1, "green"), (FX_TAIL2, "bgreen", "bold"))

"""Dragon and count."""

from __future__ import annotations

import random
from typing import Any

from onlyrunes.content.art.classic_bosses import (
    BAT_CALM,
    BAT_DIE1,
    BAT_DIE2,
    BAT_FANG,
    KBD_ART,
    KBD_BR_BITE1,
    KBD_BR_BITE2,
    KBD_BR_FIRE1,
    KBD_BR_FIRE2,
    KBD_BR_ICE1,
    KBD_BR_ICE2,
    KBD_BR_POISON1,
    KBD_BR_POISON2,
    KBD_BR_SHOCK1,
    KBD_BR_SHOCK2,
    OBOR_ART,
)
from onlyrunes.core.animation import animate, tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    FAMILY_ART,
    MONSTER_ART,
    Monster,
)
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.auto_care import note_threat
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.formulas import accuracy, dragonfire_adjust, player_def_roll
from onlyrunes.systems.combat.status import end_monster_turn


def _kbd_intro(name: str) -> list[str]:
    return [
        tint(KBD_ART, "grey"),
        tint(KBD_ART, "bred"),
        tint(KBD_ART, "bred", "bold"),
        tint(KBD_ART, "grey"),
        tint(KBD_ART, "bred", "bold"),
    ]


def _kbd_death(name: str) -> Any:
    return [tint(KBD_ART, "bred"), tint(KBD_ART, "grey"), tint(KBD_ART, "grey", "dim")]


def _kbd_br_fire(_: Any = None) -> list[str]:
    return [
        tint(KBD_BR_FIRE1, "orange", "bold"),
        tint(KBD_BR_FIRE2, "byellow", "bold"),
        tint(KBD_BR_FIRE2, "bred", "bold"),
    ]


def _kbd_br_bite(_: Any = None) -> list[str]:
    return [tint(KBD_BR_BITE1, "grey"), tint(KBD_BR_BITE2, "bred", "bold")]


def _kbd_br_shock(_: Any = None) -> list[str]:
    return [
        tint(KBD_BR_SHOCK1, "bblue", "bold"),
        tint(KBD_BR_SHOCK2, "bcyan", "bold"),
        tint(KBD_BR_SHOCK2, "bwhite", "bold"),
    ]


def _kbd_br_ice(_: Any = None) -> list[str]:
    return [
        tint(KBD_BR_ICE1, "bcyan"),
        tint(KBD_BR_ICE2, "bwhite", "bold"),
        tint(KBD_BR_ICE1, "bcyan", "bold"),
    ]


def _kbd_br_poison(_: Any = None) -> list[str]:
    return [
        tint(KBD_BR_POISON1, "green"),
        tint(KBD_BR_POISON2, "bgreen", "bold"),
        tint(KBD_BR_POISON1, "green", "bold"),
    ]


# Each KBD turn picks one of these (weighted). Mults scale its base max hit;
# normal dragonfire hits hardest, the elemental breaths trade damage for an
# effect (faithful to OSRS: shock drains stats, ice freezes, poison poisons).
KBD_ATTACKS = [
    {
        "key": "fire",
        "label": "a torrent of dragonfire",
        "verb": "unleashes",
        "color": ("orange", "bold"),
        "builder": _kbd_br_fire,
        "mult": 1.4,
        "w": 3,
    },
    {
        "key": "melee",
        "label": "its three fanged maws",
        "verb": "snaps with",
        "color": ("bred", "bold"),
        "builder": _kbd_br_bite,
        "mult": 1.0,
        "w": 3,
    },
    {
        "key": "shock",
        "label": "a crackling shock breath",
        "verb": "breathes",
        "color": ("bblue", "bold"),
        "builder": _kbd_br_shock,
        "mult": 0.85,
        "w": 2,
    },
    {
        "key": "ice",
        "label": "a freezing ice breath",
        "verb": "breathes",
        "color": ("bcyan", "bold"),
        "builder": _kbd_br_ice,
        "mult": 0.8,
        "w": 2,
    },
    {
        "key": "poison",
        "label": "a cloud of poison breath",
        "verb": "breathes",
        "color": ("bgreen", "bold"),
        "builder": _kbd_br_poison,
        "mult": 0.8,
        "w": 2,
    },
]


def _count_intro(name: str) -> list[str]:
    return [
        tint(BAT_CALM, "grey"),
        tint(BAT_FANG, "bred", "bold"),
        tint(BAT_CALM, "bmagenta"),
        tint(BAT_FANG, "bred", "bold"),
        tint(BAT_CALM, "bmagenta", "bold"),
    ]


def _count_death(name: str) -> list[str]:
    return [tint(BAT_DIE1, "bred"), tint(BAT_DIE1, "grey"), tint(BAT_DIE2, "bmagenta", "dim")]


def _obor_intro(name: str) -> list[str]:
    return [
        tint(OBOR_ART, "byellow"),
        tint(OBOR_ART, "gold", "bold"),
        tint(OBOR_ART, "byellow", "bold"),
        tint(OBOR_ART, "gold", "bold"),
        tint(OBOR_ART, "byellow", "bold"),
    ]


def _obor_death(name: str) -> list[str]:
    return [tint(OBOR_ART, "gold"), tint(OBOR_ART, "brown"), tint(OBOR_ART, "grey", "dim")]


def _obor_smash(_: Any = None) -> list[str]:
    return [tint(OBOR_ART, "gold", "bold"), tint(OBOR_ART, "byellow", "bold")]


def _obor_slam_fx(_: Any = None) -> list[str]:
    return [tint(OBOR_ART, "byellow", "bold"), tint(OBOR_ART, "gold", "bold")]


def _obor_rock_fx(_: Any = None) -> list[str]:
    return [tint(OBOR_ART, "gold", "bold"), tint(OBOR_ART, "orange", "bold")]


def _count_claw(_: Any = None) -> list[str]:
    return [tint(BAT_CALM, "bmagenta"), tint(BAT_FANG, "bred", "bold")]


def _count_bite(_: Any = None) -> list[str]:
    return [tint(BAT_FANG, "bmagenta", "bold"), tint(BAT_FANG, "bred", "bold")]


def _count_swarm(_: Any = None) -> list[str]:
    return [tint(BAT_DIE2, "bmagenta", "bold"), tint(BAT_DIE2, "bred", "bold")]


# Boss-attack effects (called with the player, monster, and damage dealt).
def _obor_stagger(p: Player, m: Monster, dmg: int) -> None:
    sd = p.stat_drain
    if sd is None:
        sd = p.stat_drain = {}
    sd["defence"] = sd.get("defence", 0) + 3
    print("  " + paint("The impact rattles your guard! (-3 defence)", "orange"))


def _count_lifesteal(p: Player, m: Monster, dmg: int) -> None:
    heal = max(1, dmg // 2)
    m["cur"] = min(m["hp"], m["cur"] + heal)
    print(
        "  "
        + paint(f"The Count drinks your blood and heals {heal}!", "bmagenta")
        + "  "
        + bar_meter(max(m["cur"], 0), m["hp"], 18, fill_color="bred")
    )


def _count_disorient(p: Player, m: Monster, dmg: Any) -> None:
    sd = p.stat_drain
    if sd is None:
        sd = p.stat_drain = {}
    sd["attack"] = sd.get("attack", 0) + 2
    print(
        "  " + paint("The swarm claws and screeches — you're disoriented! (-2 attack)", "bmagenta")
    )


# Movesets: each turn picks one (weighted). mult scales the boss's max hit;
# atype is the damage type (vs your defence + prayer); effect fires on a hit.
OBOR_ATTACKS = [
    {
        "label": "his giant club",
        "verb": "smashes down with",
        "color": ("brown", "bold"),
        "builder": _obor_smash,
        "mult": 1.4,
        "w": 3,
        "atype": "crush",
    },
    {
        "label": "the ground in a thunderous stomp",
        "verb": "slams",
        "color": ("orange", "bold"),
        "builder": _obor_slam_fx,
        "mult": 1.0,
        "w": 2,
        "atype": "crush",
        "effect": _obor_stagger,
    },
    {
        "label": "a massive boulder",
        "verb": "hurls",
        "color": ("byellow", "bold"),
        "builder": _obor_rock_fx,
        "mult": 1.1,
        "w": 2,
        "atype": "ranged",
    },
]
COUNT_ATTACKS = [
    {
        "label": "his raking claws",
        "verb": "slashes with",
        "color": ("bred", "bold"),
        "builder": _count_claw,
        "mult": 1.0,
        "w": 3,
        "atype": "slash",
    },
    {
        "label": "his fangs, drinking deep",
        "verb": "bites with",
        "color": ("bmagenta", "bold"),
        "builder": _count_bite,
        "mult": 0.9,
        "w": 2,
        "atype": "stab",
        "effect": _count_lifesteal,
    },
    {
        "label": "a shrieking swarm of bats",
        "verb": "summons",
        "color": ("bmagenta", "bold"),
        "builder": _count_swarm,
        "mult": 0.8,
        "w": 2,
        "atype": "crush",
        "effect": _count_disorient,
    },
]
BOSS_INTRO.update(
    {"king black dragon": _kbd_intro, "count draynor": _count_intro, "obor": _obor_intro}
)
BOSS_DEATH.update(
    {"king black dragon": _kbd_death, "count draynor": _count_death, "obor": _obor_death}
)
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
# Family art: any monster without its own portrait gets its family's
# silhouette (a dragon reads as a dragon), keyword-matched in order.
FAMILY_ART.extend(
    [
        (
            ("dragon",),
            r"""
         /\____/\
        ( o vv o )___
        /|  ^^  |/  /\      a DRAGON — beware
       ( |______|  /  )      its fiery breath!
        \|_|__|_|_/ /
          w      w '
""",
        ),
        (
            ("demon", "devil", "imp"),
            r"""
        \        /
        (\------/)
        ( o    o )        a DEMON of the
        /|  \/  |\         lower planes!
       ( |______| )
         ^      ^
""",
        ),
        (
            ("spectre", "banshee", "ghast", "ghost", "shade", "draugen", "wraith"),
            r"""
        .-''''''-.
       /  o    o  \
       |     _    |       something COLD
       \    '-'   /        drifts through you...
        '~~~~~~~~'
          ~  ~  ~
""",
        ),
        (
            ("giant", "troll", "ogre", "cyclops", "obor"),
            r"""
          _______
         /       \
        | [o] [o] |       a hulking BRUTE
        /|   _   |\        blocks the way!
       d |__|_|__| b
         |   |   |
        _|   |   |_
""",
        ),
        (
            ("hound", "wolf", "werewolf", "dog", "jackal"),
            r"""
         /\      /\
        /  \____/  \
       |  -      -  |     a snarling BEAST —
        \    /\    /       all fangs and hunger!
         \   \/  _/
          '----''
""",
        ),
        (
            ("crab",),
            r"""
       ,--.       ,--.
      ( () )     ( () )
       \  \_______/  /      a CRAB scuttles
        |   o   o   |        sideways at you!
       /|___________|\
      '-'   '   '   '-'
""",
        ),
        (
            ("kalphite", "scarab", "locust"),
            r"""
        ______________
       / .----------. \
      | ( (o)    (o) ) |     a KALPHITE clicks
       \ '----++----' /       its mandibles!
       /\/\  |  |  /\/\
         \/  '--'  \/
""",
        ),
        (
            (
                "horror",
                "basilisk",
                "bloodveld",
                "crawling hand",
                "experiment",
                "jelly",
                "turoth",
                "kurask",
                "cockatrice",
            ),
            r"""
        _.-''''''-._
       /  o   o  o  \
      |   o  __  o   |     a nameless HORROR
       \    (__)    /       writhes toward you!
        \|/|\--/|\|/
         '  '  '  '
""",
        ),
        (
            ("jal-", "tz-", "tzhaar"),
            r"""
         (   )   (
        )  _)_(_  (
       (  / (  ) \  )      a creature of LIVING
        || ( () ) ||        FLAME crackles forth!
        ((________))
           /    \
""",
        ),
        (
            ("dagannoth", "wallasalki", "lobster"),
            r"""
         /\______/\
        (  o    o  )___
        /|  ^^^^  |   /\     a DAGANNOTH slithers
         ||||||||||  ~~       from the surf!
        ~~~~~~~~~~~~~~
""",
        ),
        (
            ("gargoyle", "guardian", "golem", "statue"),
            r"""
        /\  _____  /\
       //  ( o o )  \\
       \\  \ ^^^ /  //      STONE grinds
        \ \|-----|/ /        into motion!
         \ | | | | /
        '  '-'-'-'  '
""",
        ),
        (
            ("monkey", "ape", "gorilla", "chimp"),
            r"""
         .--------.
        (  o    o  )
        /|    ..   |\        a MONKEY shrieks
       ( |   '--'  | )        from the trees!
        \|_________|/
        _/_/    \_\_
""",
        ),
        (
            ("yak", "bull", "bison"),
            r"""
       (__)      (__)
        \  '.__.'  /
         (  o  o  )        a shaggy HORNED
         |   ==   |         beast snorts!
        /|________|\
          ||    ||
""",
        ),
        (
            (
                "knight",
                "warrior",
                "duelist",
                "pirate",
                "bandit",
                "tribesman",
                "brigand",
                "rogue",
                "aviansie",
            ),
            r"""
          ____        ,
         / __ \      /|
        | [oo] |    / |     an armed FOE
        /|____|\   /  |      draws steel!
       / |    | \ /
         |____|__X
         _|__|_
""",
        ),
    ]
)


def _apply_kbd_effect(p: Player, key: str) -> None:
    """The lingering effect of a KBD breath that lands on you."""
    if key == "poison":
        p.poison = 4
        print("  " + paint("The poison takes hold — it will sear you each turn!", "bgreen"))
    elif key == "ice":
        p.frozen = True
        print("  " + paint("You are frozen solid — your next strike will fail!", "bcyan"))
    elif key == "shock":
        for s in ("attack", "strength", "defence", "ranged", "magic"):
            p.stat_drain[s] = p.stat_drain.get(s, 0) + 2
        print("  " + paint("Crackling energy saps your stats! (-2 combat levels)", "bblue"))


def _kbd_take_turn(p: Player, m: Monster) -> str | None:
    """The King Black Dragon's turn: pick one of its varied attacks."""
    atk = random.choices(KBD_ATTACKS, weights=[a["w"] for a in KBD_ATTACKS])[0]
    animate(atk["builder"](), delay=0.1, center=True)
    say(f"The King Black Dragon {atk['verb']} {atk['label']}!", *atk["color"])
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    dtype = "crush" if atk["key"] == "melee" else "magic"  # breaths are magical
    p_def_roll = player_def_roll(p, dtype)
    if random.random() < accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, max(1, int(m["max_hit"] * atk["mult"])))
        if atk["key"] != "melee":  # every breath is dragonfire
            dmg = dragonfire_adjust(p, dmg)
        prot = "melee" if atk["key"] == "melee" else "magic"  # prayer mitigates
        note_threat(m, prot, atk["mult"])
        if p.prayer_protects(prot):
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        print(
            "  "
            + paint(f"It strikes you for {dmg}.", "bred")
            + "  "
            + paint("HP ", "white")
            + bar_meter(max(p.hp, 0), p.max_hp, 18)
        )
        if p.hp > 0:
            _apply_kbd_effect(p, atk["key"])
    else:
        print("  " + paint("You weather the assault.", "grey"))
    return end_monster_turn(p)


def _obor_take_turn(p: Player, m: Monster) -> Any:
    return boss_take_turn(p, m, OBOR_ATTACKS)


def _count_take_turn(p: Player, m: Monster) -> Any:
    return boss_take_turn(p, m, COUNT_ATTACKS)


BOSS_TURN.update(
    {
        "king black dragon": _kbd_take_turn,
        "obor": _obor_take_turn,
        "count draynor": _count_take_turn,
    }
)

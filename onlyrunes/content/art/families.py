"""Outlines for monsters without a portrait, chosen by a word in the name (dragon, demon, giant)."""

from __future__ import annotations

from onlyrunes.core.tables import FAMILY_ART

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

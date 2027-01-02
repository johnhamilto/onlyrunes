"""The herbiboar: read its tracks through the Mushroom Forest, and pick the herbs off its back."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import HERBS, command
from onlyrunes.core.term import say
from onlyrunes.systems.skills.hunter import hunter_gate
from onlyrunes.systems.skills.trails import Trail, begin, follow, next_sign, on_trail

HERBIBOAR_ROOM = "mushroom_forest"
TRACKS = Trail(
    "herbiboar",
    "track",
    {
        "seaweed": (
            "The prints are wet, and they smell of salt.",
            "Something green and slippery was dragged this way from the shore.",
        ),
        "smelly mushroom": (
            "You pinch your nose. It rubbed its back on something rotten.",
            "Flies gather where it stopped to scratch.",
        ),
        "muddy patch": (
            "Brown splashes, still dripping. It rolled in something soft.",
            "Each print is deeper than the last, and water fills them.",
        ),
        "fallen log": (
            "Bark is scraped off at the height of your knee.",
            "There are splinters in the moss. It jumped over something and did not quite clear it.",
        ),
        "grey rock": (
            "The prints end, and scratches begin on something hard.",
            "Dust and chips lie about. It has been sharpening its tusks.",
        ),
    },
    3,
)


def herbiboar_xp(p: Player) -> int:
    """Old School's: 1,950 at level 80, 30 more a level to 95, then 19."""
    level = min(99, max(80, p.base_lvl("hunter")))
    return 1950 + 30 * (min(level, 95) - 80) + 19 * max(0, level - 95)


def herbiboar_herbs(p: Player | None) -> list[str]:
    """The herbs your Herblore level can tell apart, or all of them. Toadflax is not one."""
    level = p.lvl("herblore") if p else 99
    known = [grimy for grimy, (_leaf, lvl, _xp) in HERBS.items() if lvl <= level]
    return [grimy for grimy in known if grimy != "grimy toadflax"]


@command("track")
def cmd_track(p: Player, arg: str) -> bool | None:
    if not hunter_gate(p):
        return None
    if p.location != HERBIBOAR_ROOM:
        say("Herbiboars live in the Mushroom Forest on Fossil Island.", "grey")
        return None
    for skill, level in (("hunter", 80), ("herblore", 31)):
        if p.lvl(skill) < level:
            say(f"You need {skill} level {level} to track a herbiboar.", "byellow")
            return None
    if not on_trail(p, TRACKS):
        say("You find fresh tracks. Work out where they lead.", "bgreen")
        begin(p, TRACKS)
        return True
    how = follow(p, TRACKS, arg)
    if how is None:
        return None
    if how == "lost":
        say("Nothing there. The herbiboar has confused you, and the trail is cold.", "byellow")
        return False
    p.gain_xp("hunter", 50)
    if how == "on":
        next_sign(p, TRACKS)
        return True
    _harvest(p)
    return True


def _harvest(p: Player) -> None:
    found = random.choices(herbiboar_herbs(p), k=random.randint(1, 3) + (random.random() < 0.5))
    for herb in found:
        p.add(herb)
    say(
        "A tunnel! You stamp, and the HERBIBOAR comes out, snorting, with a garden on its back. "
        f"You pick {', '.join(found)} before it runs.",
        "bgreen",
        "bold",
    )
    p.gain_xp("hunter", herbiboar_xp(p))
    if len(found) > 1:
        p.gain_xp("herblore", 25 * (len(found) - 1))

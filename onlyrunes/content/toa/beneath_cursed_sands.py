"""Beneath cursed sands."""

from __future__ import annotations

from onlyrunes.content.art.tombs_of_amascut import AKH_ART
from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    MONSTER_ART,
    QUEST_HINTS,
    QUEST_SPAWNS,
    QUEST_TALK,
    add_mob,
    command,
)
from onlyrunes.core.term import banner, say
from onlyrunes.systems.quests.journal import quest_stage

_SANDS_SKILLS = {"agility": 62, "crafting": 55, "firemaking": 55}
add_mob(
    "menaphite akh",
    {
        "abonus": 40,
        "atktype": ["magic", "slash"],
        "att": 120,
        "cb": 351,
        "dstab": 60,
        "dslash": 60,
        "dcrush": 40,
        "dmagic": 60,
        "drange": 60,
        "def": 90,
        "hp": 180,
        "maxhit": 17,
        "str": 120,
        "weak": "crush",
    },
    [("coins", 2000, 6000, 1.0)],
    members=True,
    rank="elite",
)
MONSTER_ART["menaphite akh"] = AKH_ART
QUEST_SPAWNS.append(
    ("jaltevas", "menaphite akh", lambda p: quest_stage(p, "beneath_cursed_sands") == "akh")
)
_DIAL = "435"


def talk_maisa(p: Player) -> None:
    stage = quest_stage(p, "beneath_cursed_sands")
    if stage == "not_started":
        short = [f"{s} {n}" for s, n in _SANDS_SKILLS.items() if p.base_lvl(s) < n]
        if short:
            say(
                'Maisa: "The south road is not for you yet. Come back with: '
                + ", ".join(short)
                + '."',
                "bmagenta",
            )
            return
        banner("Quest Start: Beneath Cursed Sands", color="purple", line_color="bmagenta")
        say(
            'Maisa: "A pyramid came up out of the sand at Jaltevas. Our priests went in to pray '
            "and one of them came out wrong. He guards the door now. Put him to rest, and "
            'find out who the tomb belongs to."'
        )
        p.quests["beneath_cursed_sands"] = "akh"
    elif stage == "complete":
        say('Maisa: "Amascut, the Devourer. And you want to go back IN?"')
    else:
        say('Maisa: "Next: ' + QUEST_HINTS["beneath_cursed_sands"][stage] + '."')


QUEST_TALK["beneath_cursed_sands"] = talk_maisa


@command("dial")
def cmd_dial(p: Player, arg: str) -> bool | None:
    if p.location != "jaltevas" or quest_stage(p, "beneath_cursed_sands") != "door":
        say("There are no dials here to turn.", "grey")
        return None
    code = "".join(c for c in arg if c.isdigit())
    if not code:
        banner("Three dials", color="gold", line_color="brown")
        say("  Over the dials: a HAWK, an EYE and an ASP, in that order. Below them:")
        say("    hawk + hawk + eye = 11")
        say("    eye + asp = 8")
        say("    asp - hawk = 1")
        say("  'dial 123' sets the three dials.", "grey")
        return None
    if code != _DIAL:
        say("The dials click back to zero.", "byellow")
        return None
    p.quests["beneath_cursed_sands"] = "complete"
    complete_banner("Beneath Cursed Sands")
    say(
        "The door opens on stairs going down, and a name cut in the wall: AMASCUT. The Tombs "
        "are open to you. ('pyramid')",
        "bgreen",
        "bold",
    )
    p.gain_xp("agility", 10000)
    return True

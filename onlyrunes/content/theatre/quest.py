"""The quest: finish the Theatre of Blood once, in any mode."""

from __future__ import annotations

from typing import Any

from onlyrunes.content.theatre.raid import QUEST, Theatre
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    QUEST_TALK,
)
from onlyrunes.core.term import banner, say, show_art
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.raids.state import raid_of
from onlyrunes.systems.records.collection_log import log_loot

ALL_QUESTS[QUEST] = "The Theatre of Blood"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS[QUEST] = 4
NPC_NAMES[QUEST] = "the Lady of Ver Sinhaza"
QUEST_STARTS[QUEST] = "the Lady of Ver Sinhaza (sail 'coast' east of Port Phasmatys)"
#: 'xarpus' and 'verzik' are stages of older saves, from when the quest had three fights
_RUNNING = ("maiden", "xarpus", "verzik")
QUEST_HINTS[QUEST] = dict.fromkeys(
    _RUNNING,
    "finish the Theatre once, in any mode ('raid start entry' in its lobby is the easiest)",
)


def talk_tob_lady(p: Player) -> None:
    stage = quest_stage(p, QUEST)
    if stage == "not_started":
        banner("Quest Start: The Theatre of Blood", color="purple")
        say(
            'The Lady smiles, all teeth: "An outsider, for the stage? How BRAVE. Six acts, '
            "adventurer, and my mistress VERZIK VITUR in the last. Give the house a show, and "
            "you may keep her scythe.\" She waves you to the lobby ('theatre')."
        )
        say(
            "There, 'raid start entry' is the gentlest way through, 'raid start normal' has the "
            "rare rewards, and 'raid start hard' has more of them.",
            "grey",
        )
        p.quests[QUEST] = "maiden"
    elif stage in _RUNNING:
        say(f'The Lady: "The show must go on." ({QUEST_HINTS[QUEST][stage]})')
    else:
        say(
            'The Lady inclines her head: "You gave them a SHOW. Come back anytime. The theatre '
            "is always hungry.\" ('raid start' in the lobby)"
        )


QUEST_TALK[QUEST] = talk_tob_lady


@on_kill.listen(order=AFTER_SLAYER + 1)
def _first_show(p: Player, target: str) -> None:
    """The first time Verzik falls, the scythe is yours."""
    kind: Any = raid_of(p)
    if target != "verzik vitur" or not isinstance(kind, Theatre):
        return
    if quest_stage(p, QUEST) not in _RUNNING:
        return
    show_art(ART_QUEST, "gold", center=True)
    say(
        "Quest complete: The Theatre of Blood. The SCYTHE OF VITUR is yours, still warm. 40,000 "
        "attack and 40,000 strength xp.",
        "bgreen",
        "bold",
    )
    p.gain_xp("attack", 40000)
    p.gain_xp("strength", 40000)
    p.add("scythe of vitur")
    log_loot(p, "scythe of vitur", 1, target)
    p.quests[QUEST] = "complete"

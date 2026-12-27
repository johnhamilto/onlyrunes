"""Creature of Fenkenstrain: the doctor, his parts and his experiment."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import QUEST_TALK
from onlyrunes.core.term import banner, say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import complete_quest, quest_stage


def talk_fenkenstrain(p: Player) -> None:
    stage = quest_stage(p, "fenkenstrain")
    if stage == "not_started":
        banner("Quest Start: Creature of Fenkenstrain", color="purple", line_color="bmagenta")
        say(
            'Dr Fenkenstrain: "Science requires MATERIALS. Bring me five '
            "big bones, a needle and thread, and together we shall give "
            'death a stern talking-to."'
        )
        p.quests["fenkenstrain"] = "parts"
    elif stage == "parts":
        if p.count("big bones") >= 5 and p.has("needle") and p.has("thread"):
            p.take("big bones", 5)
            p.take("needle")
            p.take("thread")
            p.quests["fenkenstrain"] = "creature"
            say(
                "The doctor stitches, hums, and throws the great switch. "
                "LIGHTNING — and the thing on the slab sits up, looks at "
                'you both... and goes BERSERK! "Contain it! CONTAIN '
                'IT!"',
                "bmagenta",
                "bold",
            )
        else:
            say(
                'Dr Fenkenstrain: "Five big bones, a needle, thread! '
                "Graveyards are FULL of donors, none of them using their "
                'bones."'
            )
    elif stage == "creature":
        say("Dr Fenkenstrain (from behind a cabinet): \"CONTAIN IT! 'fight the experiment'!\"")
    elif stage == "loose":
        complete_quest(
            p,
            "fenkenstrain",
            'Dr Fenkenstrain mops his brow: "Science thanks you. Take '
            "this ring — I shan't be needing charm where I'm hiding.\" "
            "4,000 crafting and prayer xp awarded!",
            "gold",
            "bold",
            xp={"crafting": 4000, "prayer": 4000},
            items={"ring of charos": 1},
        )
    elif stage == "complete":
        say(
            'Dr Fenkenstrain: "The experiments outside? Harmless. '
            'Mostly. Splendid training, actually."'
        )


@on_kill.listen()
def _experiment_kill(p: Player, target: str) -> None:
    if target == "the experiment" and quest_stage(p, "fenkenstrain") == "creature":
        p.quests["fenkenstrain"] = "loose"
        say("The creature slumps, contained at last. The doctor will want a word.", "bgreen")


QUEST_TALK["fenkenstrain"] = talk_fenkenstrain

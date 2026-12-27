"""Rellekka."""

from __future__ import annotations

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import QUEST_TALK
from onlyrunes.core.term import banner, say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage

_FREM_NAMES = [
    "Skulgrimen",
    "Thorvald",
    "Sigli",
    "Manni",
    "Swensen",
    "Peer",
    "Thora",
    "Asleif",
    "Borrokar",
    "Freygerd",
]


def _frem_name(p: Player) -> str:
    return _FREM_NAMES[sum(ord(c) for c in p.name) % len(_FREM_NAMES)]


def talk_brundt(p: Player) -> None:
    stage = quest_stage(p, "fremennik_trials")
    if stage == "not_started":
        banner("Quest Start: The Fremennik Trials", color="purple", line_color="bmagenta")
        say(
            'Brundt the Chieftain: "An outerlander wants to sail OUR '
            "waters? Then become one of us. Three trials: the HUNT, the "
            "SONG, and the FEAST. First — a DRAUGEN, a drowned man's "
            'spite, haunts the crab coast. Slay it."'
        )
        p.quests["fremennik_trials"] = "hunt"
    elif stage == "hunt":
        say("Brundt: \"The Draugen still walks the coast east of here. 'fight the draugen'!\"")
    elif stage == "hunted":
        say(
            'Brundt: "The Draugen unmade! You hunt like one of us. Now '
            "the SONG — Olaf the Bard will build you a lyre, if you bring "
            'him maple logs and two balls of wool."',
            "byellow",
        )
        p.quests["fremennik_trials"] = "lyre"
    elif stage == "lyre":
        say('Brundt: "Speak to Olaf — maple logs and two balls of wool for your lyre."')
    elif stage == "song":
        if not p.has("lyre"):
            say('Brundt: "You\'d perform empty-handed? Where is your lyre?"')
            return
        say(
            "You strike the strings. The longhall falls quiet... then "
            "stamps and roars along until the rafters shake!",
            "bcyan",
            "bold",
        )
        say(
            'Brundt: "HA! The song is yours. Last comes the FEAST — '
            "bring three swordfish, cooked and steaming, for the long "
            'table."',
            "byellow",
        )
        p.quests["fremennik_trials"] = "feast"
    elif stage == "feast":
        if p.count("swordfish") < 3:
            say(
                'Brundt: "Three cooked swordfish for the table! Catherby '
                'and Musa Point run thick with them — bring a harpoon."'
            )
            return
        p.take("swordfish", 3)
        complete_banner("The Fremennik Trials")
        name = _frem_name(p)
        say(
            f"The feast is laid and the horns are drained. The longhall "
            f"rises as one and roars your Fremennik name: {name.upper()}! "
            "2,812 xp awarded across six skills — and the sail to "
            "WATERBIRTH ISLAND is yours.",
            "gold",
            "bold",
        )
        for _s in ("attack", "strength", "defence", "hitpoints", "fishing", "woodcutting"):
            p.gain_xp(_s, 2812)
        p.quests["fremennik_trials"] = "complete"
    elif stage == "complete":
        say(
            f'Brundt: "{_frem_name(p)}! The Kings still circle beneath '
            'Waterbirth, if your arm itches for glory."'
        )


def talk_olaf(p: Player) -> None:
    stage = quest_stage(p, "fremennik_trials")
    if stage == "lyre":
        if p.has("maple logs") and p.count("ball of wool") >= 2:
            p.take("maple logs", 1)
            p.take("ball of wool", 2)
            p.add("lyre")
            p.quests["fremennik_trials"] = "song"
            say(
                "Olaf carves the maple, twists the wool to strings, and "
                'hands you a LYRE. "Now play it for the chieftain — and '
                "don't you dare go flat.\"",
                "bgreen",
            )
        else:
            say(
                "Olaf: \"Maple logs and two balls of wool. Seers' maples "
                "stand south of here, and their spinning wheel isn't "
                'far."'
            )
    elif stage == "song":
        say('Olaf: "You have the lyre — go play the longhall, outerlander!"')
    else:
        say(
            "Olaf hums a saga of three Kings beneath Waterbirth: the "
            "crusher, the storm-caller, the spike-thrower — and the rings "
            "they hoard."
        )


@on_kill.listen()
def _draugen_kill(p: Player, target: str) -> None:
    if target == "the draugen" and quest_stage(p, "fremennik_trials") == "hunt":
        p.quests["fremennik_trials"] = "hunted"
        say("The Draugen unravels into cold sea-mist. Brundt will want to hear of this!", "bgreen")


QUEST_TALK["fremennik_trials"] = talk_brundt
QUEST_TALK["olaf"] = talk_olaf

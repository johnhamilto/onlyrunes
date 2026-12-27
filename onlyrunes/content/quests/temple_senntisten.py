"""Temple senntisten."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS, FIRE_LEVELS, ITEMS, QUEST_HINTS, QUEST_TALK, command
from onlyrunes.core.term import banner, say
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.skills.firemaking import cmd_light


def talk_ali_wise(p: Player) -> None:
    stage = quest_stage(p, "temple_senntisten")
    if stage == "not_started":
        short = (["prayer 50"] if p.base_lvl("prayer") < 50 else []) + (
            ["Desert Treasure"] if quest_stage(p, "desert_treasure") != "complete" else []
        )
        if not p.members:
            say("Ali the Wise: \"Members only. ('membership' unlocks it.)\"", "bmagenta")
        elif short:
            say(
                'Ali the Wise: "There is an old faith under this sand. You are not '
                "ready to hear about it. Come back with: " + ", ".join(short) + '."',
                "bmagenta",
            )
        else:
            banner("Quest Start: The Temple at Senntisten", color="purple", line_color="bmagenta")
            say(
                'Ali the Wise: "You opened the black pyramid. Something left it. A man '
                "calling himself Dr Nabanik has since bought every map of a buried "
                'temple near Varrock. Ask him what he is digging for."'
            )
            p.quests["temple_senntisten"] = "nabanik"
        return
    if stage == "complete":
        say('Ali the Wise: "You found out. Did it answer?"')
        return
    say('Ali the Wise: "Next: ' + QUEST_HINTS["temple_senntisten"][stage] + '."')


def talk_nabanik(p: Player) -> None:
    stage = quest_stage(p, "temple_senntisten")
    if stage == "not_started":
        say('Dr Nabanik: "The excavation is closed. Good day."')
    elif stage == "nabanik":
        say(
            'Dr Nabanik: "You know me already. You set four diamonds in my prison. I '
            "am AZZANADRA. My god is far away, and this temple can reach him, but its "
            "altar needs two relics. An icon, split between the six Barrows brothers. "
            'And the Frostenhorn, behind the ice of Ghorrock."'
        )
        p.quests["temple_senntisten"] = "relics"
        say("  (Next: " + QUEST_HINTS["temple_senntisten"]["relics"] + ".)", "grey")
    elif stage == "complete":
        say('Azzanadra: "He heard us. Use what he gave you."')
    else:
        say(
            'Azzanadra: "Still missing: '
            + (
                ", ".join(i for i in ("barrows icon", "frostenhorn") if not p.has(i))
                or "nothing. Go down and begin the ritual ('ritual')"
            )
            + '."'
        )


QUEST_TALK.update({"temple_senntisten": talk_ali_wise, "ts_nabanik": talk_nabanik})


@on_kill.listen(order=AFTER_SLAYER)
def _curses_kill(p: Player, target: str) -> None:
    if quest_stage(p, "temple_senntisten") not in ("relics", "thawed"):
        return
    if target == "ice demon" and not p.has("frostenhorn"):
        p.add("frostenhorn")
        say("The demon breaks apart. The FROSTENHORN lies in the pieces.", "bcyan", "bold")
    if (
        target in BROTHERS
        and not p.has("barrows icon")
        and len(set(p.barrows) | {target}) == len(BROTHERS)
    ):
        p.add("barrows icon")
        say(
            "With all six down, six splinters join in your hand: the BARROWS ICON.",
            "bmagenta",
            "bold",
        )


@cmd_light.around
def _curses_light(inner: Callable[..., Any], p: Player, arg: str) -> bool | None:
    logs = arg.strip().lower() or "logs"
    if (
        p.location != "ghorrock"
        or quest_stage(p, "temple_senntisten") != "relics"
        or "log_fm_xp" not in ITEMS.get(logs, {})
    ):
        return inner(p, arg)
    if FIRE_LEVELS.get(logs, 1) < 60:
        say(
            f"The ice drinks the heat of the {logs}. Only yew or magic logs burn hot enough.",
            "byellow",
        )
        return None
    if p.count(logs) < 5:
        say(f"You need a bigger fire: 5 {logs}. You have {p.count(logs)}.", "byellow")
        return None
    if not inner(p, logs):
        return None
    p.take(logs, 4)
    p.gain_xp("firemaking", 4 * ITEMS[logs]["log_fm_xp"])
    p.quests["temple_senntisten"] = "thawed"
    say(
        "The fire roars and the wall of ice comes down. Something behind it was "
        "waiting: an ICE DEMON. ('fight ice demon')",
        "bcyan",
        "bold",
    )
    return True


_SEALS = ("shadow", "blood", "ice", "smoke")


@command("ritual")
def cmd_ritual(p: Player, arg: str) -> bool | None:
    if p.location != "senntisten":
        say("There is no ritual to perform here.", "grey")
        return None
    if quest_stage(p, "temple_senntisten") == "complete":
        say(
            "The seals are open. ('pray curses' and 'pray normal' change your prayer book here)",
            "grey",
        )
        return None
    short = [i for i in ("barrows icon", "frostenhorn") if not p.has(i)]
    if short:
        say("The altar needs two relics. Still missing: " + ", ".join(short) + ".", "byellow")
        return None
    order = arg.lower().replace(",", " ").split()
    if not order:
        banner("The four seals", color="purple", line_color="bmagenta")
        say("  Touch the seals of blood, ice, shadow and smoke, each once.")
        say("  Blood follows directly after shadow.")
        say("  Ice is neither first nor last.")
        say("  Smoke is not first.")
        say("  'ritual blood ice shadow smoke' touches them in that order.", "grey")
        return None
    if tuple(order) != _SEALS:
        say("The seals go dark. That is not the order.", "byellow")
        return None
    for i in ("barrows icon", "frostenhorn"):
        p.take(i)
    p.quests["temple_senntisten"] = "complete"
    complete_banner("The Temple at Senntisten")
    say(
        "The altar opens onto somewhere without light, and something there looks back. "
        "You have learned the ANCIENT CURSES. 'pray curses' here, or at your own chapel "
        "altar, changes to them. 'pray normal' changes back.",
        "bmagenta",
        "bold",
    )
    p.gain_xp("prayer", 10000)
    return True

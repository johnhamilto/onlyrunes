"""Talk."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import NPC_NAMES, QUEST_TALK, ROOMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.quests.journal import quest_stage


@command("talk")
def cmd_talk(p: Player, arg: str = "") -> None:
    npc = ROOMS[p.location].get("npc")
    if not npc:
        say("There's no one here to talk to.")
        return
    npcs = npc if isinstance(npc, list) else [npc]
    want = (arg or "").strip().lower()
    if want:  # 'talk <name>' picks a specific person
        picks = [k for k in npcs if want in NPC_NAMES.get(k, k).lower()]
        if not picks:
            say(
                "No one by that name here. You can talk to: "
                + ", ".join(NPC_NAMES.get(k, k) for k in npcs)
                + "."
            )
            return
        target = picks[0]
    else:
        # talk to whoever still has an unfinished quest; else the last NPC
        target = next((k for k in npcs if quest_stage(p, k) != "complete"), npcs[-1])
        if len(npcs) > 1:
            say(
                "(Here: "
                + ", ".join(NPC_NAMES.get(k, k) for k in npcs)
                + " — 'talk <name>' to pick.)",
                "grey",
            )
    QUEST_TALK[target](p)

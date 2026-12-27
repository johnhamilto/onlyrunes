"""Searching."""

from __future__ import annotations

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import say
from onlyrunes.systems.quests.journal import quest_stage


@command("search")
def cmd_search(p: Player, _a: str) -> None:
    loc = p.location
    if (
        loc == "draynor_village"
        and quest_stage(p, "romeo_juliet") == "started"
        and not p.has("message")
    ):
        p.add("message")
        say(
            "You find Juliet here. She gives you a heartfelt message for Romeo. "
            "Take it back to Varrock Square!"
        )
        return
    if (
        loc == "varrock_sewers"
        and quest_stage(p, "restless_ghost") == "started"
        and not p.has("ghost's skull")
    ):
        p.add("ghost's skull")
        say("Among the filth you spot a grinning skull — the ghost's! You pocket it.")
        return
    if loc == "draynor_manor" and quest_stage(p, "ernest_chicken") == "started":
        for part in ["oil can", "pressure gauge", "rubber tube"]:
            if not p.has(part):
                p.add(part)
                say(f"You rummage through the manor and find a {part}.")
                return
    if quest_stage(p, "dragon_slayer") == "maps":
        if loc == "melzars_maze" and not p.has("melzar's map piece"):
            p.add("melzar's map piece")
            say(
                "Behind a crumbling wall you find Melzar's old strongbox — "
                "inside lies MELZAR'S MAP PIECE, one third of the route to "
                "Crandor!",
                "bgreen",
            )
            return
        if loc == "draynor_manor" and not p.has("lozar's map piece"):
            p.add("lozar's map piece")
            say(
                "In the manor's cellar a magic chest clicks open at your "
                "touch — LOZAR'S MAP PIECE is yours!",
                "bgreen",
            )
            return
    if loc == "black_knights_fortress" and quest_stage(p, "black_knights") == "infiltrate":
        if p.has("cabbage"):
            p.take("cabbage")
            p.quests["black_knights"] = "sabotaged"
            say(
                "You creep to a listening-hole. Below, a witch stirs a vast "
                "cauldron — the invincibility potion! You drop your CABBAGE "
                "down the chimney. The brew hisses, turns pink, and curdles. "
                "Sabotage complete — report to Sir Amik Varze!",
                "bgreen",
            )
        else:
            say(
                "You find the chimney over the witch's cauldron. Something "
                "vile dropped in would ruin the potion forever... a CABBAGE, "
                "say. (The general store sells them.)",
                "byellow",
            )
        return
    if loc == "draynor_jail" and quest_stage(p, "prince_ali") == "rescue":
        p.take("blonde wig")
        p.take("bronze key")
        p.quests["prince_ali"] = "freed"
        say(
            "You slip the bronze key into the lock while Lady Keli's back is "
            "turned. Prince Ali dons the wig and strolls out disguised — free! "
            "Return to Osman at the Al Kharid palace.",
            "bgreen",
        )
        return
    if loc == "baxtorian_falls" and quest_stage(p, "waterfall_quest") == "started":
        p.add("glarial's amulet")
        p.quests["waterfall_quest"] = "amulet"
        say(
            "Beneath a moss-grown tombstone you find GLARIAL'S AMULET. The "
            "roar of the falls seems to open like a door — the cave behind "
            "the water will admit you now ('cave').",
            "bgreen",
        )
        return
    if loc == "waterfall_cave" and quest_stage(p, "waterfall_quest") == "amulet":
        complete_banner("Waterfall Quest")
        say(
            "Past the sleeping guardians you set Glarial's amulet on the "
            "altar of Baxtorian. The chalice fills with light — and with "
            "understanding. 13,750 attack AND strength xp awarded!",
            "gold",
            "bold",
        )
        p.gain_xp("attack", 13750)
        p.gain_xp("strength", 13750)
        p.quests["waterfall_quest"] = "complete"
        return
    if loc == "camelot" and quest_stage(p, "merlins_crystal") in ("excalibur", "shatter"):
        if p.has("excalibur") or "excalibur" in p.equipment.values():
            complete_banner("Merlin's Crystal")
            say(
                "You climb the tower and strike the crystal with EXCALIBUR. "
                "It rings once, like a bell, and falls away in shards. "
                "Merlin steps out, brushing centuries off his robes: "
                '"Took your time." King Arthur is overjoyed!',
                "gold",
                "bold",
            )
            p.quests["merlins_crystal"] = "complete"
        else:
            say(
                "The crystal atop the tower shrugs off everything you try. "
                "Only EXCALIBUR will crack it.",
                "byellow",
            )
        return
    say("You find nothing of interest.")

"""Dragon Slayer: the Guildmaster, Oziach, three map pieces and the Lady Lumbridge."""

from __future__ import annotations

from onlyrunes.content.quests.misthalin import need_msg
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    ITEMS,
    QUEST_POINTS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    SHOPS,
    add_item,
)
from onlyrunes.core.term import banner, say, show_art
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import GUILD_QP, quest_points, quest_stage
from onlyrunes.systems.quests.searching import searches

# Earn 12 quest points, talk to the Guildmaster at the Champions' Guild, then
# Oziach west of Edgeville. Gather the three map pieces, buy and repair the
# Lady Lumbridge at Port Sarim, and slay Elvarg. Rewards: 18,650 strength and
# defence xp and the right to wear the rune platebody / green d'hide body.
QUEST_POINTS.update(
    {
        "cooks_assistant": 1,
        "sheep_shearer": 1,
        "dorics_quest": 1,
        "romeo_juliet": 5,
        "vampyre_slayer": 3,
        "restless_ghost": 1,
        "rune_mysteries": 1,
        "imp_catcher": 1,
        "witch_potion": 1,
        "ernest_chicken": 4,
        "dragon_slayer": 2,
    }
)
ALL_QUESTS["dragon_slayer"] = "Dragon Slayer"
MAP_PIECES = ["melzar's map piece", "wormbrain's map piece", "lozar's map piece"]
for _piece in MAP_PIECES:
    add_item(_piece, 1)
add_item(
    "anti-dragon shield",
    40,
    equip={
        "amagic": -8,
        "arange": -2,
        "dstab": 7,
        "dslash": 9,
        "dcrush": 8,
        "dmagic": 1,
        "drange": 9,
        "slot": "shield",
    },
)
# the classic rewards are locked behind the quest
ITEMS["rune platebody"]["equip"]["quest"] = "dragon_slayer"
ITEMS["green d'hide body"]["equip"]["quest"] = "dragon_slayer"
SHOPS["oziach"] = {"anti-dragon shield": 40, "rune platebody": 65000, "green d'hide body": 7800}
ROOMS.update(
    {
        "champions_guild": dict(
            name="Champions' Guild",
            desc="A proud hall south-west of Varrock where only proven "
            "adventurers may enter. The Guildmaster sizes you up from his "
            "chair by the fire.",
            exits={"east": "varrock_gate"},
            npc="dragon_slayer",
        ),
        "oziach_hut": dict(
            name="Oziach's Hut",
            desc="A shabby hut by the river west of Edgeville. Oziach, a "
            "wild-eyed armourer, mutters about dragons as he works.",
            exits={"east": "edgeville"},
            npc="oziach",
            shop="oziach",
        ),
        "melzars_maze": dict(
            name="Melzar's Maze",
            desc="A decaying stronghold north of Rimmington, sealed since Crandor "
            "fell. The shambling dead wander halls that still reek of ash.",
            exits={"out": "rimmington"},
            monsters=["zombie", "skeleton", "giant rat"],
        ),
    }
)
ROOMS["varrock_gate"]["exits"]["guild"] = "champions_guild"
ROOMS["edgeville"]["exits"]["hut"] = "oziach_hut"
ROOMS["rimmington"]["exits"]["maze"] = "melzars_maze"
ROOMS["port_sarim"]["exits"]["crandor"] = "crandor"
ROOMS["port_sarim"]["npc"] = "klarense"
REGIONS.update(
    {"champions_guild": "Varrock", "oziach_hut": "Edgeville", "melzars_maze": "Rimmington"}
)
# Crandor is unreachable until the Lady Lumbridge is seaworthy
ROOMS["crandor"]["qlock"] = (
    "dragon_slayer",
    ("sail", "complete"),
    "The reefs around Crandor have sunk every ship that dared approach. You "
    "need a seaworthy ship and a route through the reef. (Quest: Dragon Slayer)",
)


def talk_guildmaster(p: Player) -> None:
    stage = quest_stage(p, "dragon_slayer")
    if stage == "not_started":
        qp = quest_points(p)
        if qp < GUILD_QP:
            say(
                "Guildmaster: \"Champions only! Prove yourself on Gielinor's "
                f"quests and return with {GUILD_QP} quest points. You have "
                f'{qp}."',
                "byellow",
            )
            say("  (Check your progress with 'quests'.)", "grey")
            return
        banner("Quest Start: Dragon Slayer", color="purple", line_color="bmagenta")
        say(
            'Guildmaster: "So you seek the right to wear rune armour? Then '
            "hear this: ELVARG, the dragon of Crandor, burned that isle to "
            "cinders and has never been slain. Speak to OZIACH, the armourer "
            'in a hut west of Edgeville — only he can grant you the honour."'
        )
        p.quests["dragon_slayer"] = "started"
    elif stage == "complete":
        say('Guildmaster: "The slayer of Elvarg! Drinks are on the guild, champion."')
    else:
        say("Guildmaster: \"Oziach's hut is west of Edgeville ('hut'). Elvarg awaits.\"")


def talk_oziach(p: Player) -> None:
    stage = quest_stage(p, "dragon_slayer")
    if stage == "started":
        banner("Dragon Slayer", color="purple", line_color="bmagenta")
        say(
            "Oziach: \"Rune armour, is it? Slay ELVARG of Crandor and you've "
            "earned it. But no ship's route to Crandor survives whole — the "
            'map was torn in three:"'
        )
        say("  • MELZAR'S piece — search Melzar's Maze, north of Rimmington", "bcyan")
        say("  • WORMBRAIN'S piece — a goblin of Lumbridge Forest swallowed it", "bcyan")
        say("  • LOZAR'S piece — locked in a magic chest in Draynor Manor", "bcyan")
        say('Oziach: "Take this as well — no shield, no dragon-slaying."')
        p.add("anti-dragon shield")
        say("(He hands you an ANTI-DRAGON SHIELD — equip it before facing dragonfire!)", "bgreen")
        say('"With all three pieces, buy a ship from KLARENSE at Port Sarim."')
        p.quests["dragon_slayer"] = "maps"
    elif stage == "maps":
        missing = [i for i in MAP_PIECES if not p.has(i)]
        if missing:
            need_msg("Oziach", missing)
        else:
            say('Oziach: "The whole map! Now buy that ship off KLARENSE at Port Sarim and sail."')
    elif stage == "sail":
        say(
            'Oziach: "The Lady Lumbridge is ready — sail from Port Sarim '
            "('go crandor') and end Elvarg!\""
        )
    elif stage == "complete":
        say(
            'Oziach: "Dragon Slayer! My rune platebodies are yours to buy — '
            "and at last to wear. ('shop')\""
        )
    else:
        say(
            'Oziach: "I only deal with champions. See the Guildmaster at the '
            "Champions' Guild, south-west of Varrock.\""
        )


def talk_klarense(p: Player) -> None:
    stage = quest_stage(p, "dragon_slayer")
    if stage in ("sail", "complete"):
        say("Klarense: \"She's your ship now. Fair winds to Crandor! ('go crandor')\"")
        return
    if stage != "maps":
        say(
            'Klarense: "Fine ship, the Lady Lumbridge. Not for sale, mind... '
            'unless a dragon-slaying came into it."'
        )
        return
    missing = [i for i in MAP_PIECES if not p.has(i)]
    if missing:
        need_msg("Klarense", missing)
        return
    needs = []
    if not p.has("coins", 2000):
        needs.append("2,000 coins")
    if not p.has("steel bar", 2):
        needs.append("2 steel bars (to patch the hull)")
    if not p.has("hammer"):
        needs.append("a hammer")
    if needs:
        say(
            'Klarense: "The Lady Lumbridge is yours for 2,000 coins — but '
            "her hull needs work. Bring " + ", ".join(needs) + '."',
            "byellow",
        )
        return
    p.take("coins", 2000)
    p.take("steel bar", 2)
    for i in MAP_PIECES:
        p.take(i)
    banner("The Lady Lumbridge is seaworthy!", color="bcyan", line_color="bcyan")
    say(
        "You hammer steel plate over her hull and chart the reef from the "
        "three map pieces. Klarense signs her over. Crandor lies dead ahead — "
        "'go crandor'. Bring your anti-dragon shield!",
        "bgreen",
    )
    p.quests["dragon_slayer"] = "sail"


@searches("melzars_maze")
def _find_melzars_piece(p: Player) -> bool:
    if quest_stage(p, "dragon_slayer") != "maps" or p.has("melzar's map piece"):
        return False
    p.add("melzar's map piece")
    say(
        "Behind a crumbling wall you find Melzar's old strongbox — "
        "inside lies MELZAR'S MAP PIECE, one third of the route to "
        "Crandor!",
        "bgreen",
    )
    return True


@searches("draynor_manor")
def _find_lozars_piece(p: Player) -> bool:
    if quest_stage(p, "dragon_slayer") != "maps" or p.has("lozar's map piece"):
        return False
    p.add("lozar's map piece")
    say(
        "In the manor's cellar a magic chest clicks open at your "
        "touch — LOZAR'S MAP PIECE is yours!",
        "bgreen",
    )
    return True


@on_kill.listen()
def _dragon_slayer_kill(p: Player, target: str) -> None:
    if (
        target == "goblin"
        and quest_stage(p, "dragon_slayer") == "maps"
        and not p.has("wormbrain's map piece")
    ):
        p.add("wormbrain's map piece")
        say(
            "This goblin was Wormbrain — the wretch had swallowed a scrap of "
            "parchment. WORMBRAIN'S MAP PIECE is yours!",
            "bgreen",
        )
    if target == "elvarg" and quest_stage(p, "dragon_slayer") == "sail":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Dragon Slayer", color="byellow", line_color="gold")
        say(
            "Elvarg is slain and Crandor is avenged! Word of your deed spreads "
            "across Gielinor. 18,650 strength and defence xp awarded — and you "
            "have earned the right to wear the RUNE PLATEBODY and GREEN D'HIDE "
            "BODY. (Oziach sells both.)"
        )
        p.gain_xp("strength", 18650)
        p.gain_xp("defence", 18650)
        p.quests["dragon_slayer"] = "complete"


QUEST_TALK["dragon_slayer"] = talk_guildmaster
QUEST_TALK["oziach"] = talk_oziach
QUEST_TALK["klarense"] = talk_klarense

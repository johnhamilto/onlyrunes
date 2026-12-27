"""Black knights' fortress."""

from __future__ import annotations

from onlyrunes.content.base.items import METALS, TIER_VALUE
from onlyrunes.content.quests.misthalin import complete_banner, need_msg
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    SHOPS,
    add_item,
    add_mob,
)
from onlyrunes.core.term import banner, say
from onlyrunes.systems.quests.journal import GUILD_QP, quest_points, quest_stage
from onlyrunes.systems.quests.searching import searches


def talk_squire(p: Player) -> None:
    stage = quest_stage(p, "knights_sword")
    if stage == "not_started":
        banner("Quest Start: The Knight's Sword", color="purple", line_color="bmagenta")
        say(
            "Squire: \"I've lost Sir Vyvin's family sword — I'm ruined! Only "
            "an IMCANDO DWARF could reforge such a blade. THURGO, the last of "
            "them, lives at Mudskipper Point south of Port Sarim ('point'). "
            'One thing: Imcando dwarves are mad for REDBERRY PIE..."'
        )
        p.quests["knights_sword"] = "started"
    elif stage == "sword":
        has = p.has("knight's sword")
        if not has and p.equipment.get("weapon") == "knight's sword":
            p.equipment["weapon"] = None  # hand it over off your back
            has = True
        elif has:
            p.take("knight's sword")
        if has:
            complete_banner("The Knight's Sword")
            say(
                'The squire nearly faints with relief. "Sir Vyvin will never '
                'know!" Watching Thurgo work has taught you much: 12,725 '
                "smithing xp awarded!"
            )
            p.gain_xp("smithing", 12725)
            p.quests["knights_sword"] = "complete"
        else:
            say('Squire: "Where is the sword?! Thurgo was our only hope!"')
    elif stage == "complete":
        say('Squire: "Sir Vyvin suspects nothing. Thank you, friend."')
    else:
        say(
            'Squire: "Thurgo\'s at Mudskipper Point, south of Port Sarim. Take him a redberry pie!"'
        )


def talk_thurgo(p: Player) -> None:
    stage = quest_stage(p, "knights_sword")
    if stage == "started":
        if p.has("redberry pie"):
            p.take("redberry pie")
            say(
                "Thurgo devours the pie in two bites. \"Ahh! Fine, I'll forge "
                "your sword. Bring me 2 IRON BARS and 1 BLURITE ORE — there's "
                "a vein in the icy cavern ('cave'), if you can mine it (level "
                '10) and slip past the ice giants."',
                "bcyan",
            )
            p.quests["knights_sword"] = "forge"
        else:
            say(
                "Thurgo: \"Can't help you. ...Unless you happened to have a "
                'REDBERRY PIE? The general store in Lumbridge bakes them."'
            )
    elif stage == "forge":
        needs = []
        if not p.has("iron bar", 2):
            needs.append("2 iron bars")
        if not p.has("blurite ore"):
            needs.append("1 blurite ore")
        if needs:
            need_msg("Thurgo", needs)
        else:
            p.take("iron bar", 2)
            p.take("blurite ore")
            p.add("knight's sword")
            banner("Thurgo forges the blade!", color="bcyan", line_color="bcyan")
            say(
                "Sparks fly from the Imcando forge. Thurgo hands you a perfect "
                "KNIGHT'S SWORD — take it to the squire in Falador!",
                "bgreen",
            )
            p.quests["knights_sword"] = "sword"
    elif stage == "sword":
        say('Thurgo: "Get that sword to your squire before I eat it too."')
    elif stage == "complete":
        say('Thurgo: "Come by any time... especially with pie."')
    else:
        say('Thurgo: "Mmm. I do love a good redberry pie."')


def talk_osman(p: Player) -> None:
    stage = quest_stage(p, "prince_ali")
    if stage == "not_started":
        banner("Quest Start: Prince Ali Rescue", color="purple", line_color="bmagenta")
        say(
            "Osman: \"Prince Ali is held in DRAYNOR's jail by the bandit Lady "
            "Keli! We must smuggle him out in disguise. Bring me 3 BALLS OF "
            "WOOL for a wig, 2 CLAY for a key mould, and a BRONZE BAR to "
            'forge the key."'
        )
        p.quests["prince_ali"] = "started"
    elif stage == "started":
        needs = []
        if not p.has("ball of wool", 3):
            needs.append("3 balls of wool")
        if not p.has("clay", 2):
            needs.append("2 clay")
        if not p.has("bronze bar"):
            needs.append("a bronze bar")
        if needs:
            need_msg("Osman", needs)
        else:
            p.take("ball of wool", 3)
            p.take("clay", 2)
            p.take("bronze bar")
            p.add("blonde wig")
            p.add("bronze key")
            say(
                "Osman works quickly: a BLONDE WIG and a forged BRONZE KEY. "
                "\"Go to the jail in Draynor ('jail') and 'search' for a way "
                'to free the prince!"',
                "bgreen",
            )
            p.quests["prince_ali"] = "rescue"
    elif stage == "rescue":
        say("Osman: \"The prince still rots in Draynor's jail — go, 'search' for his cell!\"")
    elif stage == "freed":
        complete_banner("Prince Ali Rescue")
        say(
            "Prince Ali embraces his family. Osman presses 700 coins into "
            "your hand — and the Al Kharid gate is forever free to you."
        )
        p.add("coins", 700)
        p.quests["prince_ali"] = "complete"
    else:
        say('Osman: "Al Kharid remembers its friends. The gate is always open to you."')


@searches("draynor_jail")
def _free_the_prince(p: Player) -> bool:
    if quest_stage(p, "prince_ali") != "rescue":
        return False
    p.take("blonde wig")
    p.take("bronze key")
    p.quests["prince_ali"] = "freed"
    say(
        "You slip the bronze key into the lock while Lady Keli's back is "
        "turned. Prince Ali dons the wig and strolls out disguised — free! "
        "Return to Osman at the Al Kharid palace.",
        "bgreen",
    )
    return True


QUEST_TALK["knights_sword"] = talk_squire
QUEST_TALK["thurgo"] = talk_thurgo
QUEST_TALK["prince_ali"] = talk_osman
# journal objective hints (quest -> stage -> what to do next)
QUEST_HINTS.update(
    {
        "cooks_assistant": {
            "started": "bring the Cook an egg, a bucket of milk and a pot of flour"
        },
        "sheep_shearer": {
            "started": "bring Fred 6 balls of wool ('shear' sheep, then 'spin' at Lumbridge)"
        },
        "dorics_quest": {"started": "bring Doric 6 clay, 4 copper ore and 2 iron ore"},
        "romeo_juliet": {
            "started": "'search' Draynor Village for Juliet, take her message to Romeo"
        },
        "vampyre_slayer": {"started": "slay Count Draynor in Draynor Manor (keep Morgan's stake!)"},
        "restless_ghost": {
            "started": "'search' the Varrock sewers for the skull, return to Father Aereck"
        },
        "rune_mysteries": {"started": "study the air talisman, then return it to Sedridor"},
        "imp_catcher": {
            "started": "slay imps at the Wizard's Tower for red, yellow, black & white beads"
        },
        "witch_potion": {"started": "bring Aggie raw rat meat, a bucket of milk and an egg"},
        "ernest_chicken": {
            "started": "'search' Draynor Manor for the oil can, pressure gauge & rubber tube"
        },
        "knights_sword": {
            "started": "find Thurgo at Mudskipper Point ('point' from Port Sarim) "
            "— bring a redberry pie (Lumbridge general store)",
            "forge": "bring Thurgo 2 iron bars + 1 blurite ore (mine it in the icy cavern)",
            "sword": "return the knight's sword to the squire in Falador",
        },
        "prince_ali": {
            "started": "bring Osman 3 balls of wool, 2 clay and a bronze bar",
            "rescue": "'search' the Draynor jail ('jail' from Draynor Village)",
            "freed": "return to Osman at the Al Kharid palace",
        },
        "dragon_slayer": {
            "started": "speak to Oziach in his hut west of Edgeville ('hut')",
            "maps": "search Melzar's Maze, slay goblins in Lumbridge Forest, and "
            "search Draynor Manor for the three map pieces",
            "sail": "see Klarense at Port Sarim, then 'go crandor' — bring your "
            "anti-dragon shield!",
        },
    }
)
# The other 12-QP quest. Sir Amik Varze of the White Knights sends you to
# infiltrate the Black Knights' fortress on Ice Mountain disguised in a
# bronze med helm + iron chainbody (Wayne's Chainmail Shop, East Falador),
# and ruin their invincibility potion with a well-placed cabbage.

# chainbodies + med helms (real OSRS-ish per-type defences, bronze -> rune)
for _mname, _req, _t in METALS:
    _v = TIER_VALUE[_t]
    add_item(
        f"{_mname} chainbody",
        75 * _v,
        equip={
            "dstab": 7 + _t * 5,
            "dslash": 11 + _t * 7,
            "dcrush": 13 + _t * 8,
            "dmagic": 0,
            "drange": 7 + _t * 5,
            "slot": "body",
            "req": {"defence": _req},
        },
    )
    add_item(
        f"{_mname} med helm",
        18 * _v,
        equip={
            "dstab": 3 + _t * 2,
            "dslash": 4 + _t * 2,
            "dcrush": 3 + _t * 2,
            "dmagic": -1,
            "drange": 3 + _t * 2,
            "slot": "head",
            "req": {"defence": _req},
        },
    )
SHOPS["chainmail"] = {
    "bronze chainbody": 60,
    "iron chainbody": 210,
    "steel chainbody": 750,
    "bronze med helm": 24,
    "iron med helm": 84,
    "steel med helm": 300,
}
ROOMS["falador_east"]["shop"] = "chainmail"
ROOMS["falador_east"]["desc"] += " Wayne's Chainmail Shop stands by the gate."
add_item("cabbage", 1, heal=2)
SHOPS["general"]["cabbage"] = 1
add_mob(
    "black knight",
    {
        "abonus": 10,
        "atktype": ["slash"],
        "att": 25,
        "cb": 33,
        "dstab": 15,
        "dslash": 17,
        "dcrush": 10,
        "dmagic": 5,
        "drange": 15,
        "def": 25,
        "hp": 42,
        "maxhit": 5,
        "str": 25,
        "weak": "crush",
    },
    [
        ("bones", 1, 1, 1.0),
        ("coins", 5, 60, 0.8),
        ("black dagger", 1, 1, 0.04),
        ("black kiteshield", 1, 1, 0.02),
    ],
    rank="medium",
)
ROOMS.update(
    {
        "black_knights_fortress": dict(
            name="Black Knights' Fortress",
            desc="A grim fortress atop Ice Mountain. Black Knights drill in the "
            "yard, and somewhere below, a cauldron bubbles.",
            exits={"out": "monastery"},
            monsters=["black knight"],
            gear_lock=(
                ["bronze med helm", "iron chainbody"],
                'The gate guard bars your way: "No entry to outsiders!" '
                "You'll need to look like one of them to get inside.",
            ),
        )
    }
)
ROOMS["monastery"]["exits"]["fortress"] = "black_knights_fortress"
ROOMS["monastery"]["desc"] += (
    " To the north, the Black Knights' Fortress glowers atop Ice Mountain ('fortress')."
)
REGIONS["black_knights_fortress"] = "Edgeville"
ALL_QUESTS["black_knights"] = "Black Knights' Fortress"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["black_knights"] = 3


def talk_amik(p: Player) -> None:
    stage = quest_stage(p, "black_knights")
    if stage == "not_started":
        qp = quest_points(p)
        if qp < GUILD_QP:
            say(
                'Sir Amik Varze: "This mission needs a proven adventurer — '
                f"return when you hold {GUILD_QP} quest points. You have "
                f'{qp}."',
                "byellow",
            )
            return
        banner("Quest Start: Black Knights' Fortress", color="purple", line_color="bmagenta")
        say(
            'Sir Amik Varze: "The Black Knights are brewing an INVINCIBILITY '
            "POTION in their fortress on Ice Mountain, near the Edgeville "
            "monastery. Infiltrate it disguised as one of them — a BRONZE MED "
            "HELM and an IRON CHAINBODY should fool the guards (Wayne sells "
            "chainmail in East Falador). Then 'search' for their cauldron and "
            'ruin the brew. They say a CABBAGE would do horrid things to it."'
        )
        p.quests["black_knights"] = "infiltrate"
    elif stage == "infiltrate":
        say(
            'Sir Amik Varze: "The potion still brews! Wear the bronze med '
            "helm and iron chainbody, slip into the fortress ('fortress' from "
            "the monastery), and 'search' — with a cabbage to hand.\""
        )
    elif stage == "sabotaged":
        complete_banner("Black Knights' Fortress")
        say(
            'Sir Amik Varze: "The potion, ruined by a vegetable! Magnificent '
            'work." He counts out 2,500 coins.'
        )
        p.add("coins", 2500)
        p.quests["black_knights"] = "complete"
    else:
        say('Sir Amik Varze: "Falador sleeps easier thanks to you."')


@searches("black_knights_fortress")
def _spoil_the_potion(p: Player) -> bool:
    if quest_stage(p, "black_knights") != "infiltrate":
        return False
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
    return True


QUEST_TALK["black_knights"] = talk_amik
ROOMS["white_knights_castle"]["npc"] = ["knights_sword", "black_knights"]
ROOMS["white_knights_castle"]["desc"] += (
    " Sir Amik Varze, captain of the White Knights, studies a map."
)
QUEST_HINTS["black_knights"] = {
    "infiltrate": "wear a bronze med helm + iron chainbody (Wayne's, East "
    "Falador), take a cabbage, and 'search' the fortress "
    "('fortress' from the monastery)",
    "sabotaged": "report back to Sir Amik Varze at the White Knights' Castle",
}
# where every quest begins ('quests' shows this for unstarted ones)
QUEST_STARTS.update(
    {
        "cooks_assistant": "the Cook, Lumbridge Castle",
        "sheep_shearer": "Farmer Fred, Lumbridge Farm",
        "dorics_quest": "Doric, Falador",
        "romeo_juliet": "Romeo, Varrock Square",
        "vampyre_slayer": "Morgan, Draynor Village",
        "restless_ghost": "Father Aereck, Lumbridge Church",
        "rune_mysteries": "Sedridor, Wizard's Tower",
        "imp_catcher": "Wizard Mizgog, Wizard's Tower",
        "witch_potion": "Aggie, Draynor Village",
        "ernest_chicken": "Professor Oddenstein, Draynor Manor",
        "knights_sword": "the squire, White Knights' Castle",
        "prince_ali": "Osman, Al Kharid Palace",
        "black_knights": "Sir Amik Varze, White Knights' Castle (12 qp)",
        "priest_in_peril": "King Roald, Varrock Palace",
        "dragon_slayer": "the Guildmaster, Champions' Guild (12 qp)",
    }
)

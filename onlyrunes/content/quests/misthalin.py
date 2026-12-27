"""Quests."""

from __future__ import annotations

from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, NPC_NAMES, QUEST_SPAWNS, QUEST_TALK
from onlyrunes.core.term import banner, say, show_art
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.searching import searches
from onlyrunes.systems.skills.slayer import talk_slayer_master

# npc key -> the name players see (and can 'talk <name>' to)
NPC_NAMES.update(
    {
        "cooks_assistant": "the Cook",
        "sheep_shearer": "Farmer Fred",
        "dorics_quest": "Doric",
        "romeo_juliet": "Romeo",
        "vampyre_slayer": "Morgan",
        "restless_ghost": "Father Aereck",
        "rune_mysteries": "Sedridor",
        "imp_catcher": "Wizard Mizgog",
        "witch_potion": "Aggie",
        "ernest_chicken": "Professor Oddenstein",
        "slayer_master": "Vannaka",
        "dragon_slayer": "the Guildmaster",
        "oziach": "Oziach",
        "klarense": "Klarense",
        "knights_sword": "the squire",
        "thurgo": "Thurgo",
        "prince_ali": "Osman",
        "black_knights": "Sir Amik Varze",
    }
)


def talk_cook(p: Player) -> None:
    stage = quest_stage(p, "cooks_assistant")
    if stage == "not_started":
        banner("Quest Start: Cook's Assistant", color="purple", line_color="bmagenta")
        say(
            "\"It's the Duke's birthday and I've ruined the cake! Fetch me an "
            "EGG, a BUCKET OF MILK and a POT OF FLOUR. The farm is past "
            'the general store — north, then east!"'
        )
        say("He hands you an empty bucket and pot.")
        p.add("bucket")
        p.add("pot")
        p.quests["cooks_assistant"] = "started"
    elif stage == "started":
        need = ["egg", "bucket of milk", "pot of flour"]
        missing = [i for i in need if not p.has(i)]
        if missing:
            say('"Still missing: ' + ", ".join(missing) + '!"')
        else:
            for i in need:
                p.take(i)
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Cook's Assistant", color="byellow", line_color="gold")
            say('"The cake is saved!" 300 cooking xp and 200 coins.')
            p.add("coins", 200)
            p.gain_xp("cooking", 300)
            p.quests["cooks_assistant"] = "complete"
    else:
        say('"Thanks again for saving the cake!"')


def talk_farmer(p: Player) -> None:
    stage = quest_stage(p, "sheep_shearer")
    if stage == "not_started":
        banner("Quest Start: Sheep Shearer", color="purple", line_color="bmagenta")
        say(
            'Farmer Fred: "Shear my sheep and spin the wool — bring me 6 balls '
            "of wool and I'll reward you.\" ('shear' sheep, then 'spin' wool at "
            "Lumbridge Castle.)"
        )
        p.quests["sheep_shearer"] = "started"
    elif stage == "started":
        if p.count("ball of wool") >= 6:
            p.take("ball of wool", 6)
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Sheep Shearer", color="byellow", line_color="gold")
            say("Farmer Fred pays you 60 coins and 150 crafting xp.")
            p.add("coins", 60)
            p.gain_xp("crafting", 150)
            p.quests["sheep_shearer"] = "complete"
        else:
            say(f'"You\'ve got {p.count("ball of wool")}/6 balls of wool."')
    else:
        say('Farmer Fred: "Fine work, shepherd."')


def talk_doric(p: Player) -> None:
    stage = quest_stage(p, "dorics_quest")
    if stage == "not_started":
        banner("Quest Start: Doric's Quest", color="purple", line_color="bmagenta")
        say(
            'Doric: "Use my anvils? First fetch me 6 CLAY, 4 COPPER ORE and 2 '
            'IRON ORE for my work."'
        )
        p.quests["dorics_quest"] = "started"
    elif stage == "started":
        need = {"clay": 6, "copper ore": 4, "iron ore": 2}
        missing = [f"{q}x {i}" for i, q in need.items() if not p.has(i, q)]
        if missing:
            say('"Still need: ' + ", ".join(missing) + '"')
        else:
            for i, q in need.items():
                p.take(i, q)
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Doric's Quest", color="byellow", line_color="gold")
            say("Doric gives you 180 mining xp and 200 coins.")
            p.gain_xp("mining", 180)
            p.add("coins", 200)
            p.quests["dorics_quest"] = "complete"
    else:
        say('Doric: "Use the anvils any time!"')


def talk_romeo(p: Player) -> None:
    stage = quest_stage(p, "romeo_juliet")
    if stage == "not_started":
        banner("Quest Start: Romeo & Juliet", color="purple", line_color="bmagenta")
        say(
            "Romeo: \"Find my Juliet and bring me a MESSAGE of her love! She's "
            'in the house west of here." (He gives you a token to find her.)'
        )
        p.add("message")
        p.quests["romeo_juliet"] = "started"
    elif stage == "started":
        if p.has("message"):
            p.take("message")
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Romeo & Juliet", color="byellow", line_color="gold")
            say("Romeo weeps with joy. 5 quest points... and 150 coins.")
            p.add("coins", 150)
            p.quests["romeo_juliet"] = "complete"
        else:
            say('Romeo: "Where is her message?!"')
    else:
        say('Romeo: "My thanks, friend!"')


def talk_morgan(p: Player) -> None:
    stage = quest_stage(p, "vampyre_slayer")
    if stage == "not_started":
        banner("Quest Start: Vampyre Slayer", color="purple", line_color="bmagenta")
        say(
            'Morgan: "Count Draynor, a vampyre, terrorises us! Take this STAKE '
            'and a HAMMER, and slay him in the manor to the north!"'
        )
        p.add("stake")
        p.quests["vampyre_slayer"] = "started"  # the count now stalks the manor
    elif stage == "complete":
        say('Morgan: "You saved us all!"')
    else:
        say('Morgan: "The Count still lives! Slay him in the manor!"')


@on_kill.listen()
def _draynor_kill(p: Player, target: str) -> None:
    if target == "count draynor" and quest_stage(p, "vampyre_slayer") == "started":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Vampyre Slayer", color="byellow", line_color="gold")
        say(
            "With the stake through its heart, Count Draynor crumbles to dust! "
            "4825 attack xp awarded."
        )
        p.gain_xp("attack", 4825)
        p.quests["vampyre_slayer"] = "complete"


def need_msg(npc: str, missing: list[str]) -> None:
    say(f'{npc}: "You still need: ' + ", ".join(missing) + '."')


def complete_banner(title: str) -> None:
    show_art(ART_QUEST, "gold", center=True)
    banner(f"QUEST COMPLETE: {title}", color="byellow", line_color="gold")


def talk_aereck(p: Player) -> None:
    stage = quest_stage(p, "restless_ghost")
    if stage == "not_started":
        banner("Quest Start: The Restless Ghost", color="purple", line_color="bmagenta")
        say(
            'Father Aereck: "A ghost haunts my graveyard! He lost his SKULL — '
            "it's down in the Varrock sewers. 'search' there, fetch it, and lay "
            'him to rest."'
        )
        p.quests["restless_ghost"] = "started"
    elif stage == "started":
        if p.has("ghost's skull"):
            p.take("ghost's skull")
            complete_banner("The Restless Ghost")
            say("You return the skull and the ghost fades away in peace. 1125 prayer xp awarded!")
            p.gain_xp("prayer", 1125)
            p.quests["restless_ghost"] = "complete"
        else:
            say(
                "Father Aereck: \"The skull is in the Varrock sewers — 'search' "
                'the muck down there."'
            )
    else:
        say('Father Aereck: "Bless you for freeing that poor soul."')


def talk_sedridor(p: Player) -> None:
    stage = quest_stage(p, "rune_mysteries")
    if stage == "not_started":
        banner("Quest Start: Rune Mysteries", color="purple", line_color="bmagenta")
        say(
            'Sedridor: "Take this AIR TALISMAN, study it, and bring it back — '
            "and I'll teach you the secret of runecrafting.\""
        )
        p.add("air talisman")
        p.quests["rune_mysteries"] = "started"
    elif stage == "started":
        if p.has("air talisman"):
            p.take("air talisman")
            complete_banner("Rune Mysteries")
            say(
                "Sedridor teaches you the basics of runecrafting! "
                "100 runecrafting and 100 magic xp awarded."
            )
            p.gain_xp("runecrafting", 100)
            p.gain_xp("magic", 100)
            p.quests["rune_mysteries"] = "complete"
        else:
            say('Sedridor: "Hmm, where did that talisman go? Come back with it."')
    else:
        say('Sedridor: "The runes reveal themselves to you now."')


def talk_mizgog(p: Player) -> None:
    stage = quest_stage(p, "imp_catcher")
    beads = ["red bead", "yellow bead", "black bead", "white bead"]
    if stage == "not_started":
        banner("Quest Start: Imp Catcher", color="purple", line_color="bmagenta")
        say(
            'Wizard Mizgog: "Those imps stole my magic beads! Bring me a RED, '
            'YELLOW, BLACK and WHITE bead — slay the imps here to get them."'
        )
        p.quests["imp_catcher"] = "started"
    elif stage == "started":
        missing = [b for b in beads if not p.has(b)]
        if missing:
            need_msg("Mizgog", missing)
        else:
            for b in beads:
                p.take(b)
            complete_banner("Imp Catcher")
            say("Mizgog cheers and rewards you with 875 magic xp!")
            p.gain_xp("magic", 875)
            p.quests["imp_catcher"] = "complete"
    else:
        say('Mizgog: "My beads are safe, thank you!"')


def talk_aggie(p: Player) -> None:
    stage = quest_stage(p, "witch_potion")
    need = ["raw rat meat", "bucket of milk", "egg"]
    if stage == "not_started":
        banner("Quest Start: Witch's Potion", color="purple", line_color="bmagenta")
        say(
            "Aggie: \"Brew my potion and I'll boost your magic. Bring me RAW RAT "
            'MEAT, a BUCKET OF MILK and an EGG."'
        )
        p.quests["witch_potion"] = "started"
    elif stage == "started":
        missing = [i for i in need if not p.has(i)]
        if missing:
            need_msg("Aggie", missing)
        else:
            for i in need:
                p.take(i)
            complete_banner("Witch's Potion")
            say("Aggie brews a bubbling potion. 325 magic xp awarded!")
            p.gain_xp("magic", 325)
            p.quests["witch_potion"] = "complete"
    else:
        say('Aggie: "That potion did you good, didn\'t it?"')


def talk_oddenstein(p: Player) -> None:
    stage = quest_stage(p, "ernest_chicken")
    parts = ["oil can", "pressure gauge", "rubber tube"]
    if stage == "not_started":
        banner("Quest Start: Ernest the Chicken", color="purple", line_color="bmagenta")
        say(
            'Professor Oddenstein: "My machine turned Ernest into a chicken! '
            "To fix it, 'search' the manor for an OIL CAN, a PRESSURE GAUGE and "
            'a RUBBER TUBE."'
        )
        p.quests["ernest_chicken"] = "started"
    elif stage == "started":
        missing = [i for i in parts if not p.has(i)]
        if missing:
            need_msg("Oddenstein", missing)
        else:
            for i in parts:
                p.take(i)
            complete_banner("Ernest the Chicken")
            say("The machine whirs and Ernest is restored! 300 coins awarded.")
            p.add("coins", 300)
            p.quests["ernest_chicken"] = "complete"
    else:
        say('Oddenstein: "Ernest is most grateful to you!"')


@searches("draynor_village")
def _find_juliet(p: Player) -> bool:
    if quest_stage(p, "romeo_juliet") != "started" or p.has("message"):
        return False
    p.add("message")
    say(
        "You find Juliet here. She gives you a heartfelt message for Romeo. "
        "Take it back to Varrock Square!"
    )
    return True


@searches("varrock_sewers")
def _find_skull(p: Player) -> bool:
    if quest_stage(p, "restless_ghost") != "started" or p.has("ghost's skull"):
        return False
    p.add("ghost's skull")
    say("Among the filth you spot a grinning skull — the ghost's! You pocket it.")
    return True


@searches("draynor_manor")
def _find_machine_part(p: Player) -> bool:
    if quest_stage(p, "ernest_chicken") != "started":
        return False
    for part in ["oil can", "pressure gauge", "rubber tube"]:
        if not p.has(part):
            p.add(part)
            say(f"You rummage through the manor and find a {part}.")
            return True
    return False


QUEST_TALK.update(
    {
        "cooks_assistant": talk_cook,
        "sheep_shearer": talk_farmer,
        "dorics_quest": talk_doric,
        "romeo_juliet": talk_romeo,
        "vampyre_slayer": talk_morgan,
        "restless_ghost": talk_aereck,
        "rune_mysteries": talk_sedridor,
        "imp_catcher": talk_mizgog,
        "witch_potion": talk_aggie,
        "ernest_chicken": talk_oddenstein,
        "slayer_master": talk_slayer_master,
    }
)
# Quest-story monsters exist FOR YOU, derived from your quest state — the
# shared world map is never mutated per player. This keeps saves honest (no
# respawn-on-load bookkeeping) and the engine ready for many players in one
# world. Entries: (room, monster, alive(p)). Content blocks append to it.
QUEST_SPAWNS.extend(
    [
        ("draynor_manor", "count draynor", lambda p: quest_stage(p, "vampyre_slayer") == "started"),
        (
            "paterdomus",
            "temple guardian",
            lambda p: quest_stage(p, "priest_in_peril") == "guardian",
        ),
        ("rock_crab_coast", "the draugen", lambda p: quest_stage(p, "fremennik_trials") == "hunt"),
        (
            "fenkenstrain_castle",
            "the experiment",
            lambda p: quest_stage(p, "fenkenstrain") == "creature",
        ),
    ]
)
ALL_QUESTS.update(
    {
        "cooks_assistant": "Cook's Assistant",
        "sheep_shearer": "Sheep Shearer",
        "dorics_quest": "Doric's Quest",
        "romeo_juliet": "Romeo & Juliet",
        "vampyre_slayer": "Vampyre Slayer",
        "restless_ghost": "The Restless Ghost",
        "rune_mysteries": "Rune Mysteries",
        "imp_catcher": "Imp Catcher",
        "witch_potion": "Witch's Potion",
        "ernest_chicken": "Ernest the Chicken",
    }
)

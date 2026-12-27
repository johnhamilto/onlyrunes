"""Animal magnetism: ava's ammo-saving backpacks."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    EFFECT_NOTES,
    ITEMS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    QUEST_TALK,
    ROOMS,
    add_item,
    command,
    npcs_in,
)
from onlyrunes.core.term import banner, paint, say, show_art
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.records.guide import recipe_source
from onlyrunes.systems.skills.gathering import cmd_chop
from onlyrunes.systems.skills.slayer import talk_turael

# Requirements, stats and upgrade costs follow Old School RuneScape. A few of
# the original quest's errands are shortened.

# device: (ranged level, share of ammo saved)
add_item(
    "ava's attractor",
    999,
    members=True,
    no_ge=True,
    equip={
        "slot": "cape",
        "arange": 2,
        "ammo_save": 0.60,
        "req": {"ranged": 30},
        "quest": "animal_magnetism",
    },
)
add_item(
    "ava's accumulator",
    999,
    members=True,
    no_ge=True,
    equip={
        "slot": "cape",
        "arange": 4,
        "dslash": 1,
        "dmagic": 4,
        "ammo_save": 0.72,
        "req": {"ranged": 50},
        "quest": "animal_magnetism",
    },
)
add_item(
    "ava's assembler",
    4999,
    members=True,
    no_ge=True,
    equip={
        "slot": "cape",
        "arange": 8,
        "rstr": 2,
        "dstab": 1,
        "dslash": 1,
        "dcrush": 1,
        "dmagic": 8,
        "drange": 2,
        "ammo_save": 0.80,
        "req": {"ranged": 70},
        "quest": "animal_magnetism",
    },
)
for _i in ("ava's attractor", "ava's accumulator", "ava's assembler"):
    EFFECT_NOTES[_i] = (
        f"keeps {ITEMS[_i]['equip']['ammo_save']:.0%} of the arrows and bolts you fire"
    )
for _i, _note in {
    "undead chicken": "it glares. Ava wants two",
    "bar magnet": "five iron bars, all pointing the same way",
    "blessed axe": "cuts wood that will not stay dead",
    "undead twigs": "they wriggle",
    "research notes": "a grid of nine buttons, A to I. 'translate' reads it",
}.items():
    add_item(_i, 1, no_ge=True)
    EFFECT_NOTES[_i] = _note
ALL_QUESTS["animal_magnetism"] = "Animal Magnetism"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["animal_magnetism"] = 1
QUEST_STARTS["animal_magnetism"] = "Ava, Draynor Manor"
NPC_NAMES.update({"animal_magnetism": "Ava", "am_malcolm": "Malcolm", "am_witch": "the Witch"})
QUEST_HINTS["animal_magnetism"] = {
    "chickens": "Ava needs 2 undead chickens. Malcolm keeps them near Port "
    "Phasmatys, and wants 4 bones",
    "magnet": "bring the Witch in Draynor Manor 5 iron bars and a hammer",
    "axe": "Turael in Taverley can bless a mithril axe. Bring a holy symbol",
    "twigs": "chop the undead tree at Draynor Manor ('chop undead tree') and take the twigs to Ava",
    "notes": "work out Ava's notes ('translate' reads them)",
    "pattern": "bring Ava 1 leather for the harness",
}
ROOMS["draynor_manor"]["npc"] = npcs_in("draynor_manor") + ["animal_magnetism", "am_witch"]
ROOMS["port_phasmatys"]["npc"] = npcs_in("port_phasmatys") + ["am_malcolm"]
_AM_SKILLS = {"slayer": 18, "crafting": 19, "ranged": 30, "woodcutting": 35}
_AM_QUESTS = ("restless_ghost", "ernest_chicken", "priest_in_peril")


def _am_stage(p: Player, stage: str | None = None) -> str:
    if stage:
        p.quests["animal_magnetism"] = stage
        say("  (Next: " + QUEST_HINTS["animal_magnetism"][stage] + ".)", "grey")
    return quest_stage(p, "animal_magnetism")


def _offer_magnetism(p: Player) -> None:
    if not p.members:
        say("Ava: \"Members only, I'm afraid. ('membership' unlocks it.)\"", "bmagenta")
        return
    short = [f"{s} {n}" for s, n in _AM_SKILLS.items() if p.base_lvl(s) < n] + [
        ALL_QUESTS[q] for q in _AM_QUESTS if quest_stage(p, q) != "complete"
    ]
    if short:
        say(
            'Ava: "I have an idea for something wonderful, but not for a '
            "beginner. Come back with: " + ", ".join(short) + '."',
            "bmagenta",
        )
        return
    banner("Quest Start: Animal Magnetism", color="purple", line_color="bmagenta")
    say(
        'Ava: "Picture a backpack that catches your arrows after you '
        "fire them. I need something undead to power it. Chickens are "
        'small. Bring me two."'
    )
    _am_stage(p, "chickens")


def _finish_magnetism(p: Player) -> None:
    p.take("leather")
    if p.has("blessed axe"):
        p.take("blessed axe")
    p.quests["animal_magnetism"] = "complete"
    gift = "ava's accumulator" if p.base_lvl("ranged") >= 50 else "ava's attractor"
    p.add(gift)
    show_art(ART_QUEST, "gold", center=True)
    banner("QUEST COMPLETE: Animal Magnetism", color="byellow", line_color="gold")
    say(
        f"Ava straps the clucking device to your back. You receive {gift}: "
        f"{EFFECT_NOTES[gift]}. 'equip {gift}' wears it.",
        "bgreen",
    )
    for skill, xp in (
        ("crafting", 1000),
        ("fletching", 1000),
        ("slayer", 1000),
        ("woodcutting", 2500),
    ):
        p.gain_xp(skill, xp)


def talk_ava(p: Player) -> bool | None:
    stage = _am_stage(p)
    if stage == "complete":
        return cmd_ava(p, "")
    if stage == "not_started":
        _offer_magnetism(p)
    elif stage == "chickens" and p.has("undead chicken", 2):
        p.take("undead chicken", 2)
        say('Ava: "Perfectly horrid! Now a magnet. The Witch next door knows how to make one."')
        _am_stage(p, "magnet")
    elif stage == "magnet" and p.has("bar magnet"):
        p.take("bar magnet")
        say(
            'Ava: "Strong. Next I want wood from the undead tree outside, but '
            'no normal axe will hold its edge. Turael could bless one."'
        )
        _am_stage(p, "axe")
    elif stage == "twigs" and p.has("undead twigs"):
        p.take("undead twigs")
        p.add("research notes")
        say(
            'Ava: "Still moving, good. These notes say which buttons to press '
            "on the device. I can't make sense of them. Can you?\""
        )
        _am_stage(p, "notes")
    elif stage == "pattern" and p.has("leather"):
        _finish_magnetism(p)
    else:
        say('Ava: "Not yet: ' + QUEST_HINTS["animal_magnetism"][stage] + '."')
    return None


def talk_malcolm(p: Player) -> None:
    if _am_stage(p) != "chickens" or p.has("undead chicken", 2):
        say('Malcolm: "Mind the chickens. They\'re dead, but they still peck."')
    elif not p.has("bones", 4):
        say(
            f'Malcolm: "Two chickens? Four bones, for the Ectofuntus." ({p.count("bones")}/4 bones)'
        )
    else:
        p.take("bones", 4)
        p.add("undead chicken", 2)
        say("Malcolm stuffs two undead chickens into your pack. They object. (-4 bones)", "bgreen")


def talk_am_witch(p: Player) -> None:
    if _am_stage(p) != "magnet" or p.has("bar magnet"):
        say('The Witch: "Experiments, dear. Don\'t touch anything."')
    elif not p.has("iron bar", 5) or not p.find_tool("hammer"):
        say(
            'The Witch: "For a magnet I need five iron bars and a hammer." '
            f"({p.count('iron bar')}/5 iron bars)"
        )
    else:
        p.take("iron bar", 5)
        p.add("bar magnet")
        say(
            "The Witch lines the bars up with north and you hammer until they "
            "pull at your buckles. You have a bar magnet.",
            "bgreen",
        )


@talk_turael.around
def _bless_axe(inner: Callable[..., Any], p: Player) -> Any:
    if _am_stage(p) != "axe":
        return inner(p)
    if not p.has("mithril axe") or not (
        p.has("holy symbol") or p.equipment.get("amulet") == "holy symbol"
    ):
        say(
            "Turael: \"Ava's tree? Bring me a mithril axe, and a holy symbol "
            'to bless it with. Meanwhile..."'
        )
        return inner(p)
    p.take("mithril axe")
    p.add("blessed axe")
    say(
        "Turael murmurs over the axe until it glows. The holy symbol is yours "
        "to keep. (-1 mithril axe, +1 blessed axe)",
        "bgreen",
    )
    _am_stage(p, "twigs")


QUEST_TALK.update(
    {"animal_magnetism": talk_ava, "am_malcolm": talk_malcolm, "am_witch": talk_am_witch}
)


@cmd_chop.around
def _curses_chop(inner: Callable[..., Any], p: Player, arg: str) -> bool | None:
    if p.location != "draynor_manor" or "undead" not in (arg.lower() or "undead"):
        return inner(p, arg)
    if _am_stage(p) != "twigs" or p.has("undead twigs"):
        say("The undead tree creaks. You have no reason to cut it.", "grey")
        return None
    if not p.has("blessed axe"):
        say("Your axe bounces off. Only a blessed axe will bite.", "byellow")
        return None
    p.add("undead twigs")
    say("The blessed axe bites. You gather some undead twigs.", "bgreen")
    p.gain_xp("woodcutting", 25)
    return True


# --- Ava's notes: three of nine buttons ----------------------------------------
_AM_ANSWER = frozenset("BFG")


@command("translate")
def cmd_translate(p: Player, arg: str) -> bool | None:
    if _am_stage(p) != "notes" or not p.has("research notes"):
        say("You have nothing to translate.", "grey")
        return None
    guess = [c for c in arg.upper() if c.isalpha()]
    if not guess:
        banner("Ava's research notes", color="purple", line_color="bmagenta")
        for row in ("A B C", "D E F", "G H I"):
            print("      " + paint(row, "byellow"))
        say("  Press exactly three buttons.")
        say("  One in every row, and one in every column.")
        say("  Exactly one of the three is a corner, and it is in the bottom row.")
        say("  D stays up.")
        say("  'translate ABC' presses A, B and C.", "grey")
        return None
    if frozenset(guess) != _AM_ANSWER or len(guess) != 3:
        say("The device clucks and spits the buttons back out. That isn't it.", "byellow")
        return None
    p.take("research notes")
    say(
        'The buttons stay down and the device hums. Ava claps. "Now it only needs a harness."',
        "bgreen",
    )
    _am_stage(p, "pattern")
    return True


# --- the devices, once the quest is done -----------------------------------------
# device: (ranged level, arrows, how many, older device, coins instead of it)
AVA_DEVICES = {
    "attractor": (30, None, 0, None, 999),
    "accumulator": (50, "steel arrow", 75, "ava's attractor", 999),
    "assembler": (70, "mithril arrow", 75, "ava's accumulator", 4999),
}


def ava_short(p: Player, which: str) -> list[str]:
    """What is still missing for a device, as a list."""
    lvl, arrow, n, old, coins = AVA_DEVICES[which]
    short = [f"ranged {lvl}"] if p.base_lvl("ranged") < lvl else []
    if arrow and not p.has(arrow, n):
        short.append(f"{n - p.count(arrow)} more {arrow}s")
    if which == "assembler":
        if quest_stage(p, "dragon_slayer_2") != "complete":
            short.append("Dragon Slayer II")
        if not p.has("vorkath's head"):
            short.append("Vorkath's head")
    if not (old and (p.has(old) or p.equipment.get("cape") == old)) and not p.has("coins", coins):
        short.append(f"{coins:,} coins" + (f" or {old}" if old else ""))
    return short


@command("ava")
def cmd_ava(p: Player, arg: str) -> bool | None:
    if p.location != "draynor_manor":
        say("Ava works in Draynor Manor.", "grey")
        return None
    if _am_stage(p) != "complete":
        return talk_ava(p)
    which = next(
        (d for d in AVA_DEVICES if arg.strip() and arg.lower().replace("ava's", "").strip() in d),
        None,
    )
    if not which:
        say('Ava: "What can I build you?"')
        for d in AVA_DEVICES:
            lvl, arrow, n, old, coins = AVA_DEVICES[d]
            cost = (
                (["Vorkath's head"] if d == "assembler" else [])
                + ([f"{n} {arrow}s"] if arrow else [])
                + [f"{old} or {coins:,} coins" if old else f"{coins:,} coins"]
            )
            keeps = ITEMS["ava's " + d]["equip"]["ammo_save"]
            print(
                "  "
                + paint(f"{d:12}", "bwhite")
                + paint(f"ranged {lvl}, keeps {keeps:.0%}", "bcyan")
                + "  "
                + paint(" + ".join(cost), "grey")
            )
        say("  'ava accumulator' or 'ava assembler' makes one.", "grey")
        return None
    short = ava_short(p, which)
    if short:
        say(f'Ava: "For the {which} I still need: ' + ", ".join(short) + '."', "byellow")
        return None
    _lvl, arrow, n, old, coins = AVA_DEVICES[which]
    if arrow:
        p.take(arrow, n)
    if which == "assembler":
        p.take("vorkath's head")
    worn = old and p.equipment.get("cape") == old
    if old and p.has(old):
        p.take(old)
        worn = False
    elif not worn:
        p.take("coins", coins)
    new = f"ava's {which}"
    if worn:
        p.equipment["cape"] = new
    else:
        p.add(new)
    say(
        f"Ava hands you {new}: {EFFECT_NOTES[new]}."
        + (" It goes straight on your back." if worn else ""),
        "bgreen",
    )
    return None


@recipe_source
def _ava_recipes() -> Iterator[Any]:
    for kind, (lvl, arrow, n, old, coins) in AVA_DEVICES.items():
        mats = {arrow: n} if arrow else {}
        if kind == "assembler":
            mats["vorkath's head"] = 1
        mats[old or "coins"] = 1 if old else coins
        yield (f"ava {kind}", f"ava's {kind}", 1, mats, f"ranged {lvl}", "Ava in Draynor Manor")


def ava_actions(p: Player) -> list[dict[str, Any]]:
    """Page buttons for the undead tree, the notes and the upgrades."""
    if p.location != "draynor_manor":
        return []
    stage, acts = _am_stage(p), []
    if stage == "twigs" and not p.has("undead twigs"):
        acts = [("Chop undead tree", "chop undead tree")]
    elif stage == "notes":
        acts = [("Read notes", "translate")]
    elif stage == "complete":
        acts = [
            (f"Make {d}", f"ava {d}") for d in ("accumulator", "assembler") if not ava_short(p, d)
        ]
    return (
        [
            {
                "name": "Ava's workshop",
                "kind": "gather",
                "actions": [{"label": label, "cmd": c} for label, c in acts],
            }
        ]
        if acts
        else []
    )

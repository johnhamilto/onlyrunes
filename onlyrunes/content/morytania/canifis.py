"""The black mask, the Ectofuntus ('worship'), pirates and experiments beyond Canifis."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    EFFECT_NOTES,
    ITEMS,
    MONSTERS,
    ROOMS,
    SHOPS,
    add_item,
    add_mob,
    command,
)
from onlyrunes.core.term import say
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS

# East of Canifis the dead do business: Port Phasmatys banks in silence
# and grinds bones at the Ectofuntus, Dr Fenkenstrain stitches in his
# castle, pirates drink off Mos Le'Harmless while CAVE HORRORS wear the
# dark below — and in plague-hushed Slepe, THE NIGHTMARE feeds on sleep.

# --- items -------------------------------------------------------------------
add_item(
    "black mask",
    800000,
    members=True,
    equip={
        "astab": 1,
        "aslash": 1,
        "acrush": 1,
        "dstab": 6,
        "dslash": 6,
        "dcrush": 6,
        "drange": 5,
        "slot": "head",
        "req": {"defence": 10},
    },
)
EFFECT_NOTES["black mask"] = (
    "+15% accuracy and damage against your slayer task (the slayer helmet's dark heart)"
)
add_item("bottle of rum", 30, heal=5, members=True)
add_item("ring of charos", 1200, members=True, equip={"slot": "ring", "dmagic": 2})
EFFECT_NOTES["ring of charos"] = "Fenkenstrain's payment — a charming little thing"
add_item(
    "nightmare staff",
    350000,
    members=True,
    equip={
        "amagic": 16,
        "dmagic": 5,
        "mdmg": 15,
        "acrush": 25,
        "str": 30,
        "slot": "weapon",
        "req": {"magic": 65, "hitpoints": 50},
    },
)
EFFECT_NOTES["nightmare staff"] = "dreams given heft: +15% magic damage raises your spell cap"
SHOPS["pirate"] = {"bottle of rum": 30, "harpoon": 5, "bread": 10}


# --- ectofuntus ----------------------------------------------------------------
@command("worship", repeats=True)
def cmd_worship(p: Player, arg: str) -> bool | None:
    if not ROOMS[p.location].get("ectofuntus"):
        say("There's no Ectofuntus here — the ghosts grind bones at Port Phasmatys.", "grey")
        return None
    bone = arg.strip().lower()
    if not bone:
        bone = next(
            (b for b in ("dragon bones", "dagannoth bones", "big bones", "bones") if p.has(b)), ""
        )
    if not bone or bone not in ITEMS or "bury" not in ITEMS.get(bone, {}):
        say("Bring bones to grind — the Ectofuntus takes any of them.")
        return None
    if not p.has(bone):
        say(f"You have no {bone}.")
        return None
    p.take(bone)
    skill, xp = ITEMS[bone]["bury"]
    xp = int(xp * 2.5)  # slime + bonemeal beats a hole
    say(
        f"You grind the {bone}, add ectoplasm, and pour the mix into the "
        "Ectofuntus. Green fire answers."
    )
    p.gain_xp(skill, xp)
    return True


# --- creatures ------------------------------------------------------------------
add_mob(
    "experiment",
    {
        "abonus": 0,
        "atktype": ["crush"],
        "att": 10,
        "cb": 25,
        "dstab": 5,
        "dslash": 5,
        "dcrush": 5,
        "dmagic": 5,
        "drange": 5,
        "def": 10,
        "hp": 100,
        "maxhit": 3,
        "str": 20,
        "weak": "crush",
    },
    [("big bones", 1, 1, 1.0), ("coins", 1, 20, 0.3)],
    members=True,
    rank="easy",
)
add_mob(
    "the experiment",
    {
        "abonus": 15,
        "atktype": ["crush"],
        "att": 45,
        "cb": 51,
        "dstab": 25,
        "dslash": 25,
        "dcrush": 20,
        "dmagic": 15,
        "drange": 25,
        "def": 40,
        "hp": 80,
        "maxhit": 6,
        "str": 50,
        "weak": "crush",
    },
    [("big bones", 1, 1, 1.0)],
    members=True,
    rank="hard",
)
add_mob(
    "pirate",
    {
        "abonus": 12,
        "atktype": ["slash"],
        "att": 50,
        "cb": 57,
        "dstab": 25,
        "dslash": 25,
        "dcrush": 25,
        "dmagic": 10,
        "drange": 25,
        "def": 45,
        "hp": 60,
        "maxhit": 7,
        "str": 52,
        "weak": "stab",
    },
    [("bones", 1, 1, 1.0), ("coins", 20, 200, 0.9), ("bottle of rum", 1, 1, 0.3)],
    members=True,
    rank="hard",
)
add_mob(
    "cave horror",
    {
        "abonus": 25,
        "atktype": ["crush"],
        "att": 70,
        "cb": 80,
        "dstab": 40,
        "dslash": 40,
        "dcrush": 35,
        "dmagic": 30,
        "drange": 40,
        "def": 60,
        "hp": 55,
        "maxhit": 8,
        "str": 75,
        "weak": "crush",
    },
    [
        ("big bones", 1, 1, 1.0),
        ("coins", 40, 250, 0.7),
        ("black mask", 1, 1, 0.01),
        ("grimy ranarr", 1, 1, 0.08),
        ("grimy harralander", 1, 2, 0.2),
    ],
    members=True,
    rank="elite",
)
MONSTERS["cave horror"]["slayer_req"] = 58
DURADEL_TARGETS.append("cave horror")

"""Theatre of blood."""

from __future__ import annotations

import random

from onlyrunes.content.art.superbosses import (
    fx_bolt,
    fx_charge,
    fx_hellfire,
    fx_jaws,
    fx_miasma,
    fx_tail,
    fx_web,
)
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_SPAWNS,
    QUEST_STARTS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
    Monster,
    add_mob,
)
from onlyrunes.core.term import banner, paint, say, show_art
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- the three acts ------------------------------------------------------------------
MAIDEN_ART = r"""
        .-=========-.
       / (o)     (o) \      THE MAIDEN OF
      |    \  ^  /    |       SUGADINTI —
       \    '---'    /        blood boils up!
        './|_____|\.'
      ~~~ (  ) (  ) ~~~
"""
XARPUS_ART = r"""
         ___________
        /  \_/ \_/  \       XARPUS —
       | (o)  .  (o) |       the acid-spitter
        \  '-----'  /         drags itself close.
       __\_|_|_|_/__
      /  //     \\  \
"""
VERZIK_ART = r"""
        __/VVVV\__
       / (O)  (O) \        VERZIK VITUR —
      |  \  ||  /  |        matriarch of Ver Sinhaza,
      |   '-VV-'   |         mistress of the Theatre.
       \__|    |__/
      __/  \  /  \__
     /   \  ||  /   \
    ~     ''    ''    ~
"""


def _maiden_bloodspawn(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and random.random() < 0.4:
        extra = min(random.randint(3, 8), max(0, p.hp - 1))
        if extra:
            p.hp -= extra
            m["cur"] = min(m["hp"], m["cur"] + extra)
            print(
                "  "
                + paint(f"Blood-spawn skitter in — {extra} more, and the Maiden drinks it.", "bred")
            )


def _xarpus_venom(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and p.poison < 4 and random.random() < 0.5:
        p.poison = 4
        print("  " + paint("Xarpus spits acid — VENOM burns in.", "green"))


def _verzik_web(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and not p.frozen and random.random() < 0.35:
        p.frozen = True
        print("  " + paint("Verzik's web pins you fast — FROZEN!", "purple"))


MAIDEN_ATTACKS = [
    {
        "label": "a tide of boiling blood",
        "verb": "raises",
        "color": ("bred", "bold"),
        "builder": fx_hellfire,
        "mult": 1.1,
        "w": 3,
        "atype": "magic",
        "effect": _maiden_bloodspawn,
    },
    {
        "label": "a raking claw",
        "verb": "lashes with",
        "color": ("bred",),
        "builder": fx_jaws,
        "mult": 0.95,
        "w": 2,
        "atype": "slash",
    },
]
XARPUS_ATTACKS = [
    {
        "label": "a mouthful of acid",
        "verb": "spits",
        "color": ("green", "bold"),
        "builder": fx_miasma,
        "mult": 1.05,
        "w": 3,
        "atype": "ranged",
        "effect": _xarpus_venom,
    },
    {
        "label": "a sweep of barbed legs",
        "verb": "scythes with",
        "color": ("bgreen",),
        "builder": fx_tail,
        "mult": 0.95,
        "w": 2,
        "atype": "stab",
    },
]
VERZIK_ATTACKS = [
    {
        "label": "a bolt of raw blood-magic",
        "verb": "hurls",
        "color": ("bred", "bold"),
        "builder": fx_bolt,
        "mult": 1.15,
        "w": 3,
        "atype": "magic",
    },
    {
        "label": "a cage of crimson web",
        "verb": "weaves",
        "color": ("purple", "bold"),
        "builder": fx_web,
        "mult": 0.9,
        "w": 2,
        "atype": "ranged",
        "effect": _verzik_web,
    },
    {
        "label": "a matriarch's lunge",
        "verb": "strikes with",
        "color": ("bmagenta", "bold"),
        "builder": fx_charge,
        "mult": 1.05,
        "w": 2,
        "atype": "stab",
    },
]
_TOB = {
    "the maiden": (
        MAIDEN_ART,
        MAIDEN_ATTACKS,
        {
            "abonus": 45,
            "atktype": ["magic", "slash"],
            "att": 200,
            "cb": 560,
            "dstab": 100,
            "dslash": 100,
            "dcrush": 80,
            "dmagic": 100,
            "drange": 100,
            "def": 150,
            "hp": 280,
            "maxhit": 22,
            "str": 190,
            "weak": "crush",
        },
        [("coins", 8000, 20000, 1.0), ("blood rune", 20, 60, 0.8)],
    ),
    "xarpus": (
        XARPUS_ART,
        XARPUS_ATTACKS,
        {
            "abonus": 47,
            "atktype": ["ranged", "stab"],
            "att": 210,
            "cb": 580,
            "dstab": 105,
            "dslash": 105,
            "dcrush": 90,
            "dmagic": 100,
            "drange": 105,
            "def": 160,
            "hp": 300,
            "maxhit": 23,
            "str": 195,
            "weak": "crush",
        },
        [("coins", 9000, 22000, 1.0), ("uncut diamond", 1, 3, 0.5)],
    ),
    "verzik vitur": (
        VERZIK_ART,
        VERZIK_ATTACKS,
        {
            "abonus": 55,
            "atktype": ["magic", "ranged", "stab"],
            "att": 260,
            "cb": 1040,
            "dstab": 130,
            "dslash": 130,
            "dcrush": 110,
            "dmagic": 130,
            "drange": 130,
            "def": 220,
            "hp": 420,
            "maxhit": 27,
            "str": 240,
            "weak": "crush",
        },
        [
            ("scythe of vitur", 1, 1, 0.02),
            ("justiciar faceguard", 1, 1, 0.03),
            ("avernic defender", 1, 1, 0.05),
            ("blood rune", 40, 120, 1.0),
            ("coins", 25000, 70000, 1.0),
        ],
    ),
}
for _b, (_art, _atk, _st, _drops) in _TOB.items():
    add_mob(_b, _st, _drops, members=True)
    MONSTERS[_b]["boss"] = True
    MONSTERS[_b]["rank"] = "boss"
    BOSSES.add(_b)
    BOSS_TURN[_b] = (lambda atk: lambda p, m: boss_take_turn(p, m, atk))(_atk)
    MONSTER_ART[_b] = _art
# --- the theatre --------------------------------------------------------------------
ROOMS.update(
    {
        "ver_sinhaza": dict(
            name="Ver Sinhaza",
            desc="A drowned vampyre town on Morytania's east coast, every "
            "window lit red. At its heart looms the THEATRE OF BLOOD — "
            "and the vampyre LADY who runs the door studies you like "
            "a ticket-holder ('talk'). The theatre gapes within "
            "('theatre').",
            exits={"west": "port_phasmatys", "theatre": "tob_maiden"},
            npc="theatre_of_blood",
            members=True,
        ),
        "tob_maiden": dict(
            name="Theatre of Blood — Act I",
            desc="The first stage: a pit of rising blood where the MAIDEN OF "
            "SUGADINTI holds court. A blood-slick exit leads back to the "
            "lobby ('leave').",
            exits={"leave": "ver_sinhaza"},
            members=True,
            qlock=(
                "theatre_of_blood",
                ["maiden", "xarpus", "verzik", "complete"],
                "The Theatre admits no one who hasn't paid the Lady's "
                "price. (speak to her at Ver Sinhaza)",
            ),
        ),
        "tob_xarpus": dict(
            name="Theatre of Blood — Act II",
            desc="The stage shifts: a sunken arena of acid and bone where "
            "XARPUS, all eyes and venom, waits to be entertained "
            "('leave' quits the raid).",
            exits={"leave": "ver_sinhaza"},
            members=True,
            quest_entry=True,
        ),
        "tob_verzik": dict(
            name="Theatre of Blood — Finale",
            desc="The grand stage, red-curtained and roaring. VERZIK VITUR "
            "descends from her throne to a standing ovation of the "
            "damned. \"Let us give them a SHOW.\" ('leave' quits)",
            exits={"leave": "ver_sinhaza"},
            members=True,
            quest_entry=True,
        ),
    }
)
ROOMS["port_phasmatys"]["exits"]["coast"] = "ver_sinhaza"
ROOMS["port_phasmatys"]["desc"] += (
    " The red lights of Ver Sinhaza burn along the coast east ('coast')."
)
REGIONS.update(
    {
        "ver_sinhaza": "Morytania",
        "tob_maiden": "Morytania",
        "tob_xarpus": "Morytania",
        "tob_verzik": "Morytania",
    }
)
TRAVEL_HUBS["ver sinhaza"] = "ver_sinhaza"
TRAVEL_NAMES.append("Ver Sinhaza")
# --- The Theatre of Blood (quest-as-raid, 4 QP) ----------------------------------------
ALL_QUESTS["theatre_of_blood"] = "The Theatre of Blood"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["theatre_of_blood"] = 4
NPC_NAMES["theatre_of_blood"] = "the Lady of Ver Sinhaza"
QUEST_STARTS["theatre_of_blood"] = "the Lady of Ver Sinhaza (sail 'coast' east of Port Phasmatys)"
QUEST_HINTS["theatre_of_blood"] = {
    "maiden": "enter the theatre and best the Maiden of Sugadinti (Act I)",
    "xarpus": "survive Xarpus, the acid-spitter (Act II)",
    "verzik": "face VERZIK VITUR herself for the scythe (Finale)",
}


def talk_tob_lady(p: Player) -> None:
    stage = quest_stage(p, "theatre_of_blood")
    if stage == "not_started":
        banner("Quest Start: The Theatre of Blood", color="purple", line_color="bmagenta")
        say(
            'The Lady smiles, all teeth: "An outsider, seeking the '
            "stage? How BRAVE. Three acts, adventurer — the Maiden, "
            "Xarpus, and my mistress VERZIK VITUR at the finale. Survive "
            "them and the scythe is yours. Die, and you were only ever "
            "the warm-up.\" She waves you through ('theatre')."
        )
        p.quests["theatre_of_blood"] = "maiden"
    elif stage in ("maiden", "xarpus", "verzik"):
        hint = QUEST_HINTS["theatre_of_blood"].get(stage, "")
        say(f'The Lady: "The show must go on. {hint.capitalize()}."')
    elif stage == "complete":
        say(
            'The Lady inclines her head: "You gave them a SHOW. Ver '
            "Sinhaza will speak of it for a century. Come back anytime — "
            'the theatre is always hungry."'
        )


QUEST_TALK["theatre_of_blood"] = talk_tob_lady
# each act's boss is present only during its stage
for _b, _room, _stg in [
    ("the maiden", "tob_maiden", "maiden"),
    ("xarpus", "tob_xarpus", "xarpus"),
    ("verzik vitur", "tob_verzik", "verzik"),
]:
    QUEST_SPAWNS.append(
        (_room, _b, (lambda s: lambda pl: quest_stage(pl, "theatre_of_blood") == s)(_stg))
    )


# --- kill hook: act by act, then the matriarch ----------------------------------------
@on_kill.listen(order=AFTER_SLAYER)
def _nex_tob_kill(p: Player, target: str) -> None:
    stage = quest_stage(p, "theatre_of_blood")
    if target == "the maiden" and stage == "maiden":
        p.quests["theatre_of_blood"] = "xarpus"
        p.location = "tob_xarpus"
        say(
            "The Maiden bursts like a struck vein — and the stage sinks, "
            "carrying you to Act II. XARPUS is already watching.",
            "bred",
            "bold",
        )
        cmd_look(p, "")
    elif target == "xarpus" and stage == "xarpus":
        p.quests["theatre_of_blood"] = "verzik"
        p.location = "tob_verzik"
        say(
            "Xarpus folds up, still hissing, and the red curtain rises on "
            "the FINALE. VERZIK VITUR takes the stage.",
            "bred",
            "bold",
        )
        cmd_look(p, "")
    elif target == "verzik vitur" and stage == "verzik":
        show_art(ART_QUEST, "gold", center=True)
        banner("THEATRE COMPLETE: VERZIK VITUR SLAIN", color="byellow", line_color="gold")
        say(
            "Verzik Vitur falls from her own stage to silence, then to a "
            "roar — and the SCYTHE OF VITUR is yours, still warm. The "
            "deadliest weapon in Gielinor. 40,000 attack and 40,000 "
            "strength xp awarded. The Lady says the theatre is always "
            "open ('theatre' from Ver Sinhaza).",
            "bgreen",
        )
        p.gain_xp("attack", 40000)
        p.gain_xp("strength", 40000)
        p.add("scythe of vitur")
        log_loot(p, "scythe of vitur", 1, "verzik vitur")
        p.quests["theatre_of_blood"] = "complete"
        p.location = "ver_sinhaza"

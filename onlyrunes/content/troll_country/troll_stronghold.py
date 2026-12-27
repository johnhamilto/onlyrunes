"""Troll stronghold."""

from __future__ import annotations

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.animation import tint
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
    Monster,
    add_mob,
)
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.world.happenings import REGION_AMBIENT
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- DAD, the gatekeeper ------------------------------------------------------
DAD_ART = r"""
        ______
     .-'      '-.
    /  O      O  \
   |      __      |
   |  \________/  |
    \   ______   /
   .-'-.|      |.-'-.
  /     '------'     \
"""


def _dad_intro(name: str) -> list[str]:
    return [tint(DAD_ART, "grey"), tint(DAD_ART, "byellow", "bold")]


def _dad_death(name: str) -> list[str]:
    return [tint(DAD_ART, "byellow"), tint(DAD_ART, "grey", "dim")]


def _dad_stagger(p: Player, m: Monster, dmg: int) -> None:
    p.stat_drain["defence"] = p.stat_drain.get("defence", 0) + 2
    print("  " + paint("The slam rattles your bones! (-2 defence)", "bblue"))


DAD_ATTACKS = [
    {
        "label": "a haymaker like a falling pine",
        "verb": "swings",
        "color": ("byellow", "bold"),
        "builder": lambda: [tint(DAD_ART, "byellow", "bold")],
        "mult": 1.3,
        "w": 3,
        "atype": "crush",
    },
    {
        "label": "a boulder the size of a cartwheel",
        "verb": "hurls",
        "color": ("grey", "bold"),
        "builder": lambda: [tint(DAD_ART, "grey", "bold")],
        "mult": 1.0,
        "w": 2,
        "atype": "ranged",
    },
    {
        "label": "a ground-slam",
        "verb": "drops into",
        "color": ("brown",),
        "builder": lambda: [tint(DAD_ART, "brown")],
        "mult": 0.8,
        "w": 2,
        "atype": "crush",
        "effect": _dad_stagger,
    },
]
add_mob(
    "dad",
    {
        "abonus": 35,
        "atktype": ["crush", "ranged"],
        "att": 100,
        "cb": 101,
        "dstab": 60,
        "dslash": 60,
        "dcrush": 50,
        "dmagic": 35,
        "drange": 60,
        "def": 80,
        "hp": 120,
        "maxhit": 13,
        "str": 100,
        "weak": "slash",
    },
    [("big bones", 1, 1, 1.0), ("coins", 300, 1200, 1.0), ("law rune", 2, 8, 0.4)],
    members=True,
)
MONSTERS["dad"]["boss"] = True
MONSTERS["dad"]["rank"] = "boss"
BOSSES.add("dad")
BOSS_TURN["dad"] = lambda p, m: boss_take_turn(p, m, DAD_ATTACKS)
BOSS_INTRO["dad"] = _dad_intro
BOSS_DEATH["dad"] = _dad_death
MONSTER_ART["dad"] = DAD_ART
# --- the region ----------------------------------------------------------------
ROOMS.update(
    {
        "burthorpe": dict(
            name="Burthorpe",
            desc="A garrison town under the mountains, all drill-yards and "
            "watchfires. Denulth of the Imperial Guard frets over his "
            "maps, the Warriors' Guild stands open to proven arms "
            "('guild'), and Death Plateau looms above ('plateau').",
            exits={"south": "taverley", "guild": "warriors_guild", "plateau": "death_plateau"},
            bank=True,
            npc="troll_stronghold",
            members=True,
        ),
        "warriors_guild": dict(
            name="Warriors' Guild",
            desc="Ghommal's hall of clashing steel. In the cyclops pen, "
            "one-eyed giants guard the armoury's DEFENDERS — hold your "
            "best and slay for the next tier.",
            exits={"out": "burthorpe"},
            monsters=["cyclops"],
            members=True,
            stat_lock=(
                ["attack", "strength"],
                130,
                "Ghommal bars the door: 'Da Warriors' Guild is for "
                "WARRIORS. Come back wiv attack an' strength what add "
                "to 130.'",
            ),
        ),
        "death_plateau": dict(
            name="Death Plateau",
            desc="A wind-scoured shelf of scree where trolls squat among the "
            "boulders — some of the boulders squat back. The stronghold "
            "gate is carved into the cliff above ('up').",
            exits={"down": "burthorpe", "up": "troll_stronghold"},
            monsters=["mountain troll", "thrower troll"],
            hostile=True,
            members=True,
        ),
        "troll_stronghold": dict(
            name="Troll Stronghold",
            desc="A reeking warren of tunnels behind a gate of lashed pines. "
            "DAD fills the gate-hall, and somewhere deeper a prisoner "
            "rattles his chains.",
            exits={"out": "death_plateau", "peak": "trollheim"},
            monsters=["dad", "troll general"],
            hostile=True,
            members=True,
            npc="godric",
            qlock=(
                "troll_stronghold",
                ("started", "dad", "freed", "complete"),
                "The stronghold gate is barred from within. (Quest: Troll "
                "Stronghold — speak to Denulth in Burthorpe)",
            ),
        ),
        "trollheim": dict(
            name="Trollheim",
            desc="The roof of Troll Country. From the summit you can see half "
            "of Gielinor — and a crack in the mountainside that breathes "
            "frost, descending into the God Wars ('chasm').",
            exits={"down": "troll_stronghold", "chasm": "gwd_entrance"},
            members=True,
        ),
    }
)
ROOMS["taverley"]["exits"]["north"] = "burthorpe"
ROOMS["taverley"]["desc"] += " Burthorpe's watchfires glow to the north."
ROOMS["gwd_entrance"]["exits"]["climb"] = "trollheim"
REGIONS.update(
    {
        "burthorpe": "Asgarnia",
        "warriors_guild": "Asgarnia",
        "death_plateau": "Trollheim",
        "troll_stronghold": "Trollheim",
        "trollheim": "Trollheim",
    }
)
TRAVEL_HUBS["burthorpe"] = "burthorpe"
TRAVEL_NAMES.append("Burthorpe")
REGION_AMBIENT["Trollheim"] = [
    "Wind screams over the scree.",
    "Somewhere above, rock grinds on rock — or a troll laughs.",
    "Loose stones clatter away down the mountainside.",
]
# --- Troll Stronghold (1 QP) ---------------------------------------------------
ALL_QUESTS["troll_stronghold"] = "Troll Stronghold"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["troll_stronghold"] = 1
NPC_NAMES["troll_stronghold"] = "Denulth"
NPC_NAMES["godric"] = "Godric"
QUEST_STARTS["troll_stronghold"] = "Denulth, Burthorpe"
QUEST_HINTS["troll_stronghold"] = {
    "started": "climb Death Plateau and breach the Troll Stronghold ('up')",
    "dad": "DAD is beaten — find Godric in the stronghold and set him free",
    "freed": "return to Denulth in Burthorpe",
}


def talk_denulth(p: Player) -> None:
    stage = quest_stage(p, "troll_stronghold")
    if stage == "not_started":
        banner("Quest Start: Troll Stronghold", color="purple", line_color="bmagenta")
        say(
            'Denulth: "The trolls have taken GODRIC of the Imperial Guard '
            "and dragged him to their stronghold above Death Plateau. "
            "Their gatekeeper is a brute they call DAD. Beat the troll, "
            'breach the gate, bring our man home."'
        )
        p.quests["troll_stronghold"] = "started"
    elif stage in ("started", "dad"):
        say('Denulth: "The stronghold is up the plateau — beat DAD at the gate and find Godric!"')
    elif stage == "freed":
        complete_banner("Troll Stronghold")
        say(
            "Godric limps into the drill-yard behind you and the garrison "
            'erupts. Denulth: "The Guard owes you a debt." 8,000 '
            "agility and strength xp awarded!",
            "gold",
            "bold",
        )
        p.gain_xp("agility", 8000)
        p.gain_xp("strength", 8000)
        p.quests["troll_stronghold"] = "complete"
    elif stage == "complete":
        say('Denulth: "Burthorpe sleeps easier with you on the wall, friend."')


def talk_godric(p: Player) -> None:
    stage = quest_stage(p, "troll_stronghold")
    if stage == "dad":
        say(
            'You snap the crude troll chains. Godric: "Thought I was '
            "stew, friend. Let's get off this mountain — Denulth will "
            'want to see us both."',
            "bgreen",
        )
        p.quests["troll_stronghold"] = "freed"
    elif stage == "started":
        say(
            'Godric (from the shadows): "The gatekeeper! Deal with DAD '
            "first or we'll never walk out — 'fight dad'!\""
        )
    elif stage in ("freed", "complete"):
        say("The empty chains rattle in the draught.")
    else:
        say("A prisoner's voice echoes somewhere deeper in the warren.")


@on_kill.listen()
def _dad_kill(p: Player, target: str) -> None:
    if target == "dad" and quest_stage(p, "troll_stronghold") == "started":
        p.quests["troll_stronghold"] = "dad"
        say(
            "DAD crashes down and the gate-hall stands open. Somewhere "
            "deeper, chains rattle — find Godric! ('talk godric')",
            "bgreen",
        )


QUEST_TALK["troll_stronghold"] = talk_denulth
QUEST_TALK["godric"] = talk_godric

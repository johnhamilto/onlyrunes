"""Vorkath."""

from __future__ import annotations

import random

from onlyrunes.content.art.superbosses import (
    FX_BILLOW1,
    FX_BILLOW2,
    fx,
    fx_bolt_blue,
    fx_hellfire,
    fx_jaws,
    fx_miasma,
)
from onlyrunes.core.animation import animate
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
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
    Monster,
    add_mob,
)
from onlyrunes.core.term import bar_meter, paint, say
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- VORKATH  (the undead dragon of Ungael) ----------------------------------
VORKATH_ART = r"""
          .====.        .====.
         / ^  ^ \      / (**) \
        | (xx)(xx)|===| ~~~~~~ |     V O R K A T H
         \  vvvv /     \  __  /   the undead dragon
      ___/`----'\___   /`----'\
     /  //|    |\\  \ //       \\
    ~~~ ` |    | ` ~~~~   acid  ~~~
          w    w
"""


def _vork_ice(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and not p.frozen and random.random() < 0.5:
        p.frozen = True
        print(
            "  "
            + paint("Vorkath's frostbreath freezes you solid — your next action fails!", "bcyan")
        )


def _vork_venom(p: Player, m: Monster, dmg: int) -> None:
    if dmg > 0 and p.poison < 4 and random.random() < 0.5:
        p.poison = 4
        print("  " + paint("Acid spatters over you — VENOM courses in!", "green"))


VORKATH_ATTACKS = [
    {
        "label": "a gout of undead dragonfire",
        "verb": "breathes",
        "color": ("orange", "bold"),
        "builder": fx_hellfire,
        "mult": 1.1,
        "w": 3,
        "atype": "magic",
        "dragonfire": True,
    },
    {
        "label": "a lash of frostbreath",
        "verb": "exhales",
        "color": ("bcyan", "bold"),
        "builder": fx_bolt_blue,
        "mult": 0.9,
        "w": 2,
        "atype": "magic",
        "effect": _vork_ice,
    },
    {
        "label": "a spray of acid",
        "verb": "vomits",
        "color": ("green", "bold"),
        "builder": fx_miasma,
        "mult": 0.9,
        "w": 2,
        "atype": "ranged",
        "effect": _vork_venom,
    },
    {
        "label": "a raking bite",
        "verb": "snaps with",
        "color": ("bred", "bold"),
        "builder": fx_jaws,
        "mult": 1.0,
        "w": 2,
        "atype": "stab",
    },
]


def _vorkath_take_turn(p: Player, m: Monster) -> str | None:
    t = m.get("vork_turn", 0)
    m["vork_turn"] = t + 1
    # every seventh turn a ZOMBIFIED SPAWN erupts and snuffs your prayers
    if t and t % 7 == 6:
        animate(
            fx((FX_BILLOW1, "bmagenta"), (FX_BILLOW2, "green", "bold")), delay=0.13, center=True
        )
        say(
            "Vorkath spits a ZOMBIFIED SPAWN — it shrieks, and your prayers "
            "gutter out! (kill it fast — keep attacking)",
            "bmagenta",
            "bold",
        )
        if p.active_prayers or p.prayer_points > 0:
            p.prayer_points = 0
            p.active_prayers = []
        dmg = min(random.randint(4, 11), max(0, p.hp - 1))
        if dmg:
            p.hp -= dmg
            print(
                "  "
                + paint(f"The spawn savages you for {dmg} before you cut it down.", "bred")
                + "  "
                + paint("HP ", "white")
                + bar_meter(max(p.hp, 0), p.max_hp, 18)
            )
        return "died" if p.hp <= 0 else None
    return boss_take_turn(p, m, VORKATH_ATTACKS)


def _vorkath_intro(name: str) -> list[str]:
    return fx(
        (VORKATH_ART, "grey", "dim"),
        (VORKATH_ART, "green"),
        (VORKATH_ART, "bcyan", "bold"),
        (VORKATH_ART, "bred", "bold"),
    )


def _vorkath_death(name: str) -> list[str]:
    return fx((VORKATH_ART, "bred"), (VORKATH_ART, "green", "dim"), (VORKATH_ART, "grey", "dim"))


add_mob(
    "vorkath",
    {
        "abonus": 50,
        "atktype": ["magic", "ranged", "stab"],
        "att": 280,
        "cb": 732,
        "dstab": 130,
        "dslash": 130,
        "dcrush": 125,
        "dmagic": 110,
        "drange": 125,
        "def": 214,
        "hp": 360,
        "maxhit": 30,
        "str": 250,
        "weak": "stab",
    },
    [
        ("superior dragon bones", 1, 2, 1.0),
        ("dragon bolts", 20, 50, 0.6),
        ("coins", 12000, 40000, 1.0),
        ("vorkath's head", 1, 1, 0.03),
        ("draconic visage", 1, 1, 0.03),
        ("dragon hunter crossbow", 1, 1, 0.02),
        ("jar of decay", 1, 1, 0.01),
        ("grimy ranarr", 3, 8, 0.4),
    ],
    members=True,
)
MONSTERS["vorkath"]["boss"] = True
MONSTERS["vorkath"]["rank"] = "boss"
MONSTERS["vorkath"]["dragon"] = True
BOSSES.add("vorkath")
BOSS_TURN["vorkath"] = _vorkath_take_turn
BOSS_INTRO["vorkath"] = _vorkath_intro
BOSS_DEATH["vorkath"] = _vorkath_death
MONSTER_ART["vorkath"] = VORKATH_ART
# --- the region: Fossil Island, Lithkren, Ungael -----------------------------
ROOMS.update(
    {
        "fossil_island": dict(
            name="Fossil Island",
            desc="A wild green island of tar swamps and birdhouse marshes. At "
            "the Museum Camp, DALLAS JONES pores over dragonkin bones and "
            "waves you over ('talk'). A flooded vault gapes to the north "
            "('vault'), and a longship rides the surf, bound for the "
            "frozen isle of Ungael ('ungael').",
            exits={"sail": "port_phasmatys", "vault": "lithkren_vault", "ungael": "ungael_shore"},
            npc="dragon_slayer_2",
            members=True,
        ),
        "lithkren_vault": dict(
            name="The Lithkren Vault",
            desc="A drowned Dragonkin laboratory under the waves. Metal dragons "
            "— mithril, adamant, rune — stalk the flooded halls, guarding "
            "relics of their makers.",
            exits={"out": "fossil_island"},
            monsters=["mithril dragon", "adamant dragon", "rune dragon"],
            members=True,
        ),
        "ungael_shore": dict(
            name="Ungael Shore",
            desc="A black volcanic beach under a bruised sky. The Dragonkin's "
            "ruined tower leans over a crater to the north ('crater'), "
            "where something vast and cold still breathes.",
            exits={"boat": "fossil_island", "crater": "vorkath_crater"},
            members=True,
        ),
        "vorkath_crater": dict(
            name="Vorkath's Crater",
            desc="A frozen crater strewn with dragon bones and the shells of "
            "old spawn. VORKATH uncoils from the ice — six eyes opening, "
            "one by one.",
            exits={"out": "ungael_shore"},
            monsters=["vorkath"],
            members=True,
            qlock=(
                "dragon_slayer_2",
                ["complete"],
                "The Dragonkin ward seals the crater — only one who has "
                "finished DRAGON SLAYER II may enter.",
            ),
        ),
    }
)
ROOMS["port_phasmatys"]["exits"]["fossil"] = "fossil_island"
ROOMS["port_phasmatys"]["desc"] += (
    " A barge creaks at the pier, chartered for Fossil Island ('fossil')."
)
REGIONS.update(
    {
        "fossil_island": "Morytania",
        "lithkren_vault": "Morytania",
        "ungael_shore": "Morytania",
        "vorkath_crater": "Morytania",
    }
)
TRAVEL_HUBS["fossil island"] = "fossil_island"
TRAVEL_HUBS["fossil"] = "fossil_island"
TRAVEL_NAMES.append("Fossil Island")
# --- Dragon Slayer II (5 QP) --------------------------------------------------
ALL_QUESTS["dragon_slayer_2"] = "Dragon Slayer II"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["dragon_slayer_2"] = 5
NPC_NAMES["dragon_slayer_2"] = "Dallas Jones"
QUEST_STARTS["dragon_slayer_2"] = "Dallas Jones, Fossil Island (sail from Port Phasmatys)"
QUEST_HINTS["dragon_slayer_2"] = {
    "relics": "slay the metal dragons in the Lithkren vault ('vault') "
    "until you hold 3 dragonkin relics, then see Dallas",
    "galvek": "face GALVEK on the shore of Ungael ('ungael')",
}

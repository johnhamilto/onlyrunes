"""The King Black Dragon: a bite and four breaths, each with its own animation and effect."""

from __future__ import annotations

from onlyrunes.content.art.classic_bosses import (
    KBD_ART,
    KBD_BR_BITE1,
    KBD_BR_BITE2,
    KBD_BR_FIRE1,
    KBD_BR_FIRE2,
    KBD_BR_ICE1,
    KBD_BR_ICE2,
    KBD_BR_POISON1,
    KBD_BR_POISON2,
    KBD_BR_SHOCK1,
    KBD_BR_SHOCK2,
)
from onlyrunes.content.bosses.common import frames
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, MONSTER_TURNS, Monster
from onlyrunes.core.term import paint
from onlyrunes.systems.combat.attacks import Attack, moveset


def _venom(p: Player, m: Monster, dmg: int) -> None:
    p.poison = 4
    print("  " + paint("The poison takes hold — it will sear you each turn!", "bgreen"))


def _ice(p: Player, m: Monster, dmg: int) -> None:
    p.frozen = True
    print("  " + paint("You are frozen solid — your next strike will fail!", "bcyan"))


def _shock(p: Player, m: Monster, dmg: int) -> None:
    p.drain_stats(2, "attack", "strength", "defence", "ranged", "magic")
    print("  " + paint("Crackling energy saps your stats! (-2 combat levels)", "bblue"))


# Each KBD turn picks one of these (weighted). Mults scale its base max hit;
# normal dragonfire hits hardest, the elemental breaths trade damage for an
# effect (faithful to OSRS: shock drains stats, ice freezes, poison poisons).
KBD_ATTACKS: list[Attack] = [
    Attack(
        label="a torrent of dragonfire",
        style="magic",
        dragonfire=True,
        verb="unleashes",
        color=("orange", "bold"),
        frames=frames(
            (KBD_BR_FIRE1, "orange", "bold"),
            (KBD_BR_FIRE2, "byellow", "bold"),
            (KBD_BR_FIRE2, "bred", "bold"),
        ),
        mult=1.4,
        weight=3,
    ),
    Attack(
        label="its three fanged maws",
        verb="snaps with",
        color=("bred", "bold"),
        frames=frames((KBD_BR_BITE1, "grey"), (KBD_BR_BITE2, "bred", "bold")),
        mult=1.0,
        weight=3,
    ),
    Attack(
        label="a crackling shock breath",
        style="magic",
        dragonfire=True,
        effect=_shock,
        always=True,
        verb="breathes",
        color=("bblue", "bold"),
        frames=frames(
            (KBD_BR_SHOCK1, "bblue", "bold"),
            (KBD_BR_SHOCK2, "bcyan", "bold"),
            (KBD_BR_SHOCK2, "bwhite", "bold"),
        ),
        mult=0.85,
        weight=2,
    ),
    Attack(
        label="a freezing ice breath",
        style="magic",
        dragonfire=True,
        effect=_ice,
        always=True,
        verb="breathes",
        color=("bcyan", "bold"),
        frames=frames(
            (KBD_BR_ICE1, "bcyan"), (KBD_BR_ICE2, "bwhite", "bold"), (KBD_BR_ICE1, "bcyan", "bold")
        ),
        mult=0.8,
        weight=2,
    ),
    Attack(
        label="a cloud of poison breath",
        style="magic",
        dragonfire=True,
        effect=_venom,
        always=True,
        verb="breathes",
        color=("bgreen", "bold"),
        frames=frames(
            (KBD_BR_POISON1, "green"),
            (KBD_BR_POISON2, "bgreen", "bold"),
            (KBD_BR_POISON1, "green", "bold"),
        ),
        mult=0.8,
        weight=2,
    ),
]


BOSS_INTRO["king black dragon"] = frames(
    (KBD_ART, "grey"),
    (KBD_ART, "bred"),
    (KBD_ART, "bred", "bold"),
    (KBD_ART, "grey"),
    (KBD_ART, "bred", "bold"),
)
BOSS_DEATH["king black dragon"] = frames(
    (KBD_ART, "bred"), (KBD_ART, "grey"), (KBD_ART, "grey", "dim")
)
MONSTER_TURNS["king black dragon"] = moveset(KBD_ATTACKS)

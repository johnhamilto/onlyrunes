"""The King Black Dragon: a bite and four breaths, each with its own animation and effect."""

from __future__ import annotations

import random
from typing import Any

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
from onlyrunes.content.bosses.common import frames, hurt, lands
from onlyrunes.core.animation import animate
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, BOSS_TURN, Monster
from onlyrunes.core.term import paint, say
from onlyrunes.systems.combat.auto_care import note_threat
from onlyrunes.systems.combat.formulas import dragonfire_adjust
from onlyrunes.systems.combat.status import end_monster_turn

# Each KBD turn picks one of these (weighted). Mults scale its base max hit;
# normal dragonfire hits hardest, the elemental breaths trade damage for an
# effect (faithful to OSRS: shock drains stats, ice freezes, poison poisons).
KBD_ATTACKS: list[dict[str, Any]] = [
    {
        "key": "fire",
        "label": "a torrent of dragonfire",
        "verb": "unleashes",
        "color": ("orange", "bold"),
        "builder": frames(
            (KBD_BR_FIRE1, "orange", "bold"),
            (KBD_BR_FIRE2, "byellow", "bold"),
            (KBD_BR_FIRE2, "bred", "bold"),
        ),
        "mult": 1.4,
        "w": 3,
    },
    {
        "key": "melee",
        "label": "its three fanged maws",
        "verb": "snaps with",
        "color": ("bred", "bold"),
        "builder": frames((KBD_BR_BITE1, "grey"), (KBD_BR_BITE2, "bred", "bold")),
        "mult": 1.0,
        "w": 3,
    },
    {
        "key": "shock",
        "label": "a crackling shock breath",
        "verb": "breathes",
        "color": ("bblue", "bold"),
        "builder": frames(
            (KBD_BR_SHOCK1, "bblue", "bold"),
            (KBD_BR_SHOCK2, "bcyan", "bold"),
            (KBD_BR_SHOCK2, "bwhite", "bold"),
        ),
        "mult": 0.85,
        "w": 2,
    },
    {
        "key": "ice",
        "label": "a freezing ice breath",
        "verb": "breathes",
        "color": ("bcyan", "bold"),
        "builder": frames(
            (KBD_BR_ICE1, "bcyan"), (KBD_BR_ICE2, "bwhite", "bold"), (KBD_BR_ICE1, "bcyan", "bold")
        ),
        "mult": 0.8,
        "w": 2,
    },
    {
        "key": "poison",
        "label": "a cloud of poison breath",
        "verb": "breathes",
        "color": ("bgreen", "bold"),
        "builder": frames(
            (KBD_BR_POISON1, "green"),
            (KBD_BR_POISON2, "bgreen", "bold"),
            (KBD_BR_POISON1, "green", "bold"),
        ),
        "mult": 0.8,
        "w": 2,
    },
]


def _apply_kbd_effect(p: Player, key: str) -> None:
    """The lingering effect of a KBD breath that lands on you."""
    if key == "poison":
        p.poison = 4
        print("  " + paint("The poison takes hold — it will sear you each turn!", "bgreen"))
    elif key == "ice":
        p.frozen = True
        print("  " + paint("You are frozen solid — your next strike will fail!", "bcyan"))
    elif key == "shock":
        for s in ("attack", "strength", "defence", "ranged", "magic"):
            p.stat_drain[s] = p.stat_drain.get(s, 0) + 2
        print("  " + paint("Crackling energy saps your stats! (-2 combat levels)", "bblue"))


def _kbd_take_turn(p: Player, m: Monster) -> str | None:
    """The King Black Dragon's turn: pick one of its varied attacks."""
    atk = random.choices(KBD_ATTACKS, weights=[a["w"] for a in KBD_ATTACKS])[0]
    animate(atk["builder"](), delay=0.1, center=True)
    say(f"The King Black Dragon {atk['verb']} {atk['label']}!", *atk["color"])
    bite = atk["key"] == "melee"
    if not lands(p, m, "crush" if bite else "magic"):  # breaths are magical
        print("  " + paint("You weather the assault.", "grey"))
        return end_monster_turn(p)
    dmg = random.randint(0, max(1, int(m["max_hit"] * atk["mult"])))
    if not bite:  # every breath is dragonfire
        dmg = dragonfire_adjust(p, dmg)
    prot = "melee" if bite else "magic"  # prayer mitigates
    note_threat(m, prot, atk["mult"])
    if p.prayer_protects(prot):
        dmg = int(dmg * 0.5)
    hurt(p, dmg, f"It strikes you for {dmg}.")
    if p.hp > 0:
        _apply_kbd_effect(p, atk["key"])
    return end_monster_turn(p)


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
BOSS_TURN["king black dragon"] = _kbd_take_turn

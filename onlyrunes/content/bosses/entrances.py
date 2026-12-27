"""How the slayer superbosses and Wilderness bosses arrive and die."""

from __future__ import annotations

from typing import Any

from onlyrunes.content.art.superbosses import (
    CALL_PROWL,
    CERB_DARK,
    CERB_EMBER,
    CERB_SLUMP,
    CHAOS_SPARK,
    CORP_EYES,
    CORP_MIST,
    GROT_CRACK,
    GROT_RUBBLE,
    GROT_STILL,
    KRAKEN_BREACH,
    KRAKEN_SEA,
    SCORP_CURL,
    SCORP_MOUND,
    SIRE_FOG,
    SIRE_LOOM,
    SIRE_SLUMP,
    THERMY_GATHER,
    THERMY_SCATTER,
    THERMY_WISP,
    VEN_CURL,
    VEN_STRAND,
    VET_BONES,
    VET_GRAVE,
    VET_HALF,
)
from onlyrunes.content.bosses.common import frames
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, MONSTER_ART

# boss -> (before, colours of its portrait, after): the portrait comes between the stages
_STAGES: dict[str, tuple[list[Any], tuple[str, ...], list[Any]]] = {
    "kraken": (
        [(KRAKEN_SEA, "bblue", "dim"), (KRAKEN_BREACH, "bblue")],
        ("teal", "bcyan"),
        [(KRAKEN_BREACH, "bblue", "dim"), (KRAKEN_SEA, "grey", "dim")],
    ),
    "cerberus": (
        [(CERB_DARK, "grey", "dim"), (CERB_EMBER, "red")],
        ("bred", "orange"),
        [(CERB_SLUMP, "grey"), (CERB_SLUMP, "grey", "dim")],
    ),
    "thermonuclear smoke devil": (
        [(THERMY_WISP, "grey", "dim"), (THERMY_GATHER, "grey")],
        ("bwhite", "bmagenta"),
        [(THERMY_SCATTER, "grey"), (THERMY_WISP, "grey", "dim")],
    ),
    "abyssal sire": (
        [(SIRE_FOG, "green", "dim"), (SIRE_LOOM, "green")],
        ("purple", "bmagenta"),
        [(SIRE_SLUMP, "green"), (SIRE_FOG, "grey", "dim")],
    ),
    "grotesque guardians": (
        [(GROT_STILL, "grey", "dim"), (GROT_CRACK, "grey")],
        ("byellow", "bwhite"),
        [(GROT_RUBBLE, "grey"), (GROT_RUBBLE, "grey", "dim")],
    ),
    "corporeal beast": (
        [(CORP_MIST, "grey", "dim"), (CORP_EYES, "bred")],
        ("grey", "bred"),
        [(CORP_EYES, "grey"), (CORP_MIST, "grey", "dim")],
    ),
    "callisto": (
        [(CALL_PROWL, "grey")],
        ("brown", "bred"),
        [(CALL_PROWL, "grey"), (CALL_PROWL, "grey", "dim")],
    ),
    "venenatis": (
        [(VEN_STRAND, "grey")],
        ("purple", "bmagenta"),
        [(VEN_CURL, "grey"), (VEN_CURL, "grey", "dim")],
    ),
    "vet'ion": (
        [(VET_GRAVE, "grey", "dim"), (VET_HALF, "purple")],
        ("bmagenta", "bwhite"),
        [(VET_BONES, "grey"), (VET_BONES, "grey", "dim")],
    ),
    "chaos elemental": (
        [(CHAOS_SPARK, "bmagenta", "dim"), (CHAOS_SPARK, "bmagenta")],
        ("bmagenta", "bcyan"),
        [(CHAOS_SPARK, "bmagenta"), (CHAOS_SPARK, "grey", "dim")],
    ),
    "scorpia": (
        [(SCORP_MOUND, "brown", "dim"), (SCORP_MOUND, "brown")],
        ("green", "bgreen"),
        [(SCORP_CURL, "green"), (SCORP_CURL, "grey", "dim")],
    ),
}
for _boss, (_before, _colors, _after) in _STAGES.items():
    _art = MONSTER_ART[_boss]
    BOSS_INTRO[_boss] = frames(*_before, *[(_art, color, "bold") for color in _colors])
    BOSS_DEATH[_boss] = frames((_art, "bred"), *_after)

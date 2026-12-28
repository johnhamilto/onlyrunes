"""The six bosses of the Theatre: their stats, portraits, entrances and deaths."""

from __future__ import annotations

from onlyrunes.content.art.theatre_of_blood import (
    BLOAT_ART,
    MAIDEN_ART,
    NYLOCAS_ART,
    SOTETSEG_ART,
    VERZIK_ART,
    XARPUS_ART,
)
from onlyrunes.content.bosses.common import add_boss, frames
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.systems.combat.conditions import Condition, foe_conditions
from onlyrunes.systems.raids.signs import raid_turn

# Levels follow Old School RuneScape. Hitpoints, damage and defence fit a turn-based fight.
# hp, attack, max hit, combat level, defence, bonuses: stab slash crush magic ranged, weakness
_STATS = {
    "the maiden": (230, 140, 18, 940, 80, (100, 100, 80, 110, 100), "crush"),
    "pestilent bloat": (230, 140, 16, 870, 60, (90, 70, 90, 160, 160), "slash"),
    "nylocas vasilias": (190, 140, 17, 800, 50, (50, 50, 50, 50, 50), None),
    "sotetseg": (240, 145, 19, 995, 85, (110, 100, 110, 90, 130), "slash"),
    "xarpus": (240, 145, 18, 960, 85, (90, 110, 110, 130, 140), "stab"),
    "verzik vitur": (420, 150, 19, 1040, 90, (100, 100, 90, 110, 100), "crush"),
}
_ART = {
    "the maiden": (MAIDEN_ART, "bred"),
    "pestilent bloat": (BLOAT_ART, "green"),
    "nylocas vasilias": (NYLOCAS_ART, "bblue"),
    "sotetseg": (SOTETSEG_ART, "orange"),
    "xarpus": (XARPUS_ART, "bgreen"),
    "verzik vitur": (VERZIK_ART, "bmagenta"),
}
_BONUSES = ("dstab", "dslash", "dcrush", "dmagic", "drange")
for _name, (_hp, _att, _hit, _cb, _def, _bonus, _weak) in _STATS.items():
    _art, _color = _ART[_name]
    add_boss(
        _name,
        {
            "abonus": 70,
            "atktype": ["magic"],
            "att": _att,
            "cb": _cb,
            "def": _def,
            "hp": _hp,
            "maxhit": _hit,
            "str": _att,
            "weak": _weak,
            **dict(zip(_BONUSES, _bonus, strict=True)),
        },
        [],
        raid_turn,
        intro=frames((_art, "grey", "dim"), (_art, "grey"), (_art, _color), (_art, _color, "bold")),
        death=frames(
            (_art, "bred", "bold"), (_art, "white"), (_art, "grey"), (_art, "grey", "dim")
        ),
        art=_art,
        raid="tob",
    )


@foe_conditions.listen(order=1)
def _what_the_theatre_shows(p: Player, m: Monster, out: list[Condition]) -> None:
    if m["name"] == "pestilent bloat":
        if m.get("down"):
            out.append(("down: double damage", "bad"))
        elif m.get("told"):
            out.append(("thick hide", "good"))
    if m.get("hue") and not m.get("ward"):
        out.append((f"only {m['hue']} hurts him", "good"))
    if m["name"] == "verzik vitur" and m.get("act", 1) == 1 and m.get("n") and not m.get("dawn"):
        out.append(("shielded", "good"))
    if m.get("stare"):
        out.append(("watching who strikes him", "good"))

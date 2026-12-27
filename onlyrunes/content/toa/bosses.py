"""The five raid bosses: their stats, portraits, entrances and deaths."""

from __future__ import annotations

from onlyrunes.content.art.tombs_of_amascut import (
    AKKHA_ART,
    AKKHA_DEAD,
    BABA_ART,
    BABA_DEAD,
    BABA_RAISED,
    KEPHRI_ART,
    KEPHRI_DEAD,
    KEPHRI_WINGS,
    OBELISK_ART,
    WARDEN_ART,
    WARDEN_DEAD,
    ZEBAK_ART,
    ZEBAK_DEAD,
    ZEBAK_OPEN,
)
from onlyrunes.content.bosses.common import add_boss, frames
from onlyrunes.systems.raids.signs import raid_turn

# hp, attack, max hit, combat level, defence, bonuses: stab slash crush magic ranged, weakness
_STATS = {
    "kephri": (200, 130, 17, 341, 80, (60, 160, 100, 160, 200), "stab"),
    "akkha": (200, 135, 18, 337, 80, (90, 90, 90, 90, 90), "stab"),
    "ba-ba": (200, 140, 19, 359, 80, (80, 140, 200, 220, 160), "stab"),
    "zebak": (240, 140, 17, 371, 70, (130, 130, 200, 160, 90), "ranged"),
    "the wardens": (400, 150, 18, 489, 100, (100, 100, 100, 100, 100), "stab"),
}
# calm, wild, dead, colour
_ART = {
    "kephri": (KEPHRI_ART, KEPHRI_WINGS, KEPHRI_DEAD, "byellow"),
    "akkha": (AKKHA_ART["melee"], AKKHA_ART["magic"], AKKHA_DEAD, "gold"),
    "ba-ba": (BABA_ART, BABA_RAISED, BABA_DEAD, "orange"),
    "zebak": (ZEBAK_ART, ZEBAK_OPEN, ZEBAK_DEAD, "bgreen"),
    "the wardens": (OBELISK_ART, WARDEN_ART, WARDEN_DEAD, "gold"),
}
_BONUSES = ("dstab", "dslash", "dcrush", "dmagic", "drange")
for _name, (_hp, _att, _hit, _cb, _def, _bonus, _weak) in _STATS.items():
    _calm, _wild, _dead, _color = _ART[_name]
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
        intro=frames(
            (_calm, "grey", "dim"),
            (_calm, "grey"),
            (_calm, _color),
            (_wild, _color, "bold"),
            (_calm, _color, "bold"),
        ),
        death=frames(
            (_wild, "bred", "bold"),
            (_wild, "white"),
            (_dead, _color),
            (_dead, "grey"),
            (_dead, "grey", "dim"),
        ),
        art=_calm,
        raid="toa",
    )

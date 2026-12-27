"""The page's Look Up panel: items and prices, monsters, how to train each skill."""

from __future__ import annotations

import json

import onlyrunes.web.lookup.combat
import onlyrunes.web.lookup.gathering
import onlyrunes.web.lookup.making
import onlyrunes.web.lookup.members
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.training import TRAINING
from onlyrunes.web.lookup.items import items
from onlyrunes.web.lookup.monsters import monsters


def _skills() -> dict[str, object]:
    """{skill: [notes, [[level, command, xp for one action, details], ...]]}"""
    shown: dict[str, object] = {}
    for skill, explain in TRAINING.items():
        notes, rows = explain()
        shown[skill] = [
            notes,
            [
                [level, command, round(xp * XP_RATE), details]
                for level, command, xp, details in sorted(rows, key=lambda row: (row[0], row[2]))
            ],
        ]
    return shown


def web_lookup() -> str:
    """Everything the panel shows, as one JSON object."""
    return json.dumps({"items": items(), "monsters": monsters(), "skills": _skills()})

"""Outcome."""

from __future__ import annotations

import json
import re

from onlyrunes.core.player import Player
from onlyrunes.core.tables import HANDLERS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.saves import serialize
from onlyrunes.web.actions import HOME_LISTS
from onlyrunes.web.suggest import command_pool
from onlyrunes.web.verbs import COMBAT_VERBS, READ_ONLY, SETTINGS, canonical_verb

_REFUSAL = re.compile(
    r"\s*(There's no |No such |No one by that name"
    r"|Nothing you carry matches|Examine what)"
)


def progress(p: Player) -> str:
    """What a successful command changes, without what time changes."""
    d = serialize(p)
    for k in (
        "actions",
        "hp",
        "run_energy",
        "spec_energy",
        "achievements",
        "tips_seen",
        "seen",
        "owned",
    ):
        d.pop(k, None)
    foe = p.combat
    return json.dumps(
        [d, foe is not None, p.auto is not None, p.poison], sort_keys=True, default=str
    )


def command_failed(
    p: Player, line: str, before: str, hp: int, fighting: bool, attempted: bool, text: str
) -> bool:
    parts = line.split()
    if not parts:
        return False
    verb = parts[0].lower()
    if fighting:
        if verb in ("eat", "pray", "drink"):
            return progress(p) == before and len(parts) > 1
        return (
            verb not in COMBAT_VERBS
            and verb not in HANDLERS
            and not verb.isdigit()
            and verb not in ("a", "hit", "run", "escape")
        )
    if verb in ROOMS[p.location]["exits"] and progress(p) != before:
        return False
    base = canonical_verb(verb)
    if verb == "task" and len(parts) > 1:
        return progress(p) == before and "already among" not in text
    if verb in ("ava", "translate") and len(parts) == 1:
        return bool(_REFUSAL.match(strip_ansi(text).strip())) or "nothing to translate" in text
    if verb in HOME_LISTS and (len(parts) == 1 or verb.startswith("upgrade")):
        return bool(_REFUSAL.match(strip_ansi(text).strip())) or "No such" in text
    if base == "farm" and len(parts) > 1:
        return not attempted and progress(p) == before
    if verb == "hire" and len(parts) == 1:
        return "asks" not in text and "coins, once" not in text
    if verb == "ge" and len(parts) == 1:
        return not room_view(p).get("ge")
    if verb == "dummy":
        return "Hit chance" not in text
    if verb == "build" and len(parts) == 1:
        return p.location != "your_house"
    if verb in ("contract", "contracts"):
        return (
            len(parts) > 1
            and parts[1] != "shop"
            and progress(p) == before
            and "already" not in text
        )
    if verb == "auto":
        return len(parts) > 1 and not re.search(r" is (ON|OFF)", strip_ansi(text))
    if verb in ("slayerbuy", "rewards") and len(parts) == 1:
        return p.location != "edgeville"
    if verb in HANDLERS and base in READ_ONLY:
        lines = [x for x in strip_ansi(text).split("\n") if x.strip() and "===" not in x][:3]
        return any(_REFUSAL.match(x) for x in lines)
    if (
        attempted or p.hp < hp or progress(p) != before or "You equip the " in strip_ansi(text)
    ):  # already worn
        return False
    if base in SETTINGS and len(parts) > 1:  # already set that way
        return " ".join(parts[1:]).lower() not in {
            n for n, _note, ok in command_pool(p, base) if ok
        }
    return True

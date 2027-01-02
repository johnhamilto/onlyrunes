"""Did that command work? The box keeps your text when one fails.

Most commands do not report failure, so: one that should do something and changed
nothing has failed. The commands that only tell you things have rules of their own."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from onlyrunes.core.completions import completions
from onlyrunes.core.player import Player
from onlyrunes.core.tables import HANDLERS, ROOMS
from onlyrunes.core.term import HEADING, strip_ansi
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.saves import serialize
from onlyrunes.web.verbs import COMBAT_VERBS, READ_ONLY, SETTINGS, canonical_verb

_REFUSAL = re.compile(
    r"\s*(There's no |No such |No one by that name"
    r"|Nothing you carry matches|Examine what)"
)
#: what every command changes, because time passes
_TIME = ("actions", "hp", "run_energy", "spec_energy", "achievements", "tips_seen", "seen", "owned")


def progress(p: Player) -> str:
    """What a successful command changes, without what time changes."""
    d = serialize(p)
    for key in _TIME:
        d.pop(key, None)
    foe = p.combat
    return json.dumps(
        [d, foe is not None, p.auto is not None, p.poison, p.trail, p.contest],
        sort_keys=True,
        default=str,
    )


@dataclass
class Attempt:
    """A command that has just run, and how things were before it."""

    p: Player
    line: str
    before: str  # progress() before it
    hp: int
    attempted: bool  # it got as far as trying something
    text: str  # what it printed

    def __post_init__(self) -> None:
        self.words = self.line.split()
        self.verb = self.words[0].lower() if self.words else ""
        self.base = canonical_verb(self.verb)
        self.bare = len(self.words) == 1
        self.text = strip_ansi(self.text)

    @property
    def changed(self) -> bool:
        return progress(self.p) != self.before

    @property
    def refused(self) -> bool:
        return bool(_REFUSAL.match(self.text.strip()))


#: verb -> (whether the rule is about this form of it, whether it failed)
Rule = tuple[Callable[[Attempt], bool], Callable[[Attempt], bool]]


def _always(_a: Attempt) -> bool:
    return True


def _bare(a: Attempt) -> bool:
    return a.bare


def _with_words(a: Attempt) -> bool:
    return not a.bare


def _contract_failed(a: Attempt) -> bool:
    return not a.bare and a.words[1] != "shop" and not a.changed and "already" not in a.text


_RULES: dict[str, Rule] = {
    "task": (_with_words, lambda a: not a.changed and "already among" not in a.text),
    "ava": (_bare, lambda a: a.refused or "nothing to translate" in a.text),
    "translate": (_bare, lambda a: a.refused or "nothing to translate" in a.text),
    "farm": (_with_words, lambda a: not a.attempted and not a.changed),
    "patches": (_with_words, lambda a: not a.attempted and not a.changed),
    "hire": (_bare, lambda a: "asks" not in a.text and "coins, once" not in a.text),
    "ge": (_bare, lambda a: not room_view(a.p).get("ge")),
    "dummy": (_always, lambda a: "Hit chance" not in a.text),
    "build": (_bare, lambda a: a.p.location != "your_house"),
    "contract": (_always, _contract_failed),
    "contracts": (_always, _contract_failed),
    "auto": (_always, lambda a: not a.bare and not re.search(r" is (ON|OFF)", a.text)),
    "slayerbuy": (_bare, lambda a: a.p.location != "edgeville"),
    "rewards": (_bare, lambda a: a.p.location != "edgeville"),
    **{
        verb: (
            lambda a: a.bare or a.verb.startswith("upgrade"),
            lambda a: a.refused or "No such" in a.text,
        )
        for verb in ("upgrades", "upgrade", "mount", "dungeon", "portal")
    },
}


def _failed_in_a_fight(a: Attempt) -> bool:
    if a.verb in ("eat", "pray", "drink"):
        return not a.changed and not a.bare
    return not (
        a.verb in COMBAT_VERBS
        or a.verb in HANDLERS
        or a.verb.isdigit()
        or a.verb in ("a", "hit", "run", "escape")
    )


def _nothing_happened(a: Attempt) -> bool:
    if HEADING in a.text:  # it printed a list, such as 'pray' alone
        return False
    if a.attempted or a.p.hp < a.hp or a.changed or "You equip the " in a.text:  # already worn
        return False
    if a.base in SETTINGS and not a.bare:  # already set that way
        choices = {name for name, _note, ok in completions(a.p, a.base) or [] if ok}
        return " ".join(a.words[1:]).lower() not in choices
    return True


def command_failed(a: Attempt, fighting: bool) -> bool:
    if not a.words:
        return False
    if fighting:
        return _failed_in_a_fight(a)
    if a.verb in ROOMS[a.p.location]["exits"] and a.changed:
        return False
    applies, failed = _RULES.get(a.verb, (None, None))
    if applies and failed and applies(a):
        return failed(a)
    if a.verb in HANDLERS and a.base in READ_ONLY:
        lines = [x for x in a.text.split("\n") if x.strip() and "===" not in x][:3]
        return any(_REFUSAL.match(x) for x in lines)
    return _nothing_happened(a)

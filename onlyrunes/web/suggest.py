"""Suggestions for one command as it is typed: colours, what can follow, a hint.

The result is {spans, suggest, hint, ghost}. The spans join back to the exact text, each
with a kind that the page colours: verb, key, ok, part (not finished), warn, bad, num."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from typing import Any

import onlyrunes.web.completions  # noqa: F401  (registers what follows each command)
from onlyrunes.core.completions import Offer, completions
from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BATCHABLE, HANDLERS, ITEMS, ROOMS, SHOPS
from onlyrunes.systems.economy.shops import resale
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.web.status import HIDDEN_VERBS
from onlyrunes.web.verbs import COMBAT_VERBS, VERB_HELP, VERB_PLACE, canonical_verb

Span = tuple[int, int, str]  # from, to, kind
Result = dict[str, Any]
TRADES = ("ge buy", "ge sell", "buy", "sell")
FROM_PACK = ("ge sell", "sell", "drop", "deposit", "equip", "eat", "drink")


def _amounts_for(verb: str) -> tuple[bool, bool, bool]:
    """(takes a number, takes 'all', amount may come first)"""
    if verb in BATCHABLE:
        return True, True, True
    if verb in ("ge sell", "drop", "deposit", "withdraw", "fight"):
        return True, True, False
    return verb in ("ge buy", "buy", "sell"), False, False


@dataclass
class Line:
    """The text in the box, and what has been understood of it so far."""

    p: Player
    text: str
    spans: list[Span] = field(default_factory=list)
    start: int = 0  # where the first word begins and ends
    end: int = 0
    known: bool = True  # is the first word a command here?

    def __post_init__(self) -> None:
        self.low = self.text.lower()
        self.fighting = self.p.combat is not None
        self.exits: dict[str, str] = ROOMS[self.p.location]["exits"]
        self.start = len(self.low) - len(self.low.lstrip())
        self.verb = (self.low.split() or [""])[0]
        self.end = self.start + len(self.verb)
        self.base = canonical_verb(self.verb)
        if self.fighting:
            self.known = self.verb in COMBAT_VERBS or self.verb in HANDLERS
        else:
            self.known = self.is_exit or self.verb in HANDLERS
        place = VERB_PLACE.get(self.base) if self.known and not self.fighting else None
        #: the kind of place this command needs and that is not here
        self.missing = place[1] if place and not place[0](self.p, room_view(self.p)) else ""
        if self.start:
            self.spans.append((0, self.start, ""))

    @property
    def is_exit(self) -> bool:
        return self.verb in DIRECTIONS or self.verb in self.exits

    def words(self, start: int) -> list[tuple[int, int]]:
        return [(m.start() + start, m.end() + start) for m in re.finditer(r"\S+", self.low[start:])]

    def result(
        self, offers: list[Offer], base: str, hint: str, more: str = "", ghost: bool = True
    ) -> Result:
        """`base` is the text that the offers replace; `more` follows each of them."""
        rows = [[base + name + more, name, bool(ok)] for name, _note, ok in offers[:8]]
        first = str(rows[0][0]) if rows else ""
        faded = ""
        if (
            ghost
            and not self.low[-1:].isspace()
            and first.startswith(self.low)
            and first.strip() != self.low.strip()
        ):
            faded = first[len(self.low) :].rstrip()
        return {
            "spans": [[self.text[a:b], kind] for a, b, kind in self.spans if b > a],
            "suggest": rows,
            "hint": hint,
            "ghost": faded,
        }


def suggest(p: Player, text: str) -> Result:
    whole = " ".join(text.lower().split())
    exits = ROOMS[p.location]["exits"]
    if " " in whole and whole in exits:  # 'frozen door'
        return {
            "spans": [[text, "verb"]],
            "suggest": [],
            "hint": "Go to " + ROOMS[exits[whole]]["name"],
            "ghost": "",
        }
    line = Line(p, text)
    if not line.verb:
        return {"spans": [], "suggest": [], "hint": "", "ghost": ""}
    if line.end == len(line.low):
        return _suggest_verb(line)
    line.spans.append(
        (line.start, line.end, "warn" if line.missing else "verb" if line.known else "bad")
    )
    if not line.known:
        line.spans.append((line.end, len(text), ""))
        return line.result([], "", "Not a command")
    if line.base == "ge":
        return _suggest_exchange(line)
    return _suggest_rest(line, line.base, line.end, line.end)


# ---- still typing the first word -----------------------------------------------------
def _verbs(line: Line) -> list[Offer]:
    if line.fighting:
        return [(v, VERB_HELP.get(v, ""), True) for v in COMBAT_VERBS]
    first = [v for v in VERB_HELP if v in HANDLERS]
    others = sorted(set(HANDLERS) - HIDDEN_VERBS - set(first) - {"?"})
    return (
        [(e, "Go to " + ROOMS[to]["name"], True) for e, to in line.exits.items() if to in ROOMS]
        + [(v, VERB_HELP[v], True) for v in first]
        + [(v, "", True) for v in others]
    )


def _one_name_each(line: Line, hits: list[Offer]) -> list[Offer]:
    """An alias suggests its main name only once ('inv' -> inventory)."""
    by_name: dict[str, Offer] = {}
    for offer in hits:
        by_name.setdefault(offer[0] if line.fighting else canonical_verb(offer[0]), offer)
    return list(by_name.values())


def _verb_hint(line: Line) -> str:
    if line.verb in line.exits and line.exits[line.verb] in ROOMS and not line.fighting:
        return "Go to " + str(ROOMS[line.exits[line.verb]]["name"])
    return f"No {line.missing} here" if line.missing else VERB_HELP.get(line.base, "")


def _suggest_verb(line: Line) -> Result:
    verbs = _verbs(line)
    hits = [v for v in verbs if v[0].startswith(line.verb) and v[0] != line.verb]
    short = _one_name_each(line, hits)
    before = line.low[: line.start]
    if not line.known:
        line.spans.append((line.start, line.end, "part" if hits else "bad"))
        hint = short[0][1] if len(short) == 1 else ""
        if not short:
            close = difflib.get_close_matches(line.verb, [v[0] for v in verbs], 1, 0.65)
            short = [v for v in verbs if v[0] in close][:1]
            hint = "Not a command" + (f". Did you mean {close[0]}?" if close else "")
        return line.result(short, before, hint)
    line.spans.append((line.start, line.end, "warn" if line.missing else "verb"))
    hint = _verb_hint(line)
    if len(line.verb) == 1 or line.base == "inventory" or line.is_exit:
        return line.result(short, before, hint, ghost=False)
    # a complete verb: show what can follow it
    follow = sorted(completions(line.p, line.base) or [], key=lambda offer: not offer[2])[:6]
    result = line.result(follow, line.low.rstrip() + " ", hint, ghost=False)
    result["suggest"] += [[before + v[0], v[0], True] for v in short][: 8 - len(follow)]
    return result


# ---- the rest of the command ----------------------------------------------------------
def _suggest_exchange(line: Line) -> Result:
    """'ge' takes 'buy' or 'sell' before the item."""
    words = line.words(line.end)
    start, end = words[0] if words else (len(line.low), len(line.low))
    word = line.low[start:end]
    line.spans.append((line.end, start, ""))
    if word in ("buy", "sell") and len(line.low) > end:
        line.spans.append((start, end, "key"))
        return _suggest_rest(line, "ge " + word, end, end)
    hits = [c for c in completions(line.p, "ge") or [] if c[0].startswith(word)]
    kind = "key" if word in ("buy", "sell") else "part" if hits else "bad"
    line.spans.append((start, len(line.text), kind))
    return line.result(
        [c for c in hits if c[0] != word],
        line.low[:start] if word else line.low[: line.end] + " ",
        "No Grand Exchange here"
        if line.missing
        else "ge buy <item> [n]  or  ge sell <item> [n|all]",
        " ",
    )


@dataclass
class Rest:
    """What follows the command: a name, and perhaps an amount before or after it."""

    name: str
    start: int
    end: int
    amount: str = ""
    amount_at: tuple[int, int] | None = None


def _read_rest(line: Line, verb: str, start: int, pool: list[Offer]) -> Rest:
    number, everything, leading = _amounts_for(verb)
    words = line.words(start)

    def word(at: tuple[int, int]) -> str:
        return line.low[slice(*at)]

    def is_amount(w: str) -> bool:
        return (number and w.isdigit()) or (everything and w == "all")

    at = None
    if (
        words
        and is_amount(word(words[0]))
        and (leading or (verb == "ge sell" and word(words[0]) == "all"))
    ):
        at = words.pop(0)
    elif (
        len(words) > 1
        and is_amount(word(words[-1]))
        and " ".join(map(word, words)) not in {offer[0] for offer in pool}
    ):
        at = words.pop()
    if words:
        first, last = words[0][0], words[-1][1]
    else:
        first = last = at[1] if at and at[1] >= len(line.low) else len(line.low)
    return Rest(" ".join(line.low[first:last].split()), first, last, word(at) if at else "", at)


def _suggest_rest(line: Line, verb: str, start: int, cursor: int) -> Result:
    pool = completions(line.p, verb)
    if pool is None:
        line.spans.append((start, len(line.text), ""))
        return line.result([], "", VERB_HELP.get(verb, ""))
    rest = _read_rest(line, verb, start, pool)
    exact = next((offer for offer in pool if offer[0] == rest.name), None)
    hits = [offer for offer in pool if rest.name in offer[0]]
    kind = "ok" if exact and exact[2] else "warn" if exact else "part" if hits else "bad"
    if verb == "inventory":  # a filter: every word must match
        exact = None
        hits = [offer for offer in pool if all(w in offer[0] for w in rest.name.split())]
        kind = "ok" if hits else "bad"
        plural = "s" * (len(hits) != 1)
        hint, short = (
            (f"{len(hits)} matching item type{plural}" if hits else "Nothing you carry matches"),
            False,
        )
    else:
        hint, short = _hint(line.p, verb, rest, exact, hits, pool)
    hits.sort(key=lambda offer: (not offer[2], not offer[0].startswith(rest.name)))
    marks: list[Span] = [(rest.start, rest.end, kind)] if rest.name else []
    if rest.amount_at:
        marks.append((*rest.amount_at, "warn" if short else "num"))
    for a, b, mark in sorted(marks):
        line.spans += [(cursor, a, ""), (a, b, mark)]
        cursor = b
    line.spans.append((cursor, len(line.text), ""))
    if line.missing:
        hint = f"No {line.missing} here" + (f". {hint}" if hint else "")
    return _offer_rest(line, verb, rest, exact, hits, hint)


def _offer_rest(
    line: Line, verb: str, rest: Rest, exact: Offer | None, hits: list[Offer], hint: str
) -> Result:
    number, everything, _leading = _amounts_for(verb)
    if exact:  # the name is complete: offer amounts
        if rest.amount or not number:
            return line.result([], "", hint)
        amounts = (["all"] if everything else []) + ["5", "10"]
        if verb in ("ge buy", "buy"):
            amounts = ["5", "10", "100"]
        return line.result(
            [(n, "", True) for n in amounts], line.low[: rest.end].rstrip() + " ", hint, ghost=False
        )
    before = line.low[: rest.start] if rest.name else line.low.rstrip() + " "
    if rest.amount_at and rest.amount_at[0] > rest.start:  # keep an amount typed after the name
        return line.result(hits, before, hint, " " + rest.amount, ghost=False)
    return line.result(hits, before, hint, ghost=bool(rest.name) and verb != "inventory")


def _hint(
    p: Player, verb: str, rest: Rest, exact: Offer | None, hits: list[Offer], pool: list[Offer]
) -> tuple[str, bool]:
    """(the hint, whether the amount is more than you can pay for or have)"""
    ranked = sorted(hits, key=lambda offer: (not offer[2], not offer[0].startswith(rest.name)))
    one = exact or (ranked[0] if rest.name and len(hits) == 1 else None)
    if one:
        hint, short = one[1], False
        if rest.amount and verb in TRADES:
            hint, short = _trade_hint(p, verb, one[0], rest.amount)
        return (f"{one[0]}: {hint}" if not exact and hint else hint), short
    if not hits and rest.name in ITEMS and verb in FROM_PACK:
        return (
            f"You can't {verb} that" if p.count(rest.name) else f"You don't have any {rest.name}"
        ), False
    if not pool:
        return "Nothing here for that", False
    if not hits:
        return "No match", False
    if rest.name:
        return f"{len(hits)} matches", False
    return VERB_HELP.get(verb.split()[0], ""), False


def _trade_hint(p: Player, verb: str, item: str, amount: str) -> tuple[str, bool]:
    held = p.count(item)
    n = held if amount == "all" else int(amount)
    each = {
        "buy": lambda: SHOPS.get(ROOMS[p.location].get("shop"), {}).get(item, 0),
        "sell": lambda: max(1, int(ITEMS.get(item, {}).get("value", 1) * 0.4)),
        "ge sell": lambda: resale(item),
        "ge buy": lambda: ITEMS[item]["value"],
    }[verb]()
    if verb in ("buy", "ge buy"):
        return f"Costs {each * n:,}. You have {p.coins:,} coins", each * n > p.coins
    if n > held:
        return f"You only have {held:,}", True
    return f"Sells {n:,} for {each * n:,}", False

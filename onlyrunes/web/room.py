"""The room as the page tells it: the words for what is here can be tapped.

Each thing in the room is linked to the first words that name it in the description. What
the description leaves out follows in a line of its own, so everything can be reached."""

from __future__ import annotations

import re
from collections.abc import Callable

from onlyrunes.core.buttons import Group, buttons_here
from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, ROOMS
from onlyrunes.core.term import HEADING, MAP, an, link, mark, paint, say, session
from onlyrunes.systems.combat.foes import the
from onlyrunes.systems.world.look import counts_here, describe_room
from onlyrunes.systems.world.maps import region_name, show_automap, show_compass
from onlyrunes.web.lists import listed

Span = tuple[int, int]
#: a command in brackets, as the descriptions mention them: ('course')
_HINT = re.compile(r"\s*\((?:type )?'([^']+)'\)")


def _spellings(word: str) -> list[str]:
    """The word and its plural, or its singular."""
    if word.endswith("y"):
        return [word, word[:-1] + "ies"]
    if word.endswith("man"):
        return [word, word[:-3] + "men"]
    if word.endswith("s"):
        return [word, word[:-1]]
    return [word, word + "s", word + "es"]


def _find(text: str, names: tuple[str, ...], taken: list[Span]) -> Span | None:
    """Where the description first says one of these, in words that nothing else has."""
    for name in names:
        for word in _spellings(name):
            for found in re.finditer(rf"(?<![\w'-]){re.escape(word)}(?![\w-]|'\w)", text, re.I):
                if all(found.end() <= start or found.start() >= end for start, end in taken):
                    return found.span()
    return None


def _without_hints(desc: str, groups: list[Group], exits: dict[str, str]) -> str:
    """Leave out the commands in brackets that a link now stands for."""
    known = {word.split()[0] for g in groups for _t, word in _pairs(g)} | set(exits)

    def keep(found: re.Match[str]) -> str:
        return "" if found[1].split()[0] in known or found[1] in known else found[0]

    return _HINT.sub(keep, desc)


def _pairs(group: Group) -> list[tuple[str, str]]:
    return [(b, b) if isinstance(b, str) else b for b in group.buttons]


def weave(desc: str, groups: list[Group], exits: dict[str, str]) -> tuple[str, list[Group]]:
    """(the description with its links, the things that it does not name)"""
    text = _without_hints(desc, groups, exits)
    taken: list[Span] = []
    links: list[tuple[Span, str, str, str]] = []
    left = sorted(groups, key=lambda g: -len(g.name))  # 'magic tree' before 'tree'
    for names in (lambda g: (g.name,), lambda g: g.words):
        for group in list(left):
            at = _find(text, names(group), taken)
            if at:
                taken.append(at)
                links.append((at, group.kind, f"here:{group.name}", group.note))
                left.remove(group)
    for way in exits:
        at = None if way in DIRECTIONS.values() else _find(text, (way,), taken)
        if at:
            taken.append(at)
            links.append((at, "go", f"way:{way}", ""))
    for (start, end), kind, target, note in sorted(links, key=lambda one: -one[0][0]):
        words = link(text[start:end], kind, target) + (f" ({note})" if note else "")
        text = text[:start] + words + text[end:]
    return text, [group for group in groups if group in left]


def _named(group: Group) -> str:
    foe = MONSTERS.get(group.name, {})
    if foe.get("boss"):  # 'Porazdir' and 'the kraken'
        called = the({**foe, "name": group.name})
        return link(called, group.kind, f"here:{group.name}")
    first, *_rest = name = group.name.split()
    plain = group.name.islower() and first not in ("the", "a", "your", "wave")
    article = an(name[0]).split()[0] + " " if plain and not name[-1].endswith("s") else ""
    words = article + link(group.name, group.kind, f"here:{group.name}")
    return f"{words} ({group.note})" if group.note else words


def _ways(exits: dict[str, str]) -> str:
    """'North to Varrock Palace, east to East Varrock.'"""
    compass = [way for way in DIRECTIONS.values() if way in exits]
    ways = list(dict.fromkeys([*compass, *exits]))
    told = []
    for n, way in enumerate(ways):
        words = way if n else way[0].upper() + way[1:]
        told.append(f"{link(words, 'go', f'way:{way}')} to {ROOMS[exits[way]]['name']}")
    return listed(told, last=" and ") + "."


_SIDES = {"north": "↑\u00a0{}", "west": "←\u00a0{}", "east": "{}\u00a0→", "south": "↓\u00a0{}"}


def compass(p: Player) -> list[str]:
    """The mini-map's lines: where you are, and what lies on each side."""
    here, region = ROOMS[p.location], region_name(p.location)
    known = region in here["name"]
    lines = [f"here\t{here['name']}" + ("" if known else f"\t{region}")]
    for side, arrow in _SIDES.items():
        if side in here["exits"]:
            words = arrow.format(ROOMS[here["exits"][side]]["name"])
            lines.append(f"{side}\t{link(words, 'go', f'way:{side}')}")
    return [mark(MAP) + line for line in lines]


@show_compass.around
def _compass_on_the_page(inner: Callable[[Player], None], /, p: Player) -> None:
    if not session.web:
        inner(p)
        return
    print("\n".join(compass(p)))
    others = {way: to for way, to in ROOMS[p.location]["exits"].items() if way not in _SIDES}
    if others:
        say(_ways(others))


@describe_room.around
def _look_on_the_page(inner: Callable[[Player], None], /, p: Player) -> None:
    if not session.web:
        inner(p)
        return
    room, groups = ROOMS[p.location], buttons_here(p)
    text, left = weave(room["desc"], groups, room["exits"])
    print("\n" + mark(HEADING) + paint(room["name"], "gold", "bold"))
    say(text)
    if left:
        say("Also here: " + listed([_named(g) for g in left]) + ".")
    for line in counts_here(p, room):
        say(line, "grey")
    if p.automap == "off":
        say(_ways(room["exits"]))
    show_automap(p)

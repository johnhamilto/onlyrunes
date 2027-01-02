"""What the hunting grounds offer: traps, falcons, bird houses and tracks."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Button, Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.systems.skills.birdhouses import (
    BIRD_HOUSES,
    BIRDHOUSE_ROOM,
    SPOTS,
    can_build,
    house_left,
)
from onlyrunes.systems.skills.falconry import FALCON_ROOM, FALCONRY, GLOVE
from onlyrunes.systems.skills.herbiboar import HERBIBOAR_ROOM, TRACKS
from onlyrunes.systems.skills.hunter import HUNT, prey_here
from onlyrunes.systems.skills.trails import choices, on_trail


def _sprung(p: Player) -> int:
    here = [t for t in p.traps.values() if HUNT[t["creature"]].ground == p.location]
    return sum(p.actions - t["at"] >= HUNT[t["creature"]].spring for t in here)


@room_buttons(order=35)
def _traps(p: Player) -> Iterator[Group]:
    here = prey_here(p.location)
    if not here or not p.members:
        return
    ready = _sprung(p)
    if p.traps:
        yield Group("your traps", "thing", ["check"], f"{ready} sprung" if ready else "waiting")
    for name, prey in here.items():
        if p.lvl("hunter") >= prey.level:
            crowd = (f"{name}s", f"{name.split(' ')[-1]}s", name.split(" ")[-1])
            yield Group(name, "npc", [f"settrap {name}", f"settrap {name} all"], words=crowd)


@room_buttons(order=36)
def _falcons(p: Player) -> Iterator[Group]:
    if p.location != FALCON_ROOM or not p.has(GLOVE):
        return
    can = [k for k, v in FALCONRY.items() if p.lvl("hunter") >= v[0]]
    buttons = [f"falcon {k}" for k in reversed(can)]
    if can:
        yield Group("kebbits", "npc", [*buttons[:1], f"{buttons[0]} all", *buttons[1:]])


@room_buttons(order=37)
def _bird_houses(p: Player) -> Iterator[Group]:
    if p.location != BIRDHOUSE_ROOM or not p.members:
        return
    full = sum(not house_left(p, house) for house in p.birdhouses)
    buttons: list[Button] = [("empty bird houses", "birdhouse")] if full else []
    if len(p.birdhouses) < SPOTS:
        logs = [i for i in BIRD_HOUSES if can_build(p, i) and p.has(i)]
        buttons += [f"birdhouse {i} all" for i in reversed(logs)]
    note = f"{full} full" if full else f"{len(p.birdhouses)} of {SPOTS} up"
    yield Group("bird houses", "thing", buttons or ["birdhouse"], note, ("Four posts", "posts"))


@room_buttons(order=5)
def _tracks(p: Player) -> Iterator[Group]:
    if p.location != HERBIBOAR_ROOM or p.lvl("hunter") < 80:
        return
    if on_trail(p, TRACKS):
        yield Group("tracks", "thing", [(c, f"track {c}") for c in choices(p)])
    else:
        yield Group("tracks", "thing", ["track"])

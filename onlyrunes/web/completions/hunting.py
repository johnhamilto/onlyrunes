"""What can follow the commands for hunting."""

from __future__ import annotations

from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player
from onlyrunes.systems.skills.birdhouses import BIRD_HOUSES
from onlyrunes.systems.skills.falconry import FALCONRY, GLOVE
from onlyrunes.systems.skills.hunter import HUNT, prey_here
from onlyrunes.systems.skills.trails import choices
from onlyrunes.web.completions.wording import recipe


@completes("settrap")
def _settrap(p: Player, _verb: str) -> list[Offer]:
    here = prey_here(p.location) or HUNT
    return [(n, *recipe(p, "hunter", h.level, {h.trap: 1}, h.xp)) for n, h in here.items()]


@completes("falcon")
def _falcon(p: Player, _verb: str) -> list[Offer]:
    return [(n, *recipe(p, "hunter", v[0], {GLOVE: 1}, v[1])) for n, v in FALCONRY.items()]


@completes("birdhouse")
def _birdhouse(p: Player, _verb: str) -> list[Offer]:
    return [
        (logs, *recipe(p, "hunter", v[2], {logs: 1}, v[3]))
        for logs, v in BIRD_HOUSES.items()
        if p.lvl("crafting") >= v[0]
    ]


@completes("track", "maze")
def _track(p: Player, _verb: str) -> list[Offer]:
    return [(choice, "", True) for choice in choices(p)]

"""What the Wintertodt's prison offers: a round to start, and its moves."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.buttons import Button, Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.wintertodt.moves import in_round, moves
from onlyrunes.systems.wintertodt.round import PRISON


@room_buttons(order=1)
def _wintertodt(p: Player) -> Iterator[Group]:
    if p.location != PRISON:
        return
    if not in_round(p):
        yield Group("the Wintertodt", "npc", ["wintertodt"], words=("WINTERTODT",))
        return
    buttons: list[Button] = [*moves(p)]
    food = next(iter(foods_carried(p)), None)
    if food:
        buttons.insert(3, f"eat {food}")
    yield Group("the Wintertodt", "npc", buttons, words=("WINTERTODT",))

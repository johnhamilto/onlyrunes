"""The 'search' command. What it finds is registered by the quests."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import say
from onlyrunes.systems.quests.searching import search_room


@command("search")
def cmd_search(p: Player, _a: str) -> None:
    if not search_room(p):
        say("You find nothing of interest.")

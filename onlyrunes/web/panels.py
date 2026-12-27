"""The commands that open a list over the page: `lookup`, `buttons` and `button`.

page/js answers them itself. They are registered so that they complete and are known."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import say


@command("lookup", "buttons", "button")
def cmd_panel(_p: Player, _a: str) -> None:
    say("That opens on the page, not here.")

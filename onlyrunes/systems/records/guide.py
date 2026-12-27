"""Item guide: where an item comes from, how it is made, what it is for."""

from __future__ import annotations

from onlyrunes.core.hooks import Event
from onlyrunes.core.parsing import ASKED, resolve_named
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import say

# Shown by 'examine', by 'use <item>' and in the Look Up panel. guide_entries.py writes the lines.
_GUIDE: dict[str, dict[str, list[str]]] = {}  # filled the first time an item is asked for


class ItemGuide:
    """item -> how to get it, make it and use it, a line for each way."""

    def __init__(self) -> None:
        self.rows: dict[str, dict[str, list[str]]] = {
            i: {"get": [], "make": [], "use": []} for i in ITEMS
        }

    def put(self, item: str, part: str, text: str) -> None:
        if item in self.rows and text not in self.rows[item][part]:
            self.rows[item][part].append(text)


#: Listeners write their rows. The order they are told in is the order shown.
guide_rows: Event[[ItemGuide]] = Event()


def _item_guide(item: str) -> dict[str, list[str]]:
    if not _GUIDE:
        guide = ItemGuide()
        guide_rows(guide)
        _GUIDE.update(guide.rows)
    return _GUIDE.get(item, {})


_GUIDE_TITLES = (("get", "Get it"), ("make", "Make it"), ("use", "Use it"))


def guide_lines(item: str, only: str | None = None, most: int = 8) -> list[tuple[str, str]]:
    """[("Get it", how), ...] for the panel and for 'examine'."""
    g = _item_guide(item)
    out: list[tuple[str, str]] = []
    for part, title in _GUIDE_TITLES:
        rows = g[part]
        if only and part != only:
            continue
        if part == "use" and not rows:
            rows = ["nothing but selling it"]
        for row in rows[:most]:
            out.append((title, row))
        if len(rows) > most:
            out.append((title, f"and {len(rows) - most} more"))
    return out


def say_guide(item: str, only: str | None = None) -> None:
    last = None
    for title, row in guide_lines(item, only):
        if title != last:
            say(f"  {title}:", "gold")
        last = title
        say(f"   - {row}", "white")


@command("use")
def cmd_use(p: Player, arg: str) -> None:
    want = arg.strip().lower()
    if not want:
        say("Use what? 'use <item>' lists what an item is for.", "grey")
        return
    item = want if want in ITEMS else resolve_named(want, p.inventory)
    if item is ASKED:
        return
    if not item:
        item = resolve_named(want, ITEMS)
        if item is ASKED:
            return
    if not item:
        say(f"No such item: {want}.")
        return
    say(f"{item} (you have {p.count(item):,})", "bwhite")
    say_guide(item, "use")

"""The page's look-up lists: every item, monster and skill."""

from __future__ import annotations

import json

from onlyrunes.core.tables import ITEMS, MONSTERS, ROOMS
from onlyrunes.core.xp import SKILLS
from onlyrunes.web.lookup import web_lookup


def test_everything_is_listed():
    d = json.loads(web_lookup())
    assert len(d["items"]) == len(ITEMS) - 1, "every item listed"
    placed = {m for r in ROOMS.values() for m in r.get("monsters") or []}
    assert {m[0] for m in d["monsters"]} == placed & set(MONSTERS), "placed monsters listed"
    listed = {s for k in d["skills"] for s in k.split(", ")}
    assert listed == set(SKILLS) - {"hitpoints"}, f"every trainable skill: {set(SKILLS) ^ listed}"
    assert all(len(r) == 4 and r[2] > 0 for _n, rows in d["skills"].values() for r in rows), (
        "rows complete"
    )

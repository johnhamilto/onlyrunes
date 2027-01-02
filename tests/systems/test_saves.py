"""Saves made before the refactor load, keep every value, and save back the same."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from onlyrunes.core.belongings import Belonging
from onlyrunes.web.api import player_from_json, player_to_json

SAVES = sorted((Path(__file__).parents[1] / "golden" / "saves").glob("*.json"))
# where a loaded player keeps what the save calls by another name
FIELDS = {"equipped_prayers": "active_prayers"}
# the save lists these in order; the player holds sets
SETS = {"seen", "owned"}


@pytest.fixture(params=SAVES, ids=lambda path: path.stem)
def text(request):
    return request.param.read_text()


def _complete(saved):
    """These players were given things by hand; loading notes that they own them."""
    worn = [item for item in saved["equipment"].values() if item]
    held = {*saved["owned"], *saved["inventory"], *saved["bank"], *worn, *saved["log_first"]}
    saved = {"birdhouses": [], **saved, "owned": sorted(held)}
    if "toa" in saved:  # the first raid's record had a field of its own
        old = saved.pop("toa")
        saved["raids"] = {"toa": old} if old else {}
    return saved


def test_there_are_saves_to_try():
    assert len(SAVES) == 15


def test_loading_keeps_every_value(text):
    saved, p = _complete(json.loads(text)), player_from_json(text)
    for key, value in saved.items():
        if key != "v":
            loaded = vars(p)[FIELDS.get(key, key)]
            if isinstance(loaded, Belonging):
                loaded = loaded.to_save()
            assert loaded == (set(value) if key in SETS else value), key


def test_saving_back_gives_the_same(text):
    saved_back = player_to_json(player_from_json(text))
    assert json.loads(saved_back) == _complete(json.loads(text))
    assert player_to_json(player_from_json(saved_back)) == saved_back, "nor does a second trip"

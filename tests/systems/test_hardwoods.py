"""Teak and mahogany, and what the sawmill makes of them."""

from __future__ import annotations

import random

import pytest
from helpers import play_out, player

from onlyrunes.core.tables import ITEMS
from onlyrunes.systems.house.building import SAW

pytestmark = pytest.mark.usefixtures("in_browser")


def test_chopping_and_sawing():
    p = player("tai_bwo_wannai", 99, bronze_axe=1, coins=10000)
    random.seed(1)
    play_out(p, "chop teak all")
    play_out(p, "chop mahogany all")
    assert p.has("teak logs") and p.has("mahogany logs"), "teak and mahogany"
    n = p.count("mahogany logs")
    p.location = "sawmill"
    play_out(p, "saw mahogany logs all")
    assert p.count("mahogany plank") == min(n, 10000 // 375), f"hardwood planks: {p.inventory}"
    assert "level 35" in play_out(player("tai_bwo_wannai", 20, bronze_axe=1), "chop teak")[0], (
        "too low for teak"
    )


def test_sawing_is_no_money_machine():
    assert all(
        ITEMS[pl]["value"] - ITEMS[logs]["value"] - f <= 60 for logs, (pl, f) in SAW.items()
    ), "sawing never pays more than a small profit"

"""The page is told which commands failed; bad luck is not a failure."""

from __future__ import annotations

import pytest
from helpers import attempt, player

from onlyrunes.core.tables import ROOMS

pytestmark = pytest.mark.usefixtures("in_browser")


@pytest.mark.parametrize(
    "cmd",
    ["xyzzy", "ge sell gold bar", "smith x", "ge sell bar", "examine zzz", "mine", "inventory zzz"],
)
def test_it_failed(cmd):
    p = player("grand_exchange", mithril_bar=40, bronze_bar=5, bronze_sword=1)
    assert attempt(p, cmd)[1] is True, f"failed({cmd!r}) is True"


@pytest.mark.parametrize(
    "cmd",
    [
        "look",
        "inventory bar",
        "stats",
        "ge sell bronze bar",
        "",
        "style melee",
        "equip bronze sword",
        "examine bronze bar",
        "south",
    ],
)
def test_it_did_not_fail(cmd):
    p = player("grand_exchange", mithril_bar=40, bronze_bar=5, bronze_sword=1)
    assert attempt(p, cmd)[1] is False, f"failed({cmd!r}) is False"


def test_bad_luck_is_not_a_failure():
    forest = next(k for k, r in ROOMS.items() if "tree" in r.get("trees", []))
    p = player(forest)
    p.add("bronze axe")
    assert not any(attempt(p, "chop tree")[1] for _ in range(30)), (
        "an unlucky chop is not a failure"
    )

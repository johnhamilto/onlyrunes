"""Boss pets: found once, written in the log, and walking with you."""

from __future__ import annotations

import pytest
from helpers import player, quietly, rolls, send_flat

from onlyrunes.core.tables import MONSTERS, PETS
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_a_pet_is_found_once_and_follows():
    p = player("zulrah_shrine")
    with rolls(0.0):
        quietly(on_kill, p, "zulrah")
    with rolls(0.0):
        quietly(on_kill, p, "zulrah")
    assert p.count("pet snakeling") == 1 and "pet snakeling" in p.log_first, "one pet, in the log"
    send_flat(p, "pet snake")
    p = player_from_json(player_to_json(p))
    assert "Pet snakeling is with you" in send_flat(p, "look")[0], "it follows"
    assert "not a pet" in send_flat(p, "pet vorki")[0], "a pet you lack"


def test_every_pet_has_a_boss():
    assert all(MONSTERS[b].get("boss") for b in set(PETS) - {"wintertodt"}), (
        f"every pet has a boss: {[b for b in set(PETS) - {'wintertodt'} if not MONSTERS[b].get('boss')]}"
    )

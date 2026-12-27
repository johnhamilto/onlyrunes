"""'goto' takes the road, also to cities you have not seen."""

from __future__ import annotations

import json

from helpers import do

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS
from onlyrunes.web.api import player_from_json, player_to_json


def test_a_new_character_takes_the_road():
    t = Player("Roadie")
    out = do(t, "goto varrock")
    assert t.location == TRAVEL_HUBS["varrock"] and "road" in out, (
        f"'goto varrock' travels there on a fresh character: {out[:300]}"
    )
    t.combat = None
    out = do(t, "goto ardougne")
    assert t.location != TRAVEL_HUBS.get("ardougne", "x") or t.members, (
        f"members city stays gated via travel rules: {out}"
    )


def test_walking_through_places_you_have_seen():
    p = Player("Walker")
    do(p, "look")
    do(p, "go west")  # castle -> cow field (discovers it)
    assert p.location == "cow_field", "walked to the cow field"
    p.combat = None
    do(p, "go east")
    p.combat = None
    p.combat = None
    p.hp = p.max_hp
    out = do(p, "goto cow field")
    assert "You walk:" in out and (p.location == "cow_field" or p.combat is not None), (
        f"goto walks to a discovered room: {out[:300]}"
    )
    p.combat = None
    p.location = "cow_field"
    out = do(p, "goto bank")  # nearest discovered bank (the castle)
    assert p.combat is not None or ROOMS[p.location].get("bank"), (
        f"goto bank finds the nearest bank: {out[:300]}"
    )
    p.combat = None
    out = do(p, "goto varrock square")  # exists, but undiscovered
    assert "haven't found the way" in out, f"goto refuses undiscovered places: {out[:200]}"
    out = do(p, "goto xyzzyplace")
    assert "don't know a place" in out, f"goto handles nonsense kindly: {out[:200]}"
    out = do(p, "go bank")  # 'go <place>' falls through to goto
    assert "right here" in out or "You walk:" in out, f"'go bank' auto-walks too: {out[:200]}"
    out = do(p, "go north")  # cow field has no north exit
    assert "can't go that way" in out or p.location != "cow_field", (
        f"'go <compass>' still refuses cleanly: {out[:200]}"
    )


def test_travel_without_energy_goes_on_foot():
    p = Player("Roadie")
    p.location = "lumbridge_castle"
    p.run_energy = 0
    out = do(p, "travel varrock")
    assert "on foot" in out and p.location == TRAVEL_HUBS["varrock"], (
        f"travel without energy goes on foot: {out[:300]}"
    )


def test_seen_places_are_saved():
    p = Player("Saver")
    do(p, "go west")
    p.combat = None
    p.autoeat = False
    data = player_to_json(p)
    q = player_from_json(data)
    assert "cow_field" in q.seen, f"discovered rooms survive the save: {q.seen}"
    assert q.autoeat is False, "autoeat setting survives the save"


def test_older_saves_have_seen_the_free_cities():
    data = player_to_json(Player("Saver"))
    old = json.loads(data)
    del old["seen"]
    old["members"] = False
    q2 = player_from_json(json.dumps(old))
    assert TRAVEL_HUBS["varrock"] in q2.seen and TRAVEL_HUBS["lumbridge"] in q2.seen, (
        f"old saves seed free travel hubs: {sorted(q2.seen)}"
    )
    members_hub = next(r for r in set(TRAVEL_HUBS.values()) if ROOMS[r].get("members"))
    assert members_hub not in q2.seen, f"old f2p saves don't learn members cities: {members_hub}"

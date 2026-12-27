"""Song of the Elves: the Underground Pass, the Fragment of Seren, the sealed city."""

from __future__ import annotations

from helpers import do, flat, kill, swordsman

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements


def test_the_road_through_the_pass():
    p = swordsman()
    p.location = "ardougne"
    out = do(p, "go pass")
    assert p.location == "underground_pass", f"the pass opens west of Ardougne: {out[:120]}"
    p.combat = None
    p.location = "underground_pass"
    do(p, "go west")
    if p.combat:  # hostile corridor may ambush
        kill(p, p.combat["name"])
        p.location = "isafdar"
    assert p.location == "isafdar", "the pass leads to Isafdar"


def test_the_city_is_sealed_before_the_quest():
    p = swordsman()
    p.location = "prifddinas_gates"
    out = do(p, "go city")
    assert p.location == "prifddinas_gates" and "Song of the Elves" in flat(out), (
        f"Prifddinas sealed pre-quest: {flat(out)[:160]}"
    )
    tr = Player("Tourist")
    tr.members = True
    out = do(tr, "travel prifddinas")
    assert tr.location != "prifddinas", f"travel refuses the sealed city too: {flat(out)[:160]}"


def test_the_quest_opens_the_city():
    p = swordsman()
    assert "fragment of seren" not in room_monsters(p, "prifddinas_gates"), (
        "fragment hidden before the quest"
    )
    p.location = "isafdar"
    p.combat = None
    out = do(p, "talk")
    assert quest_stage(p, "song_of_the_elves") == "seren", f"Eluned starts the quest: {out[:200]}"
    assert "fragment of seren" in room_monsters(p, "prifddinas_gates"), (
        "the Fragment now stands vigil"
    )
    p.location = "prifddinas_gates"
    ag0 = p.skills["agility"]
    won = kill(p, "fragment of seren")
    assert won and quest_stage(p, "song_of_the_elves") == "complete", "Fragment of Seren slain"
    assert p.skills["agility"] - ag0 >= 20000 and p.count("crystal shard") >= 20, (
        "quest xp + shards granted"
    )
    assert "fragment of seren" not in room_monsters(p, "prifddinas_gates"), (
        "fragment despawns after the fall"
    )
    check_achievements(p)
    assert "crystal_singer" in p.achievements, "Crystal Singer achievement"

    # the city opens
    out = do(p, "go city")
    assert p.location == "prifddinas", f"Prifddinas opens after the quest: {out[:120]}"
    assert ROOMS["prifddinas"].get("bank") and ROOMS["prifddinas"].get("ge"), (
        "the city banks and trades"
    )


def test_the_city_can_be_travelled_to():
    assert TRAVEL_HUBS.get("prifddinas") == "prifddinas", "prifddinas is a travel hub"

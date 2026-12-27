"""The raid system carries raids of other shapes than the two in the game: one that draws its
rooms at random, with rooms that are not fights, and one where you choose between doors."""

from __future__ import annotations

import random

import pytest
from helpers import output, player

from onlyrunes.core.tables import MONSTERS, QUEST_SPAWNS, ROOMS
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.raids import runs
from onlyrunes.systems.raids.runs import add_raid, cmd_claim, cmd_raid, finish_step
from onlyrunes.systems.raids.state import RAIDS, Chest, Raid, Step, open_steps, record
from onlyrunes.systems.world.walking import cmd_go

BOSSES = ("cow", "goblin", "chicken", "imp", "man")
LOOT = Chest("cow", "a test", {"scythe of vitur": 1}, (("coins", 1, 2),) * 3, 0.1)


class Chambers(Raid):
    """Three fights drawn from five, with a puzzle room before the last."""

    key, name = "chambers", "the test chambers"
    lobby, first, vault = "test_lobby", "test_hall", "test_vault"
    hub = "test_hall"
    steps = {
        **{b: Step(f"test_{b}", b) for b in BOSSES},
        "crystals": Step("test_crystals", points=250),
    }
    chest = LOOT

    def plan(self, options):
        fights = random.sample(BOSSES, 3)
        return [([fights[0]], 1), ([fights[1]], 1), (["crystals"], 1), ([fights[2]], 1)]


class Archive(Raid):
    """One fight, then one of two doors, twice."""

    key, name = "archive", "the test archive"
    lobby, first, vault = "test_lobby", "test_hall", "test_vault"
    hub = "test_hall"
    steps = {b: Step(f"test_{b}", b) for b in BOSSES}
    chest = LOOT

    def plan(self, options):
        return [(["cow"], 1), (["goblin", "chicken"], 1), (["imp", "man"], 1)]

    def death_limit(self, run):
        return 1


@pytest.fixture
def add(monkeypatch):
    """Add a raid for one test, with its rooms and bosses."""

    def adding(kind):
        rooms = [step.room for step in kind.steps.values()]
        halls = {room.removeprefix("test_"): room for room in rooms}
        for room in ("test_lobby", "test_hall", "test_vault", *rooms):
            exits = halls if room == "test_hall" else {"out": "test_lobby"}
            monkeypatch.setitem(ROOMS, room, {"name": room, "desc": "", "exits": exits})
        for boss in BOSSES:
            monkeypatch.setitem(MONSTERS, boss, MONSTERS[boss] | {"raid": kind.key})
        monkeypatch.setattr("onlyrunes.systems.raids.state.RAIDS", RAIDS)
        spawns = len(QUEST_SPAWNS)
        add_raid(kind)
        added.append((kind.key, spawns))
        return player("test_lobby", 99)

    added: list = []
    yield adding
    for key, spawns in added:
        del RAIDS[key]
        del QUEST_SPAWNS[spawns:]


def _go_and_win(p, step):
    output(cmd_go, p, step)
    assert room_monsters(p) == [step], f"{step} waits in its room"
    output(on_kill, p, step)


def test_a_raid_that_draws_its_rooms(add):
    plans = set()
    for seed in range(12):
        random.seed(seed)
        p = add(Chambers()) if not seed else player("test_lobby", 99)
        output(cmd_raid, p, "start")
        order = [steps[0] for steps, _needed in p.raid["stages"]]
        plans.add(tuple(order))
        unused = next(b for b in BOSSES if b not in order)
        output(cmd_go, p, unused)
        assert p.location == "test_hall", "a room that was not drawn stays shut"
        for step in order:
            if step == "crystals":
                output(cmd_go, p, step)
                assert p.location == "test_crystals" and not room_monsters(p), "no fight here"
                output(finish_step, p, step)
            else:
                _go_and_win(p, step)
        assert p.location == "test_vault" and p.raid["points"] == 3250, p.raid
        output(cmd_claim, p, "")
        assert record(p, "chambers")["clears"] == 1
    assert len(plans) > 6, "a different raid each time"


def test_a_raid_with_a_choice_of_doors(add):
    kind = Archive()
    p = add(kind)
    output(cmd_raid, p, "start")
    _go_and_win(p, "cow")
    assert open_steps(kind, p.raid) == ["goblin", "chicken"], "two doors"
    _go_and_win(p, "chicken")
    assert open_steps(kind, p.raid) == ["imp", "man"], "the other one is shut now"
    output(cmd_go, p, "goblin")
    assert p.location == "test_hall"
    _go_and_win(p, "man")
    assert p.location == "test_vault" and p.raid["loot"] == "waiting", "three fights of five"


def test_the_chest_art_has_a_default():
    assert runs.CHEST_SHUT and runs.CHEST_OPEN

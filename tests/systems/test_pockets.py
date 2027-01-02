"""Richer pockets, the rogue outfit, the Rogues' Den, and the amulets of onyx and blood."""

from __future__ import annotations

import random

import pytest
from helpers import (
    attempt,
    buttons,
    damage_dealt,
    play_out,
    player,
    quietly,
    rolls,
    send,
    training_target,
    wear,
)

from onlyrunes.core.tables import ITEMS, PICKPOCKET, ROOMS
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.records.collection_log import log_pages
from onlyrunes.systems.skills.rogues_den import MAZE
from onlyrunes.systems.skills.thieving import (
    ONE_OF,
    POCKETS,
    ROGUE,
    pocket_chance,
    pocket_loot,
    rogue_share,
)

pytestmark = pytest.mark.usefixtures("in_browser")
NEW = ("master farmer", "knight of ardougne", "paladin", "hero", "vyre", "elf", "tzhaar-hur")


def test_everybody_can_be_found_and_carries_real_things():
    for who in NEW:
        assert any(who in r.get("pickpocket", []) for r in ROOMS.values()), who
    items = [row[0] for rows in (*POCKETS.values(), *ONE_OF.values()) for row in rows]
    assert all(item in ITEMS for item in items)


@pytest.mark.parametrize("who", NEW)
def test_a_pocket_at_its_level_and_below(who):
    room = next(r for r, d in ROOMS.items() if who in d.get("pickpocket", []))
    level = PICKPOCKET[who][0]
    p = player(room, level)
    with rolls(0):
        send(p, f"pickpocket {who}")
    assert p.inventory, f"{who} gives something"
    assert attempt(player(room, level - 1), f"pickpocket {who}")[1]


def test_part_of_a_name_will_do():
    p = player("ardougne", 99)
    with rolls(0):
        send(p, "pickpocket knight")
    assert p.has("coins")
    assert attempt(p, "pickpocket dragon")[1]


def test_a_paladin_is_one_thing_in_the_row():
    offered = buttons(player("ardougne", 99))
    assert offered.count("pickpocket paladin") == 1 and "fight paladin" in offered


def test_the_rogue_outfit_pays_twice():
    p = player("ardougne", 99)
    assert rogue_share(p) == 0
    wear(p, "rogue mask", "rogue top")
    assert rogue_share(p) == pytest.approx(0.30)
    wear(p, *(f"rogue {piece}" for piece in ROGUE))
    assert rogue_share(p) == 1
    random.seed(1)
    assert pocket_loot("master farmer", 0, 2).popitem()[1] == 2
    p.inventory.clear()
    send(p, "pickpocket master farmer")
    assert sum(p.inventory.values()) in (0, 2)


def test_gloves_of_silence():
    p = player("ardougne", 60)
    bare = pocket_chance(p, 55)
    wear(p, "gloves of silence")
    assert pocket_chance(p, 55) == pytest.approx(bare * 1.05)


# --- the Rogues' Den --------------------------------------------------------------------


def _run_maze(p):
    send(p, "maze")
    for _ in range(MAZE.steps):
        send(p, f"maze {p.trail['answer']}")


def test_five_mazes_or_more_give_the_outfit():
    random.seed(2)
    p = player("rogues_den", 50)
    runs = 0
    while len(pieces := [i for i in p.inventory if i.startswith("rogue ")]) < 5:
        _run_maze(p)
        runs += 1
        assert runs < 60
    assert all(p.count(piece) == 1 for piece in pieces), "never the same piece twice"
    _run_maze(p)
    assert p.has("coins") and p.kill_log["rogues' den"] == runs + 1
    assert set(log_pages()["rogues' den"]["items"]) == set(pieces)


def test_a_wrong_move_hurts_and_starts_over():
    p = player("rogues_den", 50)
    send(p, "maze")
    p.hp = 2
    wrong = next(c for c in p.trail["choices"] if c != p.trail["answer"])
    send(p, f"maze {wrong}")
    assert p.trail is None and p.hp >= 1, "but it never kills"


def test_who_may_try():
    p = player("rogues_den", 49)
    assert attempt(p, "maze")[1] and attempt(p, "crack")[1]
    assert attempt(player("burthorpe", 99), "crack")[1], "only in the den"
    p = player("rogues_den", 99)
    random.seed(1)
    play_out(p, "crack 10")
    assert p.count("coins") > 200


# --- onyx and blood -----------------------------------------------------------------------


def test_from_tokkul_to_blood_fury():
    p = player("mor_ul_rek", 99, tokkul=60000, gold_bar=1, ball_of_wool=1, blood_shard=1)
    assert attempt(p, "craft amulet of blood fury")[1], "it starts from a fury"
    send(p, "redeem uncut onyx")
    assert not p.has("tokkul")
    send(p, "craft fury")
    assert p.has("amulet of fury") and not p.has("gold bar")
    send(p, "craft blood fury")
    assert p.inventory == {"amulet of blood fury": 1}


def test_blood_fury_heals_in_melee():
    random.seed(4)
    p = player("cow_field", 99)
    foe = training_target("cow")
    wear(p, "abyssal whip", "amulet of blood fury")
    p.hp = 1
    damage_dealt(p, foe, 40)
    assert p.hp > 20
    p.equipment["amulet"], p.hp = "amulet of fury", 1
    quietly(resolve_player_hit, p, foe)
    assert p.hp == 1

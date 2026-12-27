"""Auto-fights: one kill a step on the page, all at once in the terminal."""

from __future__ import annotations

import json
import random

import pytest
from helpers import do, kitted, play_out, wear

from onlyrunes.core.player import Player
from onlyrunes.web.api import web_autostep, web_command


@pytest.fixture
def cow_hunter(in_browser):
    return kitted("cow_field", 60)


def test_one_kill_a_step_and_totals_at_the_end(cow_hunter):
    p = cow_hunter
    random.seed(3)

    res = json.loads(web_command(p, "fight cow 5"))
    assert "Auto-fight: cow" in res["text"] and "[1/5] slew the cow" in res["text"], (
        f"engage prints banner + first kill: {res['text'][-300:]}"
    )
    assert res["auto"] is True, "auto flag raised"
    assert p.auto and p.auto["done"] == 1, f"state tracks: {p.auto}"

    kills_seen = 1
    steps = 0
    while res.get("auto") and steps < 10:
        steps += 1
        res = json.loads(web_autostep(p))
        if "slew the cow" in res["text"]:
            kills_seen += 1
    assert kills_seen == 5, f"steps land one kill each: kills={kills_seen}"
    assert res["auto"] is False, "auto flag drops when done"
    assert "Defeated 5 cow(s)" in res["text"] and "Total XP" in res["text"], (
        f"totals printed at end: {res['text'][-300:]}"
    )
    assert p.auto is None, "state cleared"


def test_a_special_attack_opens_a_fight(cow_hunter):
    p = cow_hunter
    wear(p, "dragon dagger")
    p.spec_energy = 100
    play_out(p, "fight cow 1")
    assert p.spec_energy < 100, "autopilot still uses specs"


def test_another_command_breaks_it_off(cow_hunter):
    p = cow_hunter
    random.seed(7)
    res = json.loads(web_command(p, "fight cow 5"))
    assert res["auto"] is True, "run engaged again"
    res2 = json.loads(web_command(p, "stats"))
    assert "break off the auto-fight" in res2["text"], (
        f"user command breaks off: {res2['text'][:200]}"
    )
    assert res2["auto"] is False and p.auto is None, "auto cleared by command"


def test_a_beginner_does_not_fight_forever(in_browser):
    q = Player("Squishy")
    q.location = "cow_field"
    random.seed(1)
    res = json.loads(web_command(q, "fight cow 20"))
    guard = 0
    while res.get("auto") and guard < 30:
        guard += 1
        res = json.loads(web_autostep(q))
    final = res["text"]
    assert res["auto"] is False, f"run ends (done/retreat/death): {final[-200:]}"


def test_the_terminal_plays_the_whole_run_at_once():
    r = kitted("cow_field", 60)
    random.seed(9)
    out = do(r, "fight cow 3")
    assert "Defeated 3 cow(s)" in out, f"CLI run completes in one dispatch: {out[-300:]}"
    assert r.auto is None, "CLI leaves no dangling state"


def test_a_new_boss_is_fought_by_hand(cow_hunter):
    p = cow_hunter
    p.location = "graardor_arena"
    res = json.loads(web_command(p, "fight general graardor auto"))
    assert "can't be auto-fought" in res["text"], (
        f"bosses still refuse autopilot: {res['text'][:200]}"
    )
    assert p.combat is not None, "boss fight was interactive"
    while p.combat is not None:
        do(p, "flee")


def test_it_eats_from_the_pack(in_browser):
    p = kitted("lumbridge_forest", 40, swordfish=10)
    p.hp = int(p.max_hp * 0.3)
    play_out(p, "fight goblin auto 2")
    assert p.count("swordfish") < 10 or p.hp > p.max_hp * 0.4, (
        f"autopilot pauses to eat: fish={p.count('swordfish')} hp={p.hp}"
    )

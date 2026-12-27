"""Mahogany Homes: a job in another town, points, and what they buy."""

from __future__ import annotations

import json

import pytest
from helpers import play_out, player

from onlyrunes.core.term import XP_RATE
from onlyrunes.systems.house.upgrades import plank_xp
from onlyrunes.web.api import player_from_json, player_to_json
from onlyrunes.web.suggest import web_suggest

pytestmark = pytest.mark.usefixtures("in_browser")


def test_a_job_from_start_to_reward():
    p = player("falador_square", 70, mahogany_plank=500, steel_bar=50, hammer=1)
    assert play_out(p, "contract fix")[1] and play_out(p, "contract go")[1], "no job yet"
    assert not play_out(p, "contract")[1], "status is not a failure"
    was, xp0 = p.location, p.skills["construction"]
    play_out(p, "contract new")
    job = p.carpentry["job"]
    assert job["town"] != was and job["tier"] == "expert", "the job is in another town"
    assert not play_out(p, "contract new")[1] and p.carpentry["job"] == job, (
        "asking twice keeps the job"
    )
    assert play_out(p, "contract fix")[1], "cannot fix from here"
    p = player_from_json(player_to_json(p))
    play_out(p, "contract go")
    p.combat = None
    play_out(p, "contract fix")
    assert (
        p.count("mahogany plank") == 500 - job["planks"]
        and p.skills["construction"] - xp0 == (140 * job["planks"] + 2750) * XP_RATE
        and play_out(p, "contract fix")[1]
    ), "the saved job pays once"
    p.location = "ardougne"
    assert not play_out(p, "contract new novice")[1] and p.carpentry["job"]["tier"] == "novice", (
        "lower tier on request"
    )
    play_out(p, "contract drop")
    p.carpentry["points"] = 530
    play_out(p, "contract buy outfit")
    assert p.carpentry["outfit"] and plank_xp(p, 100) == 105, "the outfit adds 5%"
    assert not play_out(p, "contract buy crate")[1] and p.carpentry["points"] == 5, "a crate"
    assert play_out(p, "contract buy crate")[1], "too poor for another"


def test_a_tier_needs_its_level():
    low = player("varrock_square", 5)
    assert play_out(low, "contract new expert")[1], "tier needs its level"
    old = json.loads(player_to_json(low))
    del old["carpentry"]
    assert not play_out(player_from_json(json.dumps(old)), "contract")[1], "older saves load"


@pytest.mark.parametrize(
    "line", ["contract ", "contract new e", "build gn", "saw te", "contract buy "]
)
def test_suggestions(line):
    r = json.loads(web_suggest(player("ardougne", 80, teak_logs=3), line))
    assert r["suggest"], f"suggestions for {line!r}: {r}"

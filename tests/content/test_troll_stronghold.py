"""Troll Stronghold: Denulth, Dad, Godric, and the peak above the god wars."""

from __future__ import annotations

from helpers import champion, do, fight, output, settle

from onlyrunes.core.tables import BOSSES, MONSTER_ART, MONSTERS, REGIONS, ROOMS, TRAVEL_HUBS
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def _walk(p, *exits):
    """Take these exits, fighting off whatever attacks on the way."""
    for name in exits:
        output(cmd_go, p, name)
        settle(p)


def test_troll_country_is_on_the_map():
    for rm in ("burthorpe", "warriors_guild", "death_plateau", "troll_stronghold", "trollheim"):
        assert rm in ROOMS, f"room {rm} exists"
        assert rm in REGIONS, f"{rm} has a region"
    assert ROOMS["taverley"]["exits"].get("north") == "burthorpe", "taverley road north"
    assert TRAVEL_HUBS.get("burthorpe") == "burthorpe", "burthorpe travel hub"
    assert ROOMS["trollheim"]["exits"].get("chasm") == "gwd_entrance", (
        "trollheim chasm drops into gwd"
    )
    assert ROOMS["gwd_entrance"]["exits"].get("climb") == "trollheim", (
        "gwd climbs back to trollheim"
    )


def test_the_quest():
    p5 = champion(room="burthorpe")
    _walk(p5, "plateau")
    out = output(cmd_go, p5, "up")
    assert p5.location == "death_plateau" and "Denulth" in out, (
        f"stronghold barred pre-quest: {out}"
    )
    _walk(p5, "down")
    out = do(p5, "talk")
    assert quest_stage(p5, "troll_stronghold") == "started", f"quest starts: {out}"
    _walk(p5, "plateau", "up")
    assert p5.location == "troll_stronghold", "stronghold opens once started"
    out = do(p5, "talk godric")
    assert quest_stage(p5, "troll_stronghold") == "started", f"godric waits behind dad: {out}"
    won, turns = fight(p5, "dad", pray="melee")
    assert won and quest_stage(p5, "troll_stronghold") == "dad", (
        f"DAD beaten: won={won} turns={turns}"
    )
    out = do(p5, "talk godric")
    assert quest_stage(p5, "troll_stronghold") == "freed", f"godric freed: {out}"
    _walk(p5, "out", "down")
    qp0 = quest_points(p5)
    xp0 = p5.skills["agility"]
    out = do(p5, "talk")
    assert quest_stage(p5, "troll_stronghold") == "complete" and quest_points(p5) == qp0 + 1, (
        f"quest complete +1 QP: {out}"
    )
    assert p5.skills["agility"] > xp0, "agility xp awarded"


def test_the_peak_leads_down_into_the_god_wars():
    p5 = champion(room="burthorpe")
    p5.quests["troll_stronghold"] = "complete"
    _walk(p5, "plateau", "up", "peak")
    assert p5.location == "trollheim", "trollheim reached"
    out = output(cmd_go, p5, "chasm")
    assert p5.location == "gwd_entrance", f"chasm drops into the god wars: {out}"
    out = output(cmd_go, p5, "climb")
    assert p5.location == "trollheim", f"and climbs back out: {out}"


def test_trolls_can_be_fought():
    for t in ("mountain troll", "thrower troll", "troll general"):
        assert t in MONSTERS and MONSTERS[t].get("level", 0) > 0, f"{t} registered"
    p7 = champion()
    p7.location = "death_plateau"
    won, _ = fight(p7, "mountain troll")
    assert won, "mountain troll dies to a maxed melee"
    assert "dad" in BOSSES and "dad" in MONSTER_ART, "dad is a boss with art"


def test_the_save_keeps_it():
    ps = champion()
    ps.quests["troll_stronghold"] = "complete"
    ps.add("mithril defender")
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.quests.get("troll_stronghold") == "complete" and ps2.has("mithril defender"), (
        "quest + defender survive save"
    )

"""Things to pick: bananas, flax, cabbages, grain."""

from __future__ import annotations

import json

from helpers import do, kitted, output

from onlyrunes.systems.world.farmyard import cmd_pick
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.web.actions import web_room_actions


def test_every_field_has_its_crop():
    p = kitted(level=90)
    p.location = "karamja_port"
    out = do(p, "pick banana 5")
    assert p.count("banana") == 5, f"banana batch picking: {out}"
    p.location = "seers_village"
    output(cmd_pick, p, "")
    assert p.has("flax"), "flax pickable at seers"
    p.location = "falador_east"
    output(cmd_pick, p, "")
    assert p.has("cabbage"), "cabbage patch works"
    p.location = "lumbridge_farm"
    output(cmd_pick, p, "")
    assert p.has("grain"), "wheat still picks grain"


def test_the_page_and_the_room_show_it():
    p = kitted("karamja_port", 90)
    out = output(cmd_look, p, "")
    assert "'pick': banana" in out, f"look lists picks: {out}"
    chips = json.loads(web_room_actions(p))
    assert any(c["actions"][0]["cmd"] == "pick banana" for c in chips), (
        f"web Pick chip: {[c['name'] for c in chips]}"
    )

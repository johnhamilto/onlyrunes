"""Marks of grace, the graceful outfit and Grace who sells it."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, NPC_NAMES, QUEST_TALK, ROOMS, add_item, npcs_in
from onlyrunes.systems.skills.graceful import cmd_grace
from onlyrunes.systems.world.energy import GRACE

add_item("mark of grace", 1, members=True, no_ge=True)
EFFECT_NOTES["mark of grace"] = "from finished rooftop laps. Grace in Burthorpe takes them"
for _s, (_n, _slot) in GRACE.items():
    add_item(f"graceful {_s}", 1, members=True, no_ge=True, equip={"slot": _slot})
    EFFECT_NOTES[f"graceful {_s}"] = (
        "the full set makes running 30% cheaper and energy return 30% faster"
    )
QUEST_TALK["grace"] = lambda p: cmd_grace(p, "")
NPC_NAMES["grace"] = "Grace"
ROOMS["burthorpe"]["npc"] = npcs_in("burthorpe") + ["grace"]
ROOMS["burthorpe"]["desc"] += " GRACE sits on a roof, buying marks."

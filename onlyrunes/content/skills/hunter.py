"""Snares, traps, their catch, and the Feldip Hills."""

from __future__ import annotations

from onlyrunes.core.tables import COOK_XP, RAW_TO_COOKED, REGIONS, ROOMS, SHOPS, add_item

add_item("bird snare", 6)
add_item("box trap", 38)
add_item("raw bird meat", 4)
RAW_TO_COOKED["raw bird meat"] = ("cooked bird meat", "burnt chicken", 1)
COOK_XP["raw bird meat"] = 30
add_item("cooked bird meat", 8, heal=4)
add_item("kebbit spike", 250)
add_item("chinchompa", 700)
add_item("red chinchompa", 1500)
SHOPS["hunter"] = {"bird snare": 6, "box trap": 38}
ROOMS.update(
    {
        "feldip_hills": dict(
            name="Feldip Hunting Grounds",
            desc="Rolling scrubland south of Ardougne, alive with darting birds "
            "and chinchompas. A grizzled tracker sells traps. "
            "('settrap <creature>', then 'check' later)",
            exits={"north": "ardougne"},
            shop="hunter",
            members=True,
        )
    }
)
ROOMS["ardougne"]["exits"]["south"] = "feldip_hills"
ROOMS["ardougne"]["desc"] += " Hunting grounds stretch to the south."
REGIONS["feldip_hills"] = "Kandarin"

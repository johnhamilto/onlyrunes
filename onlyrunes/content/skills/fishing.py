"""Higher fish, where they swim, and the dragon and crystal harpoons."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, MONSTERS, ROOMS, SHOPS, add_item
from onlyrunes.systems.skills.fishing import add_fish

add_fish()
add_item("karambwan vessel", 50, members=True, tool="vessel")
SHOPS["tai_bwo"]["karambwan vessel"] = 50
ROOMS["fishing_guild"]["desc"] += " Monkfish gather by a reef."
ROOMS["tai_bwo_wannai"]["desc"] += " Karambwan hide off the shore; the shop has vessels."
ROOMS["mos_le_harmless"]["desc"] += " Anglerfish live in the deep water off the pier."
ROOMS["wilderness_wastes"]["desc"] += " Dark crabs pick over a black shore."
add_item("dragon harpoon", 90000, members=True, tool="harpoon")
add_item("crystal harpoon", 250000, members=True, tool="harpoon")
EFFECT_NOTES["dragon harpoon"] = "catches 20% faster at harpoon spots, from Fishing 61"
EFFECT_NOTES["crystal harpoon"] = "catches 35% faster at harpoon spots, from Fishing 71"
MONSTERS["kraken"]["drops"].append(("dragon harpoon", 1, 1, 0.02))
MONSTERS["dagannoth supreme"]["drops"].append(("dragon harpoon", 1, 1, 0.01))

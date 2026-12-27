"""Construction training: teak and mahogany, and the carpenters who give contracts."""

from __future__ import annotations

from onlyrunes.core.tables import ROOMS, TREES, add_item
from onlyrunes.systems.house.building import SAW
from onlyrunes.systems.house.contracts import CARPENTERS

# Levels and XP follow Old School RuneScape. Sawmill fees keep this game's
# scale, a quarter of the original price.
add_item("teak logs", 80, log_fm_xp=105)
add_item("mahogany logs", 150, log_fm_xp=157)
add_item("teak plank", 240)
add_item("mahogany plank", 575)
TREES["teak"] = ("teak logs", 35, 85)
TREES["mahogany"] = ("mahogany logs", 50, 125)
for _r in ("tai_bwo_wannai", "ape_atoll_beach"):
    ROOMS[_r]["trees"] = ROOMS[_r].get("trees", []) + ["teak", "mahogany"]
    ROOMS[_r]["desc"] += " Teak and mahogany trees grow here."
SAW["teak logs"] = ("teak plank", 125)
SAW["mahogany logs"] = ("mahogany plank", 375)
for _r, (_h, _who, _c) in CARPENTERS.items():
    ROOMS[_r]["desc"] += f" {_who} hires carpenters here. ('contract')"

"""The stalls of Varrock and Ardougne, and what is stolen from them."""

from __future__ import annotations

from onlyrunes.core.tables import ROOMS, add_item

add_item("cup of tea", 10, heal=3)
add_item("silk", 60)
ROOMS["varrock_square"]["stalls"] = ["tea stall"]
ROOMS["varrock_square"]["desc"] += " A tea stall steams by the fountain."
ROOMS["ardougne"]["stalls"] = ["baker's stall", "silk stall", "gem stall"]
ROOMS["ardougne"]["desc"] += (
    " Market stalls line the square: baked goods, silk, and glittering gems."
)

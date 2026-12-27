"""Maple trees, flax and what fletching needs from the shops."""

from __future__ import annotations

from onlyrunes.core.tables import ROOMS, SHOPS, TREES

# Sources in Kandarin + supply shops
TREES["maple"] = ("maple logs", 45, 100)
ROOMS["seers_village"]["trees"] = ["maple"]
ROOMS["seers_village"]["spinning_wheel"] = True
ROOMS["catherby"]["trees"] = ["tree", "oak", "willow"]
SHOPS["general"]["knife"] = 6
SHOPS["crafting"]["knife"] = 6
SHOPS["crafting"]["flax"] = 4
SHOPS["crafting"]["bow string"] = 12

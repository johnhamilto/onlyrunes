"""Construction  (the 22nd skill — a house of your own outside rimmington)."""

from __future__ import annotations

from onlyrunes.core.tables import MONSTERS, ROOMS, SHOPS, add_item
from onlyrunes.systems.skills.farming import SEEDS
from onlyrunes.systems.skills.thieving import STALLS

for _s in SEEDS:
    add_item(_s, 40 if "ranarr" in _s else 4)
add_item("potato", 3, heal=2)
add_item("onion", 3, heal=1)
add_item("sweetcorn", 10, heal=3)
add_item("watermelon", 30, heal=5)
SHOPS["farming"] = {
    "potato seed": 4,
    "onion seed": 6,
    "cabbage seed": 8,
    "sweetcorn seed": 25,
    "guam seed": 10,
    "marrentill seed": 16,
    "tarromin seed": 24,
}
ROOMS["falador_park"]["patches"] = ["allotment", "herb"]
ROOMS["falador_park"]["shop"] = "farming"
ROOMS["falador_park"]["desc"] += " A gardener tends tilled farming patches and sells seeds."
ROOMS["lumbridge_farm"]["patches"] = ["allotment"]
ROOMS["lumbridge_farm"]["desc"] += " A tilled allotment patch waits for seeds."
ROOMS["catherby"]["patches"] = ["allotment", "herb"]
ROOMS["catherby"]["desc"] += " Farming patches line the shore road."
ROOMS["ardougne"]["patches"] = ["allotment", "herb"]
ROOMS["ardougne"]["desc"] += " Tilled patches sit north of the market."
ROOMS["canifis"]["patches"] = ["herb"]
ROOMS["canifis"]["desc"] += " A dark-soiled herb patch grows strangely well."
# the Draynor seed stall feeds thieving into farming
STALLS["seed stall"] = (
    27,
    10,
    [
        ("potato seed", 0.25),
        ("onion seed", 0.2),
        ("cabbage seed", 0.15),
        ("guam seed", 0.15),
        ("marrentill seed", 0.1),
        ("tarromin seed", 0.08),
        ("sweetcorn seed", 0.04),
        ("ranarr seed", 0.02),
        ("watermelon seed", 0.01),
    ],
)
ROOMS["draynor_village"]["stalls"] = ["seed stall"]
ROOMS["draynor_village"]["desc"] += " A seed stall stands in the market."
# a few growers drop seeds now
for _mob, _seed, _ch in [
    ("goblin", "potato seed", 0.15),
    ("goblin", "cabbage seed", 0.08),
    ("barbarian", "guam seed", 0.10),
    ("hobgoblin", "marrentill seed", 0.10),
    ("guard", "tarromin seed", 0.08),
    ("moss giant", "ranarr seed", 0.05),
    ("chaos druid", "ranarr seed", 0.06),
    ("hill giant", "guam seed", 0.10),
    ("ice giant", "watermelon seed", 0.05),
]:
    if _mob in MONSTERS:
        MONSTERS[_mob]["drops"].append((_seed, 1, 2, _ch))
# Saw logs into planks at the Varrock sawmill, claim your house ('go house'
# from Rimmington), and 'build' furniture with real perks — up to a portal
# chamber that teleports you home from anywhere.
add_item("plank", 30)
add_item("oak plank", 120)

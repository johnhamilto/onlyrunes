"""Crops to pick, fishing spots and trees added to towns, and the Chaos Temple in the Wilderness."""

from __future__ import annotations

from onlyrunes.core.tables import REGIONS, ROOMS, add_item

# --- Pickables (data-driven 'pick') ------------------------------------------
add_item("banana", 2, heal=2)
ROOMS["lumbridge_farm"]["pick"] = ["grain"]
ROOMS["draynor_village"]["pick"] = ["grain"]
ROOMS["karamja_port"]["pick"] = ["banana"]
ROOMS["karamja_port"]["desc"] += " Banana palms sway overhead."
ROOMS["seers_village"]["pick"] = ["flax"]
ROOMS["seers_village"]["desc"] += " A blue flax field ripples south of town."
ROOMS["falador_east"]["pick"] = ["cabbage"]
ROOMS["falador_east"]["desc"] += " The famous cabbage patch grows by the wall."
# --- Fishing spots the regions were missing -----------------------------------
ROOMS["draynor_village"]["fish_tools"] = ["net"]
ROOMS["draynor_village"]["desc"] += " Fishing spots bubble along the riverbank."
ROOMS["karamja_port"]["fish_tools"] = ["net", "rod", "cage", "harpoon"]
ROOMS["karamja_port"]["desc"] += " The dock heaves with lobster pots and harpoon fishers."
# --- Edgeville's famous yews ----------------------------------------------------
ROOMS["edgeville"]["trees"] = ["yew"]
ROOMS["edgeville"]["desc"] += " A stand of old yews grows south of the bank."
# --- The Wilderness gets its green dragons + the Chaos Temple -------------------
ROOMS["deep_wilderness"]["monsters"].append("green dragon")
ROOMS["deep_wilderness"]["desc"] += " Green dragons wheel over the blasted ground."
ROOMS.update(
    {
        "chaos_temple": dict(
            name="Chaos Temple",
            desc="A ruined shrine to the god of chaos, deep in the wastes. "
            "Burying bones at its blood-stained altar honours something "
            "hungry. (bones buried here give +50% prayer xp)",
            exits={"south": "deep_wilderness"},
            prayer_altar=True,
            chaos_altar=True,
            monsters=["dark wizard"],
        )
    }
)
ROOMS["deep_wilderness"]["exits"]["temple"] = "chaos_temple"
REGIONS["chaos_temple"] = "Wilderness"

"""Fossil Island, the Lithkren vault and Ungael, and the journal entry of Dragon Slayer II."""

from __future__ import annotations

from onlyrunes.core.tables import (
    ALL_QUESTS,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
)
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- the region: Fossil Island, Lithkren, Ungael -----------------------------
ROOMS.update(
    {
        "fossil_island": dict(
            name="Fossil Island",
            desc="A wild green island of tar swamps and birdhouse marshes. At "
            "the Museum Camp, DALLAS JONES pores over dragonkin bones and "
            "waves you over ('talk'). A flooded vault gapes to the north "
            "('vault'), and a longship rides the surf, bound for the "
            "frozen isle of Ungael ('ungael').",
            exits={"sail": "port_phasmatys", "vault": "lithkren_vault", "ungael": "ungael_shore"},
            npc="dragon_slayer_2",
            members=True,
        ),
        "lithkren_vault": dict(
            name="The Lithkren Vault",
            desc="A drowned Dragonkin laboratory under the waves. Metal dragons "
            "— mithril, adamant, rune — stalk the flooded halls, guarding "
            "relics of their makers.",
            exits={"out": "fossil_island"},
            monsters=["mithril dragon", "adamant dragon", "rune dragon"],
            members=True,
        ),
        "ungael_shore": dict(
            name="Ungael Shore",
            desc="A black volcanic beach under a bruised sky. The Dragonkin's "
            "ruined tower leans over a crater to the north ('crater'), "
            "where something vast and cold still breathes.",
            exits={"boat": "fossil_island", "crater": "vorkath_crater"},
            members=True,
        ),
        "vorkath_crater": dict(
            name="Vorkath's Crater",
            desc="A frozen crater strewn with dragon bones and the shells of "
            "old spawn. VORKATH uncoils from the ice — six eyes opening, "
            "one by one.",
            exits={"out": "ungael_shore"},
            monsters=["vorkath"],
            members=True,
            qlock=(
                "dragon_slayer_2",
                ["complete"],
                "The Dragonkin ward seals the crater — only one who has "
                "finished DRAGON SLAYER II may enter.",
            ),
        ),
    }
)
ROOMS["port_phasmatys"]["exits"]["fossil"] = "fossil_island"
ROOMS["port_phasmatys"]["desc"] += (
    " A barge creaks at the pier, chartered for Fossil Island ('fossil')."
)
REGIONS.update(
    {
        "fossil_island": "Morytania",
        "lithkren_vault": "Morytania",
        "ungael_shore": "Morytania",
        "vorkath_crater": "Morytania",
    }
)
TRAVEL_HUBS["fossil island"] = "fossil_island"
TRAVEL_HUBS["fossil"] = "fossil_island"
TRAVEL_NAMES.append("Fossil Island")
# --- Dragon Slayer II (5 QP) --------------------------------------------------
ALL_QUESTS["dragon_slayer_2"] = "Dragon Slayer II"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["dragon_slayer_2"] = 5
NPC_NAMES["dragon_slayer_2"] = "Dallas Jones"
QUEST_STARTS["dragon_slayer_2"] = "Dallas Jones, Fossil Island (sail from Port Phasmatys)"
QUEST_HINTS["dragon_slayer_2"] = {
    "relics": "slay the metal dragons in the Lithkren vault ('vault') "
    "until you hold 3 dragonkin relics, then see Dallas",
    "galvek": "face GALVEK on the shore of Ungael ('ungael')",
}

"""Where the slayer superbosses live."""

from __future__ import annotations

from onlyrunes.core.tables import REGIONS, ROOMS

# --- the lairs ---------------------------------------------------------------------
ROOMS.update(
    {
        "kraken_cove": dict(
            name="Kraken Cove",
            desc="A sea-cave north of the guild where the water is the wrong "
            "kind of calm. Below the surface, something the size of a "
            "chapel unfolds. (magic bites where steel cannot)",
            exits={"out": "fishing_guild"},
            monsters=["kraken"],
            members=True,
        ),
        "cerberus_lair": dict(
            name="Cerberus' Lair",
            desc="A gate of black iron under Taverley, warm to the touch. "
            "CERBERUS waits behind it, three heads breathing in turn — "
            "and every fourth breath, the souls come.",
            exits={"out": "taverley_dungeon"},
            monsters=["cerberus"],
            members=True,
        ),
        "smoke_dungeon": dict(
            name="Smoke Devil Dungeon",
            desc="Down Pollnivneach's old well, the air is smoke that thinks. "
            "Devils coil through it — and the THERMONUCLEAR one waits "
            "at the heart, impossible to dodge.",
            exits={"up": "pollnivneach"},
            monsters=["smoke devil", "thermonuclear smoke devil"],
            hostile=True,
            members=True,
        ),
        "abyssal_nexus": dict(
            name="The Abyssal Nexus",
            desc="A rift off the tower's top floor opens on somewhere that "
            "isn't anywhere. THE ABYSSAL SIRE slumbers at its heart, "
            "tentacles drifting like kelp.",
            exits={"out": "slayer_tower_3"},
            monsters=["abyssal sire"],
            members=True,
        ),
        "tower_roof": dict(
            name="Slayer Tower Rooftop",
            desc="Wind and gargoyle-grit over Canifis. DUSK and DAWN uncoil "
            "from the parapets — stone that remembered how to hate.",
            exits={"down": "slayer_tower_3"},
            monsters=["grotesque guardians"],
            members=True,
        ),
    }
)
ROOMS["fishing_guild"]["exits"]["cove"] = "kraken_cove"
ROOMS["fishing_guild"]["desc"] += (
    " North along the rocks, a cove holds the wrong kind of calm ('cove')."
)
ROOMS["taverley_dungeon"]["exits"]["gate"] = "cerberus_lair"
ROOMS["taverley_dungeon"]["desc"] += " Hellhounds howl by a black iron gate ('gate')."
ROOMS["pollnivneach"]["exits"]["well"] = "smoke_dungeon"
ROOMS["pollnivneach"]["desc"] += " The old well breathes smoke ('well')."
ROOMS["slayer_tower_3"]["exits"]["rift"] = "abyssal_nexus"
ROOMS["slayer_tower_3"]["exits"]["roof"] = "tower_roof"
ROOMS["slayer_tower_3"]["desc"] += (
    " A rift hums in the far wall ('rift'), and stairs wind to the roof ('roof')."
)
REGIONS.update(
    {
        "kraken_cove": "Kandarin",
        "cerberus_lair": "Asgarnia",
        "smoke_dungeon": "AlKharid",
        "abyssal_nexus": "Morytania",
        "tower_roof": "Morytania",
    }
)

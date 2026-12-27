"""The rooms of the Fremennik Province, and the journal entry of The Fremennik Trials."""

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
from onlyrunes.systems.world.happenings import REGION_AMBIENT
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# --- the province --------------------------------------------------------------
ROOMS.update(
    {
        "rellekka": dict(
            name="Rellekka",
            desc="A palisaded seafarers' town of longhalls, woodsmoke and "
            "gull-cry. Brundt the Chieftain holds court, Olaf the Bard "
            "hums over his strings, and longships rock at the dock "
            "('sail'). Rock crabs bask along the coast ('coast'), and the "
            "Jarl's isle of Neitiznot lies over the water ('isles').",
            exits={
                "south": "seers_village",
                "coast": "rock_crab_coast",
                "sail": "waterbirth_island",
                "isles": "neitiznot",
            },
            bank=True,
            npc=["fremennik_trials", "olaf"],
            members=True,
        ),
        "rock_crab_coast": dict(
            name="Rock Crab Coast",
            desc="A cold grey shore where boulders sprout legs if you step too "
            "close. Warriors come from across Gielinor to batter the "
            "crabs' shells — they hit like pebbles and last like rocks.",
            exits={"west": "rellekka"},
            monsters=["rock crab"],
            fish_tools=["cage", "harpoon"],
            members=True,
        ),
        "neitiznot": dict(
            name="Neitiznot",
            desc="A tidy isle of yak-paddocks and fresh-cut timber. The Jarl's "
            "armoury sells his famous helm — to those the Fremennik call "
            "kin.",
            exits={"sail": "rellekka"},
            monsters=["yak"],
            shop="neitiznot",
            members=True,
        ),
        "waterbirth_island": dict(
            name="Waterbirth Island",
            desc="A storm-lashed rock where dagannoths boil out of blowholes. "
            "A sea-cave mouth yawns at the waterline ('cave').",
            exits={"sail": "rellekka", "cave": "waterbirth_dungeon"},
            monsters=["dagannoth", "rock crab"],
            hostile=True,
            members=True,
            qlock=(
                "fremennik_trials",
                ("complete",),
                "Jarvald bars the gangplank: 'Waterbirth is FREMENNIK "
                "water, outerlander.' (Quest: The Fremennik Trials — speak "
                "to Brundt in Rellekka)",
            ),
        ),
        "waterbirth_dungeon": dict(
            name="Waterbirth Dungeon",
            desc="Sea-cut tunnels booming with surf. Dagannoths swarm the "
            "dark, and the deepest shaft breathes like something asleep "
            "('deep').",
            exits={"up": "waterbirth_island", "deep": "dks_lair"},
            monsters=["dagannoth"],
            hostile=True,
            members=True,
        ),
        "dks_lair": dict(
            name="The Kings' Lair",
            desc="A drowned cathedral of rock. THREE KINGS circle in the black "
            "water: REX the crusher, PRIME the storm-caller, SUPREME the "
            "spike-thrower. Fight one and the others circle...",
            exits={"up": "waterbirth_dungeon"},
            monsters=["dagannoth rex", "dagannoth prime", "dagannoth supreme"],
            members=True,
        ),
    }
)
ROOMS["seers_village"]["exits"]["north"] = "rellekka"
ROOMS["seers_village"]["desc"] += (
    " North, the road runs cold toward Rellekka and the Fremennik Province."
)
for _rm in (
    "rellekka",
    "rock_crab_coast",
    "neitiznot",
    "waterbirth_island",
    "waterbirth_dungeon",
    "dks_lair",
):
    REGIONS[_rm] = "Fremennik"
TRAVEL_HUBS["rellekka"] = "rellekka"
TRAVEL_NAMES.append("Rellekka")
REGION_AMBIENT["Fremennik"] = [
    "Gulls scream over the grey water.",
    "Somewhere in the longhall, a saga finds its chorus.",
    "The surf drags cold fingers up the shingle.",
    "A war-horn sounds far out across the sound, and falls silent.",
]
# --- The Fremennik Trials (3 QP) ---------------------------------------------
ALL_QUESTS["fremennik_trials"] = "The Fremennik Trials"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["fremennik_trials"] = 3
NPC_NAMES["fremennik_trials"] = "Brundt the Chieftain"
NPC_NAMES["olaf"] = "Olaf the Bard"
QUEST_STARTS["fremennik_trials"] = "Brundt the Chieftain, Rellekka"
QUEST_HINTS["fremennik_trials"] = {
    "hunt": "slay the Draugen haunting the rock crab coast east of Rellekka",
    "hunted": "report your kill to Brundt the Chieftain",
    "lyre": "bring Olaf the Bard maple logs and 2 balls of wool",
    "song": "perform in the longhall — talk to Brundt, lyre in hand",
    "feast": "bring Brundt 3 swordfish (cooked) for the longhall table",
}

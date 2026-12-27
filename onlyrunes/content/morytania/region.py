"""Port Phasmatys, Fenkenstrain's castle, Mos Le'Harmless and Slepe, and the journal entry of Creature of Fenkenstrain."""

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

# --- the region --------------------------------------------------------------------
ROOMS.update(
    {
        "port_phasmatys": dict(
            name="Port Phasmatys",
            desc="A harbour town of the polite dead: ghost bankers, ghost "
            "dockers, ghost queues. The ECTOFUNTUS burns green over the "
            "town ('worship' your bones for rich prayer xp), and a "
            "charter ship rocks at the quay ('sail').",
            exits={"west": "canifis", "sail": "mos_le_harmless", "south": "slepe"},
            bank=True,
            ectofuntus=True,
            members=True,
        ),
        "fenkenstrain_castle": dict(
            name="Fenkenstrain's Castle",
            desc="A lightning-rodded pile above a graveyard that won't stay "
            "filled. Dr Fenkenstrain needs a steady hand, and his "
            "escaped EXPERIMENTS lumber harmlessly about — tough as "
            "walls, slow as grief.",
            exits={"south": "canifis"},
            npc="fenkenstrain",
            monsters=["experiment"],
            members=True,
        ),
        "mos_le_harmless": dict(
            name="Mos Le'Harmless",
            desc="A pirate haven of rum, dice and regret. The tavern never "
            "shuts, and a cave mouth in the cliffs breathes cold air "
            "('caves').",
            exits={"sail": "port_phasmatys", "caves": "harmless_caves"},
            bank=True,
            shop="pirate",
            monsters=["pirate"],
            members=True,
        ),
        "harmless_caves": dict(
            name="Mos Le'Harmless Caves",
            desc="Wet black tunnels where the dark itself grows faces. CAVE "
            "HORRORS stalk between the stalagmites — slayers prize the "
            "masks they wear.",
            exits={"out": "mos_le_harmless"},
            monsters=["cave horror"],
            hostile=True,
            members=True,
        ),
        "slepe": dict(
            name="Slepe",
            desc="A town asleep on its feet: doors ajar, hearths cold, "
            "townsfolk curled where they fell. Something in the "
            "cathedral is EATING their dreams ('cathedral').",
            exits={"north": "port_phasmatys", "cathedral": "nightmare_arena"},
            members=True,
        ),
        "nightmare_arena": dict(
            name="The Sisterhood Sanctuary",
            desc="Beneath Slepe's cathedral, sleepers ring a pit of violet "
            "mist. THE NIGHTMARE hangs in the air above them, vast and "
            "wrong, drinking sleep.",
            exits={"out": "slepe"},
            monsters=["the nightmare"],
            members=True,
        ),
    }
)
ROOMS["canifis"]["exits"]["east"] = "port_phasmatys"
ROOMS["canifis"]["exits"]["north"] = "fenkenstrain_castle"
ROOMS["canifis"]["desc"] += (
    " The road east runs for Port Phasmatys, and Fenkenstrain's castle broods north."
)
for _rm in (
    "port_phasmatys",
    "fenkenstrain_castle",
    "mos_le_harmless",
    "harmless_caves",
    "slepe",
    "nightmare_arena",
):
    REGIONS[_rm] = "Morytania"
TRAVEL_HUBS["phasmatys"] = "port_phasmatys"
TRAVEL_NAMES.append("Phasmatys")
# --- Creature of Fenkenstrain (1 QP) ---------------------------------------------
ALL_QUESTS["fenkenstrain"] = "Creature of Fenkenstrain"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS["fenkenstrain"] = 1
NPC_NAMES["fenkenstrain"] = "Dr Fenkenstrain"
QUEST_STARTS["fenkenstrain"] = "Dr Fenkenstrain, his castle north of Canifis"
QUEST_HINTS["fenkenstrain"] = {
    "parts": "bring the doctor 5 big bones, a needle and thread",
    "creature": "his creature broke loose — 'fight the experiment'!",
    "loose": "report the escape to Dr Fenkenstrain",
}

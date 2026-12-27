"""Places and items of The Knight's Sword and Prince Ali Rescue (quests/asgarnia.py has the talk)."""

from __future__ import annotations

from onlyrunes.core.tables import ALL_QUESTS, QUEST_POINTS, REGIONS, ROCKS, ROOMS, SHOPS, add_item

# Two more classics. The Knight's Sword: help a Falador squire replace Sir
# Vyvin's lost blade — find Thurgo the Imcando dwarf (he loves redberry pie),
# mine blurite, and reforge it for a huge slug of smithing xp. Prince Ali
# Rescue: spring the prince from Draynor jail with a disguise; the grateful
# emirate makes the Al Kharid toll gate free forever.
add_item("redberry pie", 12, heal=5)
SHOPS["general"]["redberry pie"] = 12
add_item("blurite ore", 60)
ROCKS["blurite"] = ("blurite ore", 10, 18)
add_item(
    "knight's sword",
    100,
    equip={"astab": 6, "aslash": 9, "acrush": -2, "str": 8, "slot": "weapon", "req": {"attack": 5}},
)
add_item("blonde wig", 2)
add_item("bronze key", 1)
ROOMS.update(
    {
        "white_knights_castle": dict(
            name="White Knights' Castle",
            desc="The great white keep of Falador. Knights drill in the courtyard "
            "while a young squire paces, looking close to tears.",
            exits={"south": "falador_square"},
            npc="knights_sword",
        ),
        "mudskipper_point": dict(
            name="Mudskipper Point",
            desc="A windswept spit south of Port Sarim. Thurgo, last of the "
            "Imcando dwarves, tends a forge by his hut. An icy cave mouth "
            "yawns nearby ('cave').",
            exits={"north": "port_sarim", "cave": "icy_cavern"},
            npc="thurgo",
            anvil=True,
        ),
        "icy_cavern": dict(
            name="Icy Cavern",
            desc="A frozen cavern beneath Asgarnia. Rare blurite veins glitter "
            "blue in the walls, guarded by hulking ice giants.",
            exits={"out": "mudskipper_point"},
            rocks=["blurite"],
            monsters=["ice giant"],
        ),
        "draynor_jail": dict(
            name="Draynor Jail",
            desc="A squat stone jail on the village edge. Lady Keli holds court "
            "over her toughs while a hooded prisoner waits in the cell.",
            exits={"out": "draynor_village"},
        ),
    }
)
ROOMS["falador_square"]["exits"]["castle"] = "white_knights_castle"
ROOMS["port_sarim"]["exits"]["point"] = "mudskipper_point"
ROOMS["draynor_village"]["exits"]["jail"] = "draynor_jail"
ROOMS["al_kharid_palace"]["npc"] = "prince_ali"
ROOMS["falador_square"]["desc"] += " The White Knights' Castle rises north ('castle')."
ROOMS["port_sarim"]["desc"] += " Mudskipper Point lies south ('point')."
ROOMS["draynor_village"]["desc"] += " A squat jail stands at the edge of town ('jail')."
ROOMS["al_kharid_palace"]["desc"] += " Osman, the Emir's chancellor, beckons you over."
REGIONS.update(
    {
        "white_knights_castle": "Falador",
        "mudskipper_point": "PortSarim",
        "icy_cavern": "PortSarim",
        "draynor_jail": "Draynor",
    }
)
ALL_QUESTS.update({"knights_sword": "The Knight's Sword", "prince_ali": "Prince Ali Rescue"})
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # capstone last
QUEST_POINTS.update({"knights_sword": 1, "prince_ali": 3})

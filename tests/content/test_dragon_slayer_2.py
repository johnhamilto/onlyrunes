"""Dragon Slayer II: relics from metal dragons, then Galvek; and the way to Vorkath."""

from __future__ import annotations

from helpers import do, flat, kill, swordsman

from onlyrunes.core.tables import QUEST_POINTS, ROOMS, TRAVEL_HUBS
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements


def _dragon_slayer():
    p = swordsman("dragon hunter lance", "stab")
    p.quests["dragon_slayer"] = "complete"
    return p


def test_dragon_slayer_comes_first():
    p = swordsman("rune scimitar")
    p.location = "fossil_island"
    out = do(p, "talk")
    assert quest_stage(p, "dragon_slayer_2") == "not_started" and "DRAGON SLAYER" in flat(out), (
        f"DS2 refused before Dragon Slayer: {flat(out)[:200]}"
    )


def test_the_quest():
    p = _dragon_slayer()
    p.location = "fossil_island"
    out = do(p, "talk")
    assert quest_stage(p, "dragon_slayer_2") == "relics", (
        f"DS2 starts once Dragon Slayer is done: {out[:200]}"
    )

    # metal dragons drop relics on the relic stage
    p.location = "lithkren_vault"
    for mon in ("mithril dragon", "adamant dragon", "rune dragon"):
        kill(p, mon)
    assert p.count("dragonkin relic") == 3, (
        f"three metal dragon kills yield three relics: got {p.count('dragonkin relic')}"
    )
    # extra kills give no more
    kill(p, "mithril dragon")
    assert p.count("dragonkin relic") == 3, "relics cap at three"

    # hand in relics -> galvek stage
    p.location = "fossil_island"
    out = do(p, "talk")
    assert quest_stage(p, "dragon_slayer_2") == "galvek" and p.count("dragonkin relic") == 0, (
        f"relics advance the quest to galvek: {out[:200]}"
    )

    # Galvek only appears on the shore during the galvek stage
    assert "galvek" in room_monsters(p, "ungael_shore"), (
        "galvek breaches at ungael during the quest"
    )
    tourist = swordsman("dragon hunter lance", "stab")
    assert "galvek" not in room_monsters(tourist, "ungael_shore"), "galvek hidden from non-questers"

    # Vorkath's crater is sealed until DS2 is complete
    p.location = "ungael_shore"
    out = do(p, "go crater")
    assert p.location == "ungael_shore" and "DRAGON SLAYER II" in flat(out), (
        f"crater sealed before DS2 complete: {flat(out)[:200]}"
    )
    kill(p, "galvek")
    assert quest_stage(p, "dragon_slayer_2") == "complete", (
        f"Galvek falls and completes DS2: {quest_stage(p, 'dragon_slayer_2')}"
    )
    assert p.has("dragon hunter lance"), "DS2 awards the dragon hunter lance"
    assert QUEST_POINTS["dragon_slayer_2"] == 5, "DS2 is worth 5 QP"
    check_achievements(p)
    assert "dragonkin_bane" in p.achievements, "Dragonkin's Bane achievement"

    # crater opens; Vorkath is fightable
    out = do(p, "go crater")
    assert p.location == "vorkath_crater", f"crater opens after DS2: {out[:150]}"


def test_fossil_island_is_on_the_map():
    assert TRAVEL_HUBS.get("fossil island") == "fossil_island", "fossil island is a travel hub"
    assert ROOMS["port_phasmatys"]["exits"].get("fossil") == "fossil_island", (
        "phasmatys sails to fossil island"
    )

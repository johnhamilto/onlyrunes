"""Goals."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, command
from onlyrunes.core.term import banner, say
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.records.defenders import DEFENDER_ORDER


def next_goal(p: Player) -> str:
    """The game's living compass: one suggestion matched to where you are.
    Ordered from first steps to the end of everything."""
    qp = quest_points(p)
    cb = p.combat_level()
    done = {k for k in ALL_QUESTS if quest_stage(p, k) == "complete"}
    if p.kills == 0:
        return "Win your first fight — cows and chickens graze west of Lumbridge. ('fight cow')"
    if quest_stage(p, "cooks_assistant") == "not_started":
        return "Start your first quest: the Cook is fretting in Lumbridge Castle. ('talk')"
    if cb < 12:
        return (
            "Train your combat on the goblins in Lumbridge Forest — "
            "'fight goblin auto' handles a few at once."
        )
    if max(p.lvl(s) for s in ("woodcutting", "mining", "fishing")) < 15:
        return (
            "Pick up a trade: chop trees, mine rocks or fish — and "
            "repeat the work ('mine copper 10', 'fish all')."
        )
    if len(done) < 3:
        return (
            "Work your quest journal — 'quests' shows where every story starts and what to do next."
        )
    if cb < 25:
        return (
            "The Stronghold of Security under Barbarian Village is "
            "made for your level — and Al Kharid's mine pays well."
        )
    if qp < 12:
        return (
            f"Earn 12 quest points ({qp} so far) — the Champions' Guild "
            "and the Black Knights' Fortress both demand a proven "
            "adventurer."
        )
    if quest_stage(p, "dragon_slayer") != "complete":
        return (
            "DRAGON SLAYER awaits — speak to the Guildmaster at the "
            "Champions' Guild and earn the right to rune armour. "
            "('quests' tracks each step)"
        )
    if not p.members:
        return "The members' world is open in this tribute — type 'membership' and the map doubles."
    if p.lvl("slayer") < 20:
        return (
            "Take a slayer task from Vannaka in Edgeville — focused "
            "kills, bonus xp, and points for the reward shop."
        )
    if cb < 70:
        return (
            "Push toward combat 70 — green dragons in the Wilderness "
            "and the Giant Mole under Falador Park are worthy prey."
        )
    if p.lvl("attack") + p.lvl("strength") >= 130 and not any(
        p.has(d) or d in p.equipment.values() or d in p.bank for d in DEFENDER_ORDER
    ):
        return (
            "The Warriors' Guild in Burthorpe will weigh your arm now "
            "— its cyclopes yield DEFENDERS, tier by tier up to rune."
        )
    if "obor" not in p.bosses:
        return (
            "A giant key sometimes drops from hill giants — Obor waits "
            "behind the locked door in Edgeville Dungeon."
        )
    if quest_stage(p, "priest_in_peril") != "complete":
        return (
            "King Roald in Varrock Palace has work east of the Salve — "
            "Morytania (and the Barrows) lie beyond."
        )
    if p.barrows_loots == 0:
        return (
            "Six brothers stir beneath the Barrows mounds in Morytania. "
            "Bring a spade, food, and prayers."
        )
    if p.lvl("slayer") < 60:
        return (
            "The Slayer Tower rises over Canifis \u2014 three floors of "
            "horrors, and masters in Taverley, Edgeville and Brimhaven "
            "to send you up them."
        )
    if "tztok-jad" not in p.bosses:
        return (
            "The Fight Caves smoulder in the Karamja volcano — seven "
            "waves, then TzTok-Jad, then the fire cape."
        )
    if not all(
        g in p.bosses
        for g in ("general graardor", "kree'arra", "k'ril tsutsaroth", "commander zilyana")
    ):
        return (
            "The God Wars rage beneath the deep Wilderness ('chasm') — "
            "four generals, four godswords."
        )
    if "kalphite queen" not in p.bosses:
        return (
            "Beneath the Kharidian sands the Kalphite Queen waits in "
            "two bodies \u2014 bring crush weapons, waterskins, and "
            "nerve ('south' from Al Kharid)."
        )
    if not all(k in p.bosses for k in ("dagannoth rex", "dagannoth prime", "dagannoth supreme")):
        return (
            "Three Kings circle beneath Waterbirth Island \u2014 magic "
            "fells Rex, arrows fell Prime, steel fells Supreme, and "
            "their rings have no equal. (Fremennik Trials first \u2014 "
            "Rellekka, north of Seers')"
        )
    if "the nightmare" not in p.bosses:
        return (
            "Slepe has stopped waking \u2014 beneath its cathedral THE "
            "NIGHTMARE drinks the town's dreams. Crush weapons bite "
            "deepest. (east of Canifis, then south)"
        )
    if not all(w in p.bosses for w in ("callisto", "venenatis", "vet'ion", "corporeal beast")):
        return (
            "The WARLORDS of the western Wilderness hold rings, wards "
            "and the dragon pickaxe \u2014 and the Corporeal Beast falls "
            "only to SPEARS. ('wastes' off the deep Wilderness)"
        )
    if p.lvl("slayer") >= 87 and not all(
        b in p.bosses
        for b in (
            "kraken",
            "cerberus",
            "abyssal sire",
            "grotesque guardians",
            "thermonuclear smoke devil",
        )
    ):
        return (
            "Your slayer mastery opens five lairs \u2014 the Kraken's "
            "cove, Cerberus' gate, Pollnivneach's smoking well, the "
            "tower's rift and its roof. Trident, boots and the occult "
            "await."
        )
    if quest_stage(p, "dragon_slayer_2") != "complete":
        return (
            "DRAGON SLAYER II calls \u2014 Dallas Jones digs at Fossil "
            "Island (sail from Port Phasmatys). Hunt the metal dragons "
            "of Lithkren, then face Galvek on the shore of Ungael."
        )
    if "vorkath" not in p.bosses:
        return (
            "VORKATH, the undead dragon, waits in the crater on Ungael "
            "\u2014 a dragonfire ward and a dragon-hunter weapon turn the "
            "fight. Mind the zombified spawn."
        )
    if quest_stage(p, "song_of_the_elves") != "complete":
        return (
            "SONG OF THE ELVES \u2014 brave the Underground Pass west of "
            "Ardougne ('pass'): Eluned waits in Isafdar, and the "
            "Fragment of Seren bars the crystal city."
        )
    if "crystalline hunllef" not in p.bosses:
        return (
            "Prifddinas is open \u2014 descend into THE GAUNTLET and face "
            "the Crystalline Hunllef for the blade of saeldor. "
            "(Zalcano's mine pays miners too.)"
        )
    if quest_stage(p, "recipe_for_disaster") != "complete":
        return (
            "RECIPE FOR DISASTER \u2014 the Culinaromancer has frozen the "
            "Duke's banquet. Gypsy Aris waits at Lumbridge Castle "
            "(40 QP required); the BARROWS GLOVES wait at dessert."
        )
    if "tzkal-zuk" not in p.bosses:
        return (
            "The INFERNO smoulders beneath Mor Ul Rek ('city' in the "
            "volcano) \u2014 wear your fire cape in, survive eight waves, "
            "and TzKal-Zuk guards the infernal cape at the bottom."
        )
    if "nex" not in p.bosses:
        return (
            "NEX stirs in the frozen prison beneath the God Wars "
            "('prison') \u2014 slay 40 Ancient followers to open her "
            "door, then four phases for the Torva armour."
        )
    if quest_stage(p, "theatre_of_blood") != "complete":
        return (
            "THE THEATRE OF BLOOD \u2014 Verzik Vitur runs three acts of "
            "blood magic at Ver Sinhaza (east of Port Phasmatys). The "
            "SCYTHE OF VITUR waits at the finale."
        )
    if not any(p.base_lvl(s) >= 99 for s in SKILLS):
        return "Chase your first level 99 — the Wise Old Man in Draynor sells the cape to prove it."
    mastered = sum(1 for s in SKILLS if p.base_lvl(s) >= 99)
    if mastered < len(SKILLS):
        return f"{mastered}/{len(SKILLS)} skills mastered. The grind is the destination."
    return (
        "You have conquered Gielinor — every god, every skill, every story. Thank you for playing."
    )


@command("goal", "goals", "hint")
def cmd_goal(p: Player, _a: str) -> None:
    banner("Next Up", color="bcyan", line_color="teal")
    say("  " + next_goal(p), "bcyan")
    say("  ('quests', 'me' and 'stats' for the full picture)", "grey")


@command("stop")
def cmd_stop(p: Player, _a: str) -> None:
    say("Nothing left to stop.", "grey")

"""'goal': one suggestion for what to do next, matched to how far the player is."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, say
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.records.conditions import (
    DAGANNOTH_KINGS,
    GOD_WARS_GENERALS,
    SLAYER_BOSSES,
    WILDERNESS_WARLORDS,
    Condition,
    beaten,
    finished,
    mastered_skills,
    not_yet,
    quests_done,
)
from onlyrunes.systems.records.defenders import DEFENDER_ORDER


def _has_no_trade(p: Player) -> bool:
    return max(p.lvl(s) for s in ("woodcutting", "mining", "fishing")) < 15


def _ready_for_defenders(p: Player) -> bool:
    """Strong enough for the Warriors' Guild, and without a defender so far."""
    return p.lvl("attack") + p.lvl("strength") >= 130 and not any(
        p.has(d) or d in p.equipment.values() or d in p.bank for d in DEFENDER_ORDER
    )


def _ready_for_slayer_bosses(p: Player) -> bool:
    return p.lvl("slayer") >= 87 and not beaten(*SLAYER_BOSSES)(p)


# (when it applies, what to say), from first steps to the end of the game: the first that
# applies is shown. next_goal fills in {quest_points}, {mastered} and {skills}.
_GOALS: tuple[tuple[Condition, str], ...] = (
    (
        lambda p: p.kills == 0,
        "Win your first fight — cows and chickens graze west of Lumbridge. ('fight cow')",
    ),
    (
        lambda p: quest_stage(p, "cooks_assistant") == "not_started",
        "Start your first quest: the Cook is fretting in Lumbridge Castle. ('talk')",
    ),
    (
        lambda p: p.combat_level() < 12,
        "Train your combat on the goblins in Lumbridge Forest — "
        "'fight goblin auto' handles a few at once.",
    ),
    (
        _has_no_trade,
        "Pick up a trade: chop trees, mine rocks or fish — and "
        "repeat the work ('mine copper 10', 'fish all').",
    ),
    (
        lambda p: quests_done(p) < 3,
        "Work your quest journal — 'quests' shows where every story starts and what to do next.",
    ),
    (
        lambda p: p.combat_level() < 25,
        "The Stronghold of Security under Barbarian Village is "
        "made for your level — and Al Kharid's mine pays well.",
    ),
    (
        lambda p: quest_points(p) < 12,
        "Earn 12 quest points ({quest_points} so far) — the Champions' Guild "
        "and the Black Knights' Fortress both demand a proven "
        "adventurer.",
    ),
    (
        not_yet(finished("dragon_slayer")),
        "DRAGON SLAYER awaits — speak to the Guildmaster at the "
        "Champions' Guild and earn the right to rune armour. "
        "('quests' tracks each step)",
    ),
    (
        lambda p: not p.members,
        "The members' world is open in this tribute — type 'membership' and the map doubles.",
    ),
    (
        lambda p: p.lvl("slayer") < 20,
        "Take a slayer task from Vannaka in Edgeville — focused "
        "kills, bonus xp, and points for the reward shop.",
    ),
    (
        lambda p: p.combat_level() < 70,
        "Push toward combat 70 — green dragons in the Wilderness "
        "and the Giant Mole under Falador Park are worthy prey.",
    ),
    (
        _ready_for_defenders,
        "The Warriors' Guild in Burthorpe will weigh your arm now "
        "— its cyclopes yield DEFENDERS, tier by tier up to rune.",
    ),
    (
        not_yet(beaten("obor")),
        "A giant key sometimes drops from hill giants — Obor waits "
        "behind the locked door in Edgeville Dungeon.",
    ),
    (
        not_yet(finished("priest_in_peril")),
        "King Roald in Varrock Palace has work east of the Salve — "
        "Morytania (and the Barrows) lie beyond.",
    ),
    (
        lambda p: p.barrows_loots == 0,
        "Six brothers stir beneath the Barrows mounds in Morytania. "
        "Bring a spade, food, and prayers.",
    ),
    (
        lambda p: p.lvl("slayer") < 60,
        "The Slayer Tower rises over Canifis \u2014 three floors of "
        "horrors, and masters in Taverley, Edgeville and Brimhaven "
        "to send you up them.",
    ),
    (
        not_yet(beaten("tztok-jad")),
        "The Fight Caves smoulder in the Karamja volcano — seven "
        "waves, then TzTok-Jad, then the fire cape.",
    ),
    (
        not_yet(beaten(*GOD_WARS_GENERALS)),
        "The God Wars rage beneath the deep Wilderness ('chasm') — four generals, four godswords.",
    ),
    (
        not_yet(beaten("kalphite queen")),
        "Beneath the Kharidian sands the Kalphite Queen waits in "
        "two bodies \u2014 bring crush weapons, waterskins, and "
        "nerve ('south' from Al Kharid).",
    ),
    (
        not_yet(beaten(*DAGANNOTH_KINGS)),
        "Three Kings circle beneath Waterbirth Island \u2014 magic "
        "fells Rex, arrows fell Prime, steel fells Supreme, and "
        "their rings have no equal. (Fremennik Trials first \u2014 "
        "Rellekka, north of Seers')",
    ),
    (
        not_yet(beaten("the nightmare")),
        "Slepe has stopped waking \u2014 beneath its cathedral THE "
        "NIGHTMARE drinks the town's dreams. Crush weapons bite "
        "deepest. (east of Canifis, then south)",
    ),
    (
        not_yet(beaten(*WILDERNESS_WARLORDS)),
        "The WARLORDS of the western Wilderness hold rings, wards "
        "and the dragon pickaxe \u2014 and the Corporeal Beast falls "
        "only to SPEARS. ('wastes' off the deep Wilderness)",
    ),
    (
        _ready_for_slayer_bosses,
        "Your slayer mastery opens five lairs \u2014 the Kraken's "
        "cove, Cerberus' gate, Pollnivneach's smoking well, the "
        "tower's rift and its roof. Trident, boots and the occult "
        "await.",
    ),
    (
        not_yet(finished("dragon_slayer_2")),
        "DRAGON SLAYER II calls \u2014 Dallas Jones digs at Fossil "
        "Island (sail from Port Phasmatys). Hunt the metal dragons "
        "of Lithkren, then face Galvek on the shore of Ungael.",
    ),
    (
        not_yet(beaten("vorkath")),
        "VORKATH, the undead dragon, waits in the crater on Ungael "
        "\u2014 a dragonfire ward and a dragon-hunter weapon turn the "
        "fight. Mind the zombified spawn.",
    ),
    (
        not_yet(finished("song_of_the_elves")),
        "SONG OF THE ELVES \u2014 brave the Underground Pass west of "
        "Ardougne ('pass'): Eluned waits in Isafdar, and the "
        "Fragment of Seren bars the crystal city.",
    ),
    (
        not_yet(beaten("crystalline hunllef")),
        "Prifddinas is open \u2014 descend into THE GAUNTLET and face "
        "the Crystalline Hunllef for the blade of saeldor. "
        "(Zalcano's mine pays miners too.)",
    ),
    (
        not_yet(finished("recipe_for_disaster")),
        "RECIPE FOR DISASTER \u2014 the Culinaromancer has frozen the "
        "Duke's banquet. Gypsy Aris waits at Lumbridge Castle "
        "(40 QP required); the BARROWS GLOVES wait at dessert.",
    ),
    (
        not_yet(beaten("tzkal-zuk")),
        "The INFERNO smoulders beneath Mor Ul Rek ('city' in the "
        "volcano) \u2014 wear your fire cape in, survive eight waves, "
        "and TzKal-Zuk guards the infernal cape at the bottom.",
    ),
    (
        not_yet(beaten("nex")),
        "NEX stirs in the frozen prison beneath the God Wars "
        "('prison') \u2014 slay 40 Ancient followers to open her "
        "door, then four phases for the Torva armour.",
    ),
    (
        not_yet(finished("theatre_of_blood")),
        "THE THEATRE OF BLOOD \u2014 Verzik Vitur runs three acts of "
        "blood magic at Ver Sinhaza (east of Port Phasmatys). The "
        "SCYTHE OF VITUR waits at the finale.",
    ),
    (
        lambda p: mastered_skills(p) == 0,
        "Chase your first level 99 — the Wise Old Man in Draynor sells the cape to prove it.",
    ),
    (
        lambda p: mastered_skills(p) < len(SKILLS),
        "{mastered}/{skills} skills mastered. The grind is the destination.",
    ),
)
_ALL_DONE = (
    "You have conquered Gielinor — every god, every skill, every story. Thank you for playing."
)


def next_goal(p: Player) -> str:
    """The first goal that this player has not reached yet."""
    text = next((text for applies, text in _GOALS if applies(p)), _ALL_DONE)
    return text.format(
        quest_points=quest_points(p), mastered=mastered_skills(p), skills=len(SKILLS)
    )


@command("goal", "goals", "hint")
def cmd_goal(p: Player, _a: str) -> None:
    banner("Next Up", color="bcyan", line_color="teal")
    say("  " + next_goal(p), "bcyan")
    say("  ('quests', 'me' and 'stats' for the full picture)", "grey")


@command("stop")
def cmd_stop(p: Player, _a: str) -> None:
    say("Nothing left to stop.", "grey")

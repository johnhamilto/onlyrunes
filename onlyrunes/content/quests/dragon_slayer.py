"""Crandor & elvarg  (dragons — a dragon-slayer-flavoured expansion)."""

from __future__ import annotations

from typing import Any

from onlyrunes.content.quests.misthalin import need_msg
from onlyrunes.core.animation import tint
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    ITEMS,
    MONSTER_ART,
    MONSTERS,
    QUEST_POINTS,
    QUEST_TALK,
    REGIONS,
    ROCKS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
    add_item,
    add_mob,
)
from onlyrunes.core.term import banner, say, show_art
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import GUILD_QP, quest_points, quest_stage
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, TAN_HIDES
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# New loot loop: green dragons & Elvarg drop dragon bones (bury -> big prayer
# xp) and green dragonhide (tan -> craft the green d'hide armour that already
# exists in the gear tables).
add_item("dragon bones", 90, bury=("prayer", 72))
add_item("green dragonhide", 1500)
add_item("green dragon leather", 1700)
TAN_HIDES["green dragonhide"] = ("green dragon leather", 20)
CRAFT_RECIPES.update(
    {
        "green d'hide vambraces": ("green dragon leather", 1, 57, 62),
        "green d'hide chaps": ("green dragon leather", 2, 60, 124),
        "green d'hide body": ("green dragon leather", 3, 63, 186),
    }
)
# --- Elvarg the dragon: art + a dragonfire moveset -------------------------
_ELVARG_BRAILLE = """
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⠤⣲⠟⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡠⠖⠋⢀⠞⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⠜⡇
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡰⠊⠀⠀⡠⠋⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⠊⡰⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡼⠁⠀⠀⡜⠁⠀⠀⠀⠀⠀⠀⠀⠀⣀⠤⠚⠁⡜⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡇⠀⠀⢸⠀⠀⠀⠀⢀⣀⣀⠤⠖⠈⠀⠀⢀⡜⠀⡀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⠔⠓⠲⢤⣸⠒⣊⣭⠛⠉⠀⠀⠀⠀⠀⢀⣠⢿⡶⠛⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⠇⠀⠀⠀⠀⣹⠎⠀⠀⠑⡄⠀⢀⡠⠔⢊⡥⢺⠋
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⠎⠀⠀⠀⣠⠞⠁⠀⠀⠀⢀⣾⠋⠁⣠⠞⠁⠀⢸⡀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢰⠃⠀⡠⠊⡜⠁⠀⠀⠀⢀⡊⠁⠁⠀⢊⡀⠀⠀⠀⣀⣉⣓⣦⡤⠤
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠘⡤⠊⠁⠸⠀⠀⠀⡠⡖⡝⠀⠀⠀⠀⠀⠈⢉⡩⠭⠒⢋⡟⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡸⠁⠀⠀⠀⠑⠒⠛⠒⠋⠁⠀⠀⠀⠀⠀⠀⠘⠤⣀⡀⠈⣇
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⠜⠁⠀⠀⠀⠀⠀⠀⢀⣀⠤⠄⠀⠀⠀⡰⠚⢧⠉⠒⠒⠮⠽⣾⣦⣀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⠋⠁⡠⣖⠂⠀⠀⠀⡠⠋⠉⠀⡀⠀⠀⢀⡴⠁⠀⠸⡄⠀⠀⠀⠀⡇⠙⢌⠉
⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⠀⠘⠐⠁⣀⡠⠔⠋⣀⣀⡴⠚⠓⡶⣞⣉⣀⣀⡠⢤⠇⠀⠀⠀⢰⣃⡀⠈⢳⡀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⢧⣀⣠⡊⠁⡀⣠⠞⠁⠀⠀⠀⡜⠁⠀⠀⠀⠀⠀⡜⠀⠀⠀⠀⣿⠀⠈⠑⢄⢳
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠰⣽⢻⡏⠁⠀⠀⠀⢀⠞⠑⠦⠤⠤⠤⠄⡸⠁⠀⠀⠀⢸⠉⣆⠀⠀⠘⡾
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠹⠀⠃⠀⠀⠀⢀⢏⠀⠀⠀⠀⠀⠀⡰⠁⠀⠀⠀⠀⢸⠀⠘⡄⠀⠀⠁
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⠀⠑⠦⠤⠤⠄⢲⠁⠀⠀⠀⠀⠀⠘⣆⣀⣹
"""
# blank braille (U+2800) -> real space so the negative space is empty, not a
# filled block; the dot glyphs remain to draw the dragon.
ELVARG_CALM = _ELVARG_BRAILLE.replace("⠀", " ")
ELVARG_FIRE = ELVARG_CALM
ELVARG_DIE = ELVARG_CALM


def _elvarg_intro(name: str) -> list[str]:
    return [
        tint(ELVARG_CALM, "green"),
        tint(ELVARG_CALM, "bgreen", "bold"),
        tint(ELVARG_FIRE, "orange", "bold"),
        tint(ELVARG_FIRE, "byellow", "bold"),
        tint(ELVARG_CALM, "bgreen", "bold"),
    ]


def _elvarg_death(name: str) -> list[str]:
    return [tint(ELVARG_CALM, "bred"), tint(ELVARG_CALM, "grey"), tint(ELVARG_DIE, "grey", "dim")]


def _elvarg_fire(_: Any = None) -> list[str]:
    return [
        tint(ELVARG_FIRE, "orange", "bold"),
        tint(ELVARG_FIRE, "byellow", "bold"),
        tint(ELVARG_FIRE, "bred", "bold"),
    ]


def _elvarg_bite(_: Any = None) -> list[str]:
    return [tint(ELVARG_CALM, "bgreen", "bold"), tint(ELVARG_FIRE, "bred", "bold")]


ELVARG_ATTACKS = [
    {
        "label": "a searing blast of dragonfire",
        "verb": "breathes",
        "color": ("orange", "bold"),
        "builder": _elvarg_fire,
        "mult": 1.5,
        "w": 3,
        "atype": "magic",
        "dragonfire": True,
    },
    {
        "label": "her great fangs",
        "verb": "snaps with",
        "color": ("bgreen", "bold"),
        "builder": _elvarg_bite,
        "mult": 1.0,
        "w": 3,
        "atype": "stab",
    },
    {
        "label": "a lashing tail swipe",
        "verb": "strikes with",
        "color": ("green", "bold"),
        "builder": _elvarg_bite,
        "mult": 1.1,
        "w": 2,
        "atype": "crush",
    },
]
BOSS_INTRO["elvarg"] = _elvarg_intro
BOSS_DEATH["elvarg"] = _elvarg_death
BOSS_TURN["elvarg"] = lambda p, m: boss_take_turn(p, m, ELVARG_ATTACKS)
MONSTER_ART["elvarg"] = ELVARG_CALM
# --- Dragons (green dragon is farmable; Elvarg is the boss) ----------------
add_mob(
    "green dragon",
    {
        "abonus": 0,
        "atktype": ["slash", "dragonfire"],
        "att": 68,
        "cb": 79,
        "dstab": 20,
        "dslash": 20,
        "dcrush": 20,
        "dmagic": -20,
        "drange": 10,
        "def": 68,
        "hp": 75,
        "maxhit": 8,
        "str": 68,
        "weak": "ranged",
    },
    [("dragon bones", 1, 1, 1.0), ("green dragonhide", 1, 1, 1.0), ("coins", 30, 120, 0.8)],
    rank="hard",
)
add_mob(
    "elvarg",
    {
        "abonus": 0,
        "atktype": ["slash", "dragonfire"],
        "att": 120,
        "cb": 83,
        "dstab": 10,
        "dslash": 45,
        "dcrush": 45,
        "dmagic": 25,
        "drange": 30,
        "def": 75,
        "hp": 120,
        "maxhit": 10,
        "str": 120,
        "weak": "stab",
    },
    [
        ("dragon bones", 1, 1, 1.0),
        ("green dragonhide", 2, 3, 1.0),
        ("coins", 1000, 3000, 1.0),
        ("dragon med helm", 1, 1, 0.04),
    ],
)
MONSTERS["elvarg"]["boss"] = True
MONSTERS["elvarg"]["rank"] = "boss"
BOSSES.add("elvarg")
# --- Crandor: a volcanic dragon isle reached by sailing from Karamja -------
ROOMS.update(
    {
        "crandor": dict(
            name="Crandor",
            desc="A volcanic island long shunned by sailors. Black sand, the bones "
            "of failed adventurers, and green dragons basking in the heat. A "
            "dragon's roar rolls down from the caldera.",
            exits={"sail": "karamja_port", "caldera": "elvarg_lair"},
            monsters=["skeleton", "green dragon"],
        ),
        "elvarg_lair": dict(
            name="Elvarg's Lair",
            desc="The molten heart of Crandor. Elvarg, the dread green dragon, "
            "coils atop a hoard of charred bones and gold.",
            exits={"out": "crandor"},
            monsters=["elvarg"],
        ),
    }
)
ROOMS["karamja_port"]["exits"]["sail"] = "crandor"
TRAVEL_HUBS["crandor"] = "crandor"
TRAVEL_NAMES.append("Crandor")
# Earn 12 quest points, talk to the Guildmaster at the Champions' Guild, then
# Oziach west of Edgeville. Gather the three map pieces, buy and repair the
# Lady Lumbridge at Port Sarim, and slay Elvarg. Rewards: 18,650 strength and
# defence xp and the right to wear the rune platebody / green d'hide body.
QUEST_POINTS.update(
    {
        "cooks_assistant": 1,
        "sheep_shearer": 1,
        "dorics_quest": 1,
        "romeo_juliet": 5,
        "vampyre_slayer": 3,
        "restless_ghost": 1,
        "rune_mysteries": 1,
        "imp_catcher": 1,
        "witch_potion": 1,
        "ernest_chicken": 4,
        "dragon_slayer": 2,
    }
)
ALL_QUESTS["dragon_slayer"] = "Dragon Slayer"
MAP_PIECES = ["melzar's map piece", "wormbrain's map piece", "lozar's map piece"]
for _piece in MAP_PIECES:
    add_item(_piece, 1)
add_item(
    "anti-dragon shield",
    40,
    equip={
        "amagic": -8,
        "arange": -2,
        "dstab": 7,
        "dslash": 9,
        "dcrush": 8,
        "dmagic": 1,
        "drange": 9,
        "slot": "shield",
    },
)
# the classic rewards are locked behind the quest
ITEMS["rune platebody"]["equip"]["quest"] = "dragon_slayer"
ITEMS["green d'hide body"]["equip"]["quest"] = "dragon_slayer"
SHOPS["oziach"] = {"anti-dragon shield": 40, "rune platebody": 65000, "green d'hide body": 7800}
ROOMS.update(
    {
        "champions_guild": dict(
            name="Champions' Guild",
            desc="A proud hall south-west of Varrock where only proven "
            "adventurers may enter. The Guildmaster sizes you up from his "
            "chair by the fire.",
            exits={"east": "varrock_gate"},
            npc="dragon_slayer",
        ),
        "oziach_hut": dict(
            name="Oziach's Hut",
            desc="A shabby hut by the river west of Edgeville. Oziach, a "
            "wild-eyed armourer, mutters about dragons as he works.",
            exits={"east": "edgeville"},
            npc="oziach",
            shop="oziach",
        ),
        "melzars_maze": dict(
            name="Melzar's Maze",
            desc="A decaying stronghold north of Rimmington, sealed since Crandor "
            "fell. The shambling dead wander halls that still reek of ash.",
            exits={"out": "rimmington"},
            monsters=["zombie", "skeleton", "giant rat"],
        ),
    }
)
ROOMS["varrock_gate"]["exits"]["guild"] = "champions_guild"
ROOMS["edgeville"]["exits"]["hut"] = "oziach_hut"
ROOMS["rimmington"]["exits"]["maze"] = "melzars_maze"
ROOMS["port_sarim"]["exits"]["crandor"] = "crandor"
ROOMS["port_sarim"]["npc"] = "klarense"
REGIONS.update(
    {"champions_guild": "Varrock", "oziach_hut": "Edgeville", "melzars_maze": "Rimmington"}
)
# Crandor is unreachable until the Lady Lumbridge is seaworthy
ROOMS["crandor"]["qlock"] = (
    "dragon_slayer",
    ("sail", "complete"),
    "The reefs around Crandor have sunk every ship that dared approach. You "
    "need a seaworthy ship and a route through the reef. (Quest: Dragon Slayer)",
)


def talk_guildmaster(p: Player) -> None:
    stage = quest_stage(p, "dragon_slayer")
    if stage == "not_started":
        qp = quest_points(p)
        if qp < GUILD_QP:
            say(
                "Guildmaster: \"Champions only! Prove yourself on Gielinor's "
                f"quests and return with {GUILD_QP} quest points. You have "
                f'{qp}."',
                "byellow",
            )
            say("  (Check your progress with 'quests'.)", "grey")
            return
        banner("Quest Start: Dragon Slayer", color="purple", line_color="bmagenta")
        say(
            'Guildmaster: "So you seek the right to wear rune armour? Then '
            "hear this: ELVARG, the dragon of Crandor, burned that isle to "
            "cinders and has never been slain. Speak to OZIACH, the armourer "
            'in a hut west of Edgeville — only he can grant you the honour."'
        )
        p.quests["dragon_slayer"] = "started"
    elif stage == "complete":
        say('Guildmaster: "The slayer of Elvarg! Drinks are on the guild, champion."')
    else:
        say("Guildmaster: \"Oziach's hut is west of Edgeville ('hut'). Elvarg awaits.\"")


def talk_oziach(p: Player) -> None:
    stage = quest_stage(p, "dragon_slayer")
    if stage == "started":
        banner("Dragon Slayer", color="purple", line_color="bmagenta")
        say(
            "Oziach: \"Rune armour, is it? Slay ELVARG of Crandor and you've "
            "earned it. But no ship's route to Crandor survives whole — the "
            'map was torn in three:"'
        )
        say("  • MELZAR'S piece — search Melzar's Maze, north of Rimmington", "bcyan")
        say("  • WORMBRAIN'S piece — a goblin of Lumbridge Forest swallowed it", "bcyan")
        say("  • LOZAR'S piece — locked in a magic chest in Draynor Manor", "bcyan")
        say('Oziach: "Take this as well — no shield, no dragon-slaying."')
        p.add("anti-dragon shield")
        say("(He hands you an ANTI-DRAGON SHIELD — equip it before facing dragonfire!)", "bgreen")
        say('"With all three pieces, buy a ship from KLARENSE at Port Sarim."')
        p.quests["dragon_slayer"] = "maps"
    elif stage == "maps":
        missing = [i for i in MAP_PIECES if not p.has(i)]
        if missing:
            need_msg("Oziach", missing)
        else:
            say('Oziach: "The whole map! Now buy that ship off KLARENSE at Port Sarim and sail."')
    elif stage == "sail":
        say(
            'Oziach: "The Lady Lumbridge is ready — sail from Port Sarim '
            "('go crandor') and end Elvarg!\""
        )
    elif stage == "complete":
        say(
            'Oziach: "Dragon Slayer! My rune platebodies are yours to buy — '
            "and at last to wear. ('shop')\""
        )
    else:
        say(
            'Oziach: "I only deal with champions. See the Guildmaster at the '
            "Champions' Guild, south-west of Varrock.\""
        )


def talk_klarense(p: Player) -> None:
    stage = quest_stage(p, "dragon_slayer")
    if stage in ("sail", "complete"):
        say("Klarense: \"She's your ship now. Fair winds to Crandor! ('go crandor')\"")
        return
    if stage != "maps":
        say(
            'Klarense: "Fine ship, the Lady Lumbridge. Not for sale, mind... '
            'unless a dragon-slaying came into it."'
        )
        return
    missing = [i for i in MAP_PIECES if not p.has(i)]
    if missing:
        need_msg("Klarense", missing)
        return
    needs = []
    if not p.has("coins", 2000):
        needs.append("2,000 coins")
    if not p.has("steel bar", 2):
        needs.append("2 steel bars (to patch the hull)")
    if not p.has("hammer"):
        needs.append("a hammer")
    if needs:
        say(
            'Klarense: "The Lady Lumbridge is yours for 2,000 coins — but '
            "her hull needs work. Bring " + ", ".join(needs) + '."',
            "byellow",
        )
        return
    p.take("coins", 2000)
    p.take("steel bar", 2)
    for i in MAP_PIECES:
        p.take(i)
    banner("The Lady Lumbridge is seaworthy!", color="bcyan", line_color="bcyan")
    say(
        "You hammer steel plate over her hull and chart the reef from the "
        "three map pieces. Klarense signs her over. Crandor lies dead ahead — "
        "'go crandor'. Bring your anti-dragon shield!",
        "bgreen",
    )
    p.quests["dragon_slayer"] = "sail"


@on_kill.listen()
def _dragon_slayer_kill(p: Player, target: str) -> None:
    if (
        target == "goblin"
        and quest_stage(p, "dragon_slayer") == "maps"
        and not p.has("wormbrain's map piece")
    ):
        p.add("wormbrain's map piece")
        say(
            "This goblin was Wormbrain — the wretch had swallowed a scrap of "
            "parchment. WORMBRAIN'S MAP PIECE is yours!",
            "bgreen",
        )
    if target == "elvarg" and quest_stage(p, "dragon_slayer") == "sail":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Dragon Slayer", color="byellow", line_color="gold")
        say(
            "Elvarg is slain and Crandor is avenged! Word of your deed spreads "
            "across Gielinor. 18,650 strength and defence xp awarded — and you "
            "have earned the right to wear the RUNE PLATEBODY and GREEN D'HIDE "
            "BODY. (Oziach sells both.)"
        )
        p.gain_xp("strength", 18650)
        p.gain_xp("defence", 18650)
        p.quests["dragon_slayer"] = "complete"


QUEST_TALK["dragon_slayer"] = talk_guildmaster
QUEST_TALK["oziach"] = talk_oziach
QUEST_TALK["klarense"] = talk_klarense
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

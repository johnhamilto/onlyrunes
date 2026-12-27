"""Wilderness warlords  (the boss trio, scorpia, chaos ele, kolodion, corp)."""

from __future__ import annotations

from onlyrunes.content.quests.misthalin import complete_banner
from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, QUEST_TALK, ROOMS, add_item, command
from onlyrunes.core.term import banner, say
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES


def talk_fenkenstrain(p: Player) -> None:
    stage = quest_stage(p, "fenkenstrain")
    if stage == "not_started":
        banner("Quest Start: Creature of Fenkenstrain", color="purple", line_color="bmagenta")
        say(
            'Dr Fenkenstrain: "Science requires MATERIALS. Bring me five '
            "big bones, a needle and thread, and together we shall give "
            'death a stern talking-to."'
        )
        p.quests["fenkenstrain"] = "parts"
    elif stage == "parts":
        if p.count("big bones") >= 5 and p.has("needle") and p.has("thread"):
            p.take("big bones", 5)
            p.take("needle")
            p.take("thread")
            p.quests["fenkenstrain"] = "creature"
            say(
                "The doctor stitches, hums, and throws the great switch. "
                "LIGHTNING — and the thing on the slab sits up, looks at "
                'you both... and goes BERSERK! "Contain it! CONTAIN '
                'IT!"',
                "bmagenta",
                "bold",
            )
        else:
            say(
                'Dr Fenkenstrain: "Five big bones, a needle, thread! '
                "Graveyards are FULL of donors, none of them using their "
                'bones."'
            )
    elif stage == "creature":
        say("Dr Fenkenstrain (from behind a cabinet): \"CONTAIN IT! 'fight the experiment'!\"")
    elif stage == "loose":
        complete_banner("Creature of Fenkenstrain")
        say(
            'Dr Fenkenstrain mops his brow: "Science thanks you. Take '
            "this ring — I shan't be needing charm where I'm hiding.\" "
            "4,000 crafting and prayer xp awarded!",
            "gold",
            "bold",
        )
        p.add("ring of charos")
        p.gain_xp("crafting", 4000)
        p.gain_xp("prayer", 4000)
        p.quests["fenkenstrain"] = "complete"
    elif stage == "complete":
        say(
            'Dr Fenkenstrain: "The experiments outside? Harmless. '
            'Mostly. Splendid training, actually."'
        )


@on_kill.listen()
def _experiment_kill(p: Player, target: str) -> None:
    if target == "the experiment" and quest_stage(p, "fenkenstrain") == "creature":
        p.quests["fenkenstrain"] = "loose"
        say("The creature slumps, contained at last. The doctor will want a word.", "bgreen")


QUEST_TALK["fenkenstrain"] = talk_fenkenstrain
# West of the deep Wilderness the wastes belong to monsters with names:
# Callisto the bear, Venenatis the weaver, Vet'ion the twice-buried,
# Scorpia in her pit, the Chaos Elemental over the mud — Kolodion's Mage
# Arena where only magic counts — and in a cave of old dark, the
# CORPOREAL BEAST, whose hide only spears pierce.

# --- items -----------------------------------------------------------------
add_item("tyrannical ring", 400000, members=True, equip={"slot": "ring", "acrush": 4, "dcrush": 8})
add_item("treasonous ring", 400000, members=True, equip={"slot": "ring", "astab": 4, "dstab": 8})
add_item(
    "ring of the gods",
    500000,
    members=True,
    equip={"slot": "ring", "prayer": 4, "dstab": 2, "dslash": 2, "dcrush": 2},
)
add_item(
    "dragon pickaxe",
    900000,
    members=True,
    tool="pickaxe",
    tier=7,
    equip={
        "slot": "weapon",
        "astab": 28,
        "acrush": 22,
        "str": 30,
        "req": {"attack": 60, "mining": 61},
    },
)
EFFECT_NOTES["dragon pickaxe"] = (
    "the miner's dream — its point counts as +3 mining levels while you dig"
)
add_item("odium shard", 60000, members=True)
add_item("malediction shard", 60000, members=True)
add_item(
    "odium ward",
    220000,
    members=True,
    equip={
        "slot": "shield",
        "arange": 12,
        "drange": 30,
        "dstab": 20,
        "dslash": 20,
        "dcrush": 20,
        "req": {"defence": 60},
    },
)
add_item(
    "malediction ward",
    220000,
    members=True,
    equip={
        "slot": "shield",
        "amagic": 12,
        "dmagic": 30,
        "dstab": 20,
        "dslash": 20,
        "dcrush": 20,
        "req": {"defence": 60},
    },
)
CRAFT_RECIPES.update(
    {
        "odium ward": ("odium shard", 3, 75, 300),
        "malediction ward": ("malediction shard", 3, 75, 300),
    }
)
add_item(
    "spirit shield",
    150000,
    members=True,
    equip={
        "slot": "shield",
        "dstab": 30,
        "dslash": 30,
        "dcrush": 30,
        "dmagic": 30,
        "drange": 30,
        "req": {"defence": 65},
    },
)
add_item("holy elixir", 100000, members=True)
add_item(
    "blessed spirit shield",
    600000,
    members=True,
    equip={
        "slot": "shield",
        "dstab": 45,
        "dslash": 45,
        "dcrush": 45,
        "dmagic": 45,
        "drange": 45,
        "prayer": 3,
        "req": {"defence": 70, "prayer": 60},
    },
)
add_item("god cape", 80000, members=True, equip={"slot": "cape", "amagic": 10, "dmagic": 10})
EFFECT_NOTES["god cape"] = "imbued at the Mage Arena by the god you chose — the mage's cape"
add_item(
    "god staff",
    60000,
    members=True,
    equip={"slot": "weapon", "amagic": 6, "dmagic": 2, "req": {"magic": 60}},
)


@command("bless")
def cmd_bless(p: Player, arg: str) -> bool | None:
    """Spirit shield + holy elixir at an altar -> blessed spirit shield."""
    if not ROOMS[p.location].get("prayer_altar"):
        say("You need an altar to bless anything.")
        return None
    if not (p.has("spirit shield") and p.has("holy elixir")):
        say("Blessing takes a spirit shield and a holy elixir — the Corporeal Beast guards both.")
        return None
    if p.lvl("prayer") < 85:
        say("You need prayer level 85 to channel the blessing.")
        return None
    p.take("spirit shield")
    p.take("holy elixir")
    p.add("blessed spirit shield")
    p.gain_xp("prayer", 1500)
    say("Light pools in the shield's heart — you raise a BLESSED SPIRIT SHIELD.", "gold", "bold")
    return True

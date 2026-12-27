"""Mage Arena II: three followers of the gods, and Kolodion's imbued god cape."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from onlyrunes.content.bosses.common import add_boss
from onlyrunes.content.bosses.effects import fx_bolt, fx_bolt_blue, fx_lash, fx_smash
from onlyrunes.core.buttons import Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.core.tables import EFFECT_NOTES, ITEMS, QUEST_SPAWNS, Monster, add_item, command
from onlyrunes.core.term import paint, say
from onlyrunes.systems.combat.attacks import Attack, moveset
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.records.recipes import recipe_source

IMBUED, LEVEL = "imbued god cape", 75
#: what Kolodion asks for -> who has it
PARTS = {
    "justiciar's hand": "justiciar zachariah",
    "demon's heart": "porazdir",
    "ent's roots": "derwen",
}

add_item(
    IMBUED,
    80000,
    members=True,
    no_ge=True,
    equip={
        "slot": "cape",
        "amagic": 15,
        "dmagic": 15,
        "mdmg": 2,
        "rune_save": 0.80,
        "req": {"magic": LEVEL},
    },
)
EFFECT_NOTES[IMBUED] = "makes 80% of your casts free"
for _part, _foe in PARTS.items():
    add_item(_part, 1, members=True, no_ge=True)
    EFFECT_NOTES[_part] = "Kolodion wants it, to imbue a god cape ('imbue' in his arena)"


def _roots_drink(p: Player, m: Monster, dmg: int) -> None:
    healed = min(dmg, m["hp"] - m["cur"])
    if healed > 0:
        m["cur"] += healed
        print("  " + paint(f"The roots drink. Derwen heals {healed}.", "green"))


def _stats(level: int, hp: int, top: int, weak: str = "magic") -> dict[str, Any]:
    guard = {stat: 90 for stat in ("dstab", "dslash", "dcrush", "drange")}
    return {
        "abonus": 50,
        "atktype": ["magic"],
        "att": 165,
        "cb": level,
        **guard,
        "dmagic": 65,
        "def": 95,
        "hp": hp,
        "maxhit": top,
        "str": 150,
        "weak": weak,
    }


def _drops(part: str) -> list[tuple[str, int, int, float]]:
    return [
        (part, 1, 1, 1.0),
        ("death rune", 20, 50, 1.0),
        ("blood rune", 15, 40, 0.8),
        ("soul rune", 5, 15, 0.4),
        ("coins", 3000, 9000, 1.0),
    ]


add_boss(
    "justiciar zachariah",
    _stats(348, 250, 22),
    _drops("justiciar's hand"),
    moveset(
        [
            Attack(
                label="a pillar of white light",
                verb="calls down",
                color=("bwhite", "bold"),
                frames=fx_bolt_blue,
                mult=1.1,
                weight=3,
                style="magic",
            ),
            Attack(
                label="the flat of his great shield",
                verb="swings",
                color=("grey",),
                frames=fx_smash,
                mult=0.9,
                weight=2,
                style="crush",
            ),
        ]
    ),
    art=r"""
        _/^\_
       [ + + ]     __
       /|:::|\    |++|     JUSTICIAR ZACHARIAH
      / |:::| \___|++|      raises a white shield.
        |:::|     |__|
        /_/ \_\
""",
    mage_only=True,
)
add_boss(
    "porazdir",
    _stats(235, 200, 24),
    _drops("demon's heart"),
    moveset(
        [
            Attack(
                label="a ball of black fire",
                verb="hurls",
                color=("bred", "bold"),
                frames=fx_bolt,
                mult=1.1,
                weight=3,
                style="magic",
            ),
            Attack(
                label="a whip of flame",
                verb="cracks",
                color=("orange",),
                frames=fx_lash,
                mult=0.8,
                weight=2,
                style="slash",
            ),
        ]
    ),
    art=r"""
      \\  ___  //
       \\/o o\//    ,
        ( vvv )    /|      PORAZDIR, all horn
       /|#####|\__/ |       and black fire.
      / |#####|     '
        /_/ \_\
""",
    mage_only=True,
)
add_boss(
    "derwen",
    _stats(235, 220, 20),
    _drops("ent's roots"),
    moveset(
        [
            Attack(
                label="a storm of green sparks",
                verb="shakes loose",
                color=("bgreen", "bold"),
                frames=fx_bolt,
                mult=1.1,
                weight=3,
                style="magic",
            ),
            Attack(
                label="roots that drink your blood",
                verb="sends",
                color=("green",),
                frames=fx_lash,
                mult=0.6,
                weight=2,
                style="ranged",
                effect=_roots_drink,
            ),
        ]
    ),
    art=r"""
       ,%%&%&&%%,
      %&%(o  o)%&%
       '%| ~~ |%'          DERWEN stirs, and
         |    |\__          so do his roots.
       _/|_||_|\_
     ~~  ~~  ~~  ~~
""",
    mage_only=True,
)


def _invited(p: Player) -> bool:
    """They come once you have beaten Kolodion and can wear the cape."""
    return bool(p.kill_log.get("kolodion")) and p.base_lvl("magic") >= LEVEL


QUEST_SPAWNS.extend(("mage_arena", foe, _invited) for foe in PARTS.values())


def _has_cape(p: Player) -> bool:
    return p.has("god cape") or p.equipment.get("cape") == "god cape"


@command("imbue")
def cmd_imbue(p: Player, _a: str) -> bool | None:
    """Kolodion turns a god cape and the three parts into an imbued one."""
    if p.location != "mage_arena":
        say("Kolodion imbues god capes at the Mage Arena, in the Western Wastes.", "grey")
        return None
    if not _invited(p):
        say(f'Kolodion: "Beat me first, and come back with magic {LEVEL}."', "byellow")
        return None
    short = [f"{part} (from {foe.title()})" for part, foe in PARTS.items() if not p.has(part)]
    if not _has_cape(p):
        short.append("a god cape")
    if short:
        say('Kolodion: "I still need: ' + ", ".join(short) + '."', "byellow")
        return None
    for part in PARTS:
        p.take(part)
    if p.equipment.get("cape") == "god cape":
        p.equipment["cape"] = IMBUED
    else:
        p.take("god cape")
        p.add(IMBUED)
    log_loot(p, IMBUED, 1, "kolodion")
    say(
        f"The cape drinks all three, and settles. It {EFFECT_NOTES[IMBUED]}, up from "
        f"{ITEMS['god cape']['equip']['rune_save']:.0%}.",
        "bgreen",
    )
    return True


@recipe_source
def _imbue_recipe() -> Iterator[Any]:
    needs = {"god cape": 1, **dict.fromkeys(PARTS, 1)}
    yield ("imbue", IMBUED, 1, needs, f"magic {LEVEL}", "Kolodion at the Mage Arena")


@room_buttons(order=92)
def _kolodions_offer(p: Player) -> list[Group]:
    if p.location != "mage_arena" or not _invited(p):
        return []
    ready = _has_cape(p) and all(p.has(part) for part in PARTS)
    note = "ready" if ready else f"{sum(p.has(x) for x in PARTS)} of 3 parts"
    return [Group("Kolodion's altar", "thing", ["imbue"], note)]

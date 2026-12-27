"""Barrows."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.core.animation import tint
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BARROWS_GEAR,
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    BROTHERS,
    MONSTER_ART,
    MONSTERS,
    Monster,
    add_item,
    add_mob,
    command,
)
from onlyrunes.core.term import banner, bar_meter, paint, say, show_art
from onlyrunes.systems.combat.autofight import brothers_left, start_auto
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.formulas import accuracy, player_def_roll
from onlyrunes.systems.combat.monster_turn import player_recoil
from onlyrunes.systems.combat.status import end_monster_turn
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.records.collection_log import log_loot
from onlyrunes.systems.world.look import cmd_look

_BROTHER_STATS = {
    "abonus": 30,
    "att": 100,
    "cb": 115,
    "dstab": 60,
    "dslash": 60,
    "dcrush": 60,
    "dmagic": 40,
    "drange": 60,
    "def": 70,
    "hp": 100,
    "maxhit": 16,
    "str": 100,
    "weak": "magic",
}
for _b in BROTHERS:
    _s = dict(_BROTHER_STATS)
    _s["atktype"] = ["slash"]
    add_mob(_b, _s, [("coins", 100, 600, 0.6)], members=True)
    MONSTERS[_b]["boss"] = True
    MONSTERS[_b]["rank"] = "boss"
    BOSSES.add(_b)
BARROWS_ART = r"""
        _______
       /  RIP  \
      |  .-=-.  |
      | (  x  ) |
     _|__|___|__|_
"""


def _brother_intro(name: str) -> list[str]:
    return [
        tint(BARROWS_ART, "grey", "dim"),
        tint(BARROWS_ART, "grey"),
        tint(BARROWS_ART, "purple", "bold"),
        tint(BARROWS_ART, "bmagenta", "bold"),
    ]


def _brother_death(name: str) -> list[str]:
    return [
        tint(BARROWS_ART, "purple"),
        tint(BARROWS_ART, "grey"),
        tint(BARROWS_ART, "grey", "dim"),
    ]


for _b in BROTHERS:
    MONSTER_ART[_b] = BARROWS_ART
    BOSS_INTRO[_b] = _brother_intro
    BOSS_DEATH[_b] = _brother_death


def _brother_take_turn(p: Player, m: Monster) -> Any:
    """Each wight fights with its brother's old power."""
    name = m["name"].split(" ")[0]
    style = BROTHERS[m["name"]]
    verb = {
        "magic": "hurls a gout of blighted fire",
        "ranged": "looses a volley of black bolts",
        "melee": "swings his weapon in a killing arc",
    }
    say(f"{m['name'].title()} {verb[style]}!", "purple", "bold")
    m_att_roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    dtype = {"magic": "magic", "ranged": "ranged"}.get(style, "crush")
    p_def_roll = player_def_roll(p, dtype)
    max_hit = m["max_hit"]
    if name == "dharok":  # hits harder as HIS wounds deepen
        max_hit = int(max_hit * (1 + (1 - m["cur"] / m["hp"])))
    prot = {"magic": "magic", "ranged": "ranged"}.get(style, "melee")
    protected = p.prayer_protects(prot) and name != "verac"
    if random.random() < accuracy(m_att_roll, p_def_roll):
        dmg = random.randint(0, max_hit)
        if protected:
            dmg = int(dmg * 0.5)
        p.hp -= dmg
        hpbar = "  " + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18)
        if name == "verac" and dmg and p.prayer_protects("melee"):
            print(
                "  "
                + paint(f"Verac's flail swings THROUGH your prayer for {dmg}!", "bmagenta")
                + hpbar
            )
        elif dmg == 0:
            print("  " + paint("Its blow grazes you. (0)", "grey") + hpbar)
        else:
            print("  " + paint(f"It hits you for {dmg}.", "bred") + hpbar)
        if p.hp > 0 and dmg > 0:
            player_recoil(p, m, dmg)
            if name == "ahrim" and random.random() < 0.25:
                p.stat_drain["strength"] = p.stat_drain.get("strength", 0) + 2
                print("  " + paint("Ahrim's blight saps your strength! (-2)", "bblue"))
            elif name == "guthan" and m["cur"] < m["hp"]:
                heal = dmg // 2
                if heal:
                    m["cur"] = min(m["hp"], m["cur"] + heal)
                    print("  " + paint(f"Guthan's spear siphons your life (+{heal}).", "lime"))
            elif name == "torag" and random.random() < 0.25:
                p.run_energy = max(0, p.run_energy - 20)
                print("  " + paint("Torag's hammers crush your stamina (-20 energy).", "bblue"))
            elif name == "karil" and random.random() < 0.25:
                p.stat_drain["defence"] = p.stat_drain.get("defence", 0) + 2
                print("  " + paint("Karil's taint corrodes your defence! (-2)", "bblue"))
    else:
        print("  " + paint("You weather the wight's assault.", "grey"))
    return end_monster_turn(p)


for _b in BROTHERS:
    BOSS_TURN[_b] = _brother_take_turn


# --- dig / loot ------------------------------------------------------------------------
@command("dig")
@extensible
def cmd_dig(p: Player, arg: str) -> bool | None:
    if p.location == "falador_park":
        if not p.find_tool("spade"):
            say("You need a spade (general store).", "byellow")
            return None
        say(
            "You dig into the great molehill and tumble into a dark, earth-smelling burrow...",
            "brown",
        )
        p.location = "mole_lair"
        return cmd_look(p, "")
    if p.location != "barrows_mounds":
        say("There's nothing worth digging here.", "grey")
        return None
    if not p.find_tool("spade"):
        say("You need a spade (general store).", "byellow")
        return None
    slain = set(p.barrows)
    left = [b for b in BROTHERS if b not in slain]
    if not left:
        say("All six mounds lie quiet. The tunnel below is open — 'loot' the chest!", "bgreen")
        return None
    want = arg.strip().lower()
    target = next((b for b in left if want and want in b), left[0])
    say(
        f"You dig into the mound... and drop into a burial crypt. "
        f"({len(slain)}/6 brothers at rest)",
        "purple",
    )
    start_combat(p, target)
    return None


@command("loot")
def cmd_loot(p: Player, _a: str) -> None:
    if p.location != "barrows_mounds":
        say("There's no chest to loot here.", "grey")
        return
    slain = set(p.barrows)
    left = [b for b in BROTHERS if b not in slain]
    if left:
        say(
            f"The tunnel is sealed while brothers still stir — {len(left)} mound(s) to go. ('dig')",
            "byellow",
        )
        return
    p.barrows = []
    p.barrows_loots = p.barrows_loots + 1
    show_art(ART_QUEST, "gold", center=True)
    banner("THE BARROWS CHEST", color="purple", line_color="bmagenta")
    coins = random.randint(4000, 20000)
    p.add("coins", coins)
    say(f"  Coins x{coins:,}", "gold")
    for rune, lo, hi in [("death rune", 8, 40), ("chaos rune", 15, 60), ("nature rune", 5, 25)]:
        q = random.randint(lo, hi)
        p.add(rune, q)
        say(f"  {rune} x{q}", "byellow")
    if random.random() < 0.30:
        piece = random.choice(BARROWS_GEAR)
        p.add(piece)
        log_loot(p, piece, 1, "barrows")
        say(f"  ✦ BARROWS: {piece}!", "bmagenta", "bold")
    else:
        say("  (No barrows equipment this time — the brothers stir again.)", "grey")
    say("The mounds seal themselves behind you. The dead do not stay dead here.", "purple")


@on_kill.listen()
def _barrows_on_kill(p: Player, target: str) -> None:
    if target not in BROTHERS or p.location != "barrows_mounds":
        return
    if target not in p.barrows:
        p.barrows.append(target)
    n = len(p.barrows)
    if n >= len(BROTHERS):
        say(
            "The last wight crumbles. Below the mounds, a tunnel grinds open — 'loot' the chest!",
            "bmagenta",
            "bold",
        )
    else:
        say(f"{target.title()} returns to his rest. ({n}/6 — 'dig' the next mound)", "purple")


# --- Barrows gear (weapon + body per brother; wear both for the set effect) ---
BARROWS_GEAR.extend(
    [
        "dharok's greataxe",
        "dharok's platebody",
        "ahrim's staff",
        "ahrim's robetop",
        "karil's crossbow",
        "karil's leathertop",
        "guthan's warspear",
        "guthan's platebody",
        "torag's hammers",
        "torag's platebody",
        "verac's flail",
        "verac's brassard",
    ]
)
add_item(
    "dharok's greataxe",
    800000,
    members=True,
    equip={"aslash": 90, "acrush": 70, "str": 105, "slot": "weapon", "req": {"attack": 70}},
)
add_item(
    "dharok's platebody",
    800000,
    members=True,
    equip={
        "dstab": 90,
        "dslash": 88,
        "dcrush": 85,
        "dmagic": -5,
        "drange": 90,
        "slot": "body",
        "req": {"defence": 70},
    },
)
add_item(
    "ahrim's staff",
    700000,
    members=True,
    equip={"amagic": 25, "dmagic": 15, "mdmg": 5, "slot": "weapon", "req": {"magic": 70}},
)
add_item(
    "ahrim's robetop",
    700000,
    members=True,
    equip={
        "amagic": 22,
        "dmagic": 60,
        "dstab": 35,
        "dslash": 30,
        "dcrush": 40,
        "slot": "body",
        "req": {"magic": 70},
    },
)
add_item(
    "karil's crossbow",
    700000,
    members=True,
    equip={"arange": 94, "slot": "weapon", "req": {"ranged": 70}},
)
add_item(
    "karil's leathertop",
    700000,
    members=True,
    equip={
        "drange": 90,
        "dmagic": 45,
        "dstab": 45,
        "dslash": 40,
        "dcrush": 45,
        "arange": 3,
        "slot": "body",
        "req": {"ranged": 70},
    },
)
add_item(
    "guthan's warspear",
    750000,
    members=True,
    equip={
        "astab": 85,
        "aslash": 70,
        "acrush": 70,
        "str": 85,
        "slot": "weapon",
        "req": {"attack": 70},
    },
)
add_item(
    "guthan's platebody",
    750000,
    members=True,
    equip={
        "dstab": 88,
        "dslash": 86,
        "dcrush": 83,
        "dmagic": -5,
        "drange": 88,
        "slot": "body",
        "req": {"defence": 70},
    },
)
add_item(
    "torag's hammers",
    700000,
    members=True,
    equip={"acrush": 90, "str": 90, "slot": "weapon", "req": {"attack": 70}},
)
add_item(
    "torag's platebody",
    700000,
    members=True,
    equip={
        "dstab": 92,
        "dslash": 90,
        "dcrush": 88,
        "dmagic": -4,
        "drange": 92,
        "slot": "body",
        "req": {"defence": 70},
    },
)
add_item(
    "verac's flail",
    750000,
    members=True,
    equip={
        "acrush": 88,
        "astab": 70,
        "str": 84,
        "prayer": 3,
        "slot": "weapon",
        "req": {"attack": 70},
    },
)
add_item(
    "verac's brassard",
    750000,
    members=True,
    equip={
        "dstab": 85,
        "dslash": 83,
        "dcrush": 84,
        "dmagic": 0,
        "drange": 85,
        "prayer": 3,
        "slot": "body",
        "req": {"defence": 70},
    },
)


@cmd_dig.around
def _auto_dig(inner: Callable[..., Any], p: Player, arg: str) -> Any:
    words = arg.lower().split()
    if p.location != "barrows_mounds" or not (set(words) & {"auto", "all"}):
        return inner(p, arg)
    left = brothers_left(p)
    if not left:
        return inner(p, "")
    if not p.find_tool("spade"):
        say("You need a spade (general store).", "byellow")
        return False
    for b in left:
        why = boss_auto_block(p, b)
        if why:
            say(f"You can't auto-fight the brothers yet. {b.title()}: {why}.", "bmagenta")
            return False
    start_auto(p, left[0], len(left), barrows=True)

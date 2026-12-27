"""Reforging the four godswords, their special attacks, and counting kills of a god's followers."""

from __future__ import annotations

from onlyrunes.content.troll_country.god_wars import GWD_FOLLOWERS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BARROWS_GEAR, EFFECT_NOTES, ROOMS, Monster, add_item
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.gear_effects import BARROWS_SET_NOTES
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.skills.smithing import SMITH_SPECIAL

_GS_EQUIP = {"aslash": 95, "acrush": 80, "str": 110, "slot": "weapon", "req": {"attack": 75}}
for _gs in ("bandos godsword", "armadyl godsword", "zamorak godsword", "saradomin godsword"):
    add_item(_gs, 3000000, members=True, equip=dict(_GS_EQUIP))


def _bgs_after(p: Player, m: Monster) -> None:
    m["defence"] = max(1, m["defence"] - 15)
    print("  " + paint("The blow SHATTERS its defences!", "byellow"))


def _zgs_after(p: Player, m: Monster) -> None:
    m["stunned"] = True
    print("  " + paint("Ice erupts — it is frozen solid and loses its next turn!", "bcyan"))


def _sgs_after(p: Player, m: Monster) -> None:
    heal = 15
    p.hp = max(p.hp, min(p.max_hp, p.hp + heal))
    p.prayer_points = min(p.prayer_max(), p.prayer_points + 5)
    print("  " + paint(f"Holy light knits your wounds (+{heal} hp, +5 prayer).", "bgreen"))


SPECIAL_ATTACKS.update(
    {
        "bandos godsword": {
            "name": "Warstrike",
            "cost": 50,
            "hits": 1,
            "acc": 1.2,
            "dmg": 1.21,
            "after": _bgs_after,
            "desc": "a colossal blow that shatters the enemy's defences",
        },
        "armadyl godsword": {
            "name": "Judgement",
            "cost": 50,
            "hits": 1,
            "acc": 1.2,
            "dmg": 1.375,
            "desc": "the heaviest single strike in the game",
        },
        "zamorak godsword": {
            "name": "Ice Cleave",
            "cost": 50,
            "hits": 1,
            "acc": 1.1,
            "dmg": 1.1,
            "after": _zgs_after,
            "desc": "freezes the enemy solid — it loses its next turn",
        },
        "saradomin godsword": {
            "name": "Healing Blade",
            "cost": 50,
            "hits": 1,
            "acc": 1.1,
            "dmg": 1.1,
            "after": _sgs_after,
            "desc": "restores your health and prayer as it strikes",
        },
    }
)


def _smith_godsword(p: Player, arg: str) -> None:
    """'smith godsword' (3 shards -> blade), 'smith <god> godsword'."""
    a = arg.strip().lower()
    god = next((g for g in ("bandos", "armadyl", "zamorak", "saradomin") if a.startswith(g)), None)
    if god:
        if not p.has("godsword blade"):
            say("You need a godsword blade (smith 3 godsword shards).", "byellow")
            return
        hilt = f"{god} hilt"
        if not p.has(hilt):
            say(f"You need a {hilt} — {god}'s general guards it.", "byellow")
            return
        p.take("godsword blade")
        p.take(hilt)
        sword = f"{god} godsword"
        p.add(sword)
        banner(sword.upper(), color="gold", line_color="gold")
        say(
            f"The hilt seats with a sound like a struck bell. The {sword.upper()} is whole again.",
            "gold",
            "bold",
        )
        p.gain_xp("smithing", 200)
        return
    if p.lvl("smithing") < 80:
        say("You need smithing level 80 to reforge a godsword blade.", "byellow")
        return
    if not p.has("godsword shard", 3):
        say(
            f"You need 3 godsword shards ({p.count('godsword shard')} held) "
            "— the generals drop them.",
            "byellow",
        )
        return
    p.take("godsword shard", 3)
    p.add("godsword blade")
    say(
        "You hammer the three shards into a single terrible GODSWORD BLADE. "
        "Now for a hilt... ('smith <god> godsword')",
        "gold",
        "bold",
    )
    p.gain_xp("smithing", 400)


SMITH_SPECIAL["godsword"] = _smith_godsword


@on_kill.listen()
def _god_kill(p: Player, target: str) -> None:
    god = GWD_FOLLOWERS.get(target)  # god followers grant kill count
    if god and ROOMS[p.location].get("gwd"):
        kc = p.gwd_kc
        kc[god] = kc.get(god, 0) + 1
        p.gwd_kc = kc
        print("  " + paint(f"{god.title()} kill count: {kc[god]}", "bmagenta"))


# items whose powers aren't visible in raw stats — shown by 'examine'
EFFECT_NOTES.update(
    {
        "ring of recoil": "when a monster hits you, it takes 1 damage back "
        "(can't land the killing blow)",
        "ring of life": "at a tenth of your health it crumbles and teleports "
        "you to Lumbridge, alive",
        "ring of forging": "iron bars never fail to smelt while worn",
        "ring of wealth": "+25% coins from monster drops",
        "slayer helmet": "+15% accuracy and damage against your slayer task",
        "anti-dragon shield": "soaks dragonfire — breath damage cut to a third",
        "fire cape": "proof you conquered the Fight Caves; the best cape there is",
        "spade": "digs into burial mounds and suspicious molehills",
    }
)
for _piece in BARROWS_GEAR:
    EFFECT_NOTES[_piece] = BARROWS_SET_NOTES[_piece.split("'")[0]]

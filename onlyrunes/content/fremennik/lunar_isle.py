"""Lunar Diplomacy: the Oneiromancer, your double in the dream, and the lunar spellbook."""

from __future__ import annotations

from onlyrunes.content.art.lunar_isle import ME_ART
from onlyrunes.content.bosses.common import add_boss, frames
from onlyrunes.content.bosses.effects import fx_bolt, fx_bolt_blue, fx_jaws
from onlyrunes.core.player import Player
from onlyrunes.core.tables import QUEST_SPAWNS, QUEST_TALK, SPELLS, Monster
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.combat.attacks import Attack, moveset, struck
from onlyrunes.systems.combat.conditions import Condition, your_conditions
from onlyrunes.systems.combat.foes import foe_loses
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import complete_quest, quest_stage
from onlyrunes.systems.world.membership import ALTARS


def talk_oneiromancer(p: Player) -> None:
    stage = quest_stage(p, "lunar_diplomacy")
    if stage == "not_started":
        banner("Quest Start: Lunar Diplomacy", color="purple")
        say(
            'The Oneiromancer: "Outsider. Our magic is dreamt, not '
            "memorised — and no one wields it who has not faced the "
            "dreamer's trial. Sleep, and beat the only opponent who "
            'knows your every move: YOURSELF." She presses a warm '
            "potion into your hands and points to the dream door "
            "('dream')."
        )
        p.quests["lunar_diplomacy"] = "dream"
    elif stage == "dream":
        say(
            "The Oneiromancer: \"The dream waits ('dream'). You will "
            'know the opponent when you see them."'
        )
    elif stage == "complete":
        say(
            'The Oneiromancer: "You out-dreamt yourself. The astral '
            "altar is open to you ('pray altar') — Vengeance suits you, "
            'I think."'
        )


QUEST_TALK["lunar_diplomacy"] = talk_oneiromancer
# --- 'Me': the dream trial ------------------------------------------------------------
ME_ATTACKS = [
    Attack(
        label="your own favourite feint",
        verb="opens with",
        color=("bwhite", "bold"),
        frames=fx_jaws,
        mult=1.05,
        weight=3,
        style="slash",
    ),
    Attack(
        label="the spell you'd have cast",
        verb="counters with",
        color=("bmagenta", "bold"),
        frames=fx_bolt,
        mult=1.0,
        weight=2,
        style="magic",
    ),
    Attack(
        label="the arrow you didn't see",
        verb="looses",
        color=("bgreen", "bold"),
        frames=fx_bolt_blue,
        mult=0.95,
        weight=2,
        style="ranged",
    ),
]


add_boss(
    "me",
    {
        "abonus": 30,
        "atktype": ["slash", "magic", "ranged"],
        "att": 160,
        "cb": 314,
        "dstab": 70,
        "dslash": 70,
        "dcrush": 70,
        "dmagic": 70,
        "drange": 70,
        "def": 100,
        "hp": 220,
        "maxhit": 18,
        "str": 150,
        "weak": "crush",
    },
    [("astral rune", 10, 30, 1.0), ("coins", 4000, 12000, 1.0), ("grimy ranarr", 1, 4, 0.5)],
    moveset(ME_ATTACKS),
    intro=frames((ME_ART, "grey", "dim"), (ME_ART, "bwhite"), (ME_ART, "bmagenta", "bold")),
    death=frames((ME_ART, "bmagenta"), (ME_ART, "grey", "dim")),
    art=ME_ART,
)
QUEST_SPAWNS.append(("dream_world", "me", lambda pl: quest_stage(pl, "lunar_diplomacy") == "dream"))


# --- the lunar spellbook -------------------------------------------------------------
def _lunar_venge(p: Player) -> None:
    if p.venge:
        say("Vengeance already crackles around you.", "grey")
        return
    p.venge = True
    say(
        "You raise your hand: the next blow that lands will REBOUND. "
        '"Taste vengeance" waits on your lips.',
        "bmagenta",
        "bold",
    )


@your_conditions.listen(order=15)
def _venge_ready(p: Player, out: list[Condition]) -> None:
    if p.venge:
        out.append(("vengeance", "good"))


@struck.listen(order=2)
def _vengeance(p: Player, m: Monster, dmg: int) -> None:
    """The next hit rebounds, once for each cast."""
    if p.venge and m["cur"] > 0:
        p.venge = False
        back = max(1, int(dmg * 0.75))
        print("  " + paint(f'"Taste vengeance!" — {back} damage rebounds!', "bmagenta", "bold"))
        foe_loses(p, m, back)


def _lunar_cure(p: Player) -> None:
    if p.poison > 0:
        p.poison = 0
        say("Moonlight washes the venom from your blood — cured.", "bcyan")
    else:
        say("Your blood is already clean.", "grey")


def _lunar_humidify(p: Player) -> None:
    if p.count("waterskin") >= 12:
        say("You can't carry more water than that.", "grey")
        return
    p.add("waterskin", 4)
    say(
        "Dew gathers from nothing — 4 waterskins condense into your "
        f"pack ({p.count('waterskin')} held).",
        "bblue",
    )


SPELLS.update(
    {
        "moonclan teleport": {
            "type": "tele",
            "dest": "lunar_isle",
            "lvl": 69,
            "xp": 66,
            "book": "lunar",
            "runes": {"astral rune": 2, "law rune": 1, "earth rune": 2},
        },
        "vengeance": {
            "note": "the next hit you take rebounds on the attacker",
            "type": "lunar",
            "lvl": 62,
            "xp": 112,
            "book": "lunar",
            "effect": _lunar_venge,
            "runes": {"astral rune": 4, "death rune": 2, "earth rune": 10},
        },
        "cure me": {
            "note": "cures poison",
            "type": "lunar",
            "lvl": 71,
            "xp": 69,
            "book": "lunar",
            "effect": _lunar_cure,
            "runes": {"astral rune": 2, "cosmic rune": 2},
        },
        "humidify": {
            "note": "makes 4 waterskins, up to 12",
            "type": "lunar",
            "lvl": 68,
            "xp": 65,
            "book": "lunar",
            "effect": _lunar_humidify,
            "runes": {"astral rune": 1, "water rune": 3, "fire rune": 1},
        },
    }
)


def _astral_altar(p: Player) -> None:
    """Praying at Lunar Isle's altar swaps lunar <-> standard (post-quest)."""
    if quest_stage(p, "lunar_diplomacy") != "complete":
        say(
            "The astral altar hums, indifferent — the Moonclan do not "
            "share their dreams with strangers. (Quest: Lunar Diplomacy)",
            "grey",
        )
        return
    book = p.spellbook
    p.spellbook = "lunar" if book != "lunar" else "standard"
    if p.spellbook == "lunar":
        say(
            "The altar fills your mind with moonlit patterns — the LUNAR "
            "SPELLBOOK is yours (vengeance, cure me, humidify, moonclan "
            "teleport).",
            "bmagenta",
            "bold",
        )
    else:
        say("The dream recedes; your STANDARD spellbook returns.", "bmagenta")


ALTARS["lunar_isle"] = _astral_altar


# --- kill hook: out-dream yourself ---------------------------------------------------
@on_kill.listen(order=AFTER_SLAYER)
def _double_kill(p: Player, target: str) -> None:
    if target == "me" and quest_stage(p, "lunar_diplomacy") == "dream":
        complete_quest(
            p,
            "lunar_diplomacy",
            "Your double smiles your smile, bows your bow, and comes "
            "apart into moonlight. You wake holding a SEAL OF PASSAGE — "
            "and the astral altar's patterns suddenly make sense. "
            "15,000 magic xp awarded. ('pray altar' on Lunar Isle to "
            "take up the lunar spellbook.)",
            "bgreen",
            xp={"magic": 15000},
            items={"seal of passage": 1, "astral rune": 30},
        )

"""Lunar isle."""

from __future__ import annotations

from onlyrunes.content.art.superbosses import fx, fx_bolt, fx_bolt_blue, fx_jaws
from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    BOSS_DEATH,
    BOSS_INTRO,
    BOSS_TURN,
    BOSSES,
    MONSTER_ART,
    MONSTERS,
    QUEST_SPAWNS,
    QUEST_TALK,
    SPELLS,
    add_mob,
)
from onlyrunes.core.term import banner, say, show_art
from onlyrunes.systems.combat.bosses import boss_take_turn
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.world.membership import ALTARS


def talk_oneiromancer(p: Player) -> None:
    stage = quest_stage(p, "lunar_diplomacy")
    if stage == "not_started":
        banner("Quest Start: Lunar Diplomacy", color="purple", line_color="bmagenta")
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
ME_ART = r"""
        .-''''''-.
       /  ______  \
      | |( .  . )| |       ME — it has your stance,
      | |   ..   | |        your scars, your grin.
      | | '----' | |
       \ \______/ /
        |_|    |_|
"""
ME_ATTACKS = [
    {
        "label": "your own favourite feint",
        "verb": "opens with",
        "color": ("bwhite", "bold"),
        "builder": fx_jaws,
        "mult": 1.05,
        "w": 3,
        "atype": "slash",
    },
    {
        "label": "the spell you'd have cast",
        "verb": "counters with",
        "color": ("bmagenta", "bold"),
        "builder": fx_bolt,
        "mult": 1.0,
        "w": 2,
        "atype": "magic",
    },
    {
        "label": "the arrow you didn't see",
        "verb": "looses",
        "color": ("bgreen", "bold"),
        "builder": fx_bolt_blue,
        "mult": 0.95,
        "w": 2,
        "atype": "ranged",
    },
]


def _me_intro(name: str) -> list[str]:
    return fx((ME_ART, "grey", "dim"), (ME_ART, "bwhite"), (ME_ART, "bmagenta", "bold"))


def _me_death(name: str) -> list[str]:
    return fx((ME_ART, "bmagenta"), (ME_ART, "grey", "dim"))


add_mob(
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
    members=True,
)
MONSTERS["me"]["boss"] = True
MONSTERS["me"]["rank"] = "boss"
BOSSES.add("me")
BOSS_TURN["me"] = lambda p, m: boss_take_turn(p, m, ME_ATTACKS)
BOSS_INTRO["me"] = _me_intro
BOSS_DEATH["me"] = _me_death
MONSTER_ART["me"] = ME_ART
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
            "type": "lunar",
            "lvl": 62,
            "xp": 112,
            "book": "lunar",
            "effect": _lunar_venge,
            "runes": {"astral rune": 4, "death rune": 2, "earth rune": 10},
        },
        "cure me": {
            "type": "lunar",
            "lvl": 71,
            "xp": 69,
            "book": "lunar",
            "effect": _lunar_cure,
            "runes": {"astral rune": 2, "cosmic rune": 2},
        },
        "humidify": {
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
def _miscellania_kill(p: Player, target: str) -> None:
    if target == "me" and quest_stage(p, "lunar_diplomacy") == "dream":
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Lunar Diplomacy", color="byellow", line_color="gold")
        say(
            "Your double smiles your smile, bows your bow, and comes "
            "apart into moonlight. You wake holding a SEAL OF PASSAGE — "
            "and the astral altar's patterns suddenly make sense. "
            "15,000 magic xp awarded. ('pray altar' on Lunar Isle to "
            "take up the lunar spellbook.)",
            "bgreen",
        )
        p.gain_xp("magic", 15000)
        p.add("seal of passage")
        p.add("astral rune", 30)
        p.quests["lunar_diplomacy"] = "complete"

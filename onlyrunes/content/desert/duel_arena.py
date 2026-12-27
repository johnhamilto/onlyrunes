"""The Duel Arena's stakes and rules, and the gear that counters slayer monsters."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import NPC_NAMES, QUEST_TALK, add_item, command
from onlyrunes.core.term import banner, say
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.skills.slayer import SLAYER_REWARDS

DUEL_RULES = ["no food", "no prayer", "no specials", "anything goes"]


def talk_duelmaster(p: Player) -> None:
    say(
        'Duelmaster: "Stake your coins and fight my champions \u2014 '
        "matched to your measure, under the rules of the house. Win and "
        "I pay DOUBLE. 'duel <coins>' (minimum 100). Lose \u2014 or "
        'yield \u2014 and the stake is mine."',
        "gold",
    )


QUEST_TALK["duelmaster"] = talk_duelmaster
NPC_NAMES["duelmaster"] = "the Duelmaster"


@command("duel")
def cmd_duel(p: Player, arg: str) -> None:
    if not p.members:
        say("The Duel Arena is members-only. Type 'membership'.", "bmagenta")
        return
    if p.location != "duel_arena":
        say("The Duel Arena is east of Al Kharid.", "grey")
        return
    if p.combat is not None:
        say("You're already fighting!", "bred")
        return
    try:
        stake = int(arg.strip().split()[0])
    except (ValueError, IndexError):
        say("Stake how much? 'duel 500' (minimum 100 coins).", "bcyan")
        return
    if stake < 100:
        say('The Duelmaster sneers: "Minimum stake is 100 coins."', "grey")
        return
    if not p.has("coins", stake):
        say(f"You don't have {stake:,} coins to stake.", "byellow")
        return
    p.take("coins", stake)
    rule = random.choice(DUEL_RULES)
    p.duel = {"stake": stake, "rule": rule}
    banner("DUEL!", color="gold", line_color="gold")
    say(f"Stake: {stake:,} coins.  House rule: {rule.upper()}.", "gold", "bold")
    start_combat(p, "arena duelist")
    # the house matches champions to your measure
    m = p.combat
    assert m, "the duel has begun"
    cb = p.combat_level()
    m["attack"] = max(20, int(cb * 0.9))
    m["defence"] = max(15, int(cb * 0.7))
    m["max_hit"] = max(4, cb // 9)
    m["hp"] = m["cur"] = max(40, p.max_hp - 10)
    m["level"] = cb


@on_kill.listen()
def _duel_won(p: Player, target: str) -> None:
    duel = p.duel
    if duel and target == "arena duelist":
        winnings = duel["stake"] * 2
        p.add("coins", winnings)
        p.duel = None
        banner("DUEL WON", color="gold", line_color="gold")
        say(f"The crowd roars! The Duelmaster pays out {winnings:,} coins.", "gold", "bold")


# Three floors of horrors over Canifis, each gated by slayer level, several
# demanding the right counter-gear. Masters now come in tiers: Turael
# (Taverley, gentle), Vannaka (Edgeville, standard), Duradel (Brimhaven,
# brutal). Task streaks pay bonus points at every 5th and 10th task.

# --- counter-gear -------------------------------------------------------------
add_item(
    "earmuffs", 200, members=True, equip={"dstab": 1, "dslash": 1, "dcrush": 1, "slot": "head"}
)
add_item(
    "mirror shield",
    5000,
    members=True,
    equip={
        "dstab": 20,
        "dslash": 22,
        "dcrush": 20,
        "dmagic": 25,
        "drange": 22,
        "slot": "shield",
        "req": {"defence": 20},
    },
)
add_item("rock hammer", 500, members=True, tool="rock hammer")
SLAYER_REWARDS.update(
    {
        "earmuffs": (5, "blocks a banshee's mind-splitting scream"),
        "mirror shield": (15, "turns a basilisk's gaze back on itself"),
        "rock hammer": (10, "shatters a dying gargoyle before it reforms"),
    }
)

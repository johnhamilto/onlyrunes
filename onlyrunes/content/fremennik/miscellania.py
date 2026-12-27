"""The northern isles  (miscellania's kingdom & lunar isle's dream magic)."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.core.banners import ART_QUEST
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    EFFECT_NOTES,
    NPC_NAMES,
    QUEST_HINTS,
    QUEST_POINTS,
    QUEST_STARTS,
    QUEST_TALK,
    REGIONS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
    add_item,
    command,
)
from onlyrunes.core.term import banner, paint, say, show_art
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.skills.jewellery import GEM_CUT
from onlyrunes.systems.world.farmyard import cmd_collect
from onlyrunes.systems.world.maps import TRAVEL_NAMES

# Two ships leave Rellekka's docks. One sails to MISCELLANIA, where ailing
# King Vargas will crown a helpful adventurer regent — and a regent can run
# the kingdom: fill the coffers, set the workers, and collect what the
# island produces while you adventure elsewhere. The other sails to LUNAR
# ISLE, where the Moonclan dream in shifts: pass their dream trial (a fight
# against yourself) and their ASTRAL ALTAR opens the LUNAR SPELLBOOK —
# Vengeance, Cure Me, Humidify, and the moonclan teleport.

# --- items -----------------------------------------------------------------------
add_item("astral rune", 120, members=True)
EFFECT_NOTES["astral rune"] = "moonclan rune — fuels the lunar spellbook"
add_item("seal of passage", 2000, members=True)
EFFECT_NOTES["seal of passage"] = "the Oneiromancer's mark — proof the dream did not keep you"
# --- Miscellania ---------------------------------------------------------------------
ROOMS.update(
    {
        "miscellania": dict(
            name="Miscellania",
            desc="A green island kingdom of maple groves and fishing jetties. "
            "Subjects bustle about the little castle where KING VARGAS "
            "slumps on his throne, buried in paperwork ('talk'). Maples "
            "line the shore and tuna run deep off the jetty.",
            exits={"sail": "rellekka"},
            trees=["maple"],
            fish_tools=["harpoon"],
            npc="throne_of_miscellania",
            members=True,
        )
    }
)
ROOMS["rellekka"]["exits"]["misc"] = "miscellania"
ROOMS["rellekka"]["exits"]["moon"] = "lunar_isle"
ROOMS["rellekka"]["desc"] += (
    " Two ships ride at the dock: one flies "
    "Miscellania's colours ('misc'), the other "
    "the moon-sail of Lunar Isle ('moon')."
)
REGIONS.update({"miscellania": "Fremennik", "lunar_isle": "Fremennik", "dream_world": "Fremennik"})
TRAVEL_HUBS["miscellania"] = "miscellania"
TRAVEL_NAMES.append("Miscellania")
# --- Throne of Miscellania (2 QP) ----------------------------------------------------
ALL_QUESTS["throne_of_miscellania"] = "Throne of Miscellania"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["throne_of_miscellania"] = 2
NPC_NAMES["throne_of_miscellania"] = "King Vargas"
QUEST_STARTS["throne_of_miscellania"] = "King Vargas, Miscellania (sail 'misc' from Rellekka)"
QUEST_HINTS["throne_of_miscellania"] = {
    "favor": "win the islanders' favor: bring King Vargas 10 maple logs "
    "and 10 raw tuna (both from the island itself)"
}


def talk_vargas(p: Player) -> None:
    stage = quest_stage(p, "throne_of_miscellania")
    if stage == "not_started":
        banner("Quest Start: Throne of Miscellania", color="purple", line_color="bmagenta")
        say(
            'King Vargas: "I am unwell, adventurer, and my kingdom '
            "drifts. Show my people you can provide — TEN MAPLE LOGS and "
            "TEN RAW TUNA, from our own shores — and I will name you "
            "REGENT, with the kingdom's coffers at your command.\""
        )
        p.quests["throne_of_miscellania"] = "favor"
    elif stage == "favor":
        if p.has("maple logs", 10) and p.has("raw tuna", 10):
            p.take("maple logs", 10)
            p.take("raw tuna", 10)
            p.quests["throne_of_miscellania"] = "complete"
            p.kingdom = {"coffers": 0, "focus": "wood", "at": p.actions}
            show_art(ART_QUEST, "gold", center=True)
            banner("QUEST COMPLETE: Throne of Miscellania", color="byellow", line_color="gold")
            say(
                "The islanders cheer as Vargas names you REGENT OF "
                "MISCELLANIA. 10,000 woodcutting and 10,000 fishing xp "
                "awarded. The kingdom now works for you: 'kingdom' to "
                "rule it — deposit coins, set the focus, and 'collect' "
                "here for what your subjects gather while you're away.",
                "bgreen",
            )
            p.gain_xp("woodcutting", 10000)
            p.gain_xp("fishing", 10000)
        else:
            say(
                f'King Vargas: "Maple logs {p.count("maple logs")}/10, '
                f"raw tuna {p.count('raw tuna')}/10. The groves and the "
                'jetty are right outside, regent-to-be."'
            )
    else:
        say(
            'King Vargas: "The kingdom prospers under your regency — '
            "'kingdom' to rule, 'collect' for the stores.\""
        )


QUEST_TALK["throne_of_miscellania"] = talk_vargas
# --- the kingdom: passive production on the action clock ----------------------------
_KINGDOM_YIELD = {
    "wood": "maple logs",
    "fish": "raw tuna",
    "mining": "coal",
    "herbs": "grimy ranarr",
}
_KINGDOM_COST = 75  # coins per work unit
_KINGDOM_RATE = 8  # actions per work unit
_KINGDOM_MAX_UNITS = 30  # stockpile cap per collection


def _kingdom_pending(p: Player) -> int:
    k = p.kingdom
    if not k:
        return 0
    elapsed = max(0, p.actions - k.get("at", 0))
    return min(elapsed // _KINGDOM_RATE, _KINGDOM_MAX_UNITS, k.get("coffers", 0) // _KINGDOM_COST)


@command("kingdom", "rule")
def cmd_kingdom(p: Player, arg: str) -> None:
    if quest_stage(p, "throne_of_miscellania") != "complete" or p.kingdom is None:
        say(
            "You rule nothing — yet. King Vargas of Miscellania is "
            "looking for a regent. (sail 'misc' from Rellekka)",
            "grey",
        )
        return
    k = p.kingdom
    a = arg.strip().lower().split()
    if a and a[0] == "deposit":
        amt = 0
        if len(a) > 1 and a[1].isdigit():
            amt = min(int(a[1]), p.count("coins"), 500_000 - k["coffers"])
        if amt <= 0:
            say("Deposit how much? 'kingdom deposit 5000' (coffers cap 500,000).", "grey")
            return
        p.take("coins", amt)
        k["coffers"] += amt
        say(f"You fund the coffers with {amt:,} coins (now {k['coffers']:,}).", "gold")
        return
    if a and a[0] in ("focus", "assign") and len(a) > 1 and a[1] in _KINGDOM_YIELD:
        k["focus"] = a[1]
        say(f"The workers turn to {a[1]} — they'll gather {_KINGDOM_YIELD[a[1]]}.", "bgreen")
        return
    pend = _kingdom_pending(p)
    banner("The Kingdom of Miscellania", color="gold", line_color="brown")
    print(
        "  "
        + paint(f"Coffers: {k['coffers']:,} coins", "gold")
        + paint(f"   Focus: {k['focus']} ({_KINGDOM_YIELD[k['focus']]})", "bgreen")
    )
    print(
        "  "
        + paint(f"Ready to collect: {pend} load{'s' if pend != 1 else ''}", "bcyan")
        + paint("  ('collect' on Miscellania)", "grey")
    )
    say("Rule with: kingdom deposit <coins> | kingdom focus wood/fish/mining/herbs", "grey")


@guide_rows.listen(order=60)
def _guide_kingdom(guide: ItemGuide) -> None:
    for job, i in _KINGDOM_YIELD.items():
        guide.put(i, "get", f"your kingdom of Miscellania ('kingdom focus {job}')")


@cmd_collect.around
def _miscellania_collect(inner: Callable[..., Any], p: Player, _a: str) -> None:
    if (
        p.location == "miscellania"
        and quest_stage(p, "throne_of_miscellania") == "complete"
        and p.kingdom
    ):
        k = p.kingdom
        units = _kingdom_pending(p)
        if units <= 0:
            say(
                "The stores are bare — fund the coffers ('kingdom "
                "deposit'), then adventure a while: your subjects work "
                "as you do.",
                "grey",
            )
            return
        item = _KINGDOM_YIELD[k["focus"]]
        qty = units * 2
        cost = units * _KINGDOM_COST
        k["coffers"] -= cost
        k["at"] = p.actions
        p.add(item, qty)
        say(
            f"Your subjects present the harvest: {qty}x {item} "
            f"(wages: {cost:,} coins from the coffers).",
            "bgreen",
        )
        if random.random() < 0.25:
            gem = random.choices(list(GEM_CUT), weights=[8, 5, 2, 1])[0]
            p.add(gem)
            say(f"A grateful islander adds an {gem} to the pile.", "bcyan")
        return
    inner(p, _a)


# --- Lunar Isle -------------------------------------------------------------------------
ROOMS.update(
    {
        "lunar_isle": dict(
            name="Lunar Isle",
            desc="A pale island under a moon that never quite sets. The "
            "Moonclan drift between houses inlaid with astral script; "
            "the ONEIROMANCER studies you with eyes full of sleep "
            "('talk'). Their bank vault hums, their store sells starlit "
            "runes, and the ASTRAL ALTAR glows at the isle's heart "
            "('pray altar', or 'craftrune' with rune essence).",
            exits={"sail": "rellekka", "dream": "dream_world"},
            bank=True,
            shop="moonclan",
            prayer_altar=True,
            altar="astral",
            npc="lunar_diplomacy",
            members=True,
        ),
        "dream_world": dict(
            name="The Dream World",
            desc="A shifting nowhere of moonlit water and doorways that open "
            "onto themselves. Something waits in the middle distance, "
            "wearing your face.",
            exits={"wake": "lunar_isle"},
            members=True,
            qlock=(
                "lunar_diplomacy",
                ["dream", "complete"],
                "Only those the Oneiromancer has steeped in dream-potion "
                "may sleep this deep. (Quest: Lunar Diplomacy)",
            ),
        ),
    }
)
SHOPS["moonclan"] = {
    "astral rune": 120,
    "law rune": 240,
    "earth rune": 8,
    "water rune": 8,
    "cosmic rune": 150,
    "death rune": 310,
}
# --- Lunar Diplomacy (2 QP) --------------------------------------------------------------
ALL_QUESTS["lunar_diplomacy"] = "Lunar Diplomacy"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["lunar_diplomacy"] = 2
NPC_NAMES["lunar_diplomacy"] = "the Oneiromancer"
QUEST_STARTS["lunar_diplomacy"] = "the Oneiromancer, Lunar Isle (sail 'moon' from Rellekka)"
QUEST_HINTS["lunar_diplomacy"] = {
    "dream": "enter the Dream World ('dream') and defeat the one who wears your face"
}

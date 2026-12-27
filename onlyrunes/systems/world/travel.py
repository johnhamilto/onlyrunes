"""Travel."""

from __future__ import annotations

import difflib

from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import ROOMS, SPELLS, TRAVEL_HUBS, command
from onlyrunes.core.term import say
from onlyrunes.systems.combat.formulas import consume_runes
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.world.energy import free_travel, step_energy
from onlyrunes.systems.world.journeys import arrive, leave_runs, start_journey, steady_run
from onlyrunes.systems.world.maps import TRAVEL_NAMES, teleport_for


@command("travel")
def cmd_travel(p: Player, arg: str) -> None:
    dest = arg.strip().lower()
    if not dest:
        say("Travel to which city? " + ", ".join(TRAVEL_NAMES), "bcyan")
        say(
            f"Run energy: {int(p.run_energy)}/100. Each room "
            f"you run costs {step_energy(p):.1f}; without energy you walk. A "
            "teleport is instant.",
            "grey",
        )
        return
    room = TRAVEL_HUBS.get(dest)
    if not room:
        close = difflib.get_close_matches(dest, list(TRAVEL_HUBS), 1, 0.6)
        hint = f" Did you mean '{close[0]}'?" if close else ""
        say(f"You don't know the way to '{arg}'.{hint} Cities: " + ", ".join(TRAVEL_NAMES))
        return
    if ROOMS[room].get("members") and not p.members:
        say(
            f"{ROOMS[room]['name']} is in members' lands — you can't travel "
            "there yet. Type 'membership' to unlock it.",
            "bmagenta",
        )
        return
    ql = ROOMS[room].get("qlock")
    if ql and quest_stage(p, ql[0]) not in ql[1]:
        say(ql[2], "byellow")
        return
    if p.location == room:
        say(f"You're already in {ROOMS[room]['name']}.")
        return
    if free_travel(p):
        say(f"The jewellery box takes you to {ROOMS[room]['name']}.", "bgreen")
        arrive(p, room)
        return
    tp = teleport_for(room)  # a teleport you can pay for saves the walk
    if tp and p.lvl("magic") >= SPELLS[tp]["lvl"] and consume_runes(p, SPELLS[tp]["runes"]):
        leave_runs(p)
        p.gain_xp("magic", SPELLS[tp]["xp"])
        say(f"You cast {tp} and vanish in a flash of light!", "bblue")
        arrive(p, room)
        return
    start_journey(p, hub=room)


@command("rest")
def cmd_rest(p: Player, _a: str) -> None:
    in_bed = house_perk(p, "oak bed")
    if p.location not in set(TRAVEL_HUBS.values()) and not in_bed:
        say("You can only rest in a major city — or your own bed at home.", "grey")
        return
    if (
        p.run_energy >= 100
        and p.hp >= p.max_hp
        and p.spec_energy >= 100
        and (not in_bed or p.prayer_points >= p.prayer_max())
    ):
        say("You're already fully rested.", "grey")
        return
    p.spec_energy = 100
    p.hp = p.max_hp
    if in_bed:
        p.run_energy = 100
        p.prayer_points = p.prayer_max()
        say("You sleep soundly in your own bed — everything restored, even your prayers.", "bgreen")
    else:
        say(
            "You rest a while in the city — hitpoints and special energy "
            "restored. Your breath comes back more slowly.",
            "bgreen",
        )
        if p.run_energy < 100:
            steady_run(p, {"rest": True})

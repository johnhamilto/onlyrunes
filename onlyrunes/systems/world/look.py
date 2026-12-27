"""Look."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.skills.farming import patch_state
from onlyrunes.systems.world.maps import show_automap


@command("look", "l", "exits")
@extensible
def cmd_look(p: Player, _a: str) -> None:
    r = ROOMS[p.location]
    banner(r["name"], color="bcyan", line_color="teal")
    say(r["desc"], "white")
    services = []
    for flag, label in [
        ("bank", "bank"),
        ("range", "cooking range"),
        ("furnace", "furnace"),
        ("anvil", "anvil"),
        ("ge", "Grand Exchange"),
        ("spinning_wheel", "spinning wheel"),
        ("tanner", "tanner"),
    ]:
        if r.get(flag):
            services.append(paint(label, "bmagenta"))
    if r.get("shop"):
        services.append(paint("shop", "bmagenta"))
    if r.get("trees"):
        services.append(paint("trees: " + ", ".join(r["trees"]), "bgreen"))
    if r.get("rocks"):
        services.append(paint("rocks: " + ", ".join(r["rocks"]), "brown"))
    if r.get("fish_tools"):
        services.append(paint("fishing spot", "bblue"))
    if r.get("stalls"):
        services.append(paint("stalls to 'steal' from: " + ", ".join(r["stalls"]), "purple"))
    if r.get("pick"):
        services.append(paint("'pick': " + ", ".join(r["pick"]), "lime"))
    if p.location == "your_house":
        built = p.house
        services.append(
            paint("furniture: " + (", ".join(built) if built else "none yet — 'build'"), "brown")
        )
    if r.get("gwd"):
        kc = p.gwd_kc
        kcs = ", ".join(f"{g} {n}" for g, n in sorted(kc.items()) if n)
        services.append(
            paint(
                "kill count: " + (kcs or "none — slay followers (10 opens a god's door)"),
                "bmagenta",
            )
        )
    for ptype in r.get("patches", []):
        crop = p.farm.get(f"{p.location}:{ptype}")
        if crop:
            ready, left = patch_state(p, crop)
            services.append(
                paint(
                    f"{ptype} patch: {crop['seed'].replace(' seed', '')}"
                    + (
                        " — READY ('harvest')"
                        if ready
                        else f" (~{left} actions; 'farm {ptype}' waters it)"
                    ),
                    "green",
                )
            )
        else:
            services.append(paint(f"{ptype} patch: empty — 'farm <seed>'", "green"))
    mons = room_monsters(p)
    if mons:
        services.append(paint("monsters: " + ", ".join(mons), "bred"))
    if r.get("npc"):
        services.append(paint("someone to 'talk' to", "byellow"))
    if services:
        print(paint("\n  Here: ", "grey") + "; ".join(services))
    print(paint("  Exits: ", "grey") + paint(", ".join(r["exits"].keys()), "bcyan"))
    show_automap(p)

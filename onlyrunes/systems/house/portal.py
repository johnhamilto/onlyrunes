"""The boss portals: 'portal' goes to a boss you have beaten often enough."""

from __future__ import annotations

from onlyrunes.core.parsing import pick_boss
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS, MONSTERS, ROOMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.combat.boss_access import boss_kills
from onlyrunes.systems.house.upgrades import PORTAL_KILLS, need_home
from onlyrunes.systems.skills.slayer_trips import door_open
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.walking import cmd_go


def portal_rooms(p: Player) -> dict[str, tuple[str, str | None, str]]:
    """{name: (lair, a room next to it, the exit)} for bosses beaten enough."""
    out: dict[str, tuple[str, str | None, str]] = {}
    for room, r in ROOMS.items():
        names = [m for m in r.get("monsters", []) if MONSTERS[m].get("boss")]
        if r.get("barrows"):
            names = ["barrows"] if any(boss_kills(p, b) >= PORTAL_KILLS for b in BROTHERS) else []
        else:
            names = [m for m in names if boss_kills(p, m) >= PORTAL_KILLS]
        if not names:
            continue
        door = next(
            ((a, d) for a, x in ROOMS.items() for d, to in x["exits"].items() if to == room), None
        )
        # a lair you dig or squeeze into has no door: (None, "")
        out.update({n: (room, *(door or (None, ""))) for n in names})
    return out


@command("portal")
def cmd_portal(p: Player, arg: str) -> None:
    if need_home(p, "boss portals"):
        return
    ways, want = portal_rooms(p), arg.strip().lower()
    boss = pick_boss(want, ways)
    if not boss:
        if want:
            say(f"The portal only finds bosses you have beaten {PORTAL_KILLS} times.", "byellow")
        say("  Open to: " + (", ".join(ways) or "none yet") + ".", "bmagenta")
        return
    lair, beside, way = ways[boss]
    if not beside:
        if not door_open(p, lair):
            say("The portal shows the lair, but it is closed to you.", "byellow")
            return
        p.location = lair
        cmd_look(p, "")
        return
    p.location = beside  # through the real door: its lock, key,
    cmd_go(p, way)  # kill count and fee all still apply
    if p.location != lair:
        p.location = "your_house"

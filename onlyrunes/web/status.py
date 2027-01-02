"""The status bar, the side panel, the exits and the list of commands, as JSON."""

from __future__ import annotations

import json
import math

from onlyrunes.core.parsing import DIRECTIONS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import HANDLERS, ROOMS
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.combat.conditions import conditions_of_foe, conditions_of_player
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.skills.birdhouses import house_left, house_name
from onlyrunes.systems.skills.farming import crop_name, patch_state
from onlyrunes.systems.skills.hunter import HUNT
from onlyrunes.web.room import compass

# verbs kept out of the web tab-completion list (dev tools; still runnable)
HIDDEN_VERBS = {"maxme", "devmax", "dev", "spawn", "god", "godmode"}


def web_status(player: Player) -> str:
    """Compact live status for the browser status bar (HUD)."""
    drain = player.stat_drain
    m = player.combat or player.contest
    enemy = None
    if m:
        enemy = {
            "name": m["name"],
            "hp": max(0, math.ceil(m["cur"])),
            "max": m["hp"],
            "level": m.get("level"),
        }
    return json.dumps(
        {
            "name": player.name,
            "combat": player.combat_level(),
            "hp": player.hp,
            "max_hp": player.max_hp,
            "coins": player.coins,
            "total": sum(player.lvl(s) for s in SKILLS),
            "location": ROOMS[player.location]["name"],
            "style": player.style,
            "stance": player.attack_type,
            "energy": int(player.run_energy),
            "spec": int(player.spec_energy),
            "members": bool(player.members),
            "prayer": int(player.prayer_points),
            "prayer_max": player.prayer_max(),
            "in_combat": player.combat is not None,
            "enemy": enemy,
            "you": conditions_of_player(player),
            "foe": conditions_of_foe(player, m) if m else [],
            "poison": int(player.poison),
            "frozen": bool(player.frozen),
            "drain": max(drain.values()) if drain else 0,
            "exits": _room_exits(player),
        }
    )


def _room_exits(player: Player) -> list[str]:
    """Ordered list of the current room's exits, for clickable nav buttons."""
    ex = ROOMS[player.location].get("exits", {})
    order = ["north", "east", "south", "west", "up", "down"]
    return [d for d in order if d in ex] + [d for d in ex if d not in order]


def web_commands() -> str:
    """Sorted command verbs for the browser's tab-completion / history."""
    verbs = set(HANDLERS) | set(DIRECTIONS)
    # dev tools stay runnable on beta but are hidden from autocomplete/help
    verbs -= HIDDEN_VERBS
    verbs.discard("?")
    return json.dumps(sorted(verbs))


def _due(name: str, left: int) -> dict[str, object]:
    return {"creature": name, "ready": left <= 0, "left": max(0, left)}


def web_panel(player: Player) -> str:
    """What the second column of a wide screen lists: goal, task, farm, traps, pack."""
    task = player.slayer_task
    patches = []
    for pid, crop in sorted(player.farm.items()):
        room, ptype = pid.split(":")
        ready, left = patch_state(player, crop)
        patches.append(
            {
                "place": ROOMS[room]["name"],
                "type": ptype,
                "crop": crop_name(crop["seed"]),
                "ready": ready,
                "left": left,
            }
        )
    traps = [
        _due(t["creature"], HUNT[t["creature"]].spring - (player.actions - t["at"]))
        for _slot, t in sorted(player.traps.items(), key=lambda pair: int(pair[0]))
    ] + [_due(house_name(h["logs"]), house_left(player, h)) for h in player.birdhouses]
    return json.dumps(
        {
            "goal": next_goal(player),
            "task": (
                {"monster": task.monster, "amount": task.amount, "remaining": task.remaining}
                if task and task.remaining > 0
                else None
            ),
            "streak": player.task_streak,
            "points": player.slayer_points,
            "patches": patches,
            "traps": traps,
            "map": "\n".join(compass(player)),
            "pack": sorted((name, n) for name, n in player.inventory.items() if name != "coins"),
        }
    )

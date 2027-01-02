"""Turns a player into plain data and back, and keeps it in a file."""

from __future__ import annotations

import json
import os
from dataclasses import MISSING, Field, fields
from pathlib import Path
from typing import Any

from onlyrunes.core.belongings import Belonging, Carpentry, Home, Kingdom, SlayerTask
from onlyrunes.core.gear import EQUIP_SLOTS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS, command
from onlyrunes.core.term import say
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.records.quest_items import QUEST_GIVES

SAVE_PATH = str(Path(__file__).parents[2] / "savegame.json")  # the top folder of the repo


# What a save holds, in order. Each key is the field of Player with the same name,
# except those in _RENAMED.
_KEYS = (
    "name",
    "location",
    "skills",
    "hp",
    "inventory",
    "bank",
    "equipment",
    "style",
    "train",
    "attack_type",
    "autocast",
    "spellbook",
    "prayer_book",
    "quests",
    "members",
    "prayer_points",
    "equipped_prayers",
    "run_energy",
    "spec_energy",
    "cave_wave",
    "inferno_wave",
    "barrows",
    "barrows_loots",
    "actions",
    "farm",
    "gardeners",
    "garden_haul",
    "crops",
    "house",
    "carpentry",
    "home",
    "blessed",
    "potion_kills",
    "pet",
    "raid",
    "raids",
    "bonfire",
    "traps",
    "birdhouses",
    "gwd_kc",
    "task_streak",
    "slayer_task",
    "slayer_points",
    "achievements",
    "kills",
    "kill_log",
    "bosses",
    "potions_made",
    "tips_seen",
    "seen",
    "autoeat",
    "unlocks",
    "auto_off",
    "kit_base",
    "loot_log",
    "log_first",
    "log_last",
    "macros",
    "owned",
    "kingdom",
)
_RENAMED = {"equipped_prayers": "active_prayers"}
_REQUIRED = {"name", "location", "skills", "hp", "inventory"}  # every save has had these
_BELONGINGS: dict[str, type[Belonging]] = {
    "home": Home,
    "carpentry": Carpentry,
    "slayer_task": SlayerTask,
    "kingdom": Kingdom,
}
_FIELDS = {f.name: f for f in fields(Player)}
_SAVED = {key: _FIELDS[_RENAMED.get(key, key)] for key in _KEYS}


def serialize(p: Player) -> dict[str, Any]:
    """Return a plain-dict snapshot of a player (for file or browser saves)."""
    state = vars(p)
    return {
        "v": 1,  # save-format version, for future migrations
        **{key: _plain(state[f.name]) for key, f in _SAVED.items()},
    }


def _plain(value: Any) -> Any:
    """A copy made of dicts, lists and simple values only; a set becomes a sorted list."""
    if isinstance(value, Belonging):
        return value.to_save()
    if isinstance(value, set):
        return sorted(value)
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_plain(v) for v in value]
    return value


def clean_macros(raw: list[Any]) -> list[list[str | list[str] | bool]]:
    """The player's own buttons: [[name, [command, ...]], ...]
    A third item, True, means: carry on when a command fails."""
    out: list[list[str | list[str] | bool]] = []
    for m in raw if isinstance(raw, list) else []:
        if not (
            isinstance(m, (list, tuple)) and len(m) in (2, 3) and isinstance(m[1], (list, tuple))
        ):
            continue
        steps = [" ".join(str(c).split())[:120] for c in m[1]]
        steps = [c for c in steps if c][:20]
        if steps:
            name = " ".join(str(m[0]).split())[:24] or steps[-1][:24]
            out.append([name, steps, True] if m[2:] and m[2] is True else [name, steps])
    return out[:40]


def _restored(key: str, field: Field[Any], data: dict[str, Any]) -> Any:
    """The saved value, or the field's own default when the save is older than the field."""
    value = data[key] if key in _REQUIRED else data.get(key)
    if value is None or (key in _BELONGINGS and not value):
        return field.default if field.default_factory is MISSING else field.default_factory()
    if field.default_factory is set:
        return set(value)
    value = _plain(value)
    return _BELONGINGS[key].from_save(value) if key in _BELONGINGS else value


def deserialize(data: dict[str, Any]) -> Player:
    """Rebuild a Player from a snapshot dict."""
    p = Player(data["name"])
    starting_xp = p.skills
    vars(p).update({f.name: _restored(key, f, data) for key, f in _SAVED.items()})
    p.skills = {s: p.skills.get(s, starting_xp[s]) for s in SKILLS}
    p.equipment = {**dict.fromkeys(EQUIP_SLOTS), **p.equipment}
    p.macros = clean_macros(p.macros)
    if data.get("toa"):  # the first raid's record had a field of its own
        p.raids.setdefault("toa", _plain(data["toa"]))
    for i in [i for i, v in p.log_first.items() if not v[0]]:
        del p.log_first[i]  # credit for owning it, from the log's first day
        p.loot_log.pop(i, None)
    if not p.seen:
        p.seen = _hubs_open_to(p)
    p.seen.add(p.location)
    p.owned.update(p.inventory, p.bank, filter(None, p.equipment.values()), p.log_first)
    if "owned" not in data:  # an older save: quest rewards were yours too
        p.owned.update(
            i for q, gives in QUEST_GIVES.items() if p.quests.get(q) == "complete" for i in gives
        )
    # (quest-story monsters need no restoring: QUEST_SPAWNS derives them
    #  from quest state whenever a room is looked at)
    return p


def _hubs_open_to(p: Player) -> set[str]:
    """For a save from before places were remembered: the cities 'travel' already offers.
    They're one command away regardless, so 'goto' knowing them spoils nothing."""
    hubs = set()
    for room in set(TRAVEL_HUBS.values()):
        r = ROOMS[room]
        lock = r.get("qlock")
        if r.get("members") and not p.members:
            continue
        if lock and p.quests.get(lock[0]) not in lock[1]:
            continue
        hubs.add(room)
    return hubs


@command("save")
def cmd_save(p: Player, _a: str) -> None:
    with open(SAVE_PATH, "w") as f:
        json.dump(serialize(p), f, indent=2)
    say(f"Game saved to {os.path.basename(SAVE_PATH)}.", "bgreen")


def load_game() -> Player | None:
    if not os.path.exists(SAVE_PATH):
        return None
    with open(SAVE_PATH) as f:
        return deserialize(json.load(f))


@command("load")
def cmd_load(p: Player, _a: str) -> None:
    say("Use 'load' from the title screen. (Loading mid-game not supported here.)")

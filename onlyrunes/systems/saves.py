"""Turns a player into plain data and back, and keeps it in a file."""

from __future__ import annotations

import copy
import json
import os
from typing import Any

from onlyrunes.core.gear import EQUIP_SLOTS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS, command
from onlyrunes.core.term import say
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.records.guide import QUEST_GIVES

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")


def serialize(p: Player) -> dict[str, Any]:
    """Return a plain-dict snapshot of a player (for file or browser saves)."""
    return {
        "v": 1,  # save-format version, for future migrations
        "name": p.name,
        "location": p.location,
        "skills": p.skills,
        "hp": p.hp,
        "inventory": p.inventory,
        "bank": p.bank,
        "equipment": p.equipment,
        "style": p.style,
        "train": p.train,
        "attack_type": p.attack_type,
        "autocast": p.autocast,
        "spellbook": p.spellbook,
        "prayer_book": p.prayer_book,
        "quests": p.quests,
        "members": p.members,
        "prayer_points": p.prayer_points,
        "equipped_prayers": p.active_prayers,
        "run_energy": p.run_energy,
        "spec_energy": p.spec_energy,
        "cave_wave": p.cave_wave,
        "inferno_wave": p.inferno_wave,
        "barrows": list(p.barrows),
        "barrows_loots": p.barrows_loots,
        "actions": p.actions,
        "farm": dict(p.farm),
        "gardeners": copy.deepcopy(p.gardeners),
        "garden_haul": dict(p.garden_haul),
        "crops": p.crops,
        "house": list(p.house),
        "carpentry": dict(p.carpentry),
        "home": copy.deepcopy(p.home),
        "blessed": p.blessed,
        "potion_kills": dict(p.potion_kills),
        "pet": p.pet,
        "raid": copy.deepcopy(p.raid),
        "toa": copy.deepcopy(p.toa),
        "bonfire": p.bonfire,
        "traps": dict(p.traps),
        "gwd_kc": dict(p.gwd_kc),
        "task_streak": p.task_streak,
        "slayer_task": p.slayer_task,
        "slayer_points": p.slayer_points,
        "achievements": list(p.achievements),
        "kills": p.kills,
        "kill_log": dict(p.kill_log),
        "bosses": list(p.bosses),
        "potions_made": p.potions_made,
        "tips_seen": list(p.tips_seen),
        "seen": sorted(p.seen),
        "autoeat": p.autoeat,
        "unlocks": list(p.unlocks),
        "auto_off": list(p.auto_off),
        "kit_base": p.kit_base,
        "loot_log": dict(p.loot_log),
        "log_first": {i: list(v) for i, v in p.log_first.items()},
        "log_last": dict(p.log_last),
        "macros": list(p.macros),
        "owned": sorted(p.owned),
        "kingdom": p.kingdom,
    }


def clean_macros(raw: list[Any]) -> list[list[bool | list[str] | str]]:
    """The player's own buttons: [[name, [command, ...]], ...]
    A third item, True, means: carry on when a command fails."""
    out = []
    for m in raw if isinstance(raw, list) else []:
        if not (
            isinstance(m, (list, tuple)) and len(m) in (2, 3) and isinstance(m[1], (list, tuple))
        ):
            continue
        steps = [" ".join(str(c).split())[:120] for c in m[1]]
        steps = [c for c in steps if c][:20]
        if steps:
            out.append(
                [" ".join(str(m[0]).split())[:24] or steps[-1][:24], steps]
                + ([True] if m[2:] and m[2] is True else [])
            )
    return out[:40]


def deserialize(data: dict[str, Any]) -> Player:
    """Rebuild a Player from a snapshot dict."""
    p = Player(data["name"])
    p.location = data["location"]
    p.skills = {s: data["skills"].get(s, p.skills[s]) for s in SKILLS}
    p.hp = data["hp"]
    p.inventory = data["inventory"]
    p.bank = data.get("bank", {})
    eq = {slot: None for slot in EQUIP_SLOTS}
    eq.update(data.get("equipment", {}))
    p.equipment = eq
    p.style = data.get("style", "melee")
    p.train = data.get("train", "shared")
    p.attack_type = data.get("attack_type", "slash")
    p.autocast = data.get("autocast", "wind strike")
    p.quests = data.get("quests", {})
    p.members = data.get("members", False)
    p.prayer_points = data.get("prayer_points", 1)
    p.active_prayers = data.get("equipped_prayers", [])
    p.run_energy = data.get("run_energy", 100)
    p.spec_energy = data.get("spec_energy", 100)
    p.cave_wave = data.get("cave_wave", 0)
    p.inferno_wave = data.get("inferno_wave", 0)
    p.spellbook = data.get("spellbook", "standard")
    p.prayer_book = data.get("prayer_book", "normal")
    p.barrows = data.get("barrows", [])
    p.barrows_loots = data.get("barrows_loots", 0)
    p.actions = data.get("actions", 0)
    p.farm = data.get("farm", {})
    p.crops = data.get("crops", 0)
    p.gardeners = data.get("gardeners") or {}
    p.garden_haul = data.get("garden_haul") or {}
    p.house = data.get("house", [])
    p.carpentry = data.get("carpentry") or p.carpentry
    p.home, p.blessed = data.get("home") or p.home, data.get("blessed", 0)
    p.potion_kills = data.get("potion_kills") or {}
    p.bonfire, p.pet = data.get("bonfire"), data.get("pet")
    p.raid, p.toa = data.get("raid"), data.get("toa")
    p.traps = data.get("traps", {})
    p.gwd_kc = data.get("gwd_kc", {})
    p.task_streak = data.get("task_streak", 0)
    p.slayer_task = data.get("slayer_task")
    p.slayer_points = data.get("slayer_points", 0)
    p.achievements = data.get("achievements", [])
    p.kills = data.get("kills", 0)
    p.kill_log = data.get("kill_log", {})
    p.bosses = data.get("bosses", [])
    p.potions_made = data.get("potions_made", 0)
    p.tips_seen = data.get("tips_seen", [])
    p.seen = set(data.get("seen") or [])
    p.seen.add(p.location)
    if not data.get("seen"):
        # older save: seed the cities 'travel' already offers — they're one
        # command away regardless, so 'goto' knowing them spoils nothing
        for room in set(TRAVEL_HUBS.values()):
            r = ROOMS[room]
            if r.get("members") and not p.members:
                continue
            ql = r.get("qlock")
            if ql and p.quests.get(ql[0]) not in ql[1]:
                continue
            p.seen.add(room)
    p.autoeat = data.get("autoeat", True)
    p.kingdom = data.get("kingdom")
    p.unlocks = list(data.get("unlocks") or [])
    p.auto_off = list(data.get("auto_off") or [])
    p.kit_base = data.get("kit_base")
    p.macros = clean_macros(data.get("macros", []))
    p.loot_log, p.log_first, p.log_last = (
        dict(data.get(k) or {}) for k in ("loot_log", "log_first", "log_last")
    )
    for i in [i for i, v in p.log_first.items() if not v[0]]:
        del p.log_first[i]  # credit for owning it, from the log's first day
        p.loot_log.pop(i, None)
    p.owned = set(data.get("owned") or [])
    p.owned.update(p.inventory, p.bank, filter(None, p.equipment.values()), p.log_first)
    if "owned" not in data:  # an older save: quest rewards were yours too
        p.owned.update(
            i for q, gives in QUEST_GIVES.items() if p.quests.get(q) == "complete" for i in gives
        )
    # (quest-story monsters need no restoring: QUEST_SPAWNS derives them
    #  from quest state whenever a room is looked at)
    return p


@command("save")
def cmd_save(p: Player, _a: str) -> None:
    with open(SAVE_PATH, "w") as f:
        json.dump(serialize(p), f, indent=2)
    say(f"Game saved to {os.path.basename(SAVE_PATH)}.", "bgreen")


def load_game() -> Any:
    if not os.path.exists(SAVE_PATH):
        return None
    with open(SAVE_PATH) as f:
        return deserialize(json.load(f))


@command("load")
def cmd_load(p: Player, _a: str) -> None:
    say("Use 'load' from the title screen. (Loading mid-game not supported here.)")

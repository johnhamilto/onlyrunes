# ===========================================================================
#  SAVE / LOAD
# ===========================================================================
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")


def serialize(p):
    """Return a plain-dict snapshot of a player (for file or browser saves)."""
    return {"v": 1,     # save-format version, for future migrations
            "name": p.name, "location": p.location, "skills": p.skills,
            "hp": p.hp, "inventory": p.inventory, "bank": p.bank,
            "equipment": p.equipment, "style": p.style,
            "train": getattr(p, "train", "shared"),
            "attack_type": getattr(p, "attack_type", "slash"), "autocast": p.autocast,
            "spellbook": getattr(p, "spellbook", "standard"),
            "prayer_book": getattr(p, "prayer_book", "normal"),
            "quests": p.quests, "members": p.members,
            "prayer_points": p.prayer_points, "equipped_prayers": p.active_prayers,
            "run_energy": p.run_energy, "spec_energy": getattr(p, "spec_energy", 100),
            "cave_wave": getattr(p, "cave_wave", 0),
            "inferno_wave": getattr(p, "inferno_wave", 0),
            "barrows": list(getattr(p, "barrows", [])),
            "barrows_loots": getattr(p, "barrows_loots", 0),
            "actions": getattr(p, "actions", 0),
            "farm": dict(getattr(p, "farm", {})),
            "gardeners": copy.deepcopy(getattr(p, "gardeners", None) or {}),
            "garden_haul": dict(getattr(p, "garden_haul", None) or {}),
            "crops": getattr(p, "crops", 0),
            "house": list(getattr(p, "house", [])),
            "carpentry": dict(_carpentry(p)),
            "home": copy.deepcopy(_home(p)), "blessed": getattr(p, "blessed", 0),
            "potion_kills": dict(getattr(p, "potion_kills", None) or {}),
            "pet": getattr(p, "pet", None),
            "raid": copy.deepcopy(getattr(p, "raid", None)),
            "toa": copy.deepcopy(getattr(p, "toa", None)),
            "bonfire": getattr(p, "bonfire", None),
            "traps": dict(getattr(p, "traps", {})),
            "gwd_kc": dict(getattr(p, "gwd_kc", {})),
            "task_streak": getattr(p, "task_streak", 0),
            "slayer_task": p.slayer_task,
            "slayer_points": p.slayer_points,
            "achievements": list(getattr(p, "achievements", [])),
            "kills": getattr(p, "kills", 0),
            "kill_log": dict(getattr(p, "kill_log", {})),
            "bosses": list(getattr(p, "bosses", [])),
            "potions_made": getattr(p, "potions_made", 0),
            "tips_seen": list(getattr(p, "tips_seen", [])),
            "seen": sorted(getattr(p, "seen", [])),
            "autoeat": getattr(p, "autoeat", True),
            "unlocks": list(getattr(p, "unlocks", None) or []),
            "auto_off": list(getattr(p, "auto_off", None) or []),
            "kit_base": getattr(p, "kit_base", None),
            "loot_log": dict(getattr(p, "loot_log", None) or {}),
            "log_first": {i: list(v) for i, v in
                          (getattr(p, "log_first", None) or {}).items()},
            "log_last": dict(getattr(p, "log_last", None) or {}),
            "macros": list(getattr(p, "macros", [])),
            "owned": sorted(getattr(p, "owned", ())),
            "kingdom": getattr(p, "kingdom", None)}


def clean_macros(raw):
    """The player's own buttons: [[name, [command, ...]], ...]
    A third item, True, means: carry on when a command fails."""
    out = []
    for m in raw if isinstance(raw, list) else []:
        if not (isinstance(m, (list, tuple)) and len(m) in (2, 3)
                and isinstance(m[1], (list, tuple))):
            continue
        steps = [" ".join(str(c).split())[:120] for c in m[1]]
        steps = [c for c in steps if c][:20]
        if steps:
            out.append([" ".join(str(m[0]).split())[:24] or steps[-1][:24],
                        steps] + ([True] if m[2:] and m[2] is True else []))
    return out[:40]


def deserialize(data):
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
    p.carpentry = data.get("carpentry")
    p.home, p.blessed = data.get("home"), data.get("blessed", 0)
    p.potion_kills = data.get("potion_kills") or {}
    p.bonfire, p.pet = data.get("bonfire"), data.get("pet")
    p.raid, p.toa = data.get("raid"), data.get("toa")
    p.traps = data.get("traps", {})
    p.gwd_kc = data.get("gwd_kc", {})
    p.task_streak = data.get("task_streak", 0)
    p.slayer_task = data.get("slayer_task", None)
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
    p.kingdom = data.get("kingdom", None)
    p.unlocks = list(data.get("unlocks") or [])
    p.auto_off = list(data.get("auto_off") or [])
    p.kit_base = data.get("kit_base")
    p.macros = clean_macros(data.get("macros", []))
    p.loot_log, p.log_first, p.log_last = (
        dict(data.get(k) or {}) for k in ("loot_log", "log_first", "log_last"))
    for i in [i for i, v in p.log_first.items() if not v[0]]:
        del p.log_first[i]      # credit for owning it, from the log's first day
        p.loot_log.pop(i, None)
    p.owned = set(data.get("owned") or [])
    p.owned.update(p.inventory, p.bank, filter(None, p.equipment.values()), p.log_first)
    if "owned" not in data:         # an older save: quest rewards were yours too
        p.owned.update(i for q, gives in _QUEST_GIVES.items()
                       if p.quests.get(q) == "complete" for i in gives)
    # (quest-story monsters need no restoring: QUEST_SPAWNS derives them
    #  from quest state whenever a room is looked at)
    return p


def cmd_save(p, _a):
    with open(SAVE_PATH, "w") as f:
        json.dump(serialize(p), f, indent=2)
    say(f"Game saved to {os.path.basename(SAVE_PATH)}.", "bgreen")


def load_game():
    if not os.path.exists(SAVE_PATH):
        return None
    with open(SAVE_PATH) as f:
        return deserialize(json.load(f))


def cmd_load(p, _a):
    say("Use 'load' from the title screen. (Loading mid-game not supported here.)")



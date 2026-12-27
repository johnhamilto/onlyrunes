
# ===========================================================================
#  NEW FISH, BETTER HARPOONS, AND BONFIRES
# ===========================================================================
# Levels, XP and healing are Old School's. Bait is left out.
# spot: (kind of tool, the tool's name)
FISH_SPOTS = {"net": ("net", "small fishing net"), "rod": ("rod", "fishing rod"),
              "fly": ("fly", "fly fishing rod"), "harpoon": ("harpoon", "harpoon"),
              "cage": ("cage", "lobster pot"), "reef": ("net", "small fishing net"),
              "vessel": ("vessel", "karambwan vessel"), "deep": ("rod", "fishing rod"),
              "dark": ("cage", "lobster pot")}


def _add_fish():
    for name, spot, lvl, xp, cook, cook_xp, heal, value, room in (
            ("monkfish", "reef", 62, 120, 62, 150, 16, 220, "fishing_guild"),
            ("karambwan", "vessel", 65, 50, 30, 190, 18, 260, "tai_bwo_wannai"),
            ("anglerfish", "deep", 82, 120, 84, 230, 22, 600, "mos_le_harmless"),
            ("dark crab", "dark", 85, 130, 90, 215, 22, 550, "wilderness_wastes")):
        add_item("raw " + name, value, members=True)
        add_item(name, int(value * 1.4), heal=heal, members=True)
        FISH[spot] = [("raw " + name, lvl, xp)]
        RAW_TO_COOKED["raw " + name] = (name, "burnt fish", cook)
        COOK_XP["raw " + name] = cook_xp
        ROOMS[room]["fish_tools"] = ROOMS[room].get("fish_tools", []) + [spot]
    EFFECT_NOTES["anglerfish"] = "can take you over your maximum hitpoints"


_add_fish()
add_item("karambwan vessel", 50, members=True, tool="vessel")
SHOPS["tai_bwo"]["karambwan vessel"] = 50
ROOMS["fishing_guild"]["desc"] += " Monkfish gather by a reef."
ROOMS["tai_bwo_wannai"]["desc"] += " Karambwan hide off the shore; the shop has vessels."
ROOMS["mos_le_harmless"]["desc"] += " Anglerfish live in the deep water off the pier."
ROOMS["wilderness_wastes"]["desc"] += " Dark crabs pick over a black shore."


def _fish_pick(p, want):
    """(spot, (fish, level, xp)) for 'fish <want>' here, or a refusal as text."""
    spots = _room_view(p).get("fish_tools", [])
    if not spots:
        return "No fishing spot here."
    usable = [t for t in spots if p.find_tool(FISH_SPOTS[t][0])]
    if not usable:
        return "You need: " + " or ".join(dict.fromkeys(FISH_SPOTS[t][1] for t in spots))
    if want:
        named = [(t, o) for t in usable for o in FISH[t] if want in o[0]]
        if named and want not in usable:        # a fish by name
            spot, fish = min(named, key=lambda n: (n[1][0] != "raw " + want, n[1][1]))
            if p.lvl("fishing") < fish[1]:
                return f"You need fishing level {fish[1]} to catch {fish[0]}."
            return spot, fish
        by_tool = next((t for t in usable if want in t), None)
        if not by_tool:
            return f"You can't fish '{want}' here. Spots: " + ", ".join(
                f"{t} ({', '.join(o[0].replace('raw ', '') for o in FISH[t])})" for t in usable)
        usable = [by_tool]
    able = [(t, o) for t in usable for o in FISH[t] if p.lvl("fishing") >= o[1]]
    able = [x for x in able if x[0] == able[0][0]]
    if not able:
        return f"You need fishing level {FISH[usable[0]][0][1]} to fish here."
    return max(able, key=lambda x: x[1][1])


def cmd_fish(p, arg):                               # noqa: F811 (replaces prior)
    pick = _fish_pick(p, arg.strip().lower())
    if isinstance(pick, str):
        say(pick)
        return
    fish, lvl, xp = pick[1]
    say("You cast out your line...")
    if random.random() < gather_chance(p.lvl("fishing"), lvl):
        p.add(fish)
        say(f"You catch some {fish}.")
        p.gain_xp("fishing", xp)
        return True
    say("You fail to catch anything.")
    return False


HANDLERS["fish"] = cmd_fish

# --- harpoons ------------------------------------------------------------------
# harpoon: (fishing level, seconds a catch). Old School: 20% and 35% faster.
HARPOONS = {"dragon harpoon": (61, REPEAT_SECONDS / 1.2),
            "crystal harpoon": (71, REPEAT_SECONDS / 1.35)}
add_item("dragon harpoon", 90000, members=True, tool="harpoon")
add_item("crystal harpoon", 250000, members=True, tool="harpoon")
EFFECT_NOTES["dragon harpoon"] = "catches 20% faster at harpoon spots, from Fishing 61"
EFFECT_NOTES["crystal harpoon"] = "catches 35% faster at harpoon spots, from Fishing 71"
MONSTERS["kraken"]["drops"].append(("dragon harpoon", 1, 1, 0.02))
MONSTERS["dagannoth supreme"]["drops"].append(("dragon harpoon", 1, 1, 0.01))


def _harpoon_seconds(p, arg):
    pick = _fish_pick(p, arg)
    if isinstance(pick, str) or pick[0] != "harpoon":
        return REPEAT_SECONDS
    return min([s for h, (lvl, s) in HARPOONS.items()
                if p.has(h) and p.lvl("fishing") >= lvl], default=REPEAT_SECONDS)


CRYSTAL_HARPOON = {"dragon harpoon": 1, "crystal shard": 40}
_craft_rest = cmd_craft


def cmd_craft(p, arg):                              # noqa: F811 (wraps prior)
    if "harpoon" not in arg.lower():
        return _craft_rest(p, arg)
    if p.lvl("crafting") < 76:
        say("You need crafting level 76 to sing a crystal harpoon.", "byellow")
        return
    short = [f"{q - p.count(i)} more {i}" for i, q in CRYSTAL_HARPOON.items() if not p.has(i, q)]
    if short:
        say("For a crystal harpoon you still need: " + ", ".join(short) + ".", "byellow")
        return
    for i, q in CRYSTAL_HARPOON.items():
        p.take(i, q)
    p.add("crystal harpoon")
    say("The shards climb the dragon harpoon and close over it: CRYSTAL HARPOON.",
        "bcyan", "bold")
    p.gain_xp("crafting", 1000)
    return True


HANDLERS["craft"] = cmd_craft

# --- bonfires --------------------------------------------------------------------
# RuneScape's formula: half your Firemaking level, in tenths of a percent, up to
# 5.6% more hitpoints. The logs decide how many kills it lasts.
BONFIRE_LOGS = 5
BONFIRE_KILLS = {"logs": 5, "oak logs": 10, "willow logs": 15, "teak logs": 20,
                 "maple logs": 30, "mahogany logs": 35, "yew logs": 45, "magic logs": 60}


def _bonfire_hp(p):
    return max(1, math.ceil(p.base_lvl("hitpoints") * min(
        5.6, math.ceil((p.lvl("firemaking") + 1) / 2) / 10) / 100))


def cmd_bonfire(p, arg):
    fire = getattr(p, "bonfire", None)
    logs = arg.strip().lower()
    if not logs:
        if fire:
            say(f"Warmed by a bonfire: +{fire['hp']} maximum hitpoints for {fire['left']} "
                "more kills.", "orange")
        say(f"'bonfire <logs>' burns {BONFIRE_LOGS} logs for +{_bonfire_hp(p)} maximum "
            "hitpoints. How many kills it lasts: "
            + ", ".join(f"{i} {n}" for i, n in BONFIRE_KILLS.items()) + ".", "grey")
        return
    if logs not in BONFIRE_KILLS:
        logs = next((i for i in BONFIRE_KILLS if i.startswith(logs)), logs)
    if logs not in BONFIRE_KILLS:
        say("You can't make a bonfire of that.")
        return
    if not p.find_tool("tinderbox"):
        say("You need a tinderbox.")
        return
    if p.lvl("firemaking") < FIRE_LEVELS.get(logs, 1):
        say(f"You need firemaking level {FIRE_LEVELS[logs]} to light {logs}.", "byellow")
        return
    if not p.take(logs, BONFIRE_LOGS):
        say(f"A bonfire takes {BONFIRE_LOGS} {logs}. You have {p.count(logs)}.", "byellow")
        return
    p.bonfire = None
    more = _bonfire_hp(p)
    p.bonfire = {"hp": more, "left": _bonfire_kills(p, logs)}
    p.hp = min(p.max_hp, p.hp + more)
    p.fire = {"room": p.location, "left": 25}
    say(f"The bonfire warms you through: +{more} maximum hitpoints for "
        f"{p.bonfire['left']} kills.", "orange", "bold")
    p.gain_xp("firemaking", BONFIRE_LOGS * ITEMS[logs]["log_fm_xp"]
              * (1.25 if _house_perk(p, "fire pit") else 1))
    return True


def _bonfire_kills(p, logs):
    return int(BONFIRE_KILLS[logs] * (1.5 if _cape(p, "firemaking") else 1))


def _bonfire_burns(p):
    """Called once per kill."""
    fire = getattr(p, "bonfire", None)
    if fire:
        fire["left"] -= 1
        if fire["left"] <= 0:
            p.bonfire = None
            p.hp = min(p.hp, p.max_hp)
            print("  " + paint("The warmth of the bonfire is gone.", "grey"))


HANDLERS["bonfire"] = cmd_bonfire

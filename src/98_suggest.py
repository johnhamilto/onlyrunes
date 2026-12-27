# ===========================================================================
#  COMMAND BOX  (coloring, suggestions and a preview while you type)
# ===========================================================================
# web_suggest() reads the half-typed command and says what each part means.
# A pool lists what can follow a verb: [(name, note, usable now), ...].

_VERB_HELP = {
    "look": "Describe where you are", "go": "Walk one step: go north",
    "goto": "Walk to a place you know: goto bank",
    "travel": "Go to a city", "stats": "Your skills",
    "inventory": "What you carry. Add a word to filter: inventory bar",
    "equipment": "What you wear", "equip": "Wear or wield an item",
    "unequip": "Take off an item", "drop": "Drop an item",
    "gear": "Wear your best kit for a style",
    "style": "Set your combat style", "autocast": "Pick a combat spell",
    "train": "Choose which melee skill gets the XP",
    "fight": "Attack something here. Add a number or all to keep fighting",
    "spec": "Use your weapon's special attack",
    "eat": "Eat food", "drink": "Drink a potion", "pray": "Use a prayer",
    "autoeat": "Eat automatically when badly hurt", "cast": "Cast a spell",
    "chop": "Cut a tree", "mine": "Mine a rock", "fish": "Fish here",
    "cook": "Cook raw food", "light": "Light a fire", "bonfire": "Burn 5 logs for extra hitpoints",
    "rack": "Hang skill capes at home", "unrack": "Take a cape down",
    "grace": "Marks of grace for graceful clothes", "pet": "Choose who follows you", "bury": "Bury bones",
    "smelt": "Turn ore into bars", "smith": "Make metal items from bars",
    "craft": "Make leather and jewellery", "cut": "Cut a gem or a tree",
    "fletch": "Make a bow", "string": "String a bow", "spin": "Spin wool or flax",
    "tan": "Tan hides", "clean": "Clean a herb", "brew": "Mix a potion",
    "enchant": "Enchant a ring or amulet", "craftrune": "Turn essence into runes",
    "bank": "See your bank", "deposit": "Put items in the bank",
    "withdraw": "Take items from the bank", "shop": "See what the shop sells",
    "buy": "Buy from the shop", "sell": "Sell to the shop at 40% of value",
    "ge": "Buy what you have had before, or sell for 40% of value",
    "alch": "Turn an item into coins: 60% of value with high alchemy",
    "talk": "Talk to someone here", "examine": "Details of an item or monster",
    "use": "What an item is for", "log": "Your collection log",
    "quests": "Your quest journal", "goal": "What to do next",
    "task": "Your slayer task", "auto": "Your slayer unlocks, on or off", "slayerbuy": "Spend slayer points",
    "pickpocket": "Pick a pocket", "steal": "Steal from a stall",
    "plant": "Plant a seed", "harvest": "Harvest a patch",
    "farm": "Plant, water or pick a patch; alone, lists yours",
    "hire": "Hire the gardener here", "gardeners": "Who plants from your bank",
    "wyson": "Trade mole parts for seeds", "saw": "Saw logs into planks",
    "build": "Build furniture at home", "contract": "Carpentry jobs in three towns",
    "ava": "Make an ammo-saving backpack", "translate": "Work out Ava's notes",
    "upgrades": "Big projects for your house", "nests": "Empty the bird table",
    "feast": "Eat to 10 over full health", "bathe": "Use the restoration pool",
    "servant": "Have your logs sawn", "dummy": "Your odds against a monster",
    "mount": "Hang a boss trophy", "dungeon": "Keep monsters at home",
    "portal": "Go to a boss", "fuse": "Join two rings", "unfuse": "Part a fused ring", "settrap": "Set a hunting trap",
    "check": "Check your traps", "rest": "Recover in a city",
    "map": "World map", "help": "All commands", "me": "Your character",
    "bestiary": "What you have killed", "agility": "Run a lap",
    "ritual": "Touch the four seals",
    "raid": "Your Tombs of Amascut raid", "invoke": "Set the raid level",
    "claim": "Open the sarcophagus", "dial": "Turn the three dials",
    "membership": "Unlock members content, free",
}

# commands that need something in the room: (test, what is missing)
_VERB_PLACE = {
    "smelt": (lambda p, r: r.get("furnace"), "furnace"),
    "smith": (lambda p, r: r.get("anvil") or _house_perk(p, "workbench"),
              "anvil"),
    "deposit": (lambda p, r: r.get("bank"), "bank"),
    "withdraw": (lambda p, r: r.get("bank"), "bank"),
    "bank": (lambda p, r: r.get("bank"), "bank"),
    "buy": (lambda p, r: r.get("shop"), "shop"),
    "sell": (lambda p, r: r.get("shop"), "shop"),
    "shop": (lambda p, r: r.get("shop"), "shop"),
    "ge": (lambda p, r: r.get("ge"), "Grand Exchange"),
    "tan": (lambda p, r: r.get("tanner"), "tanner"),
    "agility": (lambda p, r: r.get("agility_course"), "agility course"),
    "cook": (lambda p, r: r.get("range") or _house_perk(p, "kitchen range")
             or ((getattr(p, "fire", None) or {}).get("room") == p.location),
             "range or fire"),
    "spin": (lambda p, r: r.get("spinning_wheel"), "spinning wheel"),
    "plant": (lambda p, r: r.get("patches"), "farming patch"),
    "harvest": (lambda p, r: r.get("patches"), "farming patch"),
    "saw": (lambda p, r: p.location == "sawmill", "sawmill"),
    "build": (lambda p, r: p.location == "your_house", "house of yours"),
    "settrap": (lambda p, r: p.location == "feldip_hills", "hunting ground"),
    "slayerbuy": (lambda p, r: p.location == "edgeville", "Vannaka"),
    "worship": (lambda p, r: r.get("ectofuntus"), "Ectofuntus"),
}

_COMBAT_VERBS = ["attack", "spec", "eat", "drink", "pray", "flee", "style",
                 "gear", "autocast", "examine", "inventory", "stats"]


def _canonical_verb(verb):
    """The first name a handler was registered under: 'inv' -> 'inventory'."""
    if verb in ("chop", "cut", "fletch", "string"):   # same code, other pools
        return verb
    fn = HANDLERS.get(verb)
    return next((v for v, f in HANDLERS.items() if f is fn), verb)


def _recipe(p, skill, level, mats, xp):
    """(note, usable) for something made from materials you carry."""
    if p.lvl(skill) < level:
        return f"Needs {skill} {level}", False
    short = [f"{q - p.count(i):,} more {i}" for i, q in mats.items()
             if p.count(i) < q]
    if short:
        return "Needs " + ", ".join(short), False
    times = min(p.count(i) // q for i, q in mats.items())
    uses = ", ".join(f"{q} {i}" for i, q in mats.items())
    return (f"Uses {uses}. You can make {times:,}. "
            f"{int(xp * XP_RATE):,} XP each", True)


def _have(p, names, note=None):
    return [(i, note(i) if note else f"You have {p.count(i):,}", True)
            for i in sorted(names) if p.count(i)]


def _alch_pool(p, name=None):
    """What you could turn into coins, and for how much each."""
    s = SPELLS[name or ("high alchemy" if p.lvl("magic") >= 55 else "low alchemy")]
    return [(f"{name} {i}" if name else i, f"{max(1, int(ITEMS[i]['value'] * s['ratio'])):,}"
             f" coins each. You have {p.count(i):,}", p.lvl("magic") >= s["lvl"])
            for i in sorted(p.inventory) if i != "coins" and i in ITEMS]


def _spell_pool(p, combat_only):
    out = []
    for n, s in SPELLS.items():
        if s.get("book", "standard") != getattr(p, "spellbook", "standard") \
                or (combat_only and s["type"] != "combat"):
            continue
        ok = p.lvl("magic") >= s["lvl"]
        runes = ", ".join(f"{q} {r}" for r, q in s["runes"].items())
        if s["type"] == "alch":         # needs an item: offer the ones you hold
            out += _alch_pool(p, n)
            continue
        out.append((n, runes if ok else f"Needs magic {s['lvl']}", ok))
    return out


def _monster_note(m):
    d = MONSTERS[m]
    weak = d.get("weakness") or d.get("weak")
    return (f"Level {d.get('level', '?')}, {d['hp']} hitpoints, max hit "
            f"{d['max_hit']}" + (f", weak to {weak}" if weak else ""))


def _command_pool(p, verb):
    """What can follow this verb, or None if it takes nothing."""
    r = _room_view(p)
    inv = p.inventory
    lv = p.lvl
    if verb == "go":
        return [(d, ROOMS[t]["name"], True) for d, t in r["exits"].items()
                if t in ROOMS]
    if verb == "goto":
        seen = (getattr(p, "seen", None) or set()) | {p.location}
        names = {ROOMS[k]["name"].lower() for k in seen if k in ROOMS}
        return [(s, "The nearest one you know", True) for s in _GOTO_SERVICES] \
            + [(n, "You have been there", True) for n in sorted(names)]
    if verb == "travel":
        out = []
        for n in TRAVEL_NAMES:
            to = ROOMS.get(TRAVEL_HUBS.get(n.lower()))
            if not to:
                continue
            lock = to.get("qlock")
            shut = "Needs membership" if to.get("members") and not p.members \
                else "Locked by a quest" \
                if lock and _q(p, lock[0]) not in lock[1] else ""
            out.append((n.lower(), shut, not shut))
        return out
    if verb == "stats":
        return [(s, f"Level {lv(s)}", True) for s in SKILLS]
    if verb in ("inventory", "drop", "deposit"):
        return ([("seeds", "All your seeds, for the gardeners", True)]
                if verb == "deposit" and any(i in SEEDS for i in inv) else []) + _have(p, inv, lambda i: f"You have {p.count(i):,}, worth "
                     f"{ITEMS.get(i, {}).get('value', 0) * p.count(i):,}")
    if verb == "sell":
        return _have(p, [i for i in inv if i != "coins"], lambda i:
                     f"The shop pays {max(1, int(ITEMS.get(i, {}).get('value', 1) * 0.4)):,}"
                     f" each. You have {p.count(i):,}")
    if verb == "withdraw":
        return [(i, f"{q:,} in the bank", True)
                for i, q in sorted(p.bank.items()) if q > 0]
    if verb == "buy":
        stock = SHOPS.get(r.get("shop"), {})
        return [(i, f"Costs {c:,}", p.coins >= c) for i, c in stock.items()]
    if verb == "ge":
        return [("buy", "ge buy <item> [n]", True),
                ("sell", "ge sell <item> [n|all]", True)]
    if verb == "ge buy":
        return [(i, f"Costs {d['value']:,}", p.coins >= d["value"])
                for i, d in sorted(ITEMS.items())
                if i in p.owned and i != "coins" and not d.get("no_ge")]
    if verb == "alch":
        return _alch_pool(p)
    if verb == "ge sell":
        return _have(p, [i for i in inv if i != "coins" and i in ITEMS],
                     lambda i: f"Sells for {_resale(i):,} each. "
                     f"You have {p.count(i):,}")
    if verb == "log":
        done = lambda items: f"{_log_count(p, items)}/{len(items)} found"
        return [(s, done({i for g in _log_pages().values() if g["section"] == s
                          for i in g["items"]}), True) for s in LOG_SECTIONS] \
            + [("missing", "Pages closest to done", True),
               ("recent", "Your latest finds", True)] \
            + [(n, done(g["items"]), True) for n, g in _log_pages().items()]
    if verb == "use":
        return _have(p, inv)
    if verb == "examine":
        near = [m for m in _room_monsters(p) if m in MONSTERS]
        return [(m, _monster_note(m), True) for m in near] + _have(p, inv) \
            + [(i, f"Worth {d['value']:,}", True)
               for i, d in sorted(ITEMS.items()) if i not in inv]
    if verb == "equip":
        out = []
        for i in sorted(inv):
            eq = ITEMS.get(i, {}).get("equip")
            if eq:
                need = [f"{n} {s}" for s, n in (eq.get("req") or {}).items()
                        if lv(s) < n]
                out.append((i, "Needs " + ", ".join(need) if need
                            else f"Goes in your {eq['slot']} slot", not need))
        return out
    if verb == "unequip":
        return [(s, i, True) for s, i in p.equipment.items() if i]
    if verb == "eat":
        full = p.hp >= p.max_hp
        return [(i, "You are at full health" if full else
                 f"Heals {ITEMS[i]['heal']}. You have {p.count(i):,}", not full)
                for i in _foods(p)]
    if verb == "drink":
        return _have(p, [i for i in inv if ITEMS.get(i, {}).get("potion")],
                     lambda i: f"You have {p.count(i):,}"
                     + (f": {EFFECT_NOTES[i]}" if i in EFFECT_NOTES else ""))
    if verb == "style":
        return [(s, "", True) for s in ("melee", "ranged", "magic", "stab",
                                        "slash", "crush")]
    if verb == "gear":
        return [(s, "", True) for s in ("melee", "ranged", "magic")]
    if verb == "train":
        return [(s, "", True) for s in ("attack", "strength", "defence",
                                        "shared")]
    if verb == "autoeat":
        return [("on", "", True), ("off", "", True)]
    if verb == "automap":
        return [("off", "", True), ("compass", "", True), ("full", "", True)]
    if verb == "pray":
        altar = bool(r.get("prayer_altar"))
        return [("recharge", "" if altar else "No altar here", altar)] + \
            [(n, f"Prayer {v[0]}: {_prayer_words(n)}", lv("prayer") >= v[0])
             for n, v in PRAYERS.items() if _in_book(p, n)] + \
            [(b, "Change prayer book", p.location == "senntisten"
              or _house_perk(p, "chapel altar")) for b in ("curses", "normal")
             if _q(p, "temple_senntisten") == "complete"
             and b != _prayer_book(p)]
    if verb == "raid":
        return [("start", "Begin at the lobby", p.location == "toa_lobby"),
                ("leave", "End the raid", bool(getattr(p, "raid", None)))]
    if verb == "invoke":
        return [("none", "Clear them all", True)] + [
            (n, f"+{lvl}{' (on)' if n in _toa(p)['inv'] else ''}: {text}", True)
            for n, (lvl, _g, text) in INVOCATIONS.items()]
    if verb in ("turn", "fill", "empty", "pour", "press", "accuse"):
        path, z = _puzzle(p)
        return [] if not path else [(n, "", True) for n in {
            "turn": list(z.get("mirrors", [])), "press": [str(n) for n in range(1, 10)],
            "accuse": list(_BABOONS)}.get(verb, ["small", "big"])]
    if verb == "ritual":
        return []
    if verb == "cast":
        return _spell_pool(p, False)
    if verb == "autocast":
        return _spell_pool(p, True)
    if verb == "dig" and p.location == "barrows_mounds":
        return [("auto", "Fight every brother left", not any(
            _boss_auto_block(p, b) for b in _brothers_left(p)))] + \
            [(b.split()[0], "", True) for b in _brothers_left(p)]
    if verb == "fight":
        return [(m, _monster_note(m), True) for m in _room_monsters(p)
                if m in MONSTERS]
    if verb == "talk":
        npc = r.get("npc") or []
        return [(NPC_NAMES[k].lower(), "", True)
                for k in (npc if isinstance(npc, list) else [npc])
                if k in NPC_NAMES]
    if verb == "task":
        ring = _owns(p, "slayer ring")
        return [("go", "Teleport to your task" if ring else "Needs the slayer ring", ring),
                ("new", "Get a new task" if ring else "Needs the slayer ring", ring)]
    if verb == "auto":
        return [(f"{k} {s}", "" if _owns(p, u) else "Not unlocked yet", _owns(p, u))
                for k, u in _AUTO_TOGGLES.items() for s in ("on", "off")]
    if verb == "slayerbuy":
        return [(n, "Already yours" if _owns(p, n) else f"{c} points: {d}",
                 p.slayer_points >= c and not _owns(p, n))
                for n, (c, d) in SLAYER_REWARDS.items()]

    def gather(rows, skill):
        return [(n, f"{int(xp * XP_RATE):,} {skill} XP" if lv(skill) >= need
                 else f"Needs {skill} {need}", lv(skill) >= need)
                for n, need, xp in rows]
    trees = [(t, TREES[t][1], TREES[t][2]) for t in r.get("trees", [])]
    if verb == "chop":
        return gather(trees, "woodcutting")
    if verb == "cut":
        return gather(trees, "woodcutting") + \
            [(g, *_recipe(p, "crafting", need, {un: 1}, xp))
             for un, (g, need, xp) in GEM_CUT.items()]
    if verb == "mine":
        return gather([(k, ROCKS[k][1], ROCKS[k][2])
                       for k in r.get("rocks", [])], "mining")
    if verb == "fish":
        return gather([(f.replace("raw ", ""), need, xp)
                       for t in r.get("fish_tools", [])
                       for f, need, xp in FISH[t]], "fishing")
    if verb == "pickpocket":
        return gather([(t, *PICKPOCKET[t][:2]) for t in r.get("pickpocket", [])
                       if t in PICKPOCKET], "thieving")
    if verb == "steal":
        return gather([(t, *STALLS[t][:2]) for t in r.get("stalls", [])
                       if t in STALLS], "thieving")
    if verb == "pick":
        return [(i, "", True) for i in r.get("pick", [])]
    if verb == "harvest":
        out = []
        for t in r.get("patches", []):
            crop = getattr(p, "farm", {}).get(f"{p.location}:{t}")
            ready = bool(crop) and _patch_state(p, crop)[0]
            out.append((t, "Ready" if ready else "Still growing" if crop
                        else "Nothing planted", ready))
        return out
    if verb == "cook":
        return [(i, *_recipe(p, "cooking", RAW_TO_COOKED[i][2], {i: 1}, xp))
                for i, xp in COOK_XP.items() if i in RAW_TO_COOKED]
    if verb == "rack":
        return [("all", "Every skill cape you carry", True)] + [
            (s, CAPE_PERKS[s], True) for s in SKILLS if p.has(f"{s} cape")]
    if verb == "unrack":
        return [(s, CAPE_PERKS[s], True) for s in _racked(p)]
    if verb == "grace":
        return [(s, f"{n} marks. You have {p.count('mark of grace')}",
                 p.has("mark of grace", n)) for s, (n, _slot) in GRACE.items()]
    if verb == "pet":
        return [("off", "Walk alone", True)] + [
            (i, "", True) for i in PETS.values() if p.has(i) or p.bank.get(i)]
    if verb == "bonfire":
        return [(i, *_recipe(p, "firemaking", FIRE_LEVELS.get(i, 1), {i: BONFIRE_LOGS},
                             BONFIRE_LOGS * ITEMS[i]["log_fm_xp"])) for i in BONFIRE_KILLS]
    if verb == "light":
        return [(i, *_recipe(p, "firemaking", FIRE_LEVELS.get(i, 1), {i: 1}, d["log_fm_xp"]))
                for i, d in ITEMS.items() if "log_fm_xp" in d]
    if verb in ("bury", "worship"):
        return [(i, *_recipe(p, "prayer", 1, {i: 1}, d["bury"][1]
                             * (2.5 if verb == "worship" else 1)))
                for i, d in ITEMS.items() if "bury" in d]
    if verb == "smelt":
        return [(b, *_recipe(p, "smithing", need, _smelt_needs(p, b), xp))
                for b, (_o, need, xp) in SMELT.items()]
    if verb == "smith":
        return [(f"{m} {k}", *_recipe(p, "smithing", _smith_level(m, k),
                                      {f"{m} bar": n}, n * (12 + base // 3)))
                for m, base in SMITH_METAL_LVL.items()
                for k, n in SMITH_BARS.items() if f"{m} {k}" in ITEMS]
    if verb == "craft":
        return [(n, *_recipe(p, "crafting", need, {mat: q}, xp))
                for n, (mat, q, need, xp) in CRAFT_RECIPES.items()] + \
            [(n, *_recipe(p, "crafting", need,
                          {"gold bar": 1, **({gem: 1} if gem else {})}, xp))
             for n, (gem, need, xp) in JEWELLERY.items() if r.get("furnace")]
    if verb == "fletch":
        return [(b, *_recipe(p, "fletching", need, {logs: 1}, xp))
                for logs, bows in FLETCH_CUT.items() for b, need, xp in bows] + (
            [(n, *_recipe(p, "fletching", d[0], _ammo_mats(n), d[3]))
             for n, d in FLETCH_AMMO.items()] if _house_perk(p, "fletching bench") else [])
    if verb == "string":
        return [(b, *_recipe(p, "fletching", need, {un: 1, "bow string": 1}, xp))
                for un, (b, need, xp) in FLETCH_STRING.items()]
    if verb == "spin":
        return _have(p, ["wool", "flax"])
    if verb == "tan":
        return _have(p, TAN_HIDES, lambda i: f"{TAN_HIDES[i][1]} coins each. "
                     f"You have {p.count(i):,}")
    if verb == "clean":
        return [(g, *_recipe(p, "herblore", need, {g: 1}, xp))
                for g, (_h, need, xp) in HERBS.items()]
    if verb == "brew":
        return [(n, *_recipe(p, "herblore", d["lvl"],
                             _brew_needs(n), d["xp"]))
                for n, d in POTIONS.items()]
    if verb == "enchant":
        return [(b, *_recipe(p, "magic", need, {b: 1, **runes}, xp))
                for b, (_m, need, xp, runes) in ENCHANT.items()]
    if verb in ("plant", "farm"):
        here = r.get("patches", [])
        return ([(t, "Plant, water or pick this patch", True) for t in here]
                if verb == "farm" else []) \
            + [(i if verb == "plant" else _crop_name(i),
                *_recipe(p, "farming", d[1], {i: 1}, _plant_xp(i)))
               for i, d in SEEDS.items()]
    if verb == "hire":
        who = GARDENERS.get(p.location)
        return [("gardener", f"{who[0]}: farming {who[1]}, {who[2]:,} coins",
                 lv("farming") >= who[1] and p.coins >= who[2])] if who else []
    if verb == "wyson":
        return [("all", "Trade every mole part you carry", True)]
    if verb == "saw":
        return _have(p, _SAW, lambda i: f"{_SAW[i][1]} coins each. "
                     f"You have {p.count(i):,}")
    if verb == "build":
        return [(n, *_recipe(p, "construction", need, mats, xp))
                for n, (need, mats, xp, _d) in FURNITURE.items()] + [
            (n, "Needs " + ", ".join(sum(short, [])) if any(short) else d[4],
             not any(short)) for n, d in HOUSE_UPGRADES.items()
            if n not in p.house for short in [_upgrade_short(p, n)]]
    if verb in ("upgrades", "upgrade"):
        return [(n, "Built" if n in p.house else d[4], True)
                for n, d in HOUSE_UPGRADES.items()]
    if verb == "dummy":
        return [(m, "", True) for m in (getattr(p, "kill_log", None) or MONSTERS)]
    if verb == "portal":
        return [(b, "", True) for b in _portal_rooms(p)]
    if verb == "mount":
        return [(b, "Up already" if b in _home(p)["mounted"] else f"{MOUNT_COST:,} coins",
                 b not in _home(p)["mounted"]) for b in MONSTERS
                if MONSTERS[b].get("boss") and _boss_kills(p, b) >= MOUNT_KILLS]
    if verb == "dungeon":
        return [(m, "", True) for m in _keepable(p)] + \
            [(f"remove {m}", "Let it go", True) for m in _home(p)["monsters"]]
    if verb == "fuse":
        rings = [i for i in p.inventory if i != "fused ring"
                 and (ITEMS.get(i, {}).get("equip") or {}).get("slot") == "ring"]
        return [(f"{x} with {y}", "", True) for n, x in enumerate(rings) for y in rings[n + 1:]]
    if verb == "craftrune" and _house_perk(p, "rune altar"):
        return [(n[:-5], "" if p.lvl("runecrafting") >= d[0] else f"Needs runecrafting {d[0]}",
                 p.lvl("runecrafting") >= d[0]) for n, d in RUNECRAFT.items()]
    if verb == "ava":
        return [(d, "Needs " + ", ".join(short) if short else "Ready to make",
                 not short) for d in AVA_DEVICES for short in [_ava_short(p, d)]]
    if verb == "contract":
        job = _carpentry(p)["job"]
        office = p.location in CARPENTERS
        return [("new", "Get a job", office and not job)] + \
            [(f"new {t}", f"{d[1]}s" if p.lvl("construction") >= d[0]
              else f"Needs construction {d[0]}",
              office and not job and p.lvl("construction") >= d[0])
             for t, d in CONTRACTS.items()] + [
            ("go", _job_text(job) if job else "No job yet", bool(job)),
            ("fix", _job_text(job) if job else "No job yet",
             bool(job) and job["town"] == p.location),
            ("drop", "Give up the job", bool(job)),
            ("shop", "Spend carpenter points", True)] + [
            (f"buy {i}", f"{c} points: {d}", office and _carpentry(p)["points"] >= c)
            for i, (c, d) in CARPENTER_SHOP.items()]
    if verb == "settrap":
        return [(n, *_recipe(p, "hunter", h[1], {h[0]: 1}, h[3]))
                for n, h in HUNT.items()]
    return None


def _amounts_for(verb):
    """(takes a number, takes 'all', amount may come first)"""
    if verb in BATCHABLE:
        return True, True, True
    if verb == "ge sell":
        return True, True, False
    if verb in ("drop", "deposit", "withdraw", "fight"):
        return True, True, False
    return verb in ("ge buy", "buy", "sell"), False, False


def _suggest(p, text):
    spans, out = [], {"spans": [], "suggest": [], "hint": "", "ghost": ""}
    whole = " ".join(text.lower().split())
    if " " in whole and whole in ROOMS[p.location]["exits"]:   # 'frozen door'
        out["spans"] = [[text, "verb"]]
        out["hint"] = "Go to " + ROOMS[ROOMS[p.location]["exits"][whole]]["name"]
        return out
    low = text.lower()
    lead = len(low) - len(low.lstrip())
    body = low[lead:]
    if not body:
        return out

    def finish(cands, base, hint, more="", ghost=True):
        """cands: [(name, note, ok)]; base: the text they replace."""
        out["spans"] = [[text[a:b], k] for a, b, k in spans if b > a]
        out["hint"] = hint
        out["suggest"] = [[base + n + more, n, bool(ok)]
                          for n, _note, ok in cands[:8]]
        first = out["suggest"][0][0] if out["suggest"] else ""
        if ghost and not low[-1:].isspace() and first.startswith(low) \
                and first.strip() != low.strip():
            out["ghost"] = first[len(low):].rstrip()
        return out

    if lead:
        spans.append((0, lead, ""))
    fighting = getattr(p, "combat", None) is not None
    exits = ROOMS[p.location]["exits"]
    verb = body.split()[0]
    vend = lead + len(verb)
    if fighting:
        known = verb in _COMBAT_VERBS or verb in HANDLERS
        verbs = [(v, _VERB_HELP.get(v, ""), True) for v in _COMBAT_VERBS]
    else:
        known = verb in HANDLERS or verb in DIRECTIONS or verb in exits
        first_names = [v for v in _VERB_HELP if v in HANDLERS]
        others = sorted(set(HANDLERS) - _HIDDEN_VERBS - set(first_names)
                        - {"?"})
        verbs = [(e, "Go to " + ROOMS[t]["name"], True)
                 for e, t in exits.items() if t in ROOMS] + \
            [(v, _VERB_HELP[v], True) for v in first_names] + \
            [(v, "", True) for v in others]
    base_verb = _canonical_verb(verb)

    # --- still typing the verb ---
    if len(body) == len(verb):
        hits = [v for v in verbs if v[0].startswith(verb) and v[0] != verb]
        # an alias suggests its main name only once ('inv' -> inventory)
        seen, short = set(), []
        for v in hits:
            key = v[0] if fighting else _canonical_verb(v[0])
            if key not in seen:
                seen.add(key)
                short.append(v)
        place = _VERB_PLACE.get(base_verb) if known else None
        missing = place and not fighting \
            and not place[0](p, _room_view(p))
        spans.append((lead, vend, "warn" if missing else "verb" if known
                      else "part" if hits else "bad"))
        if known:
            if verb in exits and exits[verb] in ROOMS and not fighting:
                hint = "Go to " + ROOMS[exits[verb]]["name"]
            elif missing:
                hint = f"No {place[1]} here"
            else:
                hint = _VERB_HELP.get(base_verb, "")
        elif short:
            hint = short[0][1] if len(short) == 1 else ""
        else:
            close = difflib.get_close_matches(
                verb, [v[0] for v in verbs], 1, 0.65)
            short = [v for v in verbs if v[0] in close][:1]
            hint = "Not a command" + (f". Did you mean {close[0]}?"
                                      if close else "")
        if known and len(verb) > 1 and base_verb != "inventory" \
                and verb not in DIRECTIONS and verb not in exits:
            # a complete verb: show what can follow it
            nexts = sorted(_command_pool(p, base_verb) or [],
                           key=lambda c: not c[2])[:6]
            finish(nexts, low.rstrip() + " ", hint, ghost=False)
            out["suggest"] += [[low[:lead] + v[0], v[0], True]
                               for v in short][:8 - len(nexts)]
            return out
        return finish(short, low[:lead], hint, ghost=not known)

    # --- the rest of the command ---
    place = _VERB_PLACE.get(base_verb)
    missing = place and not fighting and not place[0](p, _room_view(p))
    spans.append((lead, vend, "warn" if missing else
                  "verb" if known else "bad"))
    if not known:
        spans.append((vend, len(text), ""))
        return finish([], "", "Not a command")
    pos = vend
    if base_verb == "ge":
        rest = low[pos:]
        word = rest.split()[0] if rest.split() else ""
        start = pos + (len(rest) - len(rest.lstrip()))
        if word in ("buy", "sell") and len(low) > start + len(word):
            spans.append((pos, start, ""))
            spans.append((start, start + len(word), "key"))
            pos = start + len(word)
            base_verb = "ge " + word
        else:
            hits = [c for c in _command_pool(p, "ge") if c[0].startswith(word)]
            spans.append((pos, start, ""))
            spans.append((start, len(text), "key" if word in ("buy", "sell")
                          else "part" if hits else "bad"))
            return finish([c for c in hits if c[0] != word],
                          low[:start] if word else low[:pos] + " ",
                          "No Grand Exchange here" if missing else
                          "ge buy <item> [n]  or  ge sell <item> [n|all]", " ")

    pool = _command_pool(p, base_verb)
    if pool is None:
        spans.append((pos, len(text), ""))
        return finish([], "", _VERB_HELP.get(base_verb, ""))
    number, everything, leading = _amounts_for(base_verb)

    def amount(w):
        return (number and w.isdigit()) or (everything and w == "all")
    rest = low[pos:]
    words = [(m.start() + pos, m.end() + pos)
             for m in re.finditer(r"\S+", rest)]
    qty, qspan = None, None
    if words and amount(low[slice(*words[0])]) and (
            leading or (base_verb == "ge sell"
                        and low[slice(*words[0])] == "all")):
        qspan = words.pop(0)
    elif len(words) > 1 and amount(low[slice(*words[-1])]) \
            and " ".join(low[slice(*w)] for w in words) not in \
            {n for n, _x, _o in pool}:
        qspan = words.pop()
    if qspan:
        qty = low[slice(*qspan)]
    if words:
        ostart, oend = words[0][0], words[-1][1]
    else:
        ostart = oend = len(low) if not qspan or qspan[1] < len(low) \
            else qspan[1]
    obj = " ".join(low[ostart:oend].split())
    exact = next((c for c in pool if c[0] == obj), None)
    if base_verb == "inventory":        # a filter: every word must match
        hits = [c for c in pool if all(w in c[0] for w in obj.split())]
        kind = "ok" if hits else "bad"
        hint = (f"{len(hits)} matching item type" + "s" * (len(hits) != 1)
                if hits else "Nothing you carry matches")
        exact = None
    else:
        hits = [c for c in pool if obj in c[0]] if obj else list(pool)
        kind = "ok" if exact and exact[2] else "warn" if exact \
            else "part" if hits else "bad"
        hint = ""
    hits.sort(key=lambda c: (not c[2], not c[0].startswith(obj)))
    cur = vend if base_verb[:3] != "ge " else pos
    for a, b, k in sorted(([(ostart, oend, kind)] if obj else [])
                          + ([(*qspan, "num")] if qspan else [])):
        spans.append((cur, a, ""))
        spans.append((a, b, k))
        cur = b
    spans.append((cur, len(text), ""))

    one = exact or (hits[0] if obj and len(hits) == 1 else None)
    if hint:
        pass
    elif one:
        hint = one[1]
        n = None
        if qty and base_verb in ("ge buy", "ge sell", "buy", "sell"):
            held = p.count(one[0])
            n = held if qty == "all" else int(qty)
            if base_verb == "buy":
                each = SHOPS.get(ROOMS[p.location].get("shop"), {}).get(one[0], 0)
            elif base_verb == "sell":
                each = max(1, int(ITEMS.get(one[0], {}).get("value", 1) * 0.4))
            elif base_verb == "ge sell":
                each = _resale(one[0])
            else:
                each = ITEMS[one[0]]["value"]
            total = each * n
            if base_verb in ("buy", "ge buy"):
                hint = f"Costs {total:,}. You have {p.coins:,} coins"
                short = total > p.coins
            else:
                hint = f"Sells {n:,} for {total:,}"
                short = n > held
                if short:
                    hint = f"You only have {held:,}"
            if short:
                spans[:] = [(a, b, "warn" if k == "num" else k)
                            for a, b, k in spans]
        if not exact and hint:
            hint = f"{one[0]}: {hint}"
    elif not hits and obj in ITEMS and base_verb in (
            "ge sell", "sell", "drop", "deposit", "equip", "eat", "drink"):
        hint = f"You don't have any {obj}" if not p.count(obj) \
            else f"You can't {base_verb} that"
    elif not pool:
        hint = "Nothing here for that"
    elif not hits:
        hint = "No match"
    elif obj:
        hint = f"{len(hits)} matches"
    else:
        hint = _VERB_HELP.get(base_verb.split()[0], "")
    if missing:
        hint = f"No {place[1]} here" + (f". {hint}" if hint else "")

    if exact:                           # the name is complete: offer amounts
        if qty or not number:
            return finish([], "", hint)
        opts = (["all"] if everything else []) + ["5", "10"]
        if base_verb in ("ge buy", "buy"):
            opts = ["5", "10", "100"]
        return finish([(o, "", True) for o in opts],
                      low[:oend].rstrip() + " ", hint, ghost=False)
    before = low[:ostart] if obj else low.rstrip() + " "
    if qspan and qspan[0] > ostart:     # keep an amount typed after the name
        return finish(hits, before, hint, " " + qty, ghost=False)
    return finish(hits, before, hint,
                  ghost=bool(obj) and base_verb != "inventory")


def _after_step(p, line):
    """(a stand-in player placed where a movement command would lead, True),
    or (p, False) for any other command. Only for reading, never for saving."""
    words = line.lower().split()
    if not words:
        return p, True
    exits = ROOMS[p.location]["exits"]
    verb, arg = words[0], " ".join(words[1:])
    if " ".join(words) in exits:
        verb, arg = " ".join(words), ""
    base = _canonical_verb(verb)
    to = None
    if verb in DIRECTIONS or verb in exits:
        to = exits.get(DIRECTIONS.get(verb, verb))
    elif base == "travel":
        to = TRAVEL_HUBS.get(arg)
    elif base in ("go", "goto"):
        to = exits.get(DIRECTIONS.get(arg, arg)) if base == "go" else None
        svc = _GOTO_SERVICES.get(arg)
        if not to and svc:
            path = _bfs_path(p, lambda room: ROOMS[room].get(svc))
            if path is not None:
                to = path[-1] if path else p.location
                to = to if to in ROOMS else None
        elif not to:
            to = next((k for k in ROOMS if ROOMS[k]["name"].lower() == arg
                       or k.replace("_", " ") == arg), TRAVEL_HUBS.get(arg))
    else:
        return p, base in _READ_ONLY
    if to not in ROOMS:
        return p, True
    ghost = copy.copy(p)
    ghost.location = to
    return ghost, True


def _suggest_chain(p, text):
    """Like _suggest, for 'one command; then another'. Each command is read
    where the ones before it would leave you."""
    parts = text.split(";")
    if len(parts) == 1:
        return _suggest(p, text)
    spans, sure, done = [], True, ""
    for i, part in enumerate(parts):
        r = _suggest(p, part)
        here = r["spans"] or ([[part, ""]] if part else [])
        if not sure:        # an earlier step changes things we cannot foresee
            verb_at = next((j for j, (t, _k) in enumerate(here) if t.strip()), 0)
            here = [[t, "part" if k in ("bad", "warn") and j > verb_at else k]
                    for j, (t, k) in enumerate(here)]
        spans += here
        if i < len(parts) - 1:
            spans.append([";", "sep"])
            done += part + ";"
            p, moved = _after_step(p, part)
            sure = sure and moved
    if not parts[-1].strip():
        r = {"suggest": [], "hint": "Add another command", "ghost": ""}
    return {"spans": spans, "hint": r["hint"], "ghost": r["ghost"],
            "suggest": [[done + (" " if not s[0].startswith(" ") else "") + s[0],
                         s[1], s[2]] for s in r["suggest"]]}


def web_macros(player, new=None):
    """The player's own buttons as JSON; pass JSON to replace them."""
    if new is not None:
        player.macros = clean_macros(json.loads(new))
    return json.dumps(getattr(player, "macros", []))


def web_suggest(player, text):
    """JSON for the command box: {spans, suggest, hint, ghost}. spans always
    join back to the exact text; suggest rows are [full command, label, usable]."""
    try:
        return json.dumps(_suggest_chain(player, text))
    except Exception:                   # typing must never break the game
        return json.dumps({"spans": [[text, ""]], "suggest": [], "hint": "",
                           "ghost": ""})


# --- did that command work? ----------------------------------------------------
# The box keeps your text when a command fails. Most handlers do not report
# failure, so: a command that should do something and changed nothing failed.
_READ_ONLY = {"look", "stats", "inventory", "equipment", "quests",
              "achievements", "examine", "use", "log", "bestiary", "map", "automap", "rest",
              "task", "save", "load", "tutorial", "feedback", "help", "stop",
              "goal", "me", "farm", "gardeners", "kingdom", "membership", "talk", "search",
              "check", "bank", "shop"}
_SETTINGS = {"style", "autocast", "train", "gear", "autoeat"}
_REFUSAL = re.compile(r"\s*(There's no |No such |No one by that name"
                      r"|Nothing you carry matches|Examine what)")


def _progress(p):
    """What a successful command changes, without what time changes."""
    d = serialize(p)
    for k in ("actions", "hp", "run_energy", "spec_energy", "achievements",
              "tips_seen", "seen", "owned"):
        d.pop(k, None)
    foe = getattr(p, "combat", None)
    return json.dumps([d, foe is not None, getattr(p, "auto", None) is not None,
                       getattr(p, "poison", 0)], sort_keys=True, default=str)


def _command_failed(p, line, before, hp, fighting, attempted, text):
    parts = line.split()
    if not parts:
        return False
    verb = parts[0].lower()
    if fighting:
        if verb in ("eat", "pray", "drink"):
            return _progress(p) == before and len(parts) > 1
        return verb not in _COMBAT_VERBS and verb not in HANDLERS \
            and not verb.isdigit() and verb not in ("a", "hit", "run", "escape")
    if verb in ROOMS[p.location]["exits"] and _progress(p) != before:
        return False
    base = _canonical_verb(verb)
    if verb == "task" and len(parts) > 1:
        return _progress(p) == before and "already among" not in text
    if verb in ("ava", "translate") and len(parts) == 1:
        return bool(_REFUSAL.match(strip_ansi(text).strip())) \
            or "nothing to translate" in text
    if verb in _HOME_LISTS and (len(parts) == 1 or verb.startswith("upgrade")):
        return bool(_REFUSAL.match(strip_ansi(text).strip())) or "No such" in text
    if base == "farm" and len(parts) > 1:
        return not attempted and _progress(p) == before
    if verb == "hire" and len(parts) == 1:
        return "asks" not in text and "coins, once" not in text
    if verb == "ge" and len(parts) == 1:
        return not _room_view(p).get("ge")
    if verb == "dummy":
        return "Hit chance" not in text
    if verb == "build" and len(parts) == 1:
        return p.location != "your_house"
    if verb in ("contract", "contracts"):
        return len(parts) > 1 and parts[1] != "shop" \
            and _progress(p) == before and "already" not in text
    if verb == "auto":
        return len(parts) > 1 and not re.search(r" is (ON|OFF)", strip_ansi(text))
    if verb in ("slayerbuy", "rewards") and len(parts) == 1:
        return p.location != "edgeville"
    if verb in HANDLERS and base in _READ_ONLY:
        lines = [x for x in strip_ansi(text).split("\n")
                 if x.strip() and "===" not in x][:3]
        return any(_REFUSAL.match(x) for x in lines)
    if attempted or p.hp < hp or _progress(p) != before \
            or "You equip the " in strip_ansi(text):    # already worn
        return False
    if base in _SETTINGS and len(parts) > 1:    # already set that way
        return " ".join(parts[1:]).lower() not in \
            {n for n, _note, ok in _command_pool(p, base) if ok}
    return True

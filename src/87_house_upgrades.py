# ===========================================================================
#  HOUSE UPGRADES: rooms that need other skills to build
# ===========================================================================
# Each is built once with 'build <name>' and joins p.house. Whatever else they
# remember lives in p.home (saved), see _home().

# name: (construction level, {other skill: level}, {material: n}, xp, perk)
# "any" in the skills means: that many OTHER skills at the level given.
HOUSE_UPGRADES = {
    "fire pit": (15, {"firemaking": 15}, {"plank": 10, "steel bar": 4, "coins": 2000},
                 290, "+25% XP for logs you light at home"),
    "bird table": (20, {"hunter": 20}, {"plank": 12, "feather": 20, "coins": 2000},
                   350, "a bird's nest every 60 actions, up to 5 waiting ('nests')"),
    "garden": (28, {"farming": 30}, {"oak plank": 10, "guam seed": 3, "coins": 5000},
               600, "a herb patch and a vegetable patch at home"),
    "fish pond": (35, {"fishing": 40}, {"oak plank": 15, "raw lobster": 10, "coins": 10000},
                  900, "every kind of fishing at home"),
    "brewing bench": (42, {"herblore": 45}, {"oak plank": 15, "vial of water": 10, "coins": 15000},
                      900, "10% chance of an extra potion when you brew at home"),
    "fletching bench": (48, {"fletching": 50, "ranged": 45},
                        {"oak plank": 20, "steel bar": 10, "feather": 50, "coins": 20000}, 1200,
                        "makes arrows and bolts, and 10% of bows cost no materials"),
    "practice beams": (52, {"agility": 50}, {"teak plank": 15, "coins": 30000},
                       1350, "travel costs 25% less energy, everywhere"),
    "vault": (55, {"thieving": 55}, {"teak plank": 20, "gold bar": 5, "coins": 250000},
              1800, "a bank and the Grand Exchange at home"),
    "forge": (58, {"smithing": 60, "mining": 60},
              {"teak plank": 20, "mithril bar": 15, "coal": 50, "coins": 75000}, 1800,
              "a furnace; 10% chance to gain or save a bar at home"),
    "training dummies": (62, {"attack": 60, "strength": 60, "defence": 60},
                         {"teak plank": 20, "leather": 10, "coins": 60000}, 1800,
                         "'dummy <monster>' shows your hit chance and max hit"),
    "jewellery box": (66, {"crafting": 65, "magic": 55},
                      {"mahogany plank": 15, "diamond": 5, "law rune": 100, "coins": 200000},
                      2100, "travel from home to any city is free"),
    "pantry": (70, {"cooking": 70}, {"mahogany plank": 20, "shark": 20, "coins": 100000},
               2800, "'feast' eats one good meal and puts you 10 over full health"),
    "servant": (72, {"woodcutting": 70}, {"mahogany plank": 20, "coins": 150000},
                2800, "'servant' has all your logs sawn, for the sawmill fee plus 10%"),
    "restoration pool": (76, {"herblore": 75, "prayer": 70},
                         {"mahogany plank": 25, "prayer potion": 10, "dragon bones": 10,
                          "coins": 300000}, 3500,
                         "'bathe' restores everything; prayer drains 25% slower for 10 kills"),
    "trophy hall": (80, {"slayer": 78}, {"mahogany plank": 30, "gold bar": 10, "coins": 400000},
                    4200, "'mount' a boss you have beaten 25 times: +3% damage to it"),
    "dungeon": (83, {"hitpoints": 80, "slayer": 80},
                {"mahogany plank": 40, "adamant bar": 20, "coins": 750000}, 5600,
                "keeps three monsters you choose at home ('dungeon')"),
    "rune altar": (86, {"runecrafting": 80},
                   {"mahogany plank": 30, "rune essence": 1000, "coins": 500000}, 4200,
                   "'craftrune <rune>' makes any rune you know, at home"),
    "boss portals": (89, {"magic": 85, "runecrafting": 75},
                     {"mahogany plank": 40, "law rune": 500, "coins": 1500000}, 5600,
                     "'portal <boss>' opens the way to bosses you have beaten 10 times"),
    "ring workbench": (92, {"crafting": 88, "smithing": 85},
                       {"mahogany plank": 40, "diamond": 10, "coins": 2000000}, 5600,
                       "'fuse' two rings into one that does both jobs"),
    "hall of mastery": (95, {"any": 5},
                        {"mahogany plank": 60, "gold bar": 20, "coins": 5000000}, 8400,
                        "+5% XP in every skill, for good"),
}
MASTERY_LEVEL = 90
NEST_ACTIONS, NEST_CAP = 60, 5
MOUNT_KILLS, MOUNT_COST = 25, 50_000
PORTAL_KILLS = 10
DUNGEON_KILLS = 25
DUNGEON_COST = {"easy": 2_000, "medium": 10_000, "hard": 50_000, "elite": 150_000}
FUSE_COST = 100_000

add_item("fused ring", 1, members=True, no_ge=True, equip={"slot": "ring"})
EFFECT_NOTES["fused ring"] = "two rings in one. 'unfuse' at home parts them"


def _has_upgrade(p, name):
    return name in (getattr(p, "house", None) or ())


def _home(p):
    if not getattr(p, "home", None):
        p.home = {"nests_at": 0, "monsters": [], "mounted": [], "fused": []}
    return p.home


def _room_view(p):
    """The room as THIS player finds it: their own house has what they built."""
    r = ROOMS[p.location]
    if p.location != "your_house" or not getattr(p, "house", None):
        return r
    r = dict(r)
    if _has_upgrade(p, "garden"):
        r["patches"] = ["allotment", "herb"]
    if _has_upgrade(p, "fish pond"):
        r["fish_tools"] = ["net", "rod", "fly", "cage", "harpoon", "reef", "vessel",
                           "deep", "dark"]
    if _has_upgrade(p, "vault"):
        r["bank"] = r["ge"] = True
    if _has_upgrade(p, "forge"):
        r["furnace"] = True
    for built, flag in (("workbench", "anvil"), ("kitchen range", "range"),
                        ("chapel altar", "prayer_altar")):
        if built in p.house:
            r[flag] = True
    return r


def _upgrade_short(p, name):
    """What is still missing for an upgrade, as (levels, materials)."""
    lvl, skills, mats, _xp, _perk = HOUSE_UPGRADES[name]
    need = [f"construction {lvl}"] if p.base_lvl("construction") < lvl else []
    for s, n in skills.items():
        if s == "any":
            have = sum(p.base_lvl(k) >= MASTERY_LEVEL for k in SKILLS if k != "construction")
            if have < n:
                need.append(f"{n} other skills at {MASTERY_LEVEL} ({have}/{n})")
        elif p.base_lvl(s) < n:
            need.append(f"{s} {n}")
    return need, [f"{q - p.count(i):,} more {i}" for i, q in mats.items() if not p.has(i, q)]


def cmd_upgrades(p, arg):
    want = arg.strip().lower()
    name = next((n for n in HOUSE_UPGRADES if want and want in n), None)
    if want and not name:
        say("No such upgrade. 'upgrades' lists them.", "grey")
        return
    if name:
        lvl, skills, mats, xp, perk = HOUSE_UPGRADES[name]
        banner(name.title(), color="brown", line_color="brown")
        say(f"  {perk[0].upper() + perk[1:]}.", "bcyan")
        if _has_upgrade(p, name):
            say("  Built.", "bgreen")
            return
        print("  Materials: " + ", ".join(f"{q:,} {i}" for i, q in mats.items()))
        need, short = _upgrade_short(p, name)
        say("  Still needs: " + ", ".join(need + short) + "." if need + short
            else f"  Ready: 'build {name}' at home.", "byellow" if need + short else "bgreen")
        return
    banner("House upgrades", color="brown", line_color="brown")
    for n, (lvl, skills, _m, _x, perk) in HOUSE_UPGRADES.items():
        need, short = _upgrade_short(p, n)
        others = ", ".join(f"{s} {v}" if s != "any" else f"{v} other skills at {MASTERY_LEVEL}"
                           for s, v in skills.items())
        print("  " + (paint("✓ ", "bgreen") if _has_upgrade(p, n) else "  ")
              + paint(n, "grey" if _has_upgrade(p, n) else "bgreen" if not need else "bwhite")
              + paint(f"  {lvl}, {others}", "grey"))
        print("      " + paint(perk, "bcyan"))
    say("  Green names are ones your levels allow. 'upgrades <name>' shows the "
        "cost, 'build <name>' builds it.", "grey")


_build_furniture = cmd_build


def cmd_build(p, arg):                              # noqa: F811 (wraps prior)
    want = arg.strip().lower()
    name = want if want in HOUSE_UPGRADES else None
    if want and not name and not any(want in f for f in FURNITURE):
        name = next((n for n in HOUSE_UPGRADES if want in n), None)
    if not name:
        r = _build_furniture(p, arg)
        if not want and not _QUIET and p.location == "your_house":
            say("  'upgrades' lists twenty bigger projects.", "grey")
        return r
    if not getattr(p, "members", False) or p.location != "your_house":
        return _build_furniture(p, "crude chair")     # says why not
    if _has_upgrade(p, name):
        say(f"You already have the {name}.", "grey")
        return
    need, short = _upgrade_short(p, name)
    if need or short:
        say(f"For the {name} you still need: " + ", ".join(need + short) + ".", "byellow")
        return
    if not p.find_tool("hammer"):
        say("You need a hammer.", "byellow")
        return
    _lvl, _skills, mats, xp, perk = HOUSE_UPGRADES[name]
    for i, q in mats.items():
        p.take(i, q)
    p.house.append(name)
    if name == "bird table":
        _home(p)["nests_at"] = getattr(p, "actions", 0)
    if not _QUIET:
        banner(f"Built: {name}", color="gold", line_color="brown")
    say(f"Now you have: {perk}.", "bgreen")
    p.gain_xp("construction", _plank_xp(p, xp))
    return True


def _need_home(p, upgrade):
    """True (and says why) when an upgrade's command cannot be used here."""
    if not _has_upgrade(p, upgrade):
        say(f"You need the {upgrade} for that ('upgrades {upgrade}').", "byellow")
    elif p.location != "your_house":
        say(f"The {upgrade} is at your house.", "byellow")
    else:
        return False
    return True


# --- bird table, pantry, pool, servant ----------------------------------------
def _nests_ready(p):
    if not _has_upgrade(p, "bird table"):
        return 0
    return min(NEST_CAP, (getattr(p, "actions", 0) - _home(p)["nests_at"]) // NEST_ACTIONS)


def cmd_nests(p, _a):
    if _need_home(p, "bird table"):
        return
    n = _nests_ready(p)
    if not n:
        left = NEST_ACTIONS - (getattr(p, "actions", 0) - _home(p)["nests_at"])
        say(f"No nests yet. The next is about {left} actions away.", "grey")
        return
    _home(p)["nests_at"] = getattr(p, "actions", 0)
    for _ in range(n):
        _birds_nest(p)


def _meals(p):
    return [f for f in _foods(p) if ITEMS[f]["heal"] >= 12 and not ITEMS[f].get("potion")]


def cmd_feast(p, _a):
    if _need_home(p, "pantry"):
        return
    if p.hp >= p.max_hp + 10:
        say("You couldn't eat another bite.", "grey")
        return
    meals = _meals(p)
    if not meals:
        say("You need a proper meal: lobster or better.", "byellow")
        return
    p.take(meals[-1])                       # the plainest meal that will do
    p.hp = p.max_hp + 10
    say(f"You feast on the {meals[-1]}. Health {p.hp}/{p.max_hp}: the extra 10 "
        "lasts until you lose it.", "bgreen")


def cmd_bathe(p, _a):
    if _need_home(p, "restoration pool"):
        return
    p.hp = max(p.hp, p.max_hp)
    p.prayer_points = p.prayer_max()
    p.run_energy = p.spec_energy = 100
    p.stat_drain, p.poison = {}, 0
    p.blessed = 10
    say("The water takes it all: health, prayer, energy, special attack. For "
        "your next 10 kills, prayer drains 25% slower.", "bgreen")


def cmd_servant(p, arg):
    if _need_home(p, "servant"):
        return
    want = arg.strip().lower()
    logs = [l for l in _SAW if p.has(l) and (want in ("", "all") or want in l)]
    if not logs:
        say("Your servant saws: " + ", ".join(_SAW) + ". You have none of those.", "byellow")
        return
    done = False
    for l in logs:
        plank, fee = _SAW[l]
        fee = -(-fee * 11 // 10)
        n = min(p.count(l), p.count("coins") // fee)
        if not n:
            say(f"The servant wants {fee} coins for each of the {l}.", "byellow")
            continue
        p.take(l, n)
        p.take("coins", n * fee)
        p.add(plank, n)
        done = True
        say(f"Your servant returns with {n:,} {plank}s. (-{n * fee:,} coins)", "bgreen")
    return True if done else None


# --- fletching bench ------------------------------------------------------------
# ammo: (level, bar, how many it makes, xp for the lot). Arrows also take one
# log for the shafts; each piece takes a feather. XP is Old School's, with the
# shafts and headless arrows included.
FLETCH_AMMO = {
    "bronze arrow": (1, "bronze bar", 15, 40), "iron arrow": (15, "iron bar", 15, 57.5),
    "steel arrow": (30, "steel bar", 15, 95), "mithril arrow": (45, "mithril bar", 15, 132.5),
    "adamant arrow": (60, "adamant bar", 15, 170), "rune arrow": (75, "rune bar", 15, 207.5),
    "adamant bolts": (61, "adamant bar", 10, 70), "runite bolts": (69, "rune bar", 10, 100),
}


def _ammo_mats(ammo):
    _lvl, bar, n, _xp = FLETCH_AMMO[ammo]
    return {bar: 1, "feather": n, **({"logs": 1} if "arrow" in ammo else {})}


_fletch_bows = cmd_fletch


def cmd_fletch(p, arg):                             # noqa: F811 (wraps prior)
    name = arg.strip().lower()
    name = name[:-1] if name.endswith("arrows") else name
    if name in FLETCH_AMMO:
        if _need_home(p, "fletching bench"):
            return
        lvl, _bar, n, xp = FLETCH_AMMO[name]
        if p.lvl("fletching") < lvl:
            say(f"You need Fletching level {lvl} to make {name}.", "byellow")
            return
        mats = _ammo_mats(name)
        short = [f"{q - p.count(i)} more {i}" for i, q in mats.items() if not p.has(i, q)]
        if short:
            say(f"For {n} {name} you still need: " + ", ".join(short) + ".", "byellow")
            return
        for i, q in mats.items():
            p.take(i, q)
        p.add(name, n)
        say(f"You make {n} {name}.", "bcyan")
        p.gain_xp("fletching", xp)
        return True
    before = dict(p.inventory)
    made = _fletch_bows(p, arg)
    if made and _house_perk(p, "fletching bench") and random.random() < 0.10:
        for i, q in before.items():
            if p.count(i) < q:
                p.add(i, q - p.count(i))
        say("The bench wastes nothing: your materials are intact.", "bgreen")
    if not name and _house_perk(p, "fletching bench"):
        say("At the bench: " + ", ".join(FLETCH_AMMO) + ".", "bcyan")
    return made


# --- training dummies -----------------------------------------------------------
def _hit_odds(p, m):
    """(hit chance, max hit) for the player as they stand, using nothing up."""
    q = copy.copy(p)
    q.inventory, q.equipment, q.skills = dict(p.inventory), dict(p.equipment), dict(p.skills)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        atk = _player_attack(q, m)
    if not atk:
        return None, " ".join(strip_ansi(out.getvalue()).split())
    kind, atype, att, top = atk
    att, top = _attack_mods(q, m, kind, att, top)
    foe = (m["defence"] + 9) * (m.get("dbonus", {}).get(atype, 0) + 64)
    return _accuracy(att, foe), top


def cmd_dummy(p, arg):
    if _need_home(p, "training dummies"):
        return
    want = arg.strip().lower()
    name = want if want in MONSTERS else next((m for m in MONSTERS if want and want in m), None)
    if not name:
        say("'dummy <monster>', for example 'dummy hellhound'.", "grey")
        return
    m = _new_monster(name)
    chance, top = _hit_odds(p, m)
    if chance is None:
        say(top, "byellow")
        return
    each = chance * top / 2
    say(f"Against the {name}, as you are now ({p.style}):", "brown")
    print(f"  Hit chance {chance:.0%}, max hit {top}, about {each:.1f} damage a turn.")
    if each > 0:
        print(f"  It has {m['hp']} health, so about {max(1, round(m['hp'] / each)):,} turns. "
              f"Its max hit is {m['max_hit']}.")


# --- trophy hall, dungeon, boss portals --------------------------------------------
def _pick_boss(want, pool):
    return want if want in pool else next((b for b in pool if want and want in b), None)


def cmd_mount(p, arg):
    if _need_home(p, "trophy hall"):
        return
    mounted = _home(p)["mounted"]
    ready = [b for b in MONSTERS if MONSTERS[b].get("boss")
             and _boss_kills(p, b) >= MOUNT_KILLS and b not in mounted]
    want = arg.strip().lower()
    boss = _pick_boss(want, ready)
    if not boss:
        if want:
            say(f"You need {MOUNT_KILLS} kills of a boss to mount it"
                + (", and that one is up already." if _pick_boss(want, mounted) else "."),
                "byellow")
        say("  Mounted: " + (", ".join(mounted) or "none") + ".", "brown")
        say(f"  Ready to mount, {MOUNT_COST:,} coins each: " + (", ".join(ready) or "none") + ".",
            "grey")
        return
    if not p.has("coins", MOUNT_COST):
        say(f"Mounting a trophy costs {MOUNT_COST:,} coins.", "byellow")
        return
    p.take("coins", MOUNT_COST)
    mounted.append(boss)
    say(f"The {boss} goes up on the wall. +3% damage to it from now on.", "gold", "bold")


def _trophy(p, m):
    return m.get("boss") and _has_upgrade(p, "trophy hall") \
        and m["name"] in _home(p)["mounted"]


def _keepable(p):
    wild = {m for r in ROOMS.values() for m in r.get("monsters", [])}
    log = getattr(p, "kill_log", None) or {}
    return [m for m in sorted(wild) if not MONSTERS[m].get("boss")
            and log.get(m, 0) >= DUNGEON_KILLS and m not in _home(p)["monsters"]]


def cmd_dungeon(p, arg):
    if _need_home(p, "dungeon"):
        return
    kept, want = _home(p)["monsters"], arg.strip().lower()
    if want.startswith(("remove", "free")):
        gone = _pick_boss(want.partition(" ")[2], kept)
        if not gone:
            say("Free which one? You keep: " + (", ".join(kept) or "none") + ".", "grey")
            return
        kept.remove(gone)
        say(f"You let the {gone} go.", "grey")
        return
    can = _keepable(p)
    mon = _pick_boss(want, can)
    if not mon:
        if want:
            say(f"You can keep monsters you have killed {DUNGEON_KILLS} times, but no "
                "bosses.", "byellow")
        say(f"  In your dungeon ({len(kept)}/3): " + (", ".join(kept) or "none") + ".", "brown")
        say("  You could add: " + (", ".join(can) or "nothing yet") + ".", "grey")
        say("  'dungeon <monster>' adds one, 'dungeon remove <monster>' frees one.", "grey")
        return
    cost = DUNGEON_COST.get(MONSTERS[mon].get("rank"), 50_000)
    if len(kept) >= 3:
        say("Your dungeon is full. 'dungeon remove <monster>' makes room.", "byellow")
        return
    if not p.has("coins", cost):
        say(f"Catching a {mon} costs {cost:,} coins.", "byellow")
        return
    p.take("coins", cost)
    kept.append(mon)
    say(f"A {mon} now paces your dungeon. (-{cost:,} coins)", "bgreen")


def _portal_rooms(p):
    """{name: (lair, a room next to it, the exit)} for bosses beaten enough."""
    out = {}
    for room, r in ROOMS.items():
        names = [m for m in r.get("monsters", []) if MONSTERS[m].get("boss")]
        if r.get("barrows"):
            names = ["barrows"] if any(_boss_kills(p, b) >= PORTAL_KILLS for b in BROTHERS) else []
        else:
            names = [m for m in names if _boss_kills(p, m) >= PORTAL_KILLS]
        if not names:
            continue
        door = next(((a, d) for a, x in ROOMS.items() for d, to in x["exits"].items()
                     if to == room), None)
        # a lair you dig or squeeze into has no door: (None, None)
        out.update({n: (room, *(door or (None, None))) for n in names})
    return out


def cmd_portal(p, arg):
    if _need_home(p, "boss portals"):
        return
    ways, want = _portal_rooms(p), arg.strip().lower()
    boss = _pick_boss(want, ways)
    if not boss:
        if want:
            say(f"The portal only finds bosses you have beaten {PORTAL_KILLS} times.", "byellow")
        say("  Open to: " + (", ".join(ways) or "none yet") + ".", "bmagenta")
        return
    lair, beside, way = ways[boss]
    if not beside:
        if not _door_open(p, lair):
            say("The portal shows the lair, but it is closed to you.", "byellow")
            return
        p.location = lair
        cmd_look(p, "")
        return
    p.location = beside               # through the real door: its lock, key,
    cmd_go(p, way)                    # kill count and fee all still apply
    if p.location != lair:
        p.location = "your_house"


# --- ring workbench --------------------------------------------------------------
def _ring(p, name):
    """Is this ring being worn, alone or as half of a fused ring?"""
    worn = p.equipment.get("ring")
    return worn == name or (worn == "fused ring" and name in _home(p)["fused"])


def _spend_ring(p, name):
    """A one-use ring breaks. The other half of a fused ring stays on."""
    worn, p.equipment["ring"] = p.equipment.get("ring"), None
    if worn == "fused ring":
        rest = [r for r in _home(p)["fused"] if r != name]
        _home(p)["fused"] = []
        p.equipment["ring"] = rest[0] if rest else None


def cmd_fuse(p, arg):
    if _need_home(p, "ring workbench"):
        return
    rings = [i for i in p.inventory if i != "fused ring"
             and (ITEMS.get(i, {}).get("equip") or {}).get("slot") == "ring"]
    parts = [x.strip() for x in re.split(r"\s+(?:with|and|to)\s+|\s*[,+]\s*", arg.lower()) if x.strip()]
    picks = [_pick_boss(x, rings) for x in parts]
    if len(picks) != 2 or None in picks or picks[0] == picks[1]:
        say("'fuse <ring> with <ring>': two different rings from your pack, for "
            f"{FUSE_COST:,} coins. You carry: " + (", ".join(rings) or "none") + ".", "grey")
        return
    if _home(p)["fused"]:
        say("You already have a fused ring. 'unfuse' it first.", "byellow")
        return
    if not p.has("coins", FUSE_COST):
        say(f"Fusing costs {FUSE_COST:,} coins.", "byellow")
        return
    p.take("coins", FUSE_COST)
    for i in picks:
        p.take(i)
    _home(p)["fused"] = picks
    p.add("fused ring")
    say(f"The {picks[0]} and the {picks[1]} close into one. 'equip fused ring'.", "gold", "bold")


def cmd_unfuse(p, _a):
    if _need_home(p, "ring workbench"):
        return
    rings = _home(p)["fused"]
    if not rings:
        say("You have no fused ring.", "grey")
        return
    if p.equipment.get("ring") == "fused ring":
        p.equipment["ring"] = None
    p.inventory.pop("fused ring", None)
    p.bank.pop("fused ring", None)
    for i in rings:
        p.add(i)
    _home(p)["fused"] = []
    say("The ring parts into " + " and ".join(rings) + ".", "bgreen")


HANDLERS.update({"upgrades": cmd_upgrades, "upgrade": cmd_upgrades, "build": cmd_build,
                 "nests": cmd_nests, "feast": cmd_feast, "bathe": cmd_bathe,
                 "servant": cmd_servant, "fletch": cmd_fletch, "string": cmd_fletch,
                 "dummy": cmd_dummy, "mount": cmd_mount, "dungeon": cmd_dungeon,
                 "portal": cmd_portal, "fuse": cmd_fuse, "unfuse": cmd_unfuse})
# commands that only list things when typed alone
_HOME_LISTS = ("upgrades", "upgrade", "mount", "dungeon", "portal")


def _home_actions(p):
    """Page buttons for whatever the player has built, one group per room so
    that they wrap on a narrow screen."""
    acts = [("projects", "Upgrades", "upgrades")]
    if _nests_ready(p):
        acts.append(("bird table", f"Nests ({_nests_ready(p)})", "nests"))
    if _has_upgrade(p, "restoration pool"):
        acts.append(("pool", "Bathe", "bathe"))
    if _has_upgrade(p, "pantry") and _meals(p) and p.hp < p.max_hp + 10:
        acts.append(("pantry", "Feast", "feast"))
    if _has_upgrade(p, "servant") and any(p.has(l) for l in _SAW):
        acts.append(("servant", "Saw logs", "servant"))
    if _has_upgrade(p, "rune altar") and p.has("rune essence"):
        acts.append(("rune altar", "Craft", "craftrune all"))
    if _has_upgrade(p, "cape rack"):
        acts.append(("cape rack", "Hang capes" if any(p.has(f"{s} cape") for s in SKILLS)
                     else "Look", "rack all" if any(p.has(f"{s} cape") for s in SKILLS)
                     else "rack"))
    out = [{"name": n, "kind": "service", "actions": [{"label": l, "cmd": c}]}
           for n, l, c in acts]
    if _has_upgrade(p, "boss portals"):
        out += [{"name": b, "kind": "service", "actions": [{"label": "Portal", "cmd": f"portal {b}"}]}
                for b in _portal_rooms(p)]
    return out

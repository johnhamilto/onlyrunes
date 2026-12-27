"""The December 2026 batch: barrages, fish, harpoons, bonfires, capes, graceful, pets."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.WEB = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-400:])


def player(room="lumbridge_castle", level=99, **items):
    p = a.Player("T")
    p.members, p.location, p.seen = True, room, set(a.ROOMS)
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp, p.prayer_points, p.achievements = p.max_hp, p.prayer_max(), list(a.ACHIEVEMENTS)
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(a.web_command(p, line))
    return " ".join(a.strip_ansi(o["text"]).split()), o


def quiet(f, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*args)


def lucky(f, value=0.0):
    real, a.random.random = a.random.random, lambda: value
    try:
        return f()
    finally:
        a.random.random = real


# --- barrages ---
p = player("soul_altar", 90, rune_essence=1)
run(p, "craftrune")
check("soul rune", p.has("soul rune"))
p = player(water_rune=6, blood_rune=2, death_rune=4)
p.spellbook = "ancient"
run(p, "autocast ice barrage")
p.style = "magic"
m = a._new_monster("cow")
m["defence"] = 1
atk = quiet(a._player_attack, p, m)
check("ice barrage", p.autocast == "ice barrage" and atk[3] == 30 and not p.inventory, (p.autocast, atk))
check("no runes, no cast", quiet(a._player_attack, p, m) is None)

# --- fish by name, by tool, by level ---
p = player("fishing_guild", harpoon=1, small_fishing_net=1)
for want in ("tuna", "swordfish", "shark", "monkfish"):
    lucky(lambda: run(p, "fish " + want))
    check("fish " + want, p.count("raw " + want) == 1, p.inventory)
lucky(lambda: run(p, "fish harpoon"))
check("a tool gives its best fish", p.count("raw shark") == 2, p.inventory)
check("no net, no monkfish", run(player("fishing_guild", harpoon=1), "fish monkfish")[1]["failed"])
check("level", "82" in run(player("mos_le_harmless", 81, fishing_rod=1), "fish")[0])
for room, tool, fish in (("tai_bwo_wannai", "karambwan vessel", "karambwan"),
                         ("mos_le_harmless", "fishing rod", "anglerfish"),
                         ("wilderness_wastes", "lobster pot", "dark crab")):
    p = player(room)
    p.inventory[tool] = 1
    lucky(lambda: run(p, "fish"))
    check(fish, p.has("raw " + fish), p.inventory)
p = player(anglerfish=1)
p.hp = 95
run(p, "eat anglerfish")
check("anglerfish goes over", p.hp == 117, p.hp)

# --- harpoon speed ---
for lvl, items, line, want in ((60, {"dragon_harpoon": 1}, "tuna", 400), (61, {"dragon_harpoon": 1}, "tuna", 333),
                               (99, {"harpoon": 1, "dragon_harpoon": 1, "crystal_harpoon": 1}, "shark", 296),
                               (99, {"crystal_harpoon": 1, "lobster_pot": 1}, "lobster", 400)):
    p = player("fishing_guild", lvl, **items)
    check(f"harpoon {lvl} {line}", run(p, f"fish {line} all")[1]["beat"] == want, run(p, "stop"))
p = player(dragon_harpoon=1, crystal_shard=39)
check("one shard short", run(p, "craft crystal harpoon")[1]["failed"] and p.has("dragon harpoon"))
p.add("crystal shard")
run(p, "craft crystal harpoon")
check("sung", p.inventory == {"crystal harpoon": 1}, p.inventory)

# --- bonfires ---
p = player(tinderbox=1, magic_logs=6, oak_logs=4)
check("four are too few", run(p, "bonfire oak")[1]["failed"] and p.count("oak logs") == 4)
run(p, "bonfire magic")
check("warm", p.max_hp == 104 and p.hp == 104 and p.count("magic logs") == 1, (p.max_hp, p.hp))
p.add("magic logs", 9)
run(p, "bonfire magic")
check("it does not stack", p.max_hp == 104)
p = a.player_from_json(a.player_to_json(p))
check("saved", p.max_hp == 104 and p.bonfire["left"] == 60)
p.bonfire["left"] = 1
quiet(a._victory, p, a._new_monster("cow"))
check("it ends after its kills", p.max_hp == 99 and p.hp <= 99 and p.bonfire is None, p.hp)
check("level", run(player(level=59, tinderbox=1, yew_logs=5), "bonfire yew")[1]["failed"])
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

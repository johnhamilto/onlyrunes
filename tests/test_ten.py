"""The December 2026 batch: barrages, fish, harpoons, bonfires, capes, graceful, pets."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.session.web = True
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
m = a._new_monster(a.Player(), "cow")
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
quiet(a._victory, p, a._new_monster(a.Player(), "cow"))
check("it ends after its kills", p.max_hp == 99 and p.hp <= 99 and p.bonfire is None, p.hp)
check("level", run(player(level=59, tinderbox=1, yew_logs=5), "bonfire yew")[1]["failed"])

# --- capes: worn, on the rack, or neither ---
p = player("your_house", rune_bar=0, runecrafting_cape=1, smithing_cape=1, runite_ore=1, coal=4,
           cooking_cape=1)
check("no rack yet", run(p, "rack all")[1]["failed"] and p.has("smithing cape"))
check("a carried cape does nothing", not a._cape(p, "smithing"))
p.house = ["cape rack", "forge"]
run(p, "rack all")
check("all hang at once", sorted(a._racked(p)) == ["cooking", "runecrafting", "smithing"]
      and not p.has("cooking cape"), p.home)
p = a.player_from_json(a.player_to_json(p))
lucky(lambda: run(p, "smelt rune bar"), 0.5)
check("half the coal", p.count("rune bar") == 1 and not p.has("coal"), p.inventory)
p.location = "air_altar"
p.add("rune essence", 28)
lucky(lambda: run(p, "craftrune"), 0.5)
check("10% more runes, anywhere", p.count("air rune") == 84 + 8, p.inventory)
p.location = "your_house"
run(p, "unrack smithing")
check("and back", p.has("smithing cape") and not a._cape(p, "smithing"))
p.equipment["cape"] = "agility cape"
bare = player()
check("worn works too", a._step_energy(p) == a._step_energy(bare) * .75)
p = player("varrock_square", raw_shark=1, cooking_cape=0)
p.equipment["cape"], p.fire = "cooking cape", {"room": "varrock_square", "left": 9}
lucky(lambda: run(p, "cook raw shark"))
check("never burns", p.has("shark"), p.inventory)
p = player("lumbridge_forest", rune_axe=1)
p.equipment["cape"] = "woodcutting cape"
lucky(lambda: run(p, "chop oak"))
check("an extra log", p.count("oak logs") == 2, p.inventory)
p = player("varrock_square", diamond=0, uncut_diamond=1, chisel=1)
p.equipment["cape"] = "crafting cape"
lucky(lambda: run(p, "cut diamond"))
check("the gem is kept, once", p.count("uncut diamond") == 1 and p.count("diamond") == 1, p.inventory)
p = player("lumbridge_castle")
p.equipment["cape"], p.hp = "defence cape", 5
check("life saved, cape kept", quiet(a._ring_of_life, p) and p.equipment["cape"] == "defence cape")
check("every skill has a perk", set(a.CAPE_PERKS) == set(a.SKILLS))

# --- graceful ---
p = player("draynor_village")
p.lap = ("draynor_village", 6)
lucky(lambda: run(p, "agility"))
check("a mark for a lap", p.count("mark of grace") == 1, p.inventory)
lucky(lambda: run(p, "agility"))
check("not for an obstacle", p.count("mark of grace") == 1)
p.location, p.inventory["mark of grace"] = "burthorpe", 259
for s in a.GRACE:
    run(p, "grace " + s)
check("one mark short of the set", p.count("graceful hood") == 1 and not p.has("graceful cape"), p.inventory)
p.add("graceful cape")
run(p, "equip graceful")
check("the full set", abs(a._graceful(p) - .30) < 1e-9 and not p.has("graceful hood"), p.equipment)

# --- pets ---
p = player("zulrah_shrine")
lucky(lambda: quiet(a.on_kill, p, "zulrah"))
lucky(lambda: quiet(a.on_kill, p, "zulrah"))
check("one pet, in the log", p.count("pet snakeling") == 1 and "pet snakeling" in p.log_first)
run(p, "pet snake")
p = a.player_from_json(a.player_to_json(p))
check("it follows", "Pet snakeling is with you" in run(p, "look")[0])
check("a pet you lack", "not a pet" in run(p, "pet vorki")[0])
check("every pet has a boss", all(a.MONSTERS[b].get("boss") for b in a.PETS), [b for b in a.PETS if not a.MONSTERS[b].get("boss")])

# --- nothing comes from the Grand Exchange alone ---
only = []
for i in a.ITEMS:
    g = a._item_guide(i) or {}
    if not g.get("make") and all(str(x).startswith("Grand Exchange") for x in g.get("get") or [])\
            and i != "coins":
        only.append(i)
check("every item has a first source", not only, only)
p = player(ruby_amulet=1, ruby_ring=1, cosmic_rune=2, fire_rune=10)
run(p, "enchant ruby amulet")
check("an amulet, not the ring", p.has("amulet of strength") and p.has("ruby ring"), p.inventory)
p = player("varrock_square", coins=1500)
run(p, "buy staff of air")
check("the new shops sell", p.has("staff of air") and not p.coins, p.inventory)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

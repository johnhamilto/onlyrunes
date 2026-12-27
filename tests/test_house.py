"""Tests: the twenty house upgrades."""
import sys, os, io, json, random, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import adventure as a

a.session.web = True
fails = []


def check(name, ok, info=""):
    print(("  ok  " if ok else "  FAIL ") + name + ("" if ok else f"   {info}"))
    if not ok:
        fails.append(name)


def cmd(p, line):
    r = json.loads(a.web_command(p, line))
    return " ".join(a.strip_ansi(r["text"]).split()), r.get("failed")


def player(lvl=99, built=(), room="your_house", **inv):
    p = a.Player("T")
    p.members, p.location = True, room
    for s in a.SKILLS:
        p.skills[s] = a._XP_TABLE[lvl]
    p.hp = p.max_hp
    p.house = list(built)
    p.inventory.update({k.replace("_", " "): v for k, v in inv.items()})
    return p


ALL = list(a.HOUSE_UPGRADES)
stock = {}
for d in a.HOUSE_UPGRADES.values():
    for i, q in d[2].items():
        stock[i] = stock.get(i, 0) + q

# --- building ---
p = player(hammer=1)
p.inventory.update(stock)
bad = [n for n in ALL if cmd(p, f"build {n}")[1]]
check("all twenty can be built, for exactly what they cost", not bad and p.house == ALL
      and not any(p.has(i) for i in stock), str(bad))
t, failed = cmd(p, "build vault")
check("never charged twice", failed and p.house.count("vault") == 1, t)
for n, d in a.HOUSE_UPGRADES.items():
    for s in ["construction"] + [k for k in d[1] if k != "any"]:
        q = player(hammer=1)
        q.inventory.update(stock)
        q.skills[s] = a._XP_TABLE[(d[0] if s == "construction" else d[1][s]) - 1]
        if not cmd(q, f"build {n}")[1] or q.house:
            check(f"{n} needs its {s} level", False)
q = player(hammer=1)
q.inventory.update(stock)
for s in a.SKILLS[5:]:
    q.skills[s] = a._XP_TABLE[50]
q.skills["construction"] = a._XP_TABLE[99]
check("mastery does not count construction", len([s for s in a.SKILLS[:5]]) == 5 and
      not cmd(q, "build hall of mastery")[1])
q = player(hammer=1, room="lumbridge_castle")
q.inventory.update(stock)
check("only at home", cmd(q, "build vault")[1] and not q.house)
p = a.player_from_json(a.player_to_json(p))
check("saved", p.house == ALL)
old = json.loads(a.player_to_json(player()))
del old["home"], old["blessed"]
check("older saves load", not cmd(a.player_from_json(json.dumps(old)), "upgrades")[1])
t, failed = cmd(player(1), "bathe")
check("no pool, no bath", failed and "restoration pool" in t)

# --- services at home, and nowhere else ---
p = player(built=ALL, coins=10**6, iron_ore=50, coal=90, guam_seed=1, harpoon=1, rune_essence=10)
p.owned.add("feather")
for line in ("bank", "ge buy feather 5", "smelt iron bar", "plant guam seed", "fish", "craftrune nature"):
    check(f"home: {line}", not cmd(p, line)[1], cmd(p, line)[0][:90])
check("rune altar makes the named rune", p.has("nature rune"))
check("rune altar respects level", cmd(player(60, ["rune altar"], rune_essence=5), "craftrune death")[1])
check("someone else's empty house has none of it", all(
    cmd(player(coins=99), line)[1] for line in ("bank", "smelt iron bar", "fish")))
check("and the world's rooms are unchanged", not a.ROOMS["your_house"].get("bank"))

# --- travel ---
walk, run = player(20), player(20, ["practice beams"])
check("beams: 25% less", abs(a._step_energy(run) - a._step_energy(walk) * .75) < 1e-9)
p = player(built=["jewellery box"], room="your_house", law_rune=9, air_rune=99, fire_rune=99)
p.run_energy = 0
cmd(p, "travel varrock")
check("jewellery box is free, runes included", p.location == "varrock_square"
      and p.count("law rune") == 9)
p.run_energy = 0
check("but only from home", not a._free_travel(p))

# --- the small rooms ---
p = player(built=["bird table"])
p.actions = 5
p.home = {"nests_at": 0, "monsters": [], "mounted": [], "fused": []}
check("no nest yet", a._nests_ready(p) == 0)
p.actions = 10**5
check("nests are capped", a._nests_ready(p) == a.NEST_CAP)
cmd(p, "nests")
check("and collected once", a._nests_ready(p) == 0 and p.count("bird's nest") == a.NEST_CAP)
p = player(built=["pantry"], shark=1, cooked_shrimp=5)
cmd(p, "feast")
top = p.hp
check("feast: 10 over", top == p.max_hp + 10 and not p.has("shark"))
check("shrimp is no feast", a._meals(p) == [])
p.inventory["shark"] = 2
a.cmd_eat(p, "shark")
check("eating never lowers extra health", p.hp >= top)
p = player(built=["servant"], oak_logs=500, coins=1000)
cmd(p, "servant")
check("the servant stops when the money runs out", p.count("oak plank") == 1000 // 66
      and p.count("oak logs") + p.count("oak plank") == 500 and p.count("coins") >= 0)
p = player(built=["restoration pool"])
p.active_prayers = ["protect from melee"]
base = p.prayer_drain()
cmd(p, "bathe")
check("pool: 25% slower", abs(p.prayer_drain() - base * .75) < 1e-9)
with contextlib.redirect_stdout(io.StringIO()):
    for _ in range(10):
        a._victory(p, a._new_monster(a.Player(), "cow"))
check("for ten kills", p.blessed == 0 and p.prayer_drain() == base)
p = player(built=["hall of mastery"])
x = p.skills["cooking"]
p.gain_xp("cooking", 100)
check("hall: +5%", p.skills["cooking"] - x == int(100 * a.XP_RATE * 1.05))

# --- fletching bench ---
p = player(built=["fletching bench"], rune_bar=2, feather=30, logs=1)
cmd(p, "fletch rune arrows 5")
check("arrows stop at the first shortage", p.count("rune arrow") == 15 and p.count("rune bar") == 1)
check("needs the bench", cmd(player(rune_bar=1, feather=15, logs=1), "fletch rune arrow")[1])
check("ammo is never made at a profit", all(
    a.ITEMS[n]["value"] * d[2] <= sum(a.ITEMS[i]["value"] * q for i, q in a._ammo_mats(n).items())
    for n, d in a.FLETCH_AMMO.items()))

# --- dummies ---
p = player(built=["training dummies"], rune_arrow=5)
p.style = "ranged"
p.equipment.update({"weapon": "magic shortbow", "ammo": "rune arrow"})
was = a.player_to_json(p)
chance, top = a._hit_odds(p, a._new_monster(a.Player(), "cow"))
check("dummies use nothing up", a.player_to_json(p) == was and 0 < chance <= 1 and top > 0)
p.equipment["weapon"] = None
check("dummies explain an empty hand", cmd(p, "dummy cow")[1])

# --- trophies, dungeon, portals ---
p = player(built=ALL, coins=10**7)
p.quests = {q: "complete" for q in a.ALL_QUESTS}
p.kill_log = {"giant mole": 24}
check("24 kills: no trophy", cmd(p, "mount giant mole")[1])
p.kill_log["giant mole"] = 25
cmd(p, "mount giant mole"); cmd(p, "mount giant mole")
check("one trophy, one price", a._home(p)["mounted"] == ["giant mole"] and p.count("coins") == 10**7 - 50000)
p.kill_log.update({"hellhound": 25, "cow": 99, "steel dragon": 30, "goblin": 24, "bloodveld": 60})
check("bosses and strangers stay out", cmd(p, "dungeon giant mole")[1] and cmd(p, "dungeon goblin")[1])
for m in ("hellhound", "cow", "steel dragon", "bloodveld"):
    cmd(p, f"dungeon {m}")
check("three at most", a._home(p)["monsters"] == ["hellhound", "cow", "steel dragon"])
check("they can be fought", "hellhound" in a._room_monsters(p) and "hellhound" not in a.ROOMS["your_house"].get("monsters", []))
cmd(p, "dungeon remove cow")
check("and freed", "cow" not in a._room_monsters(p))

p.kill_log = {m: 10 for m in a.MONSTERS}
p.gwd_kc = {g: 99 for g in ("bandos", "armadyl", "zamorak", "saradomin", "ancient")}
p.inventory["giant key"] = 5
ways = a._portal_rooms(p)
for boss, (lair, _b, _w) in ways.items():
    p.location, p.combat, p.hp = "your_house", None, p.max_hp
    with contextlib.redirect_stdout(io.StringIO()):
        a.cmd_portal(p, boss)
    if p.location != lair:
        check(f"portal to {boss}", False, p.location)
homes = {m for r in a.ROOMS.values() for m in r.get("monsters", []) if a.MONSTERS[m].get("boss")}
check("every boss with a home has a portal", homes <= set(ways), str(homes - set(ways)))
check("doors still charge", p.gwd_kc["bandos"] == 89 and p.count("giant key") == 4)
p.location, p.combat, p.gwd_kc = "your_house", None, {}
cmd(p, "portal general graardor")
check("no kill count: you stay home", p.location == "your_house")
p.kill_log = {"giant mole": 9}
check("nine kills: no portal", cmd(p, "portal giant mole")[1])

# --- fused rings ---
p = player(built=["ring workbench"], coins=10**6, berserker_ring=1, ring_of_life=1, archers_ring=1)
p.inventory["ring of life"] = 1
check("not a ring with itself", cmd(p, "fuse berserker ring with berserker ring")[1])
cmd(p, "fuse berserker with life")
check("rings used", p.has("fused ring") and not p.has("berserker ring"))
check("one fused ring at a time", cmd(p, "fuse archers with berserker")[1])
cmd(p, "equip fused ring")
p = a.player_from_json(a.player_to_json(p))
check("both work", p.equip_bonus("str") - a.ITEMS[p.equipment["weapon"]]["equip"]["str"] == 4 and a._ring(p, "ring of life"))
cmd(p, "gear melee")
check("gear keeps it on", p.equipment["ring"] == "fused ring")
p.hp = 3
with contextlib.redirect_stdout(io.StringIO()):
    a._ring_of_life(p)
check("a spent ring of life leaves the other", p.equipment["ring"] == "berserker ring"
      and not a._home(p)["fused"])
p = player(built=["ring workbench"], coins=10**6, berserker_ring=1, archers_ring=1)
cmd(p, "fuse berserker with archers"); cmd(p, "equip fused ring"); cmd(p, "unfuse"); cmd(p, "unfuse")
check("unfuse returns each ring once", p.count("berserker ring") == p.count("archers ring") == 1
      and not p.has("fused ring") and not p.equipment["ring"])

# --- page buttons and suggestions ---
p = player(built=ALL, logs=5, shark=2, rune_essence=5, coins=9999)
p.actions = 999
p.kill_log = {"giant mole": 10}
for e in json.loads(a.web_room_actions(p)):
    for act in e["actions"]:
        q = a.player_from_json(a.player_to_json(p))
        q.quests = {x: "complete" for x in a.ALL_QUESTS}
        q.inventory["harpoon"] = 1
        if act["cmd"].split()[0] in ("nests", "bathe", "feast", "servant", "craftrune", "upgrades",
                                     "portal", "bank", "ge", "build") and cmd(q, act["cmd"])[1]:
            check(f"button {act['cmd']}", False, cmd(q, act["cmd"])[0][:80])
p.house.remove("vault")
for line in ("build vau", "upgrades ", "portal ", "dummy giant m", "fletch rune a", "craftrune la"):
    r = json.loads(a.web_suggest(p, line))
    check(f"suggestions for {line!r}", r["suggest"], str(r))
print(f"FAILURES: {len(fails)}")
sys.exit(bool(fails))

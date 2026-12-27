"""Repeated commands: one action per beat, the counters, and what stops them."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.session.web = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-300:])


def player(room, level=99, **items):
    p = a.Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp = p.max_hp
    for i, q in items.items():
        p.inventory[i.replace("_", " ")] = q
    return p


def send(p, line):
    o = json.loads(a.web_command(p, line))
    return a.strip_ansi(o["text"]), o


def beat(p):
    o = json.loads(a.web_autostep(p))
    return a.strip_ansi(o["text"]), o["auto"]


TREE = next(r for r in a.ROOMS if "magic" in (a.ROOMS[r].get("trees") or []))
random.seed(4)
real = a.gather_chance
a.gather_chance = lambda level, req: 0.5

# --- a count means that many logs, misses not included; one action per beat ---
p = player(TREE, rune_axe=1)
t, o = send(p, "chop magic 10")
check("one action per command", p.auto["tries"] == 1 and p.count("magic logs") <= 1, t)
n = 1
while o["auto"] if n == 1 else going:
    before = p.count("magic logs")
    t, going = beat(p)
    n += 1
    check("never more than one a beat", p.count("magic logs") - before <= 1)
check("exactly ten logs", p.count("magic logs") == 10 and n > 10 and "0 left" in t, t)

# --- all: no end, no 'left', shows what you own ---
p = player(TREE, rune_axe=1)
p.bank["magic logs"] = 30
t, o = send(p, "chop magic all")
for _ in range(60):
    more, going = beat(p)
    t += more
check("all goes on", going and p.count("magic logs") > 20)
check("no countdown without an end", "left" not in t and "held + 30 banked" in t, t)
had = p.auto["tries"]
_t, o = send(p, "")
check("Enter hurries it", p.auto["tries"] == had + 1 and o["auto"])
send(p, "Chop  magic all")
check("so does the same command", p.auto["tries"] == had + 2)
t, o = send(p, "stop")
check("stop ends it with the totals", not o["auto"] and "woodcutting xp" in t, t)
send(p, "chop magic auto 3")
t, o = send(p, "inventory")
check("another command replaces it", p.auto is None and "magic logs" in t)
t, o = send(p, "chop teak all")
check("a refusal starts nothing", not o["auto"] and o["failed"] and "No teak" in t, t)
a.gather_chance = real

# --- materials set the end, single or repeated ---
p = player(TREE, tinderbox=1, magic_logs=5)
check("single shows what is left", "(4 left)" in send(p, "light magic logs")[0])
t, _o = send(p, "light magic logs 50")
check("material beats a larger count", "3 left" in t, t)
while p.auto:
    t, _g = beat(p)
check("ends when out", "You have no magic logs" in t and "actions)" in t, t)
p = player("al_kharid_square", iron_ore=9, coal=5)
check("the scarcest material counts", "(1 left" in send(p, "smelt steel bar")[0])

# --- hurt while thieving: eat, then stop alive ---
room = next(r for r in a.ROOMS if a.ROOMS[r].get("pickpocket"))
mark = a.ROOMS[room]["pickpocket"][0]
lvl, xp, coins, _d = a.PICKPOCKET[mark]
a.PICKPOCKET[mark] = (40, 0, coins, 5)
p = player(room, 40, shark=1)
send(p, f"pickpocket {mark} all")
for _ in range(3000):
    if not p.auto:
        break
    beat(p)
check("eats, then stops before dying", not p.auto and p.hp > 0
      and p.location == room and not p.has("shark"), p.hp)

# --- paid services do the whole order at once ---
p = player("sawmill", oak_logs=100, coins=10**6)
t, o = send(p, "saw oak logs all")
check("sawing is instant and complete", p.count("oak plank") == 100 and not o["auto"], t)

# --- runecrafting takes an inventory at a time ---
p = player("air_altar" if "air_altar" in a.ROOMS else next(
    r for r in a.ROOMS if a.ROOMS[r].get("altar")), rune_essence=61)
xp = p.skills["runecrafting"]
t, _o = send(p, "craftrune")
check("28 essence, 28 times the XP", p.count("rune essence") == 33
      and p.skills["runecrafting"] - xp == 28 * 25, t)
send(p, "craftrune")
send(p, "craftrune")
check("the last few still work", p.count("rune essence") == 0)

# --- tool speed: the best one your level allows; a gem is not a tree ---
for lvl, tools, want in ((1, ["rune_axe"], 600), (40, ["bronze_axe", "adamant_axe", "rune_axe"], 400),
                         (41, ["bronze_axe", "rune_axe"], 350)):
    p = player("lumbridge_forest", lvl, **{t: 1 for t in tools})
    check(f"axe speed at {lvl}", send(p, "chop tree all")[1]["beat"] == want, tools)
p = player(TREE, 99, rune_axe=1)
p.equipment["weapon"] = "dragon axe"
check("a wielded axe counts", send(p, "chop magic all")[1]["beat"] == 300)
p = player(TREE, 99, dragon_axe=1, chisel=1, uncut_ruby=5)
check("cutting gems keeps the normal speed", send(p, "cut ruby all")[1]["beat"] == 400)
check("examine tells the speed", "0.35s" in send(player(TREE, rune_axe=1), "examine rune axe")[0])

# --- the tool shops ---
p = player("lumbridge_castle", 1, coins=12800)
send(p, "axes")
t, o = send(p, "buy rune axe")
check("rune axe from Lumbridge", p.location == "axe_shop" and p.has("rune axe") and p.coins == 0, t)
send(p, "out")
check("and back out", p.location == "lumbridge_castle")
p = player("dwarven_mine", 1, coins=31999)
t, o = send(p, "buy rune pickaxe")
check("rune pickaxe costs 32,000", o["failed"] and not p.has("rune pickaxe"), t)
for kind in ("axes", "pickaxes"):
    check(f"no cheaper on the exchange: {kind}", all(
        a.ITEMS[n]["value"] >= c for n, c in a.SHOPS[kind].items()))

# --- terminal: an endless run without a person ends by itself ---
a.session.web = False
p = player(TREE, rune_axe=1)
with contextlib.redirect_stdout(io.StringIO()):
    a.dispatch(p, "chop magic all")
check("no endless loop", p.auto is None and p.count("magic logs") > 500)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

"""farm <seed>, trees, gardeners who work from the bank, and Wyson."""
import json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.session.web = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-400:])


def player(room, level=99, **items):
    p = a.Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp = p.max_hp
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(a.web_command(p, line))
    return a.strip_ansi(o["text"]), o


# --- one command does the whole patch, and watering doubles the speed ---
p = player("falador_park", ranarr_seed=2)
t, o = run(p, "farm ranarr")
check("plants", p.farm and p.count("ranarr seed") == 1, t)
at, n = p.actions, 0
while p.count("grimy ranarr") == 0 and n < 200:
    t, o = run(p, "farm ranarr"); n += 1
check("65 actions take about 33", 32 <= n <= 34, n)
check("picked and sown again in one action", not p.has("ranarr seed") and p.farm, t)
check("watering is not a failure", not o["failed"])
t, _o = run(p, "farm guam")
check("another crop's name still waters what grows", "water the ranarr" in t, t)
p.farm["falador_park:herb"]["at"] = -999
t, o = run(p, "farm herb")
check("last seed gone: picks, then says so", "harvest" in t and "no more seeds" in t
      and not p.farm and not o["failed"], t)
check("empty and no seed fails", run(p, "farm herb")[1]["failed"])
for line in ("farm flarg", "farm cadantine"):
    check(f"{line} fails", run(player("falador_park", 50, cadantine_seed=1), line)[1]["failed"])
check("no patch fails", run(player("varrock_square", ranarr_seed=1), "farm ranarr")[1]["failed"])
check("bare farm lists", not run(p, "farm")[1]["failed"])

# --- a run counts plantings and ends with the seeds ---
p = player("catherby", guam_seed=3)
t, o = run(p, "farm guam all")
steps = 0
while o["auto"] and steps < 500:
    o = json.loads(a.web_autostep(p)); t += a.strip_ansi(o["text"]); steps += 1
check("all: three crops, then stops", not p.has("guam seed") and not p.farm
      and p.count("grimy guam") >= 9 and "watered guam" in t, t)

# --- trees: slow, worth it, no xp for water, logs at the end ---
p = player("varrock_square", magic_seed=1)
run(p, "farm magic")
xp = p.skills["farming"]
run(p, "farm magic")
check("no xp for watering a tree", p.skills["farming"] == xp)
p.farm["varrock_square:tree"]["at"] = -9999
run(p, "farm tree")
check("grown tree", p.skills["farming"] - xp == int(13768.3 * a.XP_RATE)
      and 10 <= p.count("magic logs") <= 20, p.skills["farming"] - xp)
check("oak means acorn", "acorn" in run(player("varrock_square", acorn=1), "farm oak")[0])
check("two patches, one name", list((lambda q: (run(q, "farm willow"), q)[1])(
    player("falador_park", willow_seed=1)).farm) == ["falador_park:tree"])

# --- gardeners ---
p = player("falador_park", 19, coins=10**6, ranarr_seed=5)
check("level is checked", run(p, "hire gardener")[1]["failed"] and p.coins == 10**6)
p = player("falador_park", 40, coins=4999)
check("fee is checked", run(p, "hire gardener")[1]["failed"] and not p.gardeners)
p = player("falador_park", 40, coins=12000)
check("asking is free", not run(p, "hire")[1]["failed"] and p.coins == 12000)
run(p, "hire gardener")
check("hired once", p.coins == 7000 and run(p, "hire gardener")[1]["failed"] and p.coins == 7000)
p.bank = {"ranarr seed": 3, "cadantine seed": 2, "acorn": 4}
xp = p.skills["farming"]
for _ in range(400):
    a._regen_energy(p)
check("only what you could plant", p.bank.get("cadantine seed") == 2 and p.bank["acorn"] == 4)
check("ate the seeds, banked the herbs", "ranarr seed" not in p.bank
      and 9 <= p.bank["grimy ranarr"] <= 15, p.bank)
check("no farming xp", p.skills["farming"] == xp and not p.crops)
check("your own patch stays free", not p.farm)
q = a.player_from_json(a.player_to_json(p))
check("saved", q.gardeners == p.gardeners and q.garden_haul == p.garden_haul)
check("report once", "Your gardeners put" in run(p, "gardeners")[0]
      and "Your gardeners put" not in run(p, "gardeners")[0])
p.location = "varrock_west_bank"
p.inventory.update({"guam seed": 4, "bread": 1})
run(p, "deposit seeds")
check("deposit seeds", not p.has("guam seed") and p.has("bread"))
check("home needs the garden", run(player("your_house", coins=10**6), "hire gardener")[1]["failed"])

# --- Wyson ---
random.seed(1)
p = player("falador_park", mole_claw=2, mole_skin=3)
run(p, "wyson 4")
check("trades as many as asked", p.count("mole claw") + p.count("mole skin") == 1)
run(p, "wyson all")
check("and the rest, for seeds", not p.has("mole skin") and set(p.inventory) <= set(a.WYSON_NEST) | {"bird's nest"})
check("one empty nest per part", p.count("bird's nest") == 5)
check("nothing left fails", run(p, "wyson all")[1]["failed"])
check("a seed can be bought only after the first", run(p, "ge buy torstol seed")[1]["failed"])

# --- page buttons all work where they are shown ---
p = player("falador_park", coins=10**6, ranarr_seed=2, acorn=1, mole_claw=2)
for e in json.loads(a.web_room_actions(p)):
    for b in e["actions"]:
        if b["cmd"].split()[0] in ("farm", "hire", "wyson"):
            r = a.player_from_json(a.player_to_json(p))
            t, o = run(r, b["cmd"])
            check(f"button {b['cmd']}", not o["failed"], t)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

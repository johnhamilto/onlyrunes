"""Buying needs a first one of your own; selling pays 40%; alchemy needs a name."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.session.web = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-400:])


def player(room="grand_exchange", level=99, **items):
    p = a.Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp, p.achievements = p.max_hp, list(a.ACHIEVEMENTS)
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(a.web_command(p, line))
    return " ".join(a.strip_ansi(o["text"]).split()), o


p = player(coins=10**6)
t, o = run(p, "ge buy coal")
check("never had it", o["failed"] and "never had coal" in t and p.coins == 10**6, t)
p.add("coal")
p.take("coal")
run(p, "ge buy coal 5")
check("then it can be bought", p.count("coal") == 5)
p = a.player_from_json(a.player_to_json(p))
check("saved", "coal" in p.owned and "gold ore" not in p.owned)
run(p, "ge buy torstol")
p.add("torstol")
run(p, "ge buy torstol")
check("herbs follow the same rule", p.count("torstol") == 2)
p.add("dragon defender")
check("unique rewards never sell", run(p, "ge buy dragon defender")[1]["failed"])
d = json.loads(a.player_to_json(player(steel_bar=1)))
del d["owned"]
d["bank"], d["equipment"]["head"] = {"shark": 2}, "slayer helmet"
d["quests"]["theatre_of_blood"] = "complete"
q = a.deserialize(d)
check("an old save knows its things", {"steel bar", "shark", "slayer helmet", "scythe of vitur"} <= q.owned)

# --- no profit from going round in circles ---
for i, it in a.ITEMS.items():
    check(f"resale {i}", a._resale(i) <= max(1, it["value"]))

# --- alchemy ---
p = player(scythe_of_vitur=1, steel_bar=5, nature_rune=9, fire_rune=50, coins=0)
for line in ("cast high alchemy", "alch", "cast low alchemy", "alch high", "alch zzz", "high alch coins"):
    before = dict(p.inventory)
    t, o = run(p, line)
    check(f"{line!r} does nothing", p.inventory == before and o["failed"], t)
run(p, "cast high alchemy steel bar")
check("60%", p.coins == int(a.ITEMS["steel bar"]["value"] * .6) and p.count("steel bar") == 4, p.inventory)
run(p, "low alch steel bar")
check("low is 40%", p.count("steel bar") == 3
      and p.coins == int(a.ITEMS["steel bar"]["value"] * .6) + int(a.ITEMS["steel bar"]["value"] * .4))
t, o = run(p, "high alch steel bar all")
while o["auto"]:
    o = json.loads(a.web_autostep(p))
check("a whole stack, and only that", not p.has("steel bar") and p.has("scythe of vitur")
      and p.count("nature rune") == 4, p.inventory)
p = player(nature_rune=1, fire_rune=5)
check("the last nature rune cannot pay for itself", run(p, "alch nature rune")[1]["failed"]
      and p.count("fire rune") == 5)
p = player(level=30, steel_bar=1, nature_rune=1, fire_rune=5)
check("level 30 has low only", run(p, "alch high steel bar")[1]["failed"] and not run(p, "alch steel bar")[1]["failed"])
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

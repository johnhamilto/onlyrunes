"""Batch smithing, leading 'all' and the Look Up data."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

FAILS = []


def check(label, cond, extra=""):
    print(("  ok  " if cond else "FAIL  ") + label, "" if cond else extra)
    if not cond:
        FAILS.append(label)


a.enable_web()
ANVIL = next(k for k, r in a.ROOMS.items() if r.get("anvil") and not r.get("furnace"))
FURNACE = next(k for k, r in a.ROOMS.items() if r.get("furnace") and not r.get("members"))


def player(room, level=99, **inv):
    p = a.Player("T")
    p.location = room
    p.skills["smithing"] = a._XP_TABLE[level]
    for k, v in inv.items():
        p.inventory[k.replace("_", " ")] = v
    p.inventory["hammer"] = 1
    return p


def run(p, cmd):
    return a.strip_ansi(json.loads(a.web_command(p, cmd))["text"])


for cmd in ("smith bronze dagger all", "smith all bronze dagger"):
    p = player(ANVIL, bronze_bar=6)
    run(p, cmd)
    check(cmd, p.count("bronze dagger") == 6 and p.count("bronze bar") == 0,
          str(p.inventory))
p = player(ANVIL, bronze_bar=6)
run(p, "smith bronze scimitar 2")
check("count", p.count("bronze scimitar") == 2 and p.count("bronze bar") == 2)
run(p, "smith bronze dagger")
check("single", p.count("bronze dagger") == 1)
p = player(ANVIL, level=1, iron_bar=6)
run(p, "smith iron dagger all")
check("level still required", p.count("iron dagger") == 0 and p.count("iron bar") == 6)
for cmd in ("smelt all bronze bar", "smelt bronze all"):
    p = player(FURNACE, copper_ore=5, tin_ore=4)
    run(p, cmd)
    check(cmd, p.count("bronze bar") == 4, str(p.inventory))


d = json.loads(a.web_lookup())
check("every item listed", len(d["items"]) == len(a.ITEMS) - 1)
placed = {m for r in a.ROOMS.values() for m in r.get("monsters") or []}
check("placed monsters listed", {m[0] for m in d["monsters"]} == placed & set(a.MONSTERS))
listed = {s for k in d["skills"] for s in k.split(", ")}
check("every trainable skill", listed == set(a.SKILLS) - {"hitpoints"},
      str(set(a.SKILLS) ^ listed))
check("rows complete", all(len(r) == 4 and r[2] > 0
                           for _n, rows in d["skills"].values() for r in rows))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for f in ("index.html", "favicon.png", "favicon-32.png"):
    check(f"top-level {f} matches site/ (run build_site.sh)",
          open(os.path.join(ROOT, f), "rb").read()
          == open(os.path.join(ROOT, "site", f), "rb").read())
print("FAILURES:", len(FAILS))

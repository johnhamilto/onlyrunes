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


for cmd in ("ge sell bronze bar all", "ge sell all bronze bar"):
    p = player("grand_exchange", bronze_bar=5000, iron_bar=7)
    coins = p.coins
    run(p, cmd)
    check(cmd, p.count("bronze bar") == 0 and p.count("iron bar") == 7
          and p.coins == coins + 5000 * a.ITEMS["bronze bar"]["value"])
p = player("grand_exchange", bronze_bar=50, iron_bar=7)
before = dict(p.inventory)
for cmd in ("ge sell all", "ge sell all bar", "ge sell steel bar all",
            "ge sell nonsense all", "ge buy bronze bar all"):
    out = run(p, cmd)
    check(cmd + " changes nothing", p.inventory == before, out)
run(p, "ge sell bronze bar 3")
check("counts still work", p.count("bronze bar") == 47)
p = player("grand_exchange", bronze_bar=50, iron_bar=7, bronze_dagger=2)
for cmd, yes, no in (("inventory bar", ["bronze bar", "iron bar"], ["dagger", "hammer"]),
                     ("inv bronze bar", ["bronze bar"], ["iron bar", "dagger"]),
                     ("i BRONZE", ["bronze bar", "bronze dagger"], ["iron bar"]),
                     ("inventory", ["bronze bar", "iron bar", "hammer"], [])):
    out = run(p, cmd)
    check(cmd, all(x in out for x in yes) and not any(x in out for x in no), out)
check("no match", "Nothing you carry" in run(p, "inventory rune"))

# --- command box: every suggestion must read back as valid, spans must rejoin ---
def sug(p, text):
    r = a._suggest(p, text)             # the unguarded version, so errors show
    check(f"spans rejoin {text!r}", "".join(s[0] for s in r["spans"]) == text)
    return r


def kinds(r):
    return [k for t, k in r["spans"] if t.strip()]


p = player("grand_exchange", mithril_bar=40, bronze_bar=5)
for text, want in (("ge sell mithril bar all", ["verb", "key", "ok", "num"]),
                   ("ge sell all mithril bar", ["verb", "key", "num", "ok"]),
                   ("ge sell mith", ["verb", "key", "part"]),
                   ("ge sell mithril bar 99", ["verb", "key", "ok", "warn"]),
                   ("ge sell gold bar", ["verb", "key", "bad"]),
                   ("  Inv  BAR ", ["verb", "ok"]), ("xyzzy", ["bad"]),
                   ("smith mithril dagger", ["warn", "ok"]), ("sme", ["part"])):
    r = sug(p, text)
    check(f"colors {text!r}", kinds(r) == want, str(r["spans"]))
check("completion", sug(p, "ge sell mith")["ghost"] == "ril bar")
check("preview", "13,200" in sug(p, "ge sell mithril bar all")["hint"])
for room in a.ROOMS:
    p.location = room
    for verb in ("go", "chop", "mine", "fish", "talk", "fight", "smelt", "goto"):
        for full, _label, _ok in a._suggest(p, verb + " ")["suggest"]:
            if "bad" in kinds(a._suggest(p, full)):
                check(f"suggestion {full!r} in {room}", False)


def failed(p, cmd):
    return json.loads(a.web_command(p, cmd))["failed"]


for cmd, want in (("xyzzy", True), ("ge sell gold bar", True), ("smith x", True),
                  ("ge sell bar", True), ("examine zzz", True), ("mine", True),
                  ("inventory zzz", True), ("look", False), ("inventory bar", False),
                  ("stats", False), ("ge sell bronze bar", False), ("", False),
                  ("style melee", False), ("equip bronze sword", False),
                  ("examine bronze bar", False), ("south", False)):
    p = player("grand_exchange", mithril_bar=40, bronze_bar=5, bronze_sword=1)
    check(f"failed({cmd!r}) is {want}", failed(p, cmd) is want)
forest = next(k for k, r in a.ROOMS.items() if "tree" in r.get("trees", []))
p = player(forest)
check("an unlucky chop is not a failure",
      not any(failed(p, "chop tree") for _ in range(30)))

# --- the player's own buttons, and several commands in one line ---
p = player("grand_exchange")
p.members = True
a.web_macros(p, json.dumps([["Duradel", ["travel brimhaven", "talk duradel"]],
                            ["", [" look "]], ["empty", []], "junk", 7]))
want = [["Duradel", ["travel brimhaven", "talk duradel"]], ["look", ["look"]]]
check("buttons are cleaned", json.loads(a.web_macros(p)) == want, a.web_macros(p))
check("buttons are saved",
      json.loads(a.web_macros(a.player_from_json(a.player_to_json(p)))) == want)
old = json.loads(a.player_to_json(p))
del old["macros"]
check("older saves load", a.web_macros(a.player_from_json(json.dumps(old))) == "[]")


def chain(p, text):
    r = a._suggest_chain(p, text)
    check(f"chain spans rejoin {text!r}", "".join(s[0] for s in r["spans"]) == text)
    return r


where = p.location
r = chain(p, "travel brimhaven; talk dur")
check("second command is read at the destination",
      [s[0] for s in r["suggest"]] == ["travel brimhaven; talk duradel"], str(r))
check("no bad colors", "bad" not in kinds(chain(p, "travel brimhaven; talk duradel")))
check("unknown command still shows", "bad" in kinds(chain(p, "look; xyzzy")))
chain(p, "goto bank;;"); chain(p, ";"); chain(p, "north; chop ")
check("typing moves nobody", p.location == where)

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

"""The item guide: every recipe it prints really works, and nothing is missing."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.session.web = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-300:])


def run(p, line):
    return a.strip_ansi(json.loads(a.web_command(p, line))["text"])


def room(key, val=True):
    return next(r for r, d in a.ROOMS.items() if d.get(key) is True or d.get(key) == val)


PLACES = {"clean": None, "brew": None, "craft": None, "enchant": None, "cut": None,
          "fletch": "your_house", "string": None, "cook": room("range"),
          "smelt": room("furnace"), "smith": room("anvil"), "tan": room("tanner"),
          "spin": room("spinning_wheel"), "mill": "windmill", "milk": "lumbridge_farm",
          "saw": "sawmill", "bless": room("prayer_altar"), "ava": "draynor_manor"}
# --- the guide's own command, with only what it lists, makes the item ---
tried = 0
for cmd, made, n, needs, _skill, where in a.all_recipes():
    verb = cmd.split()[0]
    if verb == "farm":
        continue                        # grows over time: test_farming covers it
    p = a.Player("T")
    p.members = True
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[99]
    p.quests.update({q: "complete" for q in a.ALL_QUESTS})
    p.location = {"craftrune": made[:-5] + "_altar"}.get(verb) or \
        ("al_kharid_square" if "furnace" in where else PLACES.get(verb)) or "varrock_square"
    if p.location not in a.ROOMS:
        p.location = next(r for r in a.ROOMS if a.ROOMS[r].get("altar") == made[:-5])
    if verb == "fletch" and "bench" in where:
        p.house = list(getattr(p, "house", [])) + ["fletching bench"]
    p.inventory = {"needle": 1, "thread": 30, "chisel": 1, "knife": 1, "hammer": 1,
                   "tinderbox": 1}
    kit = dict(p.inventory)
    text = ""
    for _ in range(40):                 # burning food and bad ore are allowed
        for i, q in needs.items():
            p.inventory[i] = kit.get(i, 0) + q
        text = run(p, cmd)
        if p.count(made) > kit.get(made, 0) + needs.get(made, 0):
            break
    check(f"{cmd} makes {made}", p.count(made), text)
    check(f"{cmd} uses what it says", all(
        p.count(i) <= kit.get(i, 0) for i in needs if i != made), p.inventory)
    tried += 1
check("recipes tried", tried > 150, tried)

# --- both directions, and no item without an answer ---
g = {i: a._item_guide(i) for i in a.ITEMS if i != "coins"}
check("every item has a source", not [i for i in g if not g[i]["get"] + g[i]["make"]])
for table in (a._QUEST_NEEDS, a._QUEST_GIVES):
    check("quest lists name real things", all(
        q in a.ALL_QUESTS and all(i in a.ITEMS for i in items)
        for q, items in table.items()))
p = a.Player("T")
p.inventory["magic fang"] = 1
t = " ".join(run(p, "use fang").split())
check("the fang leads to the trident", "craft trident of the swamp" in t and
      "trident of the seas" in t, t)
check("unknown items are refused", "No such item" in run(p, "use flarg"))
for i in ("steel bar", "coal", "bones", "nature rune"):
    check(f"short enough: {i}", len(run(p, f"examine {i}")) < 2500)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

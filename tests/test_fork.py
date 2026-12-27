"""Batch smithing, leading 'all' and the Look Up data."""
import sys, os, io, json, random, contextlib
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
    out = json.loads(a.web_command(p, cmd))
    text = out["text"]
    while out["auto"]:
        out = json.loads(a.web_autostep(p))
        text += out["text"]
    return a.strip_ansi(text)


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
          and p.coins == coins + 5000 * int(a.ITEMS["bronze bar"]["value"] * .4))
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
check("preview", "5,280" in sug(p, "ge sell mithril bar all")["hint"])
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
q = player("cow_field")
a.web_macros(q, json.dumps([["Go", ["look"], True], ["Stop", ["look"], False]]))
check("keep-going setting is saved", json.loads(a.web_macros(a.player_from_json(
    a.player_to_json(q)))) == [["Go", ["look"], True], ["Stop", ["look"]]])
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

# --- food: best first, everywhere ---
p = player("cow_field")
p.inventory.clear()
p.inventory.update({"cooked shrimp": 5, "shark": 5, "lobster": 5})
p.hp = 5
a.web_command(p, "eat")
check("eat picks the best food", p.count("shark") == 4, str(p.inventory))
p.hp = 5
a.web_command(p, "eat shrimp")
check("a named food still wins", p.count("cooked shrimp") == 4)
a.web_command(p, "fight cow")
acts = json.loads(a.web_room_actions(p))[0]["actions"]
check("eat button offers the best food", any(x["cmd"] == "eat shark" for x in acts), str(acts))
p.hp = 5
a.web_command(p, "eat")
check("eat in a fight picks the best food", p.count("shark") == 3, str(p.inventory))
p.combat = None


def auto(foe, room, n, food, lvl=70, off=False, kills=0):
    p = player(room)
    p.members = True
    for s in a.SKILLS:
        p.skills[s] = a._XP_TABLE[lvl]
    p.hp = p.max_hp
    p.autoeat = not off
    p.inventory.clear()
    p.inventory.update(food)
    p.equipment["weapon"] = "dragon scimitar"
    p.equipment["body"] = "rune platebody"
    p.kill_log = {foe: kills}
    p.unlocks = ["auto boss"]
    out = json.loads(a.web_command(p, f"fight {foe} {n}"))
    text = out["text"]
    while out["auto"]:
        out = json.loads(a.web_autostep(p))
        text += out["text"]
    return p, text


where = next(r for r in a.ROOMS if "hellhound" in a.ROOMS[r].get("monsters", []))
random.seed(1)
runs = [auto("hellhound", where, 5, {"lobster": 200}) for _ in range(20)]
check("auto-fight eats during fights", all("ate " in t for _p, t in runs))
check("and survives", all("slain" not in t for _p, t in runs))
runs = [auto("hellhound", where, 5, {"lobster": 4}, 85) for _ in range(60)]
check("stops when the food runs out", any("out of food" in t for _p, t in runs))
runs = [auto("hellhound", where, 5, {"lobster": 200}, off=True) for _ in range(20)]
check("autoeat off is respected in fights", not any("ate " in t for _p, t in runs))

# --- bosses: auto-fight after ten kills of that boss ---
p, t = auto("giant mole", "mole_lair" if "mole_lair" in a.ROOMS else next(
    r for r in a.ROOMS if "giant mole" in a.ROOMS[r].get("monsters", [])), 5, {"shark": 20}, 99, kills=9)
check("nine kills: still a manual fight", "9/10" in t and p.combat is not None, t[:300])
labels = lambda p: [x["label"] for x in json.loads(a.web_room_actions(p))[0]["actions"]]
p.combat["cur"] = 1
while p.combat:
    t = json.loads(a.web_command(p, "attack"))["text"]
check("tenth kill unlocks it", "can be auto-fought!" in t and p.kill_log["giant mole"] == 10, t[-300:])
check("the button appears", "Auto ×5" in labels(p) and "Auto all" in labels(p), str(labels(p)))
p.kill_log["giant mole"] = 9
check("and not before", "Auto ×5" not in labels(p))
p, t = auto("giant mole", p.location, 7, {"shark": 60}, 99, kills=10)
check("boss runs go on for as long as asked", p.kill_log["giant mole"] == 17 and p.combat is None, str(p.kill_log))
q, t = auto("scorpia", next(r for r in a.ROOMS if "scorpia" in a.ROOMS[r].get("monsters", [])),
            5, {"shark": 40}, 99, kills=10)
check("no poison left over", not q.poison and not q.frozen)

# --- slayer unlocks ---
def cmd(p, line):
    out = json.loads(a.web_command(p, line))
    text = out["text"]
    while out["auto"]:
        out = json.loads(a.web_autostep(p))
        text += out["text"]
    return a.strip_ansi(text), out.get("failed")


p = player("edgeville")
p.members = True
p.slayer_points = 100
t, bad = cmd(p, "slayerbuy auto")
check("an unclear name buys nothing", bad and p.slayer_points == 100, t)
cmd(p, "slayerbuy auto boss")
check("buying an unlock", p.slayer_points == 40 and p.unlocks == ["auto boss"])
cmd(p, "slayerbuy auto boss")
check("never charged twice", p.slayer_points == 40)
cmd(p, "slayerbuy slayer ring")
check("too few points", p.slayer_points == 40 and "slayer ring" not in p.unlocks)
t, bad = cmd(p, "slayerbuy mirror")
check("old rewards still sell", p.has("mirror shield") and p.slayer_points == 25, t)
check("task go needs the ring", cmd(p, "task go")[1])
p.unlocks = list(a.SLAYER_UNLOCKS)
cmd(p, "auto gear off")
q = a.player_from_json(a.player_to_json(p))
check("unlocks and switches are saved", q.unlocks == p.unlocks and q.auto_off == ["auto gear"])
check("the list is not a failure", not cmd(p, "auto")[1])

# the ring
t, bad = cmd(p, "task new")
check("task new works anywhere", p.slayer_task and not bad, t)
t, bad = cmd(p, "task new")
check("task new keeps an unfinished task", bad and "still on the hunt" in t)
p.slayer_task = {"monster": "cow", "amount": 5, "remaining": 3}
t, bad = cmd(p, "task go")
check("task go", p.location == "cow_field" and not bad, t)
check("task go when there is not a failure", not cmd(p, "task go")[1])
t, _ = cmd(p, "fight task all")
check("fight task stops with the task", "Defeated 3 cow" in t and "TASK COMPLETE" in t, t[-500:])
p.slayer_task = {"monster": "bloodveld", "amount": 5, "remaining": 5}
fees = a._reachable(p)
check("quest doors stay shut", all(a._door_open(p, r) for r in fees if r != "lumbridge_castle"))
check("kill-count doors stay shut", "graardor_arena" not in fees)

# gear swaps never lose or copy an item, and your own outfit returns
p = player("cow_field")
p.members = True
for s_ in a.SKILLS:
    p.skills[s_] = a._XP_TABLE[85]
p.unlocks = ["auto gear"]
p.inventory.clear()
for it in ("dragon hunter lance", "anti-dragon shield", "mirror shield", "slayer helmet",
           "earmuffs", "zamorakian spear", "dragon scimitar", "rune kiteshield"):
    p.add(it)
a.cmd_equip(p, "dragon scimitar")
a.cmd_equip(p, "rune kiteshield")
mine = (dict(p.equipment), p.attack_type)
items = lambda p: sorted([i for i, n in p.inventory.items() for _ in range(n)]
                         + [i for i in p.equipment.values() if i])
had = items(p)


def kit(foe):
    with contextlib.redirect_stdout(io.StringIO()):
        a._auto_kit(p, a._new_monster(a.Player(), foe))



kit("steel dragon")
check("dragon kit", p.equipment["weapon"] == "dragon hunter lance"
      and p.equipment["shield"] == "anti-dragon shield" and p.attack_type == "stab")
kit("basilisk")
check("basilisk kit", p.equipment["shield"] == "mirror shield"
      and p.equipment["weapon"] == "dragon scimitar")
random.seed(4)
for _ in range(300):
    foe = random.choice(list(a.MONSTERS))
    p.style = random.choice(["melee", "ranged", "magic"])
    p.slayer_task = random.choice([None, {"monster": foe, "amount": 5, "remaining": 5}])
    kit(foe)
    if items(p) != had or (a._two_handed(p.equipment["weapon"]) and p.equipment["shield"]):
        check(f"swap for {foe}", False, str(p.equipment))
        break
    if random.random() < .1:
        p = a.player_from_json(a.player_to_json(p))
p.style, p.slayer_task = "melee", None
kit("cow")
check("your own outfit comes back", (dict(p.equipment), p.attack_type) == mine, str(p.equipment))

# prayer and potions
p, t = auto("hellhound", where, 5, {"lobster": 50, "prayer potion": 5, "super strength": 3}, 70)
check("nothing is drunk without the unlock", p.count("super strength") == 3)
q = player(where)
q.members = True
for s_ in a.SKILLS:
    q.skills[s_] = a._XP_TABLE[70]
q.hp, q.prayer_points = q.max_hp, q.prayer_max()
q.inventory.update({"lobster": 50, "super strength": 3, "prayer potion": 9})
q.unlocks = ["auto prayer", "auto potions"]
q.active_prayers = ["rock skin"]
points = q.prayer_points
cmd(q, "fight hellhound 3")
check("prayed and boosted", q.prayer_points < points and q.count("super strength") == 2)
check("your prayers come back", q.active_prayers == ["rock skin"], str(q.active_prayers))

# Barrows
p = player("barrows_mounds")
p.members = True
for s_ in a.SKILLS:
    p.skills[s_] = a._XP_TABLE[99]
p.hp = p.max_hp
p.inventory.update({"spade": 1, "shark": 100})
p.equipment.update({"weapon": "abyssal whip", "body": "rune platebody"})
p.attack_type = "slash"
check("Barrows needs the unlock", cmd(p, "dig auto")[1] and not p.barrows)
p.unlocks = ["auto boss"]
p.kill_log = {b: 10 for b in a.BROTHERS}
t, bad = cmd(p, "dig auto")
check("dig auto clears the mounds", len(p.barrows) == 6 and "loot" in t, t[-300:])
check("then the chest opens", "CHEST" in cmd(p, "loot")[0])

# --- on task, an open-ended auto-fight ends with the task ---
for left, ask, want in ((28, "auto all", 28), (28, "auto", 28), (28, "auto 50", 50), (28, "10", 10)):
    p = player(where)
    p.members = True
    for s_ in a.SKILLS:
        p.skills[s_] = a._XP_TABLE[99]
    p.hp = p.max_hp
    p.equipment.update({"weapon": "abyssal whip", "body": "rune platebody"})
    p.attack_type = "slash"
    p.inventory["shark"] = 50
    p.slayer_task = {"monster": "hellhound", "amount": 30, "remaining": left}
    a.web_command(p, f"fight hellhound {ask}")
    check(f"count with {left} left, asking {ask}", p.auto["count"] == want, str(p.auto))
p.auto, p.slayer_task = None, {"monster": "cow", "amount": 30, "remaining": 30}
a.web_command(p, "fight hellhound all")
check("off task it has no end", p.auto["count"] is None)

# --- exits of two words ---
p = player("ancient_prison")
p.members = True
p.gwd_kc = {"ancient": 40}
check("two-word exit is colored", kinds(a._suggest_chain(p, "frozen door")) == ["verb"])
t, bad = cmd(p, "frozen door")
check("two-word exit opens", p.location == "nex_lair" and not bad, t)
p = player("cow_field")
p.stat_drain = {"attack": 9}
a.fight_auto(p, "cow")
check("drains end with an auto-fight kill", not p.stat_drain)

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

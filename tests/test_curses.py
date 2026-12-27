"""High prayers, the ancient curses, and The Temple at Senntisten."""
import contextlib, io, itertools, json, os, random, sys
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
    p.members, p.location, p.seen = True, room, set(a.ROOMS)
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp, p.prayer_points = p.max_hp, p.prayer_max()
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(a.web_command(p, line))
    return " ".join(a.strip_ansi(o["text"]).split()), o["failed"]


def quiet(f, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        r = f(*args)
    return r, out.getvalue()


# --- boosts do not add up, and rivals switch off ---
p = player("lumbridge_castle")
for n in ("steel skin", "ultimate strength", "protect from magic"):
    run(p, "pray " + n)
check("different boosts run together", len(p.active_prayers) == 3)
t, _f = run(p, "pray piety")
check("piety replaces both", sorted(p.active_prayers) == ["piety", "protect from magic"]
      and "steel skin" in t, p.active_prayers)
run(p, "pray protect from melee")
check("one protection at a time", p.active_prayers == ["piety", "protect from melee"])
p.active_prayers = ["burst of strength", "ultimate strength"]     # from an old save
check("an old stack counts once", abs(p.prayer_mult("strength") - 1.15) < 1e-9)
check("level 69 has no piety", run(player("lumbridge_castle", 69), "pray piety")[1]
      or not p.active_prayers == ["piety"])
p.style, p.equipment["weapon"], p.equipment["ammo"] = "ranged", "magic shortbow", "rune arrow"
p.inventory["rune arrow"] = 99
p.active_prayers = []
m = a._new_monster(a.Player(), "cow")
base = a._player_attack(p, m)
p.active_prayers = ["rigour"]
boost = a._player_attack(p, m)
check("rigour: accuracy and damage", 1.15 < boost[2] / base[2] < 1.2 and boost[3] > base[3], (base, boost))

# --- curses stay shut until the quest ---
p = player("senntisten")
check("no curses yet", run(p, "pray curses")[1] and run(p, "pray turmoil")[1] and not p.active_prayers)
check("the list shows one book", "turmoil" not in run(p, "pray")[0])

# --- the quest ---
p = player("nardah", 60, yew_logs=5, tinderbox=1, magic_logs=1, oak_logs=9)
check("needs Desert Treasure", "Desert Treasure" in run(p, "talk")[0]
      and a._q(p, "temple_senntisten") == "not_started")
p.quests["desert_treasure"] = "complete"
q = player("nardah", 49)
q.quests["desert_treasure"] = "complete"
check("needs prayer 50", "prayer 50" in run(q, "talk")[0])
run(p, "talk")
p.location = "digsite"
check("the temple is shut", run(p, "go temple")[1] or p.location == "digsite")
run(p, "talk")
run(p, "go temple")
check("then open", p.location == "senntisten")
check("no relics, no ritual", run(p, "ritual shadow blood ice smoke")[1])
p.location = "ghorrock"
check("no demon behind the ice", "ice demon" not in a._room_monsters(p))
check("oak is too cool", run(p, "light oak logs")[1] and p.count("oak logs") == 9)
check("one magic log is not enough", run(p, "light magic logs")[1] and p.has("magic logs"))
run(p, "light yew logs")
check("ice melts for five", not p.has("yew logs") and a._q(p, "temple_senntisten") == "thawed")
p = a.player_from_json(a.player_to_json(p))
check("the demon wakes", "ice demon" in a._room_monsters(p))
quiet(a.on_kill, p, "ice demon")
quiet(a.on_kill, p, "ice demon")
check("one horn", p.count("frostenhorn") == 1)
p.barrows = list(a.BROTHERS)[:4]
quiet(a.on_kill, p, list(a.BROTHERS)[4])
check("five brothers: no icon", not p.has("barrows icon"))
p.barrows = list(a.BROTHERS)[:5]
quiet(a.on_kill, p, list(a.BROTHERS)[5])
check("six: icon", p.count("barrows icon") == 1)
p.location = "senntisten"
fit = [o for o in itertools.permutations(a._SEALS) if o.index("blood") == o.index("shadow") + 1
       and o.index("ice") in (1, 2) and o[0] != "smoke"]
check("the clues allow exactly one order", fit == [a._SEALS], fit)
check("a wrong order costs nothing", run(p, "ritual blood ice shadow smoke")[1] and p.has("frostenhorn"))
xp = p.skills["prayer"]
run(p, "ritual " + " ".join(a._SEALS))
check("done", a._q(p, "temple_senntisten") == "complete" and not p.has("frostenhorn")
      and p.skills["prayer"] - xp == 50000)

# --- the two books ---
run(p, "pray steel skin")
run(p, "pray curses")
check("swapping clears", a._prayer_book(p) == "curses" and not p.active_prayers)
p = a.player_from_json(a.player_to_json(p))
check("saved", a._prayer_book(p) == "curses")
check("regular prayers are away", run(p, "pray steel skin")[1])
check("level still counts", run(p, "pray turmoil")[1])
p.location = "varrock_square"
check("not anywhere", run(p, "pray normal")[1] and a._prayer_book(p) == "curses")

# --- in a fight ---
p = player("lumbridge_castle")
p.quests["temple_senntisten"], p.prayer_book = "complete", "curses"
for n in ("leech attack", "leech strength", "deflect magic", "soul split"):
    run(p, "pray " + n)
check("leeches together, soul split over deflect",
      p.active_prayers == ["leech attack", "leech strength", "soul split"], p.active_prayers)
run(p, "pray turmoil")
check("turmoil ends the leeches", p.active_prayers == ["soul split", "turmoil"], p.active_prayers)
p.attack_type = "slash"
p.equipment["weapon"] = "abyssal whip"
m = a._new_monster(a.Player(), "cow")
m.update(hp=10**6, cur=10**6, defence=100)
p.hp = 20
random.seed(1)
for _ in range(40):
    quiet(a._resolve_player_hit, p, m)
check("soul split heals", p.hp > 40 and p.hp <= p.max_hp, p.hp)
check("defence is taken in the fight only", m["defence"] == 100 and a._foe_cut(p, m, "defence") == 0.10)
p.active_prayers = ["leech strength"]
p.leeched = 0.05
check("a leech grows to 10%", abs(p.prayer_mult("strength") - 1.10) < 1e-9)
p.active_prayers, p.hp = ["deflect melee"], 99
m.update(attack=10**6, max_hit=60, atktype=["crush"])
cur = m["cur"]
lost = 0
for _ in range(20):
    p.hp = 99
    p.prayer_points = 99
    quiet(a._resolve_monster_hit, p, m)
    lost += 99 - p.hp
check("deflect halves and returns some", 0 < cur - m["cur"] <= lost / 5 and m["attack"] == 10**6, (cur - m["cur"], lost))
p.unlocks, p.active_prayers = ["auto prayer"], ["turmoil"]
m["boss"] = True
quiet(a._auto_pray, p, m)
check("auto prayer uses the deflect curse", p.active_prayers == ["turmoil", "deflect melee"], p.active_prayers)
p.active_prayers = ["soul split"]
quiet(a._auto_pray, p, m)
check("and leaves soul split alone", p.active_prayers == ["soul split"])

p = player("lumbridge_castle")
p.active_prayers, p.hp = ["redemption"], 9
m = a._new_monster(a.Player(), "cow")
m.update(attack=0, max_hit=1)
quiet(a._resolve_monster_hit, p, m)
check("redemption fires once", p.hp >= 32 and p.prayer_points == 0 and not p.active_prayers, p.hp)

# --- the small fixes ---
check("magic logs need 75", run(player("varrock_square", 74, magic_logs=1, tinderbox=1), "light magic logs")[1])
v = lambda i: a.ITEMS[i]["value"]
for n, (mat, q, _l, _x) in a.CRAFT_RECIPES.items():
    if "d'hide" in n:
        check(n + " is not a money machine", v(n) - q * v(mat) < 0.5 * v(n), n)
for room, rune in (("cosmic_altar", "cosmic rune"), ("lunar_isle", "astral rune")):
    p = player(room, rune_essence=1)
    run(p, "craftrune")
    check(rune, p.has(rune))
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

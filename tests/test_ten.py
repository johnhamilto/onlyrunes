"""The December 2026 batch: barrages, fish, harpoons, bonfires, capes, graceful, pets."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.WEB = True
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
m = a._new_monster("cow")
m["defence"] = 1
atk = quiet(a._player_attack, p, m)
check("ice barrage", p.autocast == "ice barrage" and atk[3] == 30 and not p.inventory, (p.autocast, atk))
check("no runes, no cast", quiet(a._player_attack, p, m) is None)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

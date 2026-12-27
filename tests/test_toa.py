"""Tombs of Amascut: the quest, the puzzles, every sign and its answer, deaths, loot."""
import contextlib, io, itertools, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.session.web = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-500:])


def player(room="toa_lobby", level=99, inv=(), **items):
    p = a.Player("T")
    p.members, p.location, p.seen = True, room, set(a.ROOMS)
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp, p.prayer_points, p.achievements = p.max_hp, p.prayer_max(), list(a.ACHIEVEMENTS)
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    p.quests["beneath_cursed_sands"] = "complete"
    p.equipment.update(weapon="guthan's warspear", body="bandos chestplate", legs="bandos tassets")
    p.attack_type, p.toa = "stab", {"clears": 0, "best": -1, "inv": list(inv)}
    return p


def run(p, line):
    o = json.loads(a.web_command(p, line))
    return " ".join(a.strip_ansi(o["text"]).split()), o


def quiet(f, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        r = f(*args)
    return r, a.strip_ansi(out.getvalue())


def buttons(p):
    return [x["cmd"] for e in json.loads(a.web_room_actions(p)) for x in e["actions"]]


# --- the quest ---
p = player("sophanem", 61)
p.quests["beneath_cursed_sands"] = "not_started"
check("needs agility 62", "agility 62" in quiet(a.talk_maisa, p)[1])
p.skills["agility"] = a._XP_TABLE[62]
quiet(a.talk_maisa, p)
p.location = "jaltevas"
check("the akh waits", "menaphite akh" in a._room_monsters(p))
check("sealed", run(p, "go pyramid")[1]["failed"] or p.location == "jaltevas")
check("no dials yet", run(p, "dial " + a._DIAL)[1]["failed"])
quiet(a.on_kill, p, "menaphite akh")
fit = ["".join(map(str, c)) for c in itertools.product(range(10), repeat=3)
       if c[0] * 2 + c[1] == 11 and c[1] + c[2] == 8 and c[2] - c[0] == 1]
check("one code fits", fit == [a._DIAL], fit)
run(p, "dial " + a._DIAL)
run(p, "go pyramid")
check("inside", p.location == "toa_lobby")

# --- invocations ---
run(p, "invoke insanity")
check("insanity brings overclocked", set(a._toa(p)["inv"]) == {"overclocked", "insanity"})
run(p, "invoke overclocked")
check("and leaves with it", a._toa(p)["inv"] == [])
run(p, "invoke softcore")
run(p, "invoke hardcore")
check("one per group", a._toa(p)["inv"] == ["hardcore run"] and a._toa_level(a._toa(p)["inv"]) == 25)
p.inventory = {"shark": 20, "super restore": 9}
check("29 supplies are too many", run(p, "raid start")[1]["failed"] and not p.raid)
p.inventory["shark"] = 19
run(p, "raid start")
check("28 are fine", p.location == "toa_nexus" and p.raid["level"] == 25)
check("no changing it inside", run(p, "invoke none")[1]["failed"] and p.raid["inv"] == ["hardcore run"])
check("the Wardens are shut", run(p, "go wardens")[1]["failed"] and p.location == "toa_nexus")

# --- puzzles: always solvable, never solved at the start ---
random.seed(4)
for _ in range(60):
    z = a._new_light()
    names = list(z["mirrors"])
    keep = {n: v[2] for n, v in z["mirrors"].items()}
    ok = a._light_path(z)[1] != z["seal"]
    found = False
    for combo in itertools.product("/\\", repeat=6):
        for n, g in zip(names, combo):
            z["mirrors"][n][2] = g
        found = found or a._light_path(z)[1] == z["seal"]
    check("light", ok and found, keep)
    z = a._new_tiles()
    lit = tuple(z["lit"])
    check("tiles", not all(lit) and any(all(_t["lit"]) for _t in (
        (lambda t: ([a._press(t, n) for n in c], t)[1])({"lit": list(lit)})
        for r in range(6) for c in itertools.combinations(range(9), r))))
    z = a._new_baboons()
    check("baboons", len(set(a._baboon_worlds(z))) == 1, z)
for small, big, goals in a._WATER_SETS:
    seen, todo = {(0, 0)}, [(0, 0)]
    for s, b in todo:
        for t in ((small, b), (s, big), (0, b), (s, 0),
                  (s - min(s, big - b), b + min(s, big - b)), (s + min(b, small - s), b - min(b, small - s))):
            if t not in seen:
                seen.add(t)
                todo.append(t)
    check(f"water {small} {big}", all(any(g in t for t in seen) for g in goals))


def solve(p, path):
    z = p.raid["puzzle"][path]
    if path == "het":
        for combo in itertools.product((0, 1), repeat=6):
            t = json.loads(json.dumps(z))
            for n, c in zip(t["mirrors"], combo):
                if c:
                    t["mirrors"][n][2] = "/" if t["mirrors"][n][2] == "\\" else "\\"
            if a._light_path(t)[1] == t["seal"]:
                return [f"turn {n}" for n, c in zip(t["mirrors"], combo) if c]
    if path == "scabaras":
        for r in range(10):
            for c in itertools.combinations(range(9), r):
                t = {"lit": list(z["lit"])}
                for n in c:
                    a._press(t, n)
                if all(t["lit"]):
                    return [f"press {n + 1}" for n in c]
    if path == "apmeken":
        return ["accuse " + a._baboon_worlds(z)[0]]
    start, seen, todo = (0, 0), {(0, 0): []}, [(0, 0)]
    S, B = z["size"]["small"], z["size"]["big"]
    for s, b in todo:
        if z["goal"] in (s, b):
            return seen[s, b] + ["water"]
        for cmd, t in (("fill small", (S, b)), ("fill big", (s, B)), ("empty small", (0, b)), ("empty big", (s, 0)),
                       ("pour small", (s - min(s, B - b), b + min(s, B - b))),
                       ("pour big", (s + min(b, S - s), b - min(b, S - s)))):
            if t not in seen:
                seen[t] = seen[s, b] + [cmd]
                todo.append(t)


# --- a whole raid by hand, reading the signs ---
def fight(p, boss, wise=True):
    """Play through the buttons. Wise: answer every sign from the game's own record."""
    run(p, "fight " + boss)
    kinds = set()
    for _ in range(900):
        m = p.combat
        if not m:
            break
        p.hp, p.prayer_points = p.max_hp, 99
        tell = m.get("tell")
        if tell:
            kinds.add(tell["ask"].split(":")[0][:22])
            offered = buttons(p)
            check("every answer has a button", all(c in offered for _l, c in tell["choices"]), tell)
            if m.get("roar"):
                line = "jug" if m["roar"]["jugs"] < m["roar"]["need"] else "hide"
            else:
                line = next(iter(tell["safe"])) or "attack"
            before = p.max_hp
            t, _o = run(p, line if wise else "attack")
            big = [w for w in ("throws you", "bursts for", "takes every", "burst around", "rolls over you",
                               "shockwave hits", "rock hits you", "burns you", "drags you", "ROAR throws",
                               "jaws close", "Lightning burns", "drink your light") if w in t]
            check(f"{boss}: the right answer avoids it", not (wise and big), t[-300:])
            continue
        if m.get("always") and wise:
            zone = a._SLAMS[m["slam"] % 3]
            if m["pos"] == zone:
                run(p, next(z for z in a._SLAMS if z != zone))
                continue
        run(p, "attack")
    return kinds


random.seed(7)
p = player(shark=5)
run(p, "raid start")
for path, boss in a.TOA_PATHS.items():
    run(p, "go " + path)
    check(f"{boss} waits for the puzzle", boss not in a._room_monsters(p) and path in p.raid["puzzle"])
    for line in solve(p, path):
        check(f"button: {line}", line in buttons(p), buttons(p))
        run(p, line)
    check(f"{path} solved", path in p.raid["solved"], p.raid)
    kinds = fight(p, boss)
    check(f"{boss} beaten", path in p.raid["done"] and p.location == "toa_nexus", (p.location, kinds))
    check(f"{boss} showed its signs", len(kinds) >= {"zebak": 3, "akkha": 3, "ba-ba": 4, "kephri": 2}[boss], kinds)
check("supplies", p.count("honey locust") == 24 and p.count("ambrosia") == 4, p.inventory)
p = a.player_from_json(a.player_to_json(p))
check("a raid survives a save", p.raid and len(p.raid["done"]) == 4)
run(p, "go wardens")
kinds = fight(p, "the wardens")
check("the Wardens fall", p.location == "toa_vault" and a._toa(p)["clears"] == 1, (p.location, kinds))
check("the vault holds you until you claim", run(p, "go up")[1]["failed"] and p.location == "toa_vault")
real, a._toa_chance = a._toa_chance, lambda r: 1
held = dict(p.inventory)
run(p, "claim")
got = [i for i in p.inventory if i in a.TOA_UNIQUES]
check("one treasure, logged", len(got) == 1 and got[0] in p.log_first, p.inventory)
a._toa_chance = real
check("once", run(p, "claim")[1]["failed"])
run(p, "go up")
check("outside: raid over, dust gone", p.raid is None and not p.has("honey locust"), p.inventory)
check("the page is in the log", "tombs of amascut" in a._log_pages() and "boss pets" in a._log_pages())

# --- held Enter still finishes, at a price ---
p = player()
run(p, "raid start")
p.raid["solved"], p.location = list(a.TOA_PATHS), "toa_apmeken"
fight(p, "ba-ba", wise=False)
check("ignoring signs is not a dead end", "apmeken" in p.raid["done"])

# --- dying ---
for inv, over in (((), False), (("hardcore run",), True)):
    p = player(inv=inv, shark=3)
    run(p, "raid start")
    p.raid["solved"], p.location = ["het"], "toa_het"
    p.raid["points"] = 1000
    run(p, "fight akkha")
    p.hp, p.autoeat, p.combat["max_hit"], p.combat["attack"] = 1, False, 10**4, 10**6
    run(p, "attack")
    check(f"death, limit {over}", p.combat is None and p.hp == 99 and (
        p.location == "toa_lobby" and p.raid is None if over else
        p.location == "toa_nexus" and p.raid["deaths"] == 1 and p.raid["points"] == 800), (p.location, p.raid))
    check("things kept", p.count("shark") == 3)
p = player(law_rune=5, air_rune=9, fire_rune=9)
run(p, "raid start")
run(p, "cast varrock teleport")
run(p, "raid")
check("a teleport ends the raid", p.location == "varrock_square" and p.raid is None)

# --- rules ---
p = player(inv=("on a diet", "overly draining"), shark=3)
run(p, "raid start")
p.hp = 20
check("no food on a diet", run(p, "eat shark")[1]["failed"] and p.count("shark") == 3 and not a._foods(p))
check("specials cost it all", a._spec_cost(p, {"cost": 25}) == 100)
p = player(inv=("ancient haste",))
p.unlocks = ["auto boss"]
run(p, "raid start")
check("no auto before ten", "10 times" in a._boss_auto_block(p, "akkha"))
p.toa.update(clears=10, best=5)
check("nor above your best", "beaten (5)" in a._boss_auto_block(p, "akkha"))
p.toa["best"] = 10
check("then yes", a._boss_auto_block(p, "akkha") is None)
run(p, "go het")
run(p, "solve")
check("and puzzles can be skipped", "het" in p.raid["solved"])

# --- the treasures ---
p = player("cow_field", soul_rune=2, chaos_rune=5)
p.equipment.update(weapon="tumeken's shadow", amulet="occult necklace")
p.style = "magic"
m = a._new_monster(a.Player(), "cow")
bare = a.ITEMS["occult necklace"]["equip"].get("mdmg", 0)
atk = quiet(a._player_attack, p, m)[0]
check("the shadow triples magic damage", atk[3] == int(34 * (1 + bare * 3 / 100)) and not p.inventory, (atk, bare))
check("no runes, no cast", quiet(a._player_attack, p, m)[0] is None)
p.style, p.equipment["weapon"], p.attack_type = "melee", "osmumten's fang", "stab"
m["cur"] = m["hp"] = 10**6
top = a._player_attack(p, m)[3]
hits = []
for _ in range(300):
    was = m["cur"]
    quiet(a._resolve_player_hit, p, m)
    if was > m["cur"]:
        hits.append(was - m["cur"])
check("the fang hits 15% to 85%", int(top * .15) <= min(hits) and max(hits) <= int(top * .85), (min(hits), max(hits), top))

# --- art fits a phone ---
for name, art in vars(a).items():
    if isinstance(art, str) and name.isupper() and name.split("_")[0] in (
            "KEPHRI", "ZEBAK", "BABA", "AKKHA", "WARDEN", "OBELISK", "SIPHON", "CHEST", "EGGS"):
        check(f"{name} width", max(map(len, art.split("\n"))) <= 42)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

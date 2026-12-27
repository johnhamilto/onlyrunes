"""Journeys, rest, teleports, rooftops, runite, and meals that take a turn."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.WEB = True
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
    return a.strip_ansi(o["text"]), o


def finish(p, o):
    beats, text = [], ""
    while o["auto"] and len(beats) < 400:
        beats.append(o["beat"])
        o = json.loads(a.web_autostep(p))
        text += a.strip_ansi(o["text"])
    return beats, text


a._maybe_ambush = lambda p: None        # the road is safe for this test
# --- a journey takes time, less with agility, and never hurries ---
p = player("lumbridge_castle", 1)
t, o = run(p, "travel varrock")
check("not there yet", p.location == "lumbridge_castle" and o["auto"] and o["steady"]
      and not o["failed"], t)
left, energy = p.auto["left"], p.run_energy
run(p, ""); run(p, "Travel  varrock")
check("Enter changes nothing", (p.auto["left"], p.run_energy) == (left, energy))
beats, t = finish(p, o)
check("arrives running", p.location == "varrock_square" and set(beats) == {250}
      and len(beats) == 3, beats)
p.run_energy = 0
_t, o = run(p, "travel lumbridge")
beats, _t = finish(p, o)
check("without energy it is slow", beats.count(1000) >= 2 and p.location == "lumbridge_castle", beats)
p = player("lumbridge_castle", 99)
p.run_energy = 3
for hub in ("ardougne", "lumbridge", "yanille"):
    beats, _t = finish(p, run(p, "travel " + hub)[1])
    check(f"99 agility never walks ({hub})", 1000 not in beats, beats)
p = player("lumbridge_castle", 1)
finish(p, run(p, "travel ardougne")[1])
beats, _t = finish(p, run(p, "travel lumbridge")[1])
check("1 agility runs out on a long road", 1000 in beats, beats)

# --- goto moves room by room, and stopping leaves you on the way ---
p = player("lumbridge_castle", 50)
_t, o = run(p, "goto varrock square")
json.loads(a.web_autostep(p))
where = p.location
t, o = run(p, "stop")
check("stopped on the way", not o["auto"] and p.location == where
      and where not in ("lumbridge_castle", "varrock_square"), where)
p = player("al_kharid_gate", 50)
t, o = run(p, "goto al kharid square")
beats, more = finish(p, o)
check("a closed door ends it", p.location == "al_kharid_gate" and p.auto is None, t + more)

# --- rest: health at once, breath over time ---
p = player("varrock_square", 50)
p.hp, p.run_energy = 5, 0
_t, o = run(p, "rest")
check("rest heals at once", p.hp >= p.max_hp - 1 and 0 < p.run_energy < 20, p.run_energy)
beats, _t = finish(p, o)
check("then breath", p.run_energy == 100 and 6 <= len(beats) <= 10, len(beats))

# --- teleports are instant ---
p = player("lumbridge_castle", 60, air_rune=9, law_rune=3)
p.run_energy = 0
t, o = run(p, "travel seers village")
check("travel uses a teleport you can pay for", p.location == "seers_village"
      and not o["auto"] and p.count("law rune") == 2, t)
p = player("lumbridge_castle", 40, earth_rune=1, air_rune=1, law_rune=1)
run(p, "cast house teleport")
check("home by spell", p.location == "your_house")
p = player("lumbridge_castle", 99, fire_rune=2, law_rune=2)
p.seen.discard("trollheim")
check("Trollheim must be climbed first", run(p, "cast trollheim teleport")[1]["failed"]
      and p.count("law rune") == 2)

# --- rooftops: one obstacle an action ---
p = player("seers_village", 60)
real, a.random.random = a.random.random, lambda: 0.0
xp = p.skills["agility"]
texts = [run(p, "agility")[0] for _ in range(6)]
a.random.random = real
check("a lap is its obstacles", abs(p.skills["agility"] - xp - 570 * a.XP_RATE) <= 6
      and "clean lap" in texts[-1] and "clean lap" not in texts[-2], texts[-1])
check("level gate", run(player("ardougne", 89), "agility")[1]["failed"])

# --- runite ---
p = player("al_kharid_square", 85, runite_ore=1, coal=8)
run(p, "smelt rune bar")
check("rune bar", p.inventory == {"rune bar": 1}, p.inventory)
anvil = next(r for r in a.ROOMS if a.ROOMS[r].get("anvil"))
check("platebody needs 99", run(player(anvil, 98, rune_bar=5, hammer=1),
                                "smith rune platebody")[1]["failed"])
p = player(anvil, 99, rune_bar=5, hammer=1)
run(p, "smith rune platebody")
check("rune platebody", p.has("rune platebody") and not p.has("rune bar"))
check("mining level", run(player("mining_guild", 84, rune_pickaxe=1), "mine runite")[1]["failed"])
random.seed(2)
p = player("mining_guild", 99, rune_pickaxe=1)
for _ in range(400):
    a.cmd_mine.__globals__["_QUIET"] = True
    a.cmd_mine(p, "runite")
a.cmd_mine.__globals__["_QUIET"] = False
check("scarce", 60 < p.count("runite ore") < 170, p.count("runite ore"))
check("not for sale", all("Nobody sells" in run(player("grand_exchange", coins=10**7),
      "ge buy " + i)[0] for i in ("runite ore", "rune bar")))

# --- blood runes ---
p = player("blood_altar", 77, rune_essence=30)
xp = p.skills["runecrafting"]
run(p, "craftrune")
check("blood rune", p.inventory == {"rune essence": 2, "blood rune": 28}
      and abs(p.skills["runecrafting"] - xp - 119 * 28) <= 1, p.inventory)
check("blood level", run(player("blood_altar", 76, rune_essence=1), "craftrune")[1]["failed"])
p = player("canifis", 77)
finish(p, run(p, "goto blood altar")[1])
check("the altar can be walked to", p.location == "blood_altar", p.location)
check("the guide knows it", "blood altar" in run(p, "examine blood rune")[0].lower())

# --- essence grows with Mining, its XP does not ---
real, a.random.random = a.random.random, lambda: 0.0
for lvl, want in ((9, 1), (10, 2), (99, 10)):
    p = player("essence_mine", lvl)
    xp = p.skills["mining"]
    run(p, "mine")
    check(f"essence at {lvl}", p.count("rune essence") == want
          and p.skills["mining"] - xp == 25, p.inventory)
p = player("mining_guild", 99, rune_pickaxe=1)
run(p, "mine coal")
check("ore stays at one", p.count("coal") == 1, p.inventory)
a.random.random = real

# --- a reflex meal takes the turn, by hand and in auto-fights ---
p = player("cow_field", 60, shark=5)
hits = []
real_hit, a._resolve_monster_hit = a._resolve_monster_hit, lambda p, m: hits.append(1)
run(p, "fight cow")
p.combat["cur"] = p.combat["hp"] = 10**6
p.hp = 10
hits.clear()
run(p, "attack")
check("by hand: the foe hits again", len(hits) == 2 and p.count("shark") == 4, len(hits))
swings = []
real_swing, a._resolve_player_hit = a._resolve_player_hit, \
    lambda p, m: swings.append(1) or (m.update(cur=0) or "won")
p.combat, p.hp = None, 10
hits.clear()
with contextlib.redirect_stdout(io.StringIO()):
    a.fight_auto(p, "cow", {})
check("auto: a meal, a hit, then the swing", len(hits) == 1 and len(swings) == 1
      and p.count("shark") == 3, (hits, swings))
a._resolve_monster_hit, a._resolve_player_hit = real_hit, real_swing
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

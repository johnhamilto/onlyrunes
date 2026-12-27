"""Tests: Animal Magnetism, and the ammo-saving devices."""
import sys, os, io, json, random, contextlib, itertools
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import adventure as a

a.session.web = True
fails = []


def check(name, ok, info=""):
    print(("  ok  " if ok else "  FAIL ") + name + ("" if ok else f"   {info}"))
    if not ok:
        fails.append(name)


def cmd(p, line):
    r = json.loads(a.web_command(p, line))
    p.combat = None
    return " ".join(a.strip_ansi(r["text"]).split()), r.get("failed")


p = a.Player("T")
p.members, p.location = True, "draynor_manor"
check("refuses a beginner", "Come back with" in cmd(p, "talk ava")[0] and a._am_stage(p) == "not_started")
for s in a.SKILLS:
    p.skills[s] = a._XP_TABLE[49]
p.hp = p.max_hp
p.quests.update({q: "complete" for q in a._AM_QUESTS})
cmd(p, "talk ava")
check("starts", a._am_stage(p) == "chickens")
check("no skipping ahead", cmd(p, "chop undead tree")[1] and cmd(p, "translate BFG")[1])
p.location = "port_phasmatys"
p.inventory.update({"bones": 8, "iron bar": 5, "hammer": 1, "mithril axe": 1, "leather": 1})
cmd(p, "talk malcolm"); cmd(p, "talk malcolm")
check("Malcolm charges once", p.count("undead chicken") == 2 and p.count("bones") == 4)
p.location = "draynor_manor"
cmd(p, "talk ava"); cmd(p, "talk witch"); cmd(p, "talk ava")
check("magnet handed over", a._am_stage(p) == "axe" and p.count("iron bar") == 0)
p.location = "taverley"
cmd(p, "talk")
check("no holy symbol: axe kept, and Turael still gives tasks", p.has("mithril axe") and p.slayer_task)
p.equipment["amulet"] = "holy symbol"
cmd(p, "talk")
check("a worn holy symbol works", p.has("blessed axe") and p.equipment["amulet"] == "holy symbol")
p.location = "draynor_manor"
p = a.player_from_json(a.player_to_json(p))
cmd(p, "chop undead tree"); cmd(p, "chop undead tree")
check("one set of twigs", p.count("undead twigs") == 1)
cmd(p, "talk ava")
check("wrong answers cost nothing", cmd(p, "translate AEI")[1] and p.has("research notes"))
row, col = (lambda c: "ABCDEFGHI".index(c) // 3), (lambda c: "ABCDEFGHI".index(c) % 3)
fit = [g for g in itertools.combinations("ABCDEFGHI", 3)
       if len({row(c) for c in g}) == len({col(c) for c in g}) == 3
       and [c for c in g if c in "ACGI"] in (["G"], ["I"]) and "D" not in g]
check("the clues allow exactly one answer", fit == [tuple(sorted(a._AM_ANSWER))], str(fit))
cmd(p, "translate " + "".join(a._AM_ANSWER))
cmd(p, "talk ava")
check("done, with the level 30 device below ranged 50", a._am_stage(p) == "complete"
      and p.has("ava's attractor") and not p.has("ava's accumulator"))

# upgrades
p.inventory.update({"steel arrow": 75, "mithril arrow": 75, "coins": 0, "vorkath's head": 1})
check("accumulator needs ranged 50", cmd(p, "ava accumulator")[1] and p.has("steel arrow", 75))
p.skills["ranged"] = a._XP_TABLE[70]
cmd(p, "equip ava's attractor")
cmd(p, "ava accumulator")
check("a worn device is upgraded in place", p.equipment["cape"] == "ava's accumulator"
      and not p.has("ava's attractor") and p.count("steel arrow") == 0)
check("assembler needs Dragon Slayer II", cmd(p, "ava assembler")[1] and p.has("vorkath's head"))
p.quests["dragon_slayer_2"] = "complete"
cmd(p, "ava assembler")
check("assembler uses the head", p.equipment["cape"] == "ava's assembler" and not p.has("vorkath's head"))
p.location = "grand_exchange"
p.inventory["coins"] = 10**8
check("neither the devices nor the head can be bought", all(cmd(p, f"ge buy {i}")[1]
      for i in ("ava's assembler", "vorkath's head")))


def used(cape, shots=4000):
    p = a.Player("T")
    p.style = "ranged"
    p.skills["ranged"] = a._XP_TABLE[80]
    p.equipment.update({"weapon": "magic shortbow", "ammo": "rune arrow", "cape": cape})
    p.inventory["rune arrow"] = shots
    m = a._new_monster(a.Player(), "cow")
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(shots):
            a._player_attack(p, m)
    return 1 - p.count("rune arrow") / shots


random.seed(1)
for cape, save in (("fire cape", 0), ("ava's attractor", .6), ("ava's assembler", .8)):
    u = used(cape)
    check(f"{cape} saves {save:.0%}", abs(1 - u - save) < .03, str(u))
best = max((i for i in a.ITEMS if (a.ITEMS[i].get("equip") or {}).get("slot") == "cape"),
           key=lambda i: a._gear_score(a.ITEMS[i]["equip"], "ranged"))
check("the assembler is the best ranged cape", best == "ava's assembler", best)
print(f"FAILURES: {len(fails)}")
sys.exit(bool(fails))

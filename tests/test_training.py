"""Tests: construction training, contracts, hardwoods, and which ammo fits."""
import sys, os, io, json, random, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import adventure as a

a.session.web = True
fails = []


def check(name, ok, info=""):
    print(("  ok  " if ok else "  FAIL ") + name + ("" if ok else f"   {info}"))
    if not ok:
        fails.append(name)


def player(room, lvl=1, **inv):
    p = a.Player("T")
    p.members, p.location = True, room
    for s in a.SKILLS:
        p.skills[s] = a._XP_TABLE[lvl]
    p.hp = p.max_hp
    for k, v in inv.items():
        p.inventory[k.replace("_", " ")] = v
    return p


def cmd(p, line):
    r = json.loads(a.web_command(p, line))
    text, failed = r["text"], r.get("failed")
    for _ in range(28):             # 'all' goes on: a pack's worth will do
        if r["auto"]:
            r = json.loads(a.web_autostep(p))
            text += r["text"]
    if r["auto"]:
        text += json.loads(a.web_command(p, "stop"))["text"]
    return a.strip_ansi(text), failed


# --- every level can reach the next one ---
levels = sorted(f[0] for f in a.FURNITURE.values())
check("something to build at level 1", levels[0] == 1)
p = player("your_house", 40, oak_plank=20, hammer=1)
xp0 = p.skills["construction"]
t, bad = cmd(p, "build oak larder all")
check("build all uses what you have", p.count("oak plank") == 4 and not bad
      and p.skills["construction"] - xp0 == 2 * 480 * a.XP_RATE, t)
check("then says what is missing", "need" in cmd(p, "build oak larder")[0])

# --- hardwoods ---
p = player("tai_bwo_wannai", 99, bronze_axe=1, coins=10000)
random.seed(1)
cmd(p, "chop teak all"); cmd(p, "chop mahogany all")
check("teak and mahogany", p.has("teak logs") and p.has("mahogany logs"))
n = p.count("mahogany logs")
p.location = "sawmill"
cmd(p, "saw mahogany logs all")
check("hardwood planks", p.count("mahogany plank") == min(n, 10000 // 375), str(p.inventory))
check("too low for teak", "level 35" in cmd(player("tai_bwo_wannai", 20, bronze_axe=1), "chop teak")[0])
fee = {k: v[1] for k, v in a._SAW.items()}
check("sawing never pays more than a small profit", all(
    a.ITEMS[pl]["value"] - a.ITEMS[l]["value"] - f <= 60 for l, (pl, f) in a._SAW.items()))

# --- contracts ---
p = player("falador_square", 70, mahogany_plank=500, steel_bar=50, hammer=1)
check("no job yet", cmd(p, "contract fix")[1] and cmd(p, "contract go")[1])
check("status is not a failure", not cmd(p, "contract")[1])
was, xp0 = p.location, p.skills["construction"]
cmd(p, "contract new")
job = a._carpentry(p)["job"]
check("the job is in another town", job["town"] != was and job["tier"] == "expert")
check("asking twice keeps the job", not cmd(p, "contract new")[1] and a._carpentry(p)["job"] == job)
check("cannot fix from here", cmd(p, "contract fix")[1])
p = a.player_from_json(a.player_to_json(p))
cmd(p, "contract go")
p.combat = None
cmd(p, "contract fix")
check("the saved job pays once", p.count("mahogany plank") == 500 - job["planks"]
      and p.skills["construction"] - xp0 == (140 * job["planks"] + 2750) * a.XP_RATE
      and cmd(p, "contract fix")[1])
p.location = "ardougne"
check("lower tier on request", not cmd(p, "contract new novice")[1]
      and a._carpentry(p)["job"]["tier"] == "novice")
cmd(p, "contract drop")
a._carpentry(p)["points"] = 530
cmd(p, "contract buy outfit")
check("the outfit adds 5%", a._carpentry(p)["outfit"] and a._plank_xp(p, 100) == 105)
check("a crate", not cmd(p, "contract buy crate")[1] and a._carpentry(p)["points"] == 5)
check("too poor for another", cmd(p, "contract buy crate")[1])
low = player("varrock_square", 5)
check("tier needs its level", cmd(low, "contract new expert")[1])
old = json.loads(a.player_to_json(low))
del old["carpentry"]
check("older saves load", not cmd(a.player_from_json(json.dumps(old)), "contract")[1])
for line in ("contract ", "contract new e", "build gn", "saw te", "contract buy "):
    r = json.loads(a.web_suggest(player("ardougne", 80, teak_logs=3), line))
    check(f"suggestions for {line!r}", r["suggest"], str(r))

# --- ammunition ---
fits = lambda w, x: a._fits(w, x)
check("arrows in bows only", fits("shortbow", "bronze arrow") and not fits("rune crossbow", "rune arrow"))
check("bolts in crossbows only", fits("rune crossbow", "runite bolts") and not fits("magic shortbow", "runite bolts"))
check("dragon bolts need a better crossbow", not fits("rune crossbow", "dragon bolts")
      and fits("zaryte crossbow", "dragon bolts"))
check("weak bows take weak arrows", not fits("shortbow", "rune arrow") and fits("yew shortbow", "rune arrow"))
st = lambda i: a.ITEMS[i]["equip"]["rstr"]
check("dragon beats runite beats adamant", st("dragon bolts") > st("runite bolts") > st("adamant bolts"))
bows = [w for w in a.ITEMS if a._launcher(w)]
check("every launcher has ammo", all(a._launcher(w) == "self" or any(fits(w, x) for x in a.AMMO) for w in bows))


def shoot(weapon, ammo, **inv):
    p = player("cow_field", 99, **inv)
    p.style = "ranged"
    p.equipment["weapon"], p.equipment["ammo"] = weapon, ammo
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = a._player_attack(p, a._new_monster(a.Player(), "cow"))
    return p, r, a.strip_ansi(out.getvalue())


p, r, t = shoot("magic shortbow", "runite bolts")
check("a bow refuses bolts", r is None and "nothing your magic shortbow can fire" in t, t)
p, r, t = shoot("magic shortbow", "runite bolts", steel_arrow=5, rune_arrow=9)
check("and loads the best arrows instead", r and p.equipment["ammo"] == "rune arrow"
      and p.count("runite bolts") == 1, t)
p, r, t = shoot("zaryte crossbow", "dragon bolts", dragon_bolts=3)
check("the zaryte crossbow uses bolts", r and p.count("dragon bolts") == 2)
check("strength counts only when it fits", p.equip_bonus("rstr") == 122)
p.equipment["weapon"] = "toxic blowpipe"
check("bolts give the blowpipe nothing", p.equip_bonus("rstr") == 40)
p, r, t = shoot("shortbow", "bronze arrow")
check("the last arrow is fired", r and p.equipment["ammo"] is None)
p = player("cow_field", 99, zaryte_crossbow=1, dragon_bolts=50, runite_bolts=50, magic_shortbow=1,
           rune_arrow=50)
cmd(p, "gear ranged")
check("gear picks a matching pair", (p.equipment["weapon"], p.equipment["ammo"])
      == ("zaryte crossbow", "dragon bolts"))
p = player("cow_field", 99, zaryte_crossbow=1, magic_shortbow=1, rune_arrow=50)
cmd(p, "gear ranged")
check("no bolts: the bow wins", (p.equipment["weapon"], p.equipment["ammo"])
      == ("magic shortbow", "rune arrow"))

print(f"FAILURES: {len(fails)}")
sys.exit(bool(fails))

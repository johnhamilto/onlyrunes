"""Collection log: what counts, what is announced, old saves, and the pages."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.WEB = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-400:])


def player(room="lumbridge_castle", level=99):
    p = a.Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp = p.max_hp
    return p


def run(p, line):
    o = json.loads(a.web_command(p, line))
    return a.strip_ansi(o["text"]), o


def quiet(f, *args):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        f(*args)
    return a.strip_ansi(b.getvalue())


def drop(p, monster, *items):
    """Kill something that drops exactly these."""
    m = a._new_monster(monster)
    m["drops"] = [(i, 1, 1, 1.0) for i in items]
    p.combat = None
    return quiet(a._victory, p, m)


pages = a._log_pages()
places = {m for r in a.ROOMS.values() for m in r.get("monsters") or []} \
    | {m for _r, m, _t in a.QUEST_SPAWNS} | set(a.CAVE_WAVES) | set(a.INFERNO_WAVES)
check("every page has a source you can reach", not [
    s for g in pages.values() for s in g["from"]
    if s in a.MONSTERS and s not in places and s != "verzik vitur"],
    [s for g in pages.values() for s in g["from"] if s in a.MONSTERS and s not in places])

# --- first, repeat, shared items, pages, dry streak ---
p = player()
t = drop(p, "zulrah", "magic fang", "coins")
check("first find is announced", "COLLECTION LOG: magic fang" in t and "zulrah: 1/3" in t, t)
t = drop(p, "zulrah", "magic fang")
check("the second is counted quietly", "COLLECTION" not in t and p.loot_log["magic fang"] == 2, t)
drop(p, "zulrah", "coins"); drop(p, "zulrah", "coins")
t, _o = run(p, "log zulrah")
check("the page: found, missing, dry", "magic fang x2" in t and "zulrah, kill 1" in t
      and "2 since the last" in t and "1 in 33" in t, t)
check("coins stay out", "coins" not in p.loot_log)
drop(p, "callisto", "dragon pickaxe")
check("a shared item fills every page", all(
    a._log_count(p, pages[n]["items"]) == 1 for n in ("callisto", "venenatis", "chaos elemental")))
check("and is one item in the total", a._log_count(p, a._log_items()) == 2)
check("a one-item page is complete", "PAGE COMPLETE: kraken" in
      drop(p, "kraken", "trident of the seas"))
before = p.loot_log.copy()
p.add("tanzanite fang")
check("owning is not finding", "tanzanite fang" not in p.log_first and p.loot_log == before)

# --- save, reload, and a save from before the log ---
q = a.player_from_json(a.player_to_json(p))
check("survives a save", (q.loot_log, q.log_first, q.log_last)
      == (p.loot_log, p.log_first, p.log_last))
old = player()
old.kill_log = {"zulrah": 9, "general graardor": 3, "cyclops": 40}
old.bosses = ["zulrah", "tztok-jad"]
old.inventory.update({"trident of the swamp": 1, "bandos godsword": 1, "steel defender": 1})
old.bank["berserker ring"] = 1              # never fought the Kings: bought
d = json.loads(a.player_to_json(old))
for k in ("loot_log", "log_first", "log_last"):
    del d[k]
q = a.deserialize(d)
check("old save: parts of what you made", {"magic fang", "bandos hilt", "godsword shard"}
      <= set(q.log_first), q.log_first)
check("old save: only what you could have won", "berserker ring" not in q.log_first
      and "trident of the seas" not in q.log_first, q.log_first)
check("old save: lower defenders and the cape", {"bronze defender", "fire cape"}
      <= set(q.log_first) and "black defender" not in q.log_first)
check("old save reads well", "before the log" in run(q, "log zulrah")[0])
check("credited once only", a.player_from_json(a.player_to_json(q)).loot_log == q.loot_log)

# --- a bought defender cannot lock the lower ones out ---
p = player()
p.inventory["rune defender"] = 1
real, a.random.random = a.random.random, lambda: 0.0
quiet(a._quest_on_kill, p, "cyclops")
a.random.random = real
check("bronze comes first", list(p.log_first) == ["bronze defender"], p.log_first)

# --- an auto-fight still shows it ---
p = player("zulrah_shrine")
p.location = next(r for r in a.ROOMS if "cow" in a.ROOMS[r].get("monsters", []))
cow = a.MONSTERS["cow"]["drops"]
a.MONSTERS["cow"]["drops"] = [("magic fang", 1, 1, 1.0)]
t, o = run(p, "fight cow auto 1")
a.MONSTERS["cow"]["drops"] = cow
check("auto-fight repeats the news once", t.count("COLLECTION LOG: magic fang") == 1, t)

# --- the command tree ---
p = player()
for i in sorted(a._log_items())[:-1]:
    quiet(a._log_loot, p, i, 1, "zulrah")
check("not complete one short", "log_full" not in a._earned_achievements(p))
quiet(a._log_loot, p, sorted(a._log_items())[-1], 1, "zulrah")
check("complete", {"log_page", "log_half", "log_full"} <= a._earned_achievements(p)
      and "Gilded" in run(p, "log")[0])
p = player()
for line, want in (("log", "log bosses"), ("clog raids", "theatre of blood"),
                   ("log rex", "dagannoth kings"), ("log missing", "No page is started"),
                   ("log recent", "Nothing yet"), ("log magic fang", "not found yet"),
                   ("log dragon", "Which one?"), ("me", "0/92 items"),
                   ("examine magic fang", "collection log: not found"),
                   ("examine zulrah", "log zulrah")):
    t, o = run(p, line)
    check(line, want in t and not o["failed"], t)
check("unknown page fails", run(p, "log flarg")[1]["failed"])
for n in pages:
    t, _o = run(p, "log " + n)
    check(f"page opens: {n}", f"Log: {n}" in t, t)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

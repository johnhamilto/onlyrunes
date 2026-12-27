"""Higher potions: what each one does, limits, and what auto-fights drink."""
import contextlib, io, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adventure as a

a.session.web = True
FAILS = []


def check(name, ok, info=""):
    if not ok:
        FAILS.append(name)
        print("FAIL ", name, str(info)[-400:])


def player(level=99, room="lumbridge_castle", **items):
    p = a.Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = a._XP_TABLE[level]
    p.hp, p.prayer_points = p.max_hp, p.prayer_max()
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(a.web_command(p, line))
    return a.strip_ansi(o["text"]), o


def quiet(f, *args):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        r = f(*args)
    return r, a.strip_ansi(b.getvalue())


# --- brews: 32, over the top but not without limit, no drain ---
p = player(saradomin_brew=9)
p.hp = 20
run(p, "eat")
check("a brew heals 32 as food", 52 <= p.hp <= 53 and p.count("saradomin brew") == 8, p.hp)
run(p, "drink saradomin brew"); run(p, "drink saradomin brew")
check("over the maximum, then stops", p.hp == 99 + 16, p.hp)
n = p.count("saradomin brew")
check("full: kept", run(p, "drink saradomin brew")[1]["failed"] and
      run(p, "eat")[1]["failed"] and p.count("saradomin brew") == n)
check("defence up, nothing down", p.lvl("defence") == 99 + 21
      and all(p.lvl(s) == 99 for s in ("attack", "strength", "ranged", "magic")))
check("best food", a._foods(player(shark=1, saradomin_brew=1))[0] == "saradomin brew")
p = player(saradomin_brew=1)
check("a feast is not made of brews", not a._meals(p))

# --- restores ---
p = player(restore_potion=2, super_restore=3, prayer_potion=1)
check("nothing drained: kept", run(p, "drink restore")[1]["failed"]
      and p.count("restore potion") == 2)
p.stat_drain = {"attack": 60, "magic": 5}
run(p, "drink restore")
check("restore is partial", p.stat_drain == {"attack": 60 - 39}, p.stat_drain)
p.prayer_points = 0
run(p, "drink super restore")
sup = p.prayer_points
check("super restore clears all", p.stat_drain == {} and sup == 49 + 10, sup)
p.prayer_points = 0
run(p, "drink prayer")
check("and beats a prayer potion", sup > p.prayer_points * 1.5, p.prayer_points)

# --- dragonfire and poison ---
p = player(antifire=1, super_antifire=1, superantipoison=1)
fire = lambda: quiet(a._dragonfire_adjust, p, 30)[0]
check("bare", fire() == 45)
run(p, "drink antifire")
check("antifire", fire() == 10)
p.equipment["shield"] = "anti-dragon shield"
check("with a shield", fire() == 0)
p.equipment["shield"] = None
run(p, "drink super antifire")
check("super alone", fire() == 0)
p.poison = 6
run(p, "drink superantipoison")
p.poison = 6
quiet(a._tick_poison, p)
check("poison kept off", p.poison == 0 and p.hp == p.max_hp)
q = a.player_from_json(a.player_to_json(p))
check("saved", q.potion_kills == p.potion_kills and len(q.potion_kills) == 3)
for _ in range(a.POTION_KILLS):
    check("lasts", a._potion_on(p, "superfire"))
    a._potions_wear_off(p)
check("wears off", fire() == 45 and not p.potion_kills)

# --- combined potions ---
p = player(torstol=1, super_combat=1, ranging_potion=1, magic_potion=1)
run(p, "brew overload")
check("one torstol, four overloads", p.inventory == {"overload": 4}, p.inventory)
run(p, "drink overload")
one = player(super_combat=1, ranging_potion=1, magic_potion=1)
for i in list(one.inventory):
    run(one, "drink " + i)
check("same as the three it is made of", p.stat_boost == one.stat_boost
      and len(p.stat_boost) == 5, (p.stat_boost, one.stat_boost))
check("95 is not enough", run(player(95, torstol=1, super_combat=1, ranging_potion=1,
                                     magic_potion=1), "brew overload")[1]["failed"])
check("no potion or ingredient is for sale", not [
    i for i in [*a._HIGH_POTIONS, *(m for n in a._HIGH_POTIONS for m in a._brew_needs(n))]
    if not [g for g in a._item_guide(i)["get"] + a._item_guide(i)["make"]
            if not g.startswith("Grand")]])

# --- a refused drink costs no turn; auto-fights use the right ones ---
p = player(room="cow_field", restore_potion=1)
run(p, "fight cow")
hp, cur = p.hp, p.combat["cur"]
run(p, "drink restore")
check("no turn lost", p.hp == hp and p.combat["cur"] == cur)
p = player(overload=5, super_combat=5, antifire=5, super_restore=5)
p.unlocks = ["auto potions"]
kbd = a._new_monster(a.Player(), "king black dragon")
quiet(a._auto_boost, p, kbd)
check("auto: overload and antifire once", (p.count("overload"), p.count("super combat"),
      p.count("antifire")) == (4, 5, 4), p.inventory)
quiet(a._auto_boost, p, kbd)
check("auto: not twice", p.count("overload") == 4 and p.count("antifire") == 4)
p.stat_drain = {"attack": 9}
check("auto: small drains wait", not quiet(a._auto_sip, p, kbd)[0])
p.stat_drain = {"attack": 10}
check("auto: restores", quiet(a._auto_sip, p, kbd)[0] and p.stat_drain == {})
p.style = "ranged"; p.stat_boost = {}
p.inventory = {"super combat": 2, "ranging potion": 2}
quiet(a._auto_boost, p, kbd)
check("auto: fits the style", p.inventory == {"super combat": 2, "ranging potion": 1}, p.inventory)
print("FAILURES:", len(FAILS))
sys.exit(bool(FAILS))

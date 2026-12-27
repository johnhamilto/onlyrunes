"""IN-DEPTH God Wars Dungeon test: all generals, kc edges, mechanics math,
godsword edge cases, drop statistics, balance simulation."""

import contextlib
import io
import random
import statistics

from onlyrunes.content.troll_country.god_wars import _kril_take_turn, _zilyana_take_turn
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.specials import do_special
from onlyrunes.systems.combat.victory import _roll_drops, on_kill
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.skills.smithing import cmd_smith
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def settle(pl):
    """Fight out any ambush so the test can proceed."""
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 300:
        guard += 1
        run(dispatch, pl, "attack")


def fresh_max(style="melee"):
    p = Player("T")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    for slot, item in best_gear_for_style(style).items():
        p.add(item)
        run(p.equip_item, item, True)
    if style == "ranged" and p.equipment.get("ammo"):
        p.add(p.equipment["ammo"], 10000)
    p.add("swordfish", 2000)
    return p


def fight(p, mname, style_pray=None, max_turns=600):
    """Interactive fight loop. Returns (won, turns, food_eaten)."""
    food0 = p.count("swordfish")
    run(dispatch, p, f"fight {mname}")
    n = 0
    while p.combat is not None and p.hp > 0 and n < max_turns:
        n += 1
        if p.prayer_points < 12:
            p.prayer_points = p.prayer_max()  # simulate prayer pots
        if style_pray and not p.prayer_protects(style_pray):
            nm = {"ranged": "missiles"}.get(style_pray, style_pray)
            run(dispatch, p, f"pray protect from {nm}")
            if not p.prayer_protects(style_pray):
                run(dispatch, p, "attack")  # never stall on a bad prayer
            continue
        if p.hp < 55 and p.has("swordfish"):
            run(dispatch, p, "eat swordfish")
        else:
            run(dispatch, p, "attack")
    return (p.hp > 0 and p.combat is None), n, food0 - p.count("swordfish")


def max_hit_seen(pl, mon, n=400):
    best = 0
    random.seed(5)
    for _ in range(n):
        mon["cur"] = mon["hp"]
        buf = run(resolve_player_hit, pl, mon)
        if "for" in buf and "glances" not in buf:
            try:
                best = max(best, int(buf.split("for ")[1].split("!")[0]))
            except Exception:
                pass
    return best


def test_gwd_deep():
    p = fresh_max()
    p.location = "gwd_entrance"
    # kc only counts inside gwd rooms
    p.location = "lumbridge_castle"
    run(on_kill, p, "spiritual warrior")
    assert p.gwd_kc.get("bandos", 0) == 0, ("no kc outside the dungeon", str(p.gwd_kc))
    p.location = "bandos_stronghold"
    settle(p)
    for _ in range(13):
        run(on_kill, p, "spiritual warrior")
    assert p.gwd_kc["bandos"] == 13, "kc accumulates past 10"
    out = run(cmd_go, p, "door")
    assert p.gwd_kc["bandos"] == 3 and p.location == "graardor_arena", (
        "door consumes exactly 10",
        out,
    )
    run(cmd_go, p, "out")
    settle(p)  # ambush kills may add kc; pin it for the check
    p.gwd_kc["bandos"] = 3
    out = run(cmd_go, p, "door")
    assert p.location == "bandos_stronghold" and "3/10" in out, ("re-entry costs another 10", out)
    p.hp = p.max_hp
    settle(p)
    out = run(dispatch, p, "fight spiritual warrior 3")
    assert p.gwd_kc["bandos"] > 3, ("auto-fight grants kc", str(p.gwd_kc))
    # kc survives death
    kc_before = dict(p.gwd_kc)
    p.hp = 1
    run(handle_death, p)
    assert p.gwd_kc == kc_before, "kc survives death"
    # serialization mid-grind
    p2 = deserialize(serialize(p))
    assert p2.gwd_kc == p.gwd_kc, "kc round-trips"
    results = {}
    plans = [
        ("general graardor", "melee", "melee", "bandos"),
        ("kree'arra", "ranged", "ranged", "armadyl"),
        ("k'ril tsutsaroth", "melee", "melee", "zamorak"),
        ("commander zilyana", "melee", "magic", "saradomin"),
    ]
    hunter_p = fresh_max()
    for mname, style, pray, god in plans:
        q = fresh_max(style)
        if style == "ranged":
            q.style = "ranged"
        q.gwd_kc = {god: 10}
        wing = {
            "bandos": "bandos_stronghold",
            "armadyl": "armadyl_eyrie",
            "zamorak": "zamorak_fortress",
            "saradomin": "saradomin_encampment",
        }[god]
        q.location = wing
        settle(q)
        run(cmd_go, q, "door")
        won, turns, food = fight(q, mname, style_pray=pray)
        results[mname] = (won, turns, food)
        assert won, (f"{mname} slain ({style}, pray {pray})", f"turns={turns} hp={q.hp}")
        assert mname in q.bosses, f"{mname} logged as boss kill"
    for mname, (won, turns, food) in results.items():
        print(f"      {mname:22} turns={turns:<4} swordfish eaten={food}")
    allp = fresh_max()
    allp.bosses = [m for m, _, _, _ in plans]
    assert "god_slayer" in earned_achievements(allp), "god_slayer achievement"
    q = fresh_max("melee")
    kree = new_monster(Player(), "kree'arra")
    melee_max = max_hit_seen(q, kree)
    qr = fresh_max("ranged")
    qr.style = "ranged"
    ranged_max = max_hit_seen(qr, kree)
    assert melee_max <= ranged_max * 0.75, (
        "flying halves melee vs kree",
        f"melee max {melee_max} vs ranged max {ranged_max}",
    )
    # grounded monster unaffected
    g = new_monster(Player(), "hill giant")
    grounded = max_hit_seen(q, g)
    assert grounded > melee_max, ("grounded melee unaffected", f"{grounded} vs {melee_max}")
    q = fresh_max()
    run(cmd_pray, q, "protect from melee")
    kril = new_monster(Player(), "k'ril tsutsaroth")
    smashes = 0
    for _ in range(400):
        q.hp = q.max_hp
        q.prayer_points = q.prayer_max()
        buf = run(_kril_take_turn, q, kril)
        if "STRAIGHT THROUGH" in buf:
            smashes += 1
    rate = smashes / 400
    assert 0.18 < rate < 0.32, ("through-prayer rate ~25%", f"{rate:.0%}")
    q = fresh_max()
    run(cmd_pray, q, "protect from melee")
    pp0 = q.prayer_points
    zil = new_monster(Player(), "commander zilyana")
    run(_zilyana_take_turn, q, zil)
    drain = pp0 - q.prayer_points
    assert drain > 0, ("zilyana drains prayer twice", str(drain))
    q = fresh_max()
    q.location = "varrock_west_bank"
    q.skills["smithing"] = XP_TABLE[79]
    q.add("godsword shard", 3)
    out = run(cmd_smith, q, "godsword")
    assert "level 80" in out and not q.has("godsword blade"), ("blade gated at 80 smithing", out)
    q.skills["smithing"] = XP_TABLE[80]
    run(cmd_smith, q, "godsword")
    assert q.has("godsword blade"), "blade at exactly 80"
    out = run(cmd_smith, q, "armadyl godsword")
    assert "armadyl hilt" in out and q.has("godsword blade"), ("assembly needs the right hilt", out)
    q.add("armadyl hilt")
    run(cmd_smith, q, "armadyl godsword")
    assert (
        q.has("armadyl godsword") and not q.has("godsword blade") and not q.has("armadyl hilt")
    ), "ags assembled, parts consumed"
    q.location = "lumbridge_forest"
    q.add("godsword shard", 3)
    out = run(cmd_smith, q, "godsword")
    assert "anvil" in out and q.count("godsword shard") == 3, ("no anvil, no forging", out)
    # spec kill skips 'after' (no freeze on a corpse)
    run(q.equip_item, "armadyl godsword", True)
    q.add("zamorak godsword")
    run(q.equip_item, "zamorak godsword", True)
    q.spec_energy = 100
    weak = new_monster(Player(), "chicken")
    weak["cur"] = 1
    out = run(do_special, q, weak)
    assert "frozen solid" not in out or weak["cur"] > 0, ("spec kill skips after-effect", out)
    # AGS hits hardest
    q.spec_energy = 100
    run(q.equip_item, "armadyl godsword", True)
    tgt = new_monster(Player(), "hill giant")
    tgt["hp"] = tgt["cur"] = 9999
    best_ags = 0
    for _ in range(60):
        q.spec_energy = 100
        buf = run(do_special, q, tgt)
        if "for" in buf:
            try:
                best_ags = max(best_ags, int(buf.split("for ")[1].split("!")[0]))
            except Exception:
                pass
    normal_best = max_hit_seen(q, tgt, 300)
    assert best_ags > normal_best, (
        "AGS judgement out-hits normal swings",
        f"ags {best_ags} vs normal {normal_best}",
    )
    q = fresh_max()
    counts = {
        "godsword shard": 0,
        "bandos hilt": 0,
        "bandos chestplate": 0,
        "bandos tassets": 0,
        "big bones": 0,
    }
    m = MONSTERS["general graardor"]
    fake = {"drops": m["drops"], "name": "general graardor"}
    for _ in range(400):
        before = {k: q.count(k) for k in counts}
        run(_roll_drops, q, fake)
        for k in counts:
            counts[k] += q.count(k) - before[k]
    shard_rate = counts["godsword shard"] / 400
    hilt_rate = counts["bandos hilt"] / 400
    assert 0.18 < shard_rate < 0.32, ("shard rate ~25%", f"{shard_rate:.1%}")
    assert 0.02 < hilt_rate < 0.09, ("hilt rate ~5%", f"{hilt_rate:.1%}")
    assert counts["big bones"] == 400, "big bones always"
    low = Player("Low")
    low.members = True
    low.add("bandos chestplate")
    out = run(low.equip_item, "bandos chestplate")
    assert "defence level 65" in out, ("bandos needs def 65", out)
    low.add("armadyl chestplate")
    out = run(low.equip_item, "armadyl chestplate")
    assert "ranged level 70" in out, ("armadyl needs ranged 70", out)
    melee_bis = best_gear_for_style("melee")
    ranged_bis = best_gear_for_style("ranged")
    assert ITEMS[melee_bis.get("weapon", "")]["equip"].get("two_handed"), (
        "melee BIS weapon is a top-tier 2h",
        melee_bis.get("weapon"),
    )
    assert ranged_bis.get("body") == "masori body", (
        "masori is ranged BIS body",
        ranged_bis.get("body"),
    )
    for mname, style, pray, god in plans:
        wins, turnlist, foodlist = 0, [], []
        for trial in range(10):
            q = fresh_max(style)
            if style == "ranged":
                q.style = "ranged"
            q.location = {
                "bandos": "graardor_arena",
                "armadyl": "kree_arena",
                "zamorak": "kril_arena",
                "saradomin": "zilyana_arena",
            }[god]
            won, turns, food = fight(q, mname, style_pray=pray)
            wins += won
            turnlist.append(turns)
            foodlist.append(food)
        assert wins >= 7, (f"{mname}: winnable but not free", f"{wins}/10 wins")
        print(
            f"      {mname:22} {wins}/10 wins | median turns "
            f"{statistics.median(turnlist):.0f} | median food "
            f"{statistics.median(foodlist):.0f}"
        )

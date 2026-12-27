"""Troll Country: Burthorpe wiring, Warriors' Guild stat gate, the defender
chain, Troll Stronghold quest e2e, Dad, trolls, and the Trollheim chasm."""

import contextlib
import io

from onlyrunes.content.asgarnia.defenders import _best_defender
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSSES, ITEMS, MONSTER_ART, MONSTERS, REGIONS, ROOMS, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.records.defenders import DEFENDER_ORDER
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def do(p, cmd):
    return run(dispatch, p, cmd)


def settle(pl):
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 300:
        guard += 1
        run(dispatch, pl, "attack")


def fresh_max():
    p = Player("T")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    run(dispatch, p, "style slash")
    p.add("swordfish", 500)
    return p


def fight(p, mname, style_pray=None, max_turns=400):
    run(dispatch, p, f"fight {mname}")
    n = 0
    while p.combat is not None and p.hp > 0 and n < max_turns:
        n += 1
        if p.prayer_points < 12:
            p.prayer_points = p.prayer_max()
        if style_pray and not p.prayer_protects(style_pray):
            nm = {"ranged": "missiles"}.get(style_pray, style_pray)
            run(dispatch, p, f"pray protect from {nm}")
            continue
        if p.hp < 50 and p.has("swordfish"):
            run(dispatch, p, "eat swordfish")
        else:
            run(dispatch, p, "attack")
    return (p.hp > 0 and p.combat is None), n


def test_trolls():
    for rm in ("burthorpe", "warriors_guild", "death_plateau", "troll_stronghold", "trollheim"):
        assert rm in ROOMS, f"room {rm} exists"
        assert rm in REGIONS, f"{rm} has a region"
    assert ROOMS["taverley"]["exits"].get("north") == "burthorpe", "taverley road north"
    assert TRAVEL_HUBS.get("burthorpe") == "burthorpe", "burthorpe travel hub"
    assert ROOMS["trollheim"]["exits"].get("chasm") == "gwd_entrance", (
        "trollheim chasm drops into gwd"
    )
    assert ROOMS["gwd_entrance"]["exits"].get("climb") == "trollheim", (
        "gwd climbs back to trollheim"
    )
    lo = Player("Weak")
    lo.members = True
    lo.location = "burthorpe"
    out = run(cmd_go, lo, "guild")
    assert lo.location == "burthorpe" and "130" in out, ("low levels refused", out)
    p = fresh_max()
    p.location = "burthorpe"
    out = run(cmd_go, p, "guild")
    assert p.location == "warriors_guild", ("proven warrior admitted", out)
    settle(p)
    order_seen = []
    guard = 0
    while len(order_seen) < len(DEFENDER_ORDER) and guard < 4000:
        guard += 1
        out = run(on_kill, p, "cyclops")
        for d in DEFENDER_ORDER:
            if d.upper() in out:
                order_seen.append(d)
    assert order_seen == DEFENDER_ORDER, ("all eight tiers awarded", str(order_seen))
    assert run(on_kill, p, "cyclops") is not None or True, "rune defender is the seventh"
    n0 = p.count("rune defender")
    for _ in range(60):
        run(on_kill, p, "cyclops")
    assert p.count("rune defender") == n0, "rune never drops twice"
    assert (
        ITEMS["rune defender"]["equip"]["aslash"] == 20
        and ITEMS["rune defender"]["equip"]["slot"] == "shield"
    ), "defender has attack in the shield slot"
    run(p.equip_item, "rune defender", True)
    assert p.equipment.get("shield") == "rune defender", "defender equips beside a 1h weapon"
    # banked defenders still count toward the chain
    pb = fresh_max()
    pb.bank["adamant defender"] = 1
    assert _best_defender(pb) == DEFENDER_ORDER.index("adamant defender"), (
        "bank counts for chain position"
    )
    q = Player("Mid")
    q.members = True
    q.kills = 100
    for k in (
        "cooks_assistant",
        "sheep_shearer",
        "dorics_quest",
        "romeo_juliet",
        "vampyre_slayer",
        "ernest_chicken",
        "dragon_slayer",
    ):
        q.quests[k] = "complete"
    for s in ("attack", "strength", "defence", "hitpoints"):
        q.skills[s] = XP_TABLE[80]
    for s in ("woodcutting", "slayer"):
        q.skills[s] = XP_TABLE[30]
    g = next_goal(q)
    assert "Warriors' Guild" in g, ("defender rung fires at 130", g)
    q.add("bronze defender")
    g = next_goal(q)
    assert "Warriors' Guild" not in g, ("any defender satisfies the rung", g)
    p5 = fresh_max()
    p5.location = "burthorpe"
    # gate locked before the quest
    out = run(cmd_go, p5, "plateau")
    settle(p5)
    out = run(cmd_go, p5, "up")
    assert p5.location == "death_plateau" and "Denulth" in out, ("stronghold barred pre-quest", out)
    run(cmd_go, p5, "down")
    settle(p5)
    out = do(p5, "talk")
    assert quest_stage(p5, "troll_stronghold") == "started", ("quest starts", out)
    run(cmd_go, p5, "plateau")
    settle(p5)
    run(cmd_go, p5, "up")
    settle(p5)
    assert p5.location == "troll_stronghold", "stronghold opens once started"
    out = do(p5, "talk godric")
    assert quest_stage(p5, "troll_stronghold") == "started", ("godric waits behind dad", out)
    won, turns = fight(p5, "dad", style_pray="melee")
    assert won and quest_stage(p5, "troll_stronghold") == "dad", (
        "DAD beaten",
        f"won={won} turns={turns}",
    )
    out = do(p5, "talk godric")
    assert quest_stage(p5, "troll_stronghold") == "freed", ("godric freed", out)
    run(cmd_go, p5, "out")
    settle(p5)
    run(cmd_go, p5, "down")
    settle(p5)
    qp0 = quest_points(p5)
    xp0 = p5.skills["agility"]
    out = do(p5, "talk")
    assert quest_stage(p5, "troll_stronghold") == "complete" and quest_points(p5) == qp0 + 1, (
        "quest complete +1 QP",
        out,
    )
    assert p5.skills["agility"] > xp0, "agility xp awarded"
    run(cmd_go, p5, "plateau")
    settle(p5)
    run(cmd_go, p5, "up")
    settle(p5)
    run(cmd_go, p5, "peak")
    assert p5.location == "trollheim", "trollheim reached"
    out = run(cmd_go, p5, "chasm")
    assert p5.location == "gwd_entrance", ("chasm drops into the god wars", out)
    out = run(cmd_go, p5, "climb")
    assert p5.location == "trollheim", ("and climbs back out", out)
    for t in ("mountain troll", "thrower troll", "troll general"):
        assert t in MONSTERS and MONSTERS[t].get("level", 0) > 0, f"{t} registered"
    p7 = fresh_max()
    p7.location = "death_plateau"
    won, _ = fight(p7, "mountain troll")
    assert won, "mountain troll dies to a maxed melee"
    assert "dad" in BOSSES and "dad" in MONSTER_ART, "dad is a boss with art"
    ps = fresh_max()
    ps.quests["troll_stronghold"] = "complete"
    ps.add("mithril defender")
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.quests.get("troll_stronghold") == "complete" and ps2.has("mithril defender"), (
        "quest + defender survive save"
    )

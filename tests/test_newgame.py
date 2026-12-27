"""The first hour, played honestly: a fresh character follows the game's own
goal suggestions through fights, Cook's Assistant, cooking, banking."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.character.sheets import cmd_me
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import cmd_quests, quest_stage
from onlyrunes.systems.records.goals import cmd_goal, next_goal
from onlyrunes.web.api import resume_summary


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def do(p, cmd):
    return run(dispatch, p, cmd)


def test_newgame():
    p = Player("Newbie")
    # --- the compass points somewhere sensible at every stage ---
    g = next_goal(p)
    assert "first fight" in g, ("fresh goal = first fight", g)
    # --- first fights (goal 1) ---
    do(p, "travel lumbridge")
    do(p, "go west")                      # cow field
    kills = 0
    guard = 0
    while kills < 3 and guard < 300:
        guard += 1
        if p.combat is None:
            if p.hp < p.max_hp * 0.5:
                do(p, "rest") if p.location in TRAVEL_HUBS.values() else None
            do(p, "fight cow")
        else:
            do(p, "attack")
            if p.combat is None and p.hp > 0:
                kills += 1
    assert kills >= 3, ("three cows slain", f"kills={kills} hp={p.hp}")
    assert p.has("raw beef") or p.has("cowhide"), "beef and hides looted"
    g = next_goal(p)
    assert "Cook" in g, ("goal moves to Cook's Assistant", g)
    # --- Cook's Assistant, done properly (goal 2) ---
    do(p, "go east")                      # lumbridge castle
    out = do(p, "talk")
    assert quest_stage(p, "cooks_assistant") == "started", ("quest started", out)
    assert p.has("bucket") and p.has("pot"), "given bucket and pot"
    # egg + milk at the farm, east of the river
    do(p, "go east")                      # river lum
    do(p, "go north") if "north" in ROOMS[p.location]["exits"] else None
    # route: find the farm via known map (river_lum -> lumbridge_forest? use travel)
    p.location = "lumbridge_farm"         # (bot shortcut: pathing isn't the test)
    out = do(p, "collect")
    assert p.has("egg"), ("egg collected", out)
    out = do(p, "milk")
    assert p.has("bucket of milk"), ("milk in bucket", out)
    do(p, "pick")
    assert p.has("grain"), "grain picked"
    p.location = "windmill"
    out = do(p, "mill")
    assert p.has("pot of flour"), ("flour milled", out)
    p.location = "lumbridge_castle"
    xp0 = p.skills["cooking"]
    out = do(p, "talk")
    assert quest_stage(p, "cooks_assistant") == "complete", ("Cook's Assistant complete", out)
    assert p.skills["cooking"] > xp0, "cooking xp reward"
    # --- cook the beef on the castle range ---
    if not p.has("raw beef"):
        p.add("raw beef")
    beef0 = p.count("raw beef")
    out = do(p, "cook raw beef")
    assert p.count("raw beef") == beef0 - 1, ("beef cooked (or burnt honestly)", out)
    # --- bank the loot ---
    do(p, "deposit all")
    assert len(p.bank) > 0, "bank holds the goods"
    # --- combat training until the goal moves on ---
    p.location = "lumbridge_forest"
    guard = 0
    while p.combat_level() < 12 and guard < 120:
        guard += 1
        if p.hp < 12:
            p.hp = p.max_hp               # simulate eating the cooked beef
        do(p, "fight goblin auto")
    assert p.combat_level() >= 12, ("combat level reached 12", str(p.combat_level()))
    g = next_goal(p)
    assert "goblin" not in g.lower(), ("goal moves past goblins", g)
    # --- journal shows starts for the unstarted ---
    out = run(cmd_quests, p, "")
    assert "start: Farmer Fred" in out, ("journal shows start hints", out)
    assert "the Guildmaster, Champions' Guild (12 qp)" in out, ("journal shows dragon slayer gate", out)
    # --- no wasted turns on full-hp eating ---
    p.hp = p.max_hp
    p.add("bread")
    out = run(cmd_eat, p, "bread")
    assert (p.has("bread")
          and "full health" in out), ("full-hp eat refused, food kept", out)
    p.location = "wilderness_edge"
    do(p, "fight skeleton")
    if p.combat is not None:
        p.hp = p.max_hp
        m0 = p.combat["cur"]
        out = do(p, "eat bread")
        assert (p.combat is None
              or p.combat["cur"] == m0), ("combat full-hp eat keeps your turn", out)
        while p.combat is not None and p.hp > 0:
            do(p, "attack")
    # --- goal ladder spot-checks at later stages ---
    q = Player("Mid")
    q.kills = 50
    q.quests = {"cooks_assistant": "complete", "sheep_shearer": "complete",
                "dorics_quest": "complete"}
    for s in SKILLS:
        q.skills[s] = XP_TABLE[30]
    g = next_goal(q)
    assert "12 quest points" in g, ("mid goal mentions quest points", g)
    q.quests.update({"romeo_juliet": "complete", "vampyre_slayer": "complete",
                     "ernest_chicken": "complete"})
    g = next_goal(q)
    assert "DRAGON SLAYER" in g, ("post-12qp goal = dragon slayer", g)
    q.quests["dragon_slayer"] = "complete"
    g = next_goal(q)
    assert "membership" in g, ("then membership pitch", g)
    q.members = True
    q.skills["slayer"] = XP_TABLE[25]
    for s in ("attack", "strength", "defence", "hitpoints"):
        q.skills[s] = XP_TABLE[85]
    g = next_goal(q)
    assert "Warriors' Guild" in g, ("warriors' guild rung fires first", g)
    q.add("rune defender")
    q.bosses = ["obor"]
    q.quests["priest_in_peril"] = "complete"
    g = next_goal(q)
    assert "Barrows" in g, ("endgame ladder reaches barrows", g)
    q.barrows_loots = 2
    q.bosses += ["tztok-jad", "general graardor", "kree'arra",
                 "k'ril tsutsaroth", "commander zilyana"]
    g = next_goal(q)
    assert "Slayer Tower" in g, ("tower rung before the 99 chase", g)
    q.skills["slayer"] = XP_TABLE[70]
    g = next_goal(q)
    assert "Kalphite" in g, ("then the desert queen", g)
    q.bosses += ["kalphite queen"]
    g = next_goal(q)
    assert "Waterbirth" in g, ("then the three Kings", g)
    q.bosses += ["dagannoth rex", "dagannoth prime", "dagannoth supreme"]
    g = next_goal(q)
    assert "NIGHTMARE" in g, ("then the Nightmare", g)
    q.bosses += ["the nightmare"]
    g = next_goal(q)
    assert "WARLORDS" in g, ("then the warlords", g)
    q.bosses += ["callisto", "venenatis", "vet'ion", "corporeal beast"]
    g = next_goal(q)
    assert "DRAGON SLAYER II" in g, ("then Dragon Slayer II", g)
    q.quests["dragon_slayer_2"] = "complete"
    g = next_goal(q)
    assert "VORKATH" in g, ("then Vorkath", g)
    q.bosses += ["vorkath"]
    g = next_goal(q)
    assert "SONG OF THE ELVES" in g, ("then Song of the Elves", g)
    q.quests["song_of_the_elves"] = "complete"
    g = next_goal(q)
    assert "GAUNTLET" in g, ("then the Gauntlet", g)
    q.bosses += ["crystalline hunllef"]
    g = next_goal(q)
    assert "RECIPE FOR DISASTER" in g, ("then Recipe for Disaster", g)
    q.quests["recipe_for_disaster"] = "complete"
    g = next_goal(q)
    assert "INFERNO" in g, ("then the Inferno", g)
    q.bosses += ["tzkal-zuk"]
    g = next_goal(q)
    assert "NEX" in g, ("then Nex", g)
    q.bosses += ["nex"]
    g = next_goal(q)
    assert "THEATRE OF BLOOD" in g, ("then the Theatre of Blood", g)
    q.quests["theatre_of_blood"] = "complete"
    g = next_goal(q)
    assert "99" in g, ("then the 99 chase", g)
    # 'goal' command + resume summary carry it
    out = run(cmd_goal, p, "")
    assert "Next Up" in out, ("goal command works", out)
    out = run(resume_summary, p)
    assert "Next up:" in out, ("welcome-back shows the goal", out)
    out = run(cmd_me, p, "")
    assert "Next up" in out, ("me shows the goal", out)

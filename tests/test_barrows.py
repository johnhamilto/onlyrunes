"""Morytania & Barrows: Priest in Peril, ghasts, six brothers, chest, sets."""

import contextlib
import io
import json

from onlyrunes.content.morytania.barrows import _brother_take_turn, cmd_dig, cmd_loot
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BARROWS_GEAR, BROTHERS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.gear_effects import barrows_set
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.actions import web_room_actions


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def settle(pl):
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 300:
        guard += 1
        run(dispatch, pl, "attack")


def test_barrows():
    p = Player("Tester")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[90]
    p.hp = p.max_hp
    p.members = True
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    p.add("swordfish", 300)
    # --- PRIEST IN PERIL ---
    p.location = "varrock_palace"
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "priest_in_peril") == "started", ("roald starts quest", out)
    p.location = "varrock_east_bank"
    out = run(cmd_go, p, "east")
    assert p.location == "paterdomus", ("paterdomus reachable", out)
    out = run(cmd_go, p, "cross")
    assert p.location == "paterdomus", ("canifis locked pre-quest", out)
    assert "Priest in Peril" in out, ("lock names the quest", out)
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "priest_in_peril") == "guardian" and "temple guardian" in room_monsters(
        p, "paterdomus"
    ), ("drezel spawns guardian", out)
    prayer0 = p.skills["prayer"]
    run(dispatch, p, "fight temple guardian")
    n = 0
    while p.combat is not None and p.hp > 0 and n < 200:
        run(dispatch, p, "attack")
        n += 1
    assert quest_stage(p, "priest_in_peril") == "cleansed", "guardian slain -> cleansed"
    assert "temple guardian" not in room_monsters(p, "paterdomus"), "guardian removed from room"
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "priest_in_peril") == "complete", ("quest complete", out)
    assert p.skills["prayer"] - prayer0 >= 1406 * 2, "1406 prayer xp"  # XP_RATE 2
    out = run(cmd_go, p, "cross")
    assert p.location == "canifis", ("canifis open post-quest", out)
    # --- GHASTS ROT FOOD ---
    run(cmd_go, p, "south")
    settle(p)
    assert p.location == "mort_myre", "mort myre reachable"
    q = new_monster(Player(), "ghast")
    buf = ""
    sw0 = p.count("swordfish")
    for _ in range(80):
        buf += run(resolve_monster_hit, p, q)
        if "rots your" in buf:
            break
    assert "rots your" in buf and p.has("rotten food"), ("ghast rots food", buf[-150:])
    # --- THE BARROWS ---
    run(cmd_go, p, "south")
    settle(p)
    assert p.location == "barrows_mounds", "barrows reachable"
    out = run(cmd_dig, p, "")
    assert "spade" in out, ("dig needs spade", out)
    p.add("spade")
    out = run(cmd_loot, p, "")
    assert "sealed" in out, ("chest sealed while brothers stir", out)
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    guard = 0
    while len(p.barrows) < 6 and guard < 3000:
        guard += 1
        if p.combat is None:
            if p.hp < p.max_hp - 30 and p.has("swordfish"):
                run(dispatch, p, "eat swordfish")
            else:
                if p.prayer_points < 20:
                    p.prayer_points = p.prayer_max()
                run(dispatch, p, "dig")
            continue
        if p.hp < 45 and p.has("swordfish"):
            run(dispatch, p, "eat swordfish")
        else:
            run(dispatch, p, "attack")
        if p.hp <= 0:
            break
    assert len(p.barrows) == 6, (
        "all six brothers slain",
        f"slain={p.barrows} hp={p.hp} turns={guard}",
    )
    assert all(b in p.bosses for b in BROTHERS), "brothers in boss log"
    coins0 = p.count("coins")
    out = run(cmd_loot, p, "")
    assert p.count("coins") > coins0, ("chest loots coins", out)
    assert p.has("death rune"), ("chest loots runes", out)
    assert p.barrows == [], "run resets after loot"
    assert p.barrows_loots == 1, "loot counted"
    assert "grave_robber" in earned_achievements(p), "grave robber achievement"
    # loot until a barrows piece drops (30% each)
    got_piece = None
    for _ in range(40):
        p.barrows = list(BROTHERS)
        run(cmd_loot, p, "")
        got_piece = next((g for g in BARROWS_GEAR if p.has(g)), None)
        if got_piece:
            break
    assert bool(got_piece), ("barrows gear drops from chest", str(got_piece))
    # --- SET EFFECTS ---
    p.add("dharok's greataxe")
    p.add("dharok's platebody")
    p.add("dharok's greataxe")
    p.add("dharok's platebody")
    run(p.equip_item, "dharok's greataxe", True)
    run(p.equip_item, "dharok's platebody", True)
    assert barrows_set(p) == "dharok", "dharok set detected"
    m = new_monster(Player(), "cow")
    p.hp = 1  # max dharok rage
    hits = []
    for _ in range(200):
        m["cur"] = m["hp"]
        buf = run(resolve_player_hit, p, m)
        if "for" in buf:
            try:
                hits.append(int(buf.split("for ")[1].split("!")[0].split(".")[0]))
            except Exception:
                pass
    assert max(hits) > 40, (
        "dharok low-hp hits exceed normal max",
        f"max hit seen: {max(hits) if hits else 0}",
    )
    p.hp = p.max_hp
    p.add("verac's flail")
    p.add("verac's brassard")
    p.add("verac's flail")
    p.add("verac's brassard")
    run(p.equip_item, "verac's flail", True)
    run(p.equip_item, "verac's brassard", True)
    assert barrows_set(p) == "verac", "verac set detected"
    buf = ""
    tough = new_monster(Player(), "tztok-jad")  # def 100 — misses will happen
    for _ in range(300):
        buf += run(resolve_player_hit, p, tough)
        if "pierces its guard" in buf:
            break
    assert "pierces its guard" in buf, "verac pierces defence"
    p.add("guthan's warspear")
    p.add("guthan's platebody")
    p.add("guthan's warspear")
    p.add("guthan's platebody")
    run(p.equip_item, "guthan's warspear", True)
    run(p.equip_item, "guthan's platebody", True)
    p.hp = 20
    buf = ""
    g = new_monster(Player(), "hill giant")
    for _ in range(300):
        g["cur"] = g["hp"]
        buf += run(resolve_player_hit, p, g)
        if "siphons life" in buf:
            break
    assert "siphons life" in buf and p.hp > 20, "guthan heals on hit"
    p.add("torag's hammers")
    p.add("torag's platebody")
    p.add("torag's hammers")
    p.add("torag's platebody")
    run(p.equip_item, "torag's hammers", True)
    run(p.equip_item, "torag's platebody", True)
    buf = ""
    t = new_monster(Player(), "hill giant")
    for _ in range(400):
        t["cur"] = t["hp"]
        buf += run(resolve_player_hit, p, t)
        if t.get("stunned"):
            break
    assert t.get("stunned") is True, "torag stuns"
    buf = run(resolve_monster_hit, p, t)
    assert "misses its turn" in buf, ("stunned monster misses turn", buf)
    # --- brother mechanics spot-check: verac hits through prayer ---
    p.hp = p.max_hp
    run(cmd_pray, p, "protect from melee")
    v = new_monster(Player(), "verac the defiled")
    buf = ""
    for _ in range(120):
        buf += run(_brother_take_turn, p, v)
        if "THROUGH your prayer" in buf:
            break
        if p.hp < 30:
            p.hp = p.max_hp
        if p.prayer_points < 5:
            p.prayer_points = p.prayer_max()
    assert "THROUGH your prayer" in buf, ("verac strikes through prayer", buf[-200:])
    # dharok's rage: his max grows as he's wounded
    d = new_monster(Player(), "dharok the wretched")
    d["cur"] = 1
    p.active_prayers = []
    big = 0
    for _ in range(200):
        hp0 = p.hp
        run(_brother_take_turn, p, d)
        big = max(big, hp0 - p.hp)
        p.hp = p.max_hp
    assert big > 16, ("wounded dharok hits huge", str(big))
    # --- serialization ---
    p.barrows = ["ahrim the blighted"]
    p2 = deserialize(serialize(p))
    assert p2.barrows == ["ahrim the blighted"], "barrows run serialized"
    assert p2.barrows_loots == p.barrows_loots, "loot count serialized"
    # web chips
    p.location = "barrows_mounds"
    chips = json.loads(web_room_actions(p))
    names = [c["name"] for c in chips]
    assert any("burial mounds" in n for n in names), ("web dig chip", str(names))

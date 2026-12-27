"""The Barrows: ghasts on the way, six brothers, their chest and the armour sets."""

from __future__ import annotations

import json
import random

from helpers import champion, damage_shown, do, output, settle, wear

from onlyrunes.content.morytania.barrows import _brother_take_turn, cmd_dig, cmd_loot
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BARROWS_GEAR, BROTHERS
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.gear_effects import barrows_set
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.actions import web_room_actions


def _visitor(room):
    p = champion(room=room, food="swordfish")
    p.quests["priest_in_peril"] = "complete"
    return p


def test_ghasts_rot_food():
    p = _visitor("canifis")
    output(cmd_go, p, "south")
    settle(p)
    assert p.location == "mort_myre", "mort myre reachable"
    q = new_monster(Player(), "ghast")
    buf = ""
    random.seed(4)
    p.count("swordfish")
    for _ in range(80):
        buf += output(resolve_monster_hit, p, q)
        if "rots your" in buf:
            break
    assert "rots your" in buf and p.has("rotten food"), f"ghast rots food: {buf[-150:]}"


def test_the_brothers_and_their_chest():
    p = _visitor("mort_myre")
    output(cmd_go, p, "south")
    settle(p)
    assert p.location == "barrows_mounds", "barrows reachable"
    out = output(cmd_dig, p, "")
    assert "spade" in out, f"dig needs spade: {out}"
    p.add("spade")
    out = output(cmd_loot, p, "")
    assert "sealed" in out, f"chest sealed while brothers stir: {out}"

    random.seed(21)
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    guard = 0
    while len(p.barrows) < 6 and guard < 3000:
        guard += 1
        if p.combat is None:
            if p.hp < p.max_hp - 30 and p.has("swordfish"):
                do(p, "eat swordfish")
            else:
                if p.prayer_points < 20:
                    p.prayer_points = p.prayer_max()
                do(p, "dig")
            continue
        if p.hp < 45 and p.has("swordfish"):
            do(p, "eat swordfish")
        else:
            do(p, "attack")
        if p.hp <= 0:
            break

    assert len(p.barrows) == 6, f"all six brothers slain: slain={p.barrows} hp={p.hp} turns={guard}"
    assert all(b in p.bosses for b in BROTHERS), "brothers in boss log"

    coins0 = p.count("coins")
    random.seed(2)
    out = output(cmd_loot, p, "")
    assert p.count("coins") > coins0, f"chest loots coins: {out}"
    assert p.has("death rune"), f"chest loots runes: {out}"
    assert p.barrows == [], "run resets after loot"
    assert p.barrows_loots == 1, "loot counted"
    assert "grave_robber" in earned_achievements(p), "grave robber achievement"

    # loot until a barrows piece drops (30% each)
    got_piece = None
    for _ in range(40):
        p.barrows = list(BROTHERS)
        output(cmd_loot, p, "")
        got_piece = next((g for g in BARROWS_GEAR if p.has(g)), None)
        if got_piece:
            break
    assert bool(got_piece), f"barrows gear drops from chest: {got_piece}"


def test_dharok_hits_harder_when_wounded():
    p = champion()
    wear(p, "dharok's greataxe", "dharok's platebody")
    assert barrows_set(p) == "dharok", "dharok set detected"
    m = new_monster(Player(), "cow")
    p.hp = 1  # max dharok rage
    random.seed(0)
    hits = []
    for _ in range(200):
        m["cur"] = m["hp"]
        hits.append(damage_shown(output(resolve_player_hit, p, m)))
    assert max(hits) > 40, f"dharok low-hp hits exceed normal max: max hit seen: {max(hits)}"


def test_verac_ignores_defence():
    p = champion()
    wear(p, "verac's flail", "verac's brassard")
    assert barrows_set(p) == "verac", "verac set detected"
    buf = ""
    random.seed(1)
    tough = new_monster(Player(), "tztok-jad")  # def 100 — misses will happen
    for _ in range(300):
        buf += output(resolve_player_hit, p, tough)
        if "pierces its guard" in buf:
            break
    assert "pierces its guard" in buf, "verac pierces defence"


def test_guthan_heals():
    p = champion()
    wear(p, "guthan's warspear", "guthan's platebody")
    p.hp = 20
    buf = ""
    random.seed(2)
    g = new_monster(Player(), "hill giant")
    for _ in range(300):
        g["cur"] = g["hp"]
        buf += output(resolve_player_hit, p, g)
        if "siphons life" in buf:
            break
    assert "siphons life" in buf and p.hp > 20, "guthan heals on hit"


def test_torag_stuns():
    p = champion()
    wear(p, "torag's hammers", "torag's platebody")
    buf = ""
    random.seed(3)
    t = new_monster(Player(), "hill giant")
    for _ in range(400):
        t["cur"] = t["hp"]
        buf += output(resolve_player_hit, p, t)
        if t.get("stunned"):
            break
    assert t.get("stunned") is True, "torag stuns"
    buf = output(resolve_monster_hit, p, t)
    assert "misses its turn" in buf, f"stunned monster misses turn: {buf}"


def test_verac_strikes_through_prayer():
    p = champion()
    p.hp = p.max_hp
    output(cmd_pray, p, "protect from melee")
    v = new_monster(Player(), "verac the defiled")
    buf = ""
    random.seed(5)
    for _ in range(120):
        buf += output(_brother_take_turn, p, v)
        if "THROUGH your prayer" in buf:
            break
        if p.hp < 30:
            p.hp = p.max_hp
        if p.prayer_points < 5:
            p.prayer_points = p.prayer_max()
    assert "THROUGH your prayer" in buf, f"verac strikes through prayer: {buf[-200:]}"


def test_a_wounded_dharok_hits_huge():
    p = champion()
    d = new_monster(Player(), "dharok the wretched")
    d["cur"] = 1
    p.active_prayers = []
    big = 0
    random.seed(6)
    for _ in range(200):
        hp0 = p.hp
        output(_brother_take_turn, p, d)
        big = max(big, hp0 - p.hp)
        p.hp = p.max_hp
    assert big > 16, f"wounded dharok hits huge: {big}"


def test_the_run_is_saved():
    p = _visitor("barrows_mounds")
    p.barrows_loots = 1
    p.barrows = ["ahrim the blighted"]
    p2 = deserialize(serialize(p))
    assert p2.barrows == ["ahrim the blighted"], "barrows run serialized"
    assert p2.barrows_loots == p.barrows_loots, "loot count serialized"


def test_the_page_offers_to_dig():
    p = _visitor("barrows_mounds")
    chips = json.loads(web_room_actions(p))
    names = [c["name"] for c in chips]
    assert any("burial mounds" in n for n in names), f"web dig chip: {names}"

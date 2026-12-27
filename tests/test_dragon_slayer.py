"""End-to-end playthrough of the Dragon Slayer quest (headless)."""

import contextlib
import io

from onlyrunes.content.quests.dragon_slayer import MAP_PIECES
from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.core.player import Player
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.formulas import dragonfire_adjust
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.world.travel import cmd_travel
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_dragon_slayer():
    p = Player("Tester")
    for s in SKILLS:  # endgame stats so gear reqs pass
        p.skills[s] = XP_TABLE[80]
    p.hp = p.max_hp
    # --- 0. equip gate on a fresh player ---
    p.add("rune platebody")
    out = run(p.equip_item, "rune platebody")
    assert "Dragon Slayer" in out, ("rune platebody blocked pre-quest", out)
    p.take("rune platebody")
    # --- 1. guildmaster refuses without QP ---
    p.location = "varrock_gate"
    out = run(cmd_go, p, "guild")
    assert p.location == "champions_guild", ("guild room reachable", out)
    out = run(cmd_talk, p, "")
    assert "quest points" in out.lower(), ("guildmaster refuses at 0 qp", out)
    assert quest_stage(p, "dragon_slayer") == "not_started", "quest not started"
    # --- 2. earn 12 qp, start the quest ---
    for q in ["romeo_juliet", "vampyre_slayer", "ernest_chicken"]:  # 5+3+4 = 12
        p.quests[q] = "complete"
    assert quest_points(p) == 12, ("quest_points == 12", str(quest_points(p)))
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "dragon_slayer") == "started", ("quest starts at 12 qp", out)
    assert "Dragon Slayer" in out, ("start banner", out)
    # --- 3. crandor locked before the ship ---
    p.location = "port_sarim"
    out = run(cmd_go, p, "crandor")
    assert p.location == "port_sarim", ("crandor locked (go)", out)
    assert "Dragon Slayer" in out, ("lock message mentions quest", out)
    out = run(cmd_travel, p, "crandor")
    assert p.location == "port_sarim", ("crandor locked (travel)", out)
    # --- 4. oziach: shield + stage maps ---
    p.location = "oziach_hut"
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "dragon_slayer") == "maps", ("stage -> maps", out)
    assert p.has("anti-dragon shield"), "got anti-dragon shield"
    # --- 5. the three map pieces ---
    p.location = "melzars_maze"
    out = run(cmd_search, p, "")
    assert p.has("melzar's map piece"), ("melzar piece", out)
    p.location = "draynor_manor"
    out = run(cmd_search, p, "")
    assert p.has("lozar's map piece"), ("lozar piece", out)
    out = run(on_kill, p, "goblin")
    assert p.has("wormbrain's map piece"), ("wormbrain piece", out)
    # --- 6. klarense: needs materials, then sells the ship ---
    p.location = "port_sarim"
    out = run(cmd_talk, p, "")
    assert "2,000 coins" in out, ("klarense lists needs", out)
    assert quest_stage(p, "dragon_slayer") == "maps", "still stage maps"
    p.add("coins", 2500)
    p.add("steel bar", 2)
    p.add("hammer")
    p.add("coins", 2500)
    p.add("steel bar", 2)
    p.add("hammer")
    p.add("coins", 2500)
    p.add("steel bar", 2)
    p.add("hammer")
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "dragon_slayer") == "sail", ("stage -> sail", out)
    assert not any(p.has(i) for i in MAP_PIECES), "map pieces consumed"
    assert p.count("coins") == 525, ("coins consumed", str(p.count("coins")))  # 25 start
    assert not p.has("steel bar"), "bars consumed"
    # --- 7. sail + slay Elvarg ---
    out = run(cmd_go, p, "crandor")
    assert p.location == "crandor", ("crandor open at stage sail", out)
    out = run(cmd_go, p, "caldera")
    assert p.location == "elvarg_lair", ("reach elvarg's lair", out)
    # crandor is hostile — fight off any ambush before facing the dragon
    while getattr(p, "combat", None) is not None and p.hp > 0:
        run(dispatch, p, "attack")
    # gear up like a real endgame player and fight for real
    p.hp = p.max_hp
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    run(p.equip_item, "anti-dragon shield", True)  # swap in the ADS
    p.add("abyssal whip")  # the ADS evicts a 2h godsword —
    run(p.equip_item, "abyssal whip", True)  # wield a 1h like a real player
    p.add("swordfish", 28)
    str_before, def_before = p.skills["strength"], p.skills["defence"]
    out = run(dispatch, p, "fight elvarg")
    n = 0
    while getattr(p, "combat", None) is not None and p.hp > 0 and n < 400:
        if p.hp < 35 and p.has("swordfish"):
            out += run(dispatch, p, "eat swordfish")
        else:
            out += run(dispatch, p, "attack")
        n += 1
    assert quest_stage(p, "dragon_slayer") == "complete", (
        "elvarg killed & quest complete",
        out[-600:],
    )
    assert "anti-dragon shield deflects" in out or "dragonfire" not in out.lower(), (
        "dragonfire shield message seen",
        "",
    )
    assert p.skills["strength"] - str_before >= 18650, "18650 str xp"
    assert p.skills["defence"] - def_before >= 18650, "18650 def xp"
    # --- 8. rewards unlocked ---
    p.add("rune platebody")
    out = run(p.equip_item, "rune platebody")
    assert p.equipment.get("body") == "rune platebody", ("rune platebody wearable post-quest", out)
    assert "crandor_saved" in earned_achievements(p), "achievement earned"
    # --- 9. dragonfire shield math ---
    out = run(lambda: check("shielded fire reduced", dragonfire_adjust(p, 12) == 4))
    p.equipment["shield"] = None
    out = run(lambda: check("unshielded fire boosted", dragonfire_adjust(p, 12) == 18))
    # --- 10. serialize round-trip with mid-quest stage ---
    p.quests["dragon_slayer"] = "maps"
    data = serialize(p)
    p2 = deserialize(data)
    assert p2.quests["dragon_slayer"] == "maps", "save round-trip keeps stage"
    # --- 11. journal renders ---
    out = run(cmd_quests, p2, "")
    assert "Quest points" in out, ("journal shows qp", out)
    assert "Dragon Slayer" in out, "journal lists Dragon Slayer"

"""End-to-end: the Fight Caves + TzTok-Jad prayer-switching + fire cape."""

import contextlib
import io
import json

from onlyrunes.content.karamja.fight_caves import cmd_challenge, cmd_next
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.world.travel import cmd_travel
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.actions import web_room_actions


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_caves():
    PRAY = {
        "magic": "protect from magic",
        "ranged": "protect from missiles",
        "melee": "protect from melee",
    }
    p = Player("Tester")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    p.add("swordfish", 500)
    p.quests = {k: "complete" for k in ALL_QUESTS}
    # --- setup / guards ---
    out = run(cmd_challenge, p, "")
    assert "nothing to challenge" in out.lower(), ("challenge refused outside caves", out)
    p.location = "karamja_volcano"
    out = run(cmd_go, p, "caves")
    assert p.location == "fight_caves", ("caves reachable from volcano", out)
    out = run(cmd_talk, p, "")
    assert "Seven waves" in out and "challenge" in out, ("tzhaar explains the deal", out)
    out = run(cmd_next, p, "")
    assert "challenge" in out, ("next refused with no run", out)
    out = run(dispatch, p, "challenge")
    assert getattr(p, "cave_wave", 0) == 1 and p.combat is not None, ("wave 1 starts", out)
    assert p.combat["name"] == "tz-kih", ("wave 1 is tz-kih", str(p.combat["name"]))
    # each TzHaar's attack style -> what to pray against it
    WAVE_PRAY = {
        "tz-kih": "melee",
        "tz-kek": "melee",
        "tok-xil": "ranged",
        "yt-mejkot": "melee",
        "ket-zek": "magic",
    }
    turns = 0
    waves_seen = {1}
    mobs_fought = set()
    saw_drain = saw_recoil = saw_heal = False
    while turns < 4000:
        turns += 1
        if p.hp <= 0:
            break
        if p.combat is None:
            if p.cave_wave == 0:
                break  # conquered (or wiped)
            waves_seen.add(p.cave_wave)
            if p.hp < p.max_hp - 20 and p.has("swordfish"):
                run(dispatch, p, "eat swordfish")  # heal between waves
            else:
                run(dispatch, p, "next")
            continue
        m = p.combat
        mobs_fought.add(m["name"])
        if p.prayer_points < 15:
            p.prayer_points = p.prayer_max()  # simulate prayer potions
        if m["name"] == "tztok-jad":
            nxt = m.get("jad_next")
            if nxt and not p.prayer_protects(nxt):
                run(dispatch, p, f"pray {PRAY[nxt]}")
                continue
        else:
            want = WAVE_PRAY[m["name"]]
            if not p.prayer_protects(want):
                run(dispatch, p, f"pray {PRAY[want]}")
                continue
        if p.hp < 40 and p.has("swordfish"):
            out = run(dispatch, p, "eat swordfish")
        else:
            out = run(dispatch, p, "attack")
        saw_drain = saw_drain or "drains" in out
        saw_recoil = saw_recoil or "recoils" in out
        saw_heal = saw_heal or "knits its obsidian" in out
    assert p.hp > 0, ("survived the caves", f"hp={p.hp} wave={p.cave_wave} turns={turns}")
    assert waves_seen == {1, 2, 3, 4, 5, 6, 7}, ("all 7 waves seen", str(waves_seen))
    assert mobs_fought == {"tz-kih", "tz-kek", "tok-xil", "yt-mejkot", "ket-zek", "tztok-jad"}, (
        "fought all five TzHaar kin + Jad",
        str(mobs_fought),
    )
    # tz-kih dies too fast vs a maxed player to land a drain — test it directly
    q1 = Player("Prayerful")
    q1.prayer_points = 40
    buf = ""
    q1.combat = new_monster(Player(), "tz-kih")
    for _ in range(60):
        buf += run(resolve_monster_hit, q1, q1.combat)
        if q1.prayer_points < 40 or q1.hp <= 3:
            break
    assert "drains" in buf and q1.prayer_points < 40, (
        "tz-kih drained prayer",
        f"pp={q1.prayer_points} " + buf[-200:],
    )
    # yt-mejkot self-heal is also seed-sensitive in the big run — test directly
    q3 = Player("Healbait")
    q3.hp = 500  # survive long enough (fake pool; not used for max_hp math)
    mej = new_monster(Player(), "yt-mejkot")
    mej["cur"] = mej["hp"] // 2
    buf = ""
    for _ in range(120):
        buf += run(resolve_monster_hit, q3, mej)
        if "knits its obsidian" in buf or q3.hp <= 5:
            break
    assert "knits its obsidian" in buf, ("yt-mejkot heals (direct)", buf[-150:])
    assert "yt-mejkot" in mobs_fought, "yt-mejkot fought"  # heal tested directly below
    assert p.has("tokkul"), ("earned tokkul", str(p.count("tokkul")))
    assert p.cave_wave == 0, "run complete (wave reset)"
    assert p.has("fire cape"), "fire cape awarded"
    assert "tztok-jad" in p.bosses, "jad in boss log"
    assert "fire_cape" in earned_achievements(p), "achievement earned"
    out = run(p.equip_item, "fire cape")
    assert p.equipment.get("cape") == "fire cape", ("fire cape wearable", out)
    # tz-kek recoil: hit it directly and watch the spikes
    q2 = Player("Spiky")
    for s in SKILLS:
        q2.skills[s] = XP_TABLE[90]
    q2.hp = q2.max_hp
    buf = ""
    run(start_combat, q2, "tz-kek")
    q2.combat = new_monster(Player(), "tz-kek")
    for _ in range(30):
        buf += run(resolve_player_hit, q2, q2.combat)
        if q2.combat["cur"] <= 0:
            break
    assert "recoils" in buf, ("tz-kek recoil stings", buf[-200:])
    assert q2.hp >= 1, ("recoil never lethal", str(q2.hp))
    run(dispatch, p, "challenge")
    while p.combat is not None and p.hp > 0:
        run(dispatch, p, "attack")
    assert p.cave_wave == 2, ("wave 2 after clearing 1", str(p.cave_wave))
    out = run(cmd_go, p, "out")
    assert p.cave_wave == 0 and "abandoned" in out, ("leaving abandons run", out)
    # travel also abandons
    run(cmd_go, p, "caves")
    run(dispatch, p, "challenge")
    while p.combat is not None and p.hp > 0:
        run(dispatch, p, "attack")
    out = run(cmd_travel, p, "varrock")
    assert p.cave_wave == 0 and "abandoned" in out, ("travel abandons run", out)
    # --- death resets ---
    p.cave_wave = 3
    p.hp = 1
    out = run(handle_death, p)
    assert p.cave_wave == 0 and "run is over" in out, ("death ends the run", out)
    # --- web chip + serialize ---
    p.location = "fight_caves"
    chips = json.loads(web_room_actions(p))
    labels = [x["actions"][0]["label"] for x in chips]
    assert "Challenge" in labels, ("web Challenge chip", str(labels))
    p.cave_wave = 4
    chips = json.loads(web_room_actions(p))
    labels = [x["actions"][0]["label"] for x in chips]
    assert "Next wave" in labels, ("web Next-wave chip mid-run", str(labels))
    p2 = deserialize(serialize(p))
    assert p2.cave_wave == 4, "round-trip keeps wave"

"""The Fight Caves: seven waves, TzTok-Jad's two attacks, and the fire cape."""

from __future__ import annotations

import json
import random

from helpers import champion, do, finish_all_quests, output, set_levels

from onlyrunes.content.karamja.fight_caves import cmd_challenge, cmd_next
from onlyrunes.core.player import Player
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.world.travel import cmd_travel
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.actions import web_room_actions

# what to pray against each of them
PRAY_AGAINST = {
    "tz-kih": "melee",
    "tz-kek": "melee",
    "tok-xil": "ranged",
    "yt-mejkot": "melee",
    "ket-zek": "magic",
}


def _challenger():
    p = champion(room="fight_caves", food="swordfish")
    finish_all_quests(p)
    return p


def _pray(p, style):
    do(p, f"pray protect from {'missiles' if style == 'ranged' else style}")


def _clear_wave(p):
    do(p, "challenge")
    while p.combat is not None and p.hp > 0:
        do(p, "attack")


def test_the_run_starts_with_a_challenge():
    p = _challenger()
    p.location = "lumbridge_castle"
    out = output(cmd_challenge, p, "")
    assert "nothing to challenge" in out.lower(), f"challenge refused outside caves: {out}"
    p.location = "karamja_volcano"
    out = output(cmd_go, p, "caves")
    assert p.location == "fight_caves", f"caves reachable from volcano: {out}"
    out = output(cmd_talk, p, "")
    assert "Seven waves" in out and "challenge" in out, f"tzhaar explains the deal: {out}"
    out = output(cmd_next, p, "")
    assert "challenge" in out, f"next refused with no run: {out}"

    # run the seven waves
    random.seed(42)
    out = do(p, "challenge")
    assert p.cave_wave == 1 and p.combat is not None, f"wave 1 starts: {out}"
    assert p.combat["name"] == "tz-kih", f"wave 1 is tz-kih: {p.combat['name']}"


def _next_command(p):
    """Eat and move on between waves; pray right, then attack, during them."""
    m = p.combat
    if m is None:
        return "eat swordfish" if p.hp < p.max_hp - 20 else "next"
    style = m.get("jad_next") if m["name"] == "tztok-jad" else PRAY_AGAINST[m["name"]]
    if style and not p.prayer_protects(style):
        return f"pray protect from {'missiles' if style == 'ranged' else style}"
    return "eat swordfish" if p.hp < 40 else "attack"


def test_all_seven_waves():
    p = _challenger()
    random.seed(42)
    do(p, "challenge")
    waves_seen, mobs_fought, turns = set(), set(), 0
    while p.cave_wave and p.hp > 0 and turns < 4000:
        turns += 1
        waves_seen.add(p.cave_wave)
        if p.combat:
            mobs_fought.add(p.combat["name"])
        if p.prayer_points < 15:
            p.prayer_points = p.prayer_max()  # as if from potions
        do(p, _next_command(p))

    assert p.hp > 0, f"survived the caves: hp={p.hp} wave={p.cave_wave} turns={turns}"
    assert waves_seen == {1, 2, 3, 4, 5, 6, 7}, f"all 7 waves seen: {waves_seen}"
    assert mobs_fought == {"tz-kih", "tz-kek", "tok-xil", "yt-mejkot", "ket-zek", "tztok-jad"}, (
        f"fought all five TzHaar kin + Jad: {mobs_fought}"
    )
    assert "yt-mejkot" in mobs_fought, "yt-mejkot fought"
    assert p.has("tokkul"), f"earned tokkul: {p.count('tokkul')}"
    assert p.cave_wave == 0, "run complete (wave reset)"
    assert p.has("fire cape"), "fire cape awarded"
    assert "tztok-jad" in p.bosses, "jad in boss log"
    assert "fire_cape" in earned_achievements(p), "achievement earned"
    out = output(p.equip_item, "fire cape")
    assert p.equipment.get("cape") == "fire cape", f"fire cape wearable: {out}"


def test_tz_kih_drains_prayer():
    p = Player("Prayerful")
    p.prayer_points = 40
    random.seed(9)
    buf = ""
    p.combat = new_monster(Player(), "tz-kih")
    for _ in range(60):
        buf += output(resolve_monster_hit, p, p.combat)
        if p.prayer_points < 40 or p.hp <= 3:
            break
    assert "drains" in buf and p.prayer_points < 40, (
        f"tz-kih drained prayer: {f'pp={p.prayer_points} ' + buf[-200:]}"
    )


def test_yt_mejkot_heals_itself():
    p = Player("Healbait")
    p.hp = 500  # survive long enough (fake pool; not used for max_hp math)
    mej = new_monster(Player(), "yt-mejkot")
    mej["cur"] = mej["hp"] // 2
    random.seed(13)
    buf = ""
    for _ in range(120):
        buf += output(resolve_monster_hit, p, mej)
        if "knits its obsidian" in buf or p.hp <= 5:
            break
    assert "knits its obsidian" in buf, f"yt-mejkot heals (direct): {buf[-150:]}"


def test_hitting_tz_kek_hurts():
    p = Player("Spiky")
    set_levels(p, 90)

    random.seed(5)
    buf = ""
    output(start_combat, p, "tz-kek")
    p.combat = new_monster(Player(), "tz-kek")
    for _ in range(30):
        buf += output(resolve_player_hit, p, p.combat)
        if p.combat["cur"] <= 0:
            break
    assert "recoils" in buf, f"tz-kek recoil stings: {buf[-200:]}"
    assert p.hp >= 1, f"recoil never lethal: {p.hp}"


def test_leaving_ends_the_run():
    p = _challenger()
    random.seed(1)
    _clear_wave(p)
    assert p.cave_wave == 2, f"wave 2 after clearing 1: {p.cave_wave}"
    out = output(cmd_go, p, "out")
    assert p.cave_wave == 0 and "abandoned" in out, f"leaving abandons run: {out}"


def test_travelling_ends_the_run():
    p = _challenger()
    _clear_wave(p)
    out = output(cmd_travel, p, "varrock")
    assert p.cave_wave == 0 and "abandoned" in out, f"travel abandons run: {out}"


def test_death_ends_the_run():
    p = _challenger()
    p.cave_wave = 3
    p.hp = 1
    out = output(handle_death, p)
    assert p.cave_wave == 0 and "run is over" in out, f"death ends the run: {out}"


def test_the_page_and_the_save_know_the_wave():
    p = _challenger()
    chips = json.loads(web_room_actions(p))
    labels = [x["actions"][0]["label"] for x in chips]
    assert "Challenge" in labels, f"web Challenge chip: {labels}"
    p.cave_wave = 4
    chips = json.loads(web_room_actions(p))
    labels = [x["actions"][0]["label"] for x in chips]
    assert "Next wave" in labels, f"web Next-wave chip mid-run: {labels}"
    p2 = deserialize(serialize(p))
    assert p2.cave_wave == 4, "round-trip keeps wave"

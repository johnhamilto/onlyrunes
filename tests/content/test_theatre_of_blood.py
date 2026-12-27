"""The Theatre of Blood: six acts in three modes, its chest and its quest."""

from __future__ import annotations

import random
from collections import Counter

import pytest
from helpers import buttons, do, flat, kitted, output, player, send_flat
from tob_player import fight

from onlyrunes.content.theatre.raid import _ACTS, Theatre
from onlyrunes.content.theatre.rewards import JUSTICIAR, TOB_UNIQUES
from onlyrunes.core.tables import ITEMS, MONSTERS, ROOMS
from onlyrunes.systems.combat.attacks import soften
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements
from onlyrunes.systems.records.collection_log import log_pages
from onlyrunes.systems.records.guide import guide_lines
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")

#: how many different signs each boss shows, at least, in a fight long enough to see them
SIGNS_AT_LEAST = {
    "the maiden": 2,
    "pestilent bloat": 2,
    "nylocas vasilias": 0,  # his colour is the sign
    "sotetseg": 3,
    "xarpus": 3,
    "verzik vitur": 5,
}
#: what a wrong answer says
MISTAKES = (
    "boils under you",
    "crawlers reach her",
    "He sees you",
    "with you under his feet",
    "He drinks your",
    "catches you running",
    "wrong tile",
    "exhumed mend",
    "Acid pours back",
    "acid burns you",
    "lightning finds you",
    "goes off beside",
    "throws you across",
    "web holds you",
    "dark bursts over",
    "tornado takes you",
    "nylocas reach her",
)


def _guest(room="tob_lobby", stage="complete", **items):
    p = player(room, 99, **items)
    p.quests["theatre_of_blood"] = stage
    p.equipment.update(weapon="abyssal whip", body="bandos chestplate", legs="bandos tassets")
    p.attack_type = "slash"
    return p


def _play(p, mode, wise=True):
    """A whole run, all signs answered. Returns how many kinds of sign each boss showed."""
    send_flat(p, f"raid start {mode}")
    shown = {}
    for step, (boss, _act, _sight) in _ACTS.items():
        assert p.location == f"tob_{step}", f"{step}: {p.location}"
        signs, said = fight(p, boss, wise)
        assert step in p.raid["done"], f"{boss} falls: {said[-300:]}"
        slips = [words for words in MISTAKES if words in said]
        assert not (wise and slips), f"{boss}: the right answers avoid these: {slips}"
        shown[boss] = len(signs)
        if step != "verzik":
            send_flat(p, "go onward")
    return shown


def test_the_quest_and_the_six_acts():
    random.seed(4)
    p = _guest("port_phasmatys", "not_started", shark=5)
    p.quests.pop("theatre_of_blood")
    do(p, "go coast")
    assert p.location == "ver_sinhaza", "Ver Sinhaza reachable east of Phasmatys"
    do(p, "go theatre")
    out = do(p, "raid start")
    assert p.raid is None and "leave" in flat(out), f"theatre sealed before the quest: {out[-160:]}"
    do(p, "go out")
    out = do(p, "talk")
    assert quest_stage(p, "theatre_of_blood") == "maiden", f"the Lady starts the raid: {out[:200]}"
    do(p, "go theatre")
    send_flat(p, "raid start entry")
    assert p.location == "tob_maiden", "the theatre admits the raider"
    assert "the maiden" in room_monsters(p) and "verzik vitur" not in room_monsters(
        p, "tob_verzik"
    ), "only the Maiden is on stage now"
    assert send_flat(p, "go onward")[1]["failed"] and p.location == "tob_maiden", "curtain down"
    send_flat(p, "raid leave")
    before = p.skills["attack"]
    _play(p, "entry")
    assert quest_stage(p, "theatre_of_blood") == "complete", "Verzik falls, the Theatre is complete"
    assert p.has("scythe of vitur") and p.skills["attack"] - before >= 40000, (
        "scythe of vitur + big xp granted"
    )
    check_achievements(p)
    assert "final_boss" in p.achievements, "The Final Boss achievement"
    assert p.location == "tob_vault" and "claim" in buttons(p), "the chest waits"
    send_flat(p, "claim")
    send_flat(p, "go up")
    assert p.location == "tob_lobby" and p.raid is None, "swept back to the lobby after the show"
    do(p, "go out")
    out = do(p, "talk")
    assert "Come back anytime" in flat(out), (
        f"theatre replayable after completion (Lady welcomes back): {out[:160]}"
    )
    send_flat(p, "go theatre")
    send_flat(p, "raid start normal")
    assert "the maiden" in room_monsters(p), "and the Maiden is there again"


@pytest.mark.parametrize("stage", ["maiden", "xarpus", "verzik"])
def test_a_save_from_the_middle_of_the_old_quest_can_finish(stage):
    random.seed(1)
    p = player_from_json(player_to_json(_guest("tob_verzik", stage)))
    send_flat(p, "look")
    send_flat(p, "go leave")
    assert p.location == "tob_lobby", "the way out is open"
    _play(p, "entry")
    assert quest_stage(p, "theatre_of_blood") == "complete"


def test_reading_every_sign_in_normal_mode():
    random.seed(11)
    p = _guest()
    shown = _play(p, "normal")
    few = {boss: n for boss, n in shown.items() if n < SIGNS_AT_LEAST[boss]}
    assert not few, f"every boss showed its signs: {shown}"


def test_ignoring_the_signs_is_not_a_dead_end():
    random.seed(5)
    p = _guest()
    send_flat(p, "raid start normal")
    for step in ("bloat", "sotetseg", "xarpus", "verzik"):
        p.raid["done"] = list(_ACTS)[: list(_ACTS).index(step)]
        p.location = f"tob_{step}"
        fight(p, _ACTS[step][0], wise=False)
        assert step in p.raid["done"], step


def test_vasilias_only_minds_one_colour():
    p = _guest()
    m = new_monster(p, "nylocas vasilias")
    p.combat, m["cur"], m["hue"], m["defence"] = m, 100, "magic", -60
    random.seed(1)
    said = "".join(output(resolve_player_hit, p, m) for _ in range(8))
    assert m["cur"] > 100 and "He drinks your melee" in said, "the wrong style heals him"
    at, m["hue"] = m["cur"], "melee"
    for _ in range(8):
        output(resolve_player_hit, p, m)
    assert m["cur"] < at, "the right one does not"


def test_deaths_count_by_mode():
    for mode, limit in (("entry", None), ("normal", 3), ("hard", 1)):
        p = _guest(shark=3)
        send_flat(p, f"raid start {mode}")
        for death in range(1, 5):
            send_flat(p, "fight the maiden")
            p.hp, p.autoeat, p.combat["max_hit"], p.combat["attack"] = 1, False, 10**4, 10**6
            p.combat["n"] = 0
            send_flat(p, "attack")
            assert p.combat is None and p.count("shark") == 3, f"{mode}: things kept"
            if death == limit:
                assert p.raid is None and p.location == "tob_lobby", f"{mode} ends at {limit}"
                break
            assert p.location == "tob_maiden" and p.raid["deaths"] == death, f"{mode}: {death}"
        assert limit or p.raid, "entry never ends"


def test_what_the_chest_gives():
    kind = Theatre()
    run = {"points": 7000, "deaths": 0, "level": 1, "inv": []}
    assert kind.unique_chance(run) == 0.11, "11% without a death"
    assert kind.unique_chance(run | {"points": 5600}) == pytest.approx(0.088), "less after one"
    assert kind.unique_chance(run | {"inv": ["hard"]}) == 0.13 and not kind.unique_chance(
        run | {"inv": ["entry"]}
    ), "13% in hard, none in entry"
    assert kind.loot_size(run | {"inv": ["hard"]}) == pytest.approx(1.15 * kind.loot_size(run))
    assert sum(TOB_UNIQUES.values()) == 19 and TOB_UNIQUES["scythe of vitur"] == 1
    assert not {item for item, *_ in MONSTERS["verzik vitur"]["drops"]} & set(TOB_UNIQUES), (
        "only the chest gives them"
    )
    page = log_pages()["theatre of blood"]
    assert set(page["items"]) == set(TOB_UNIQUES), "its page"
    guide = guide_lines("ghrazi rapier")
    assert "Theatre of Blood" in str(guide), f"the guide knows: {guide}"


def test_a_unique_from_the_chest(monkeypatch):
    random.seed(8)
    monkeypatch.setattr(Theatre, "unique_chance", lambda _kind, _run: 1)
    got = Counter()
    for _ in range(300):
        p = _guest("tob_vault")
        p.raid = {"raid": "tob", "stages": [], "inv": [], "level": 1, "done": list(_ACTS)}
        p.raid |= {"deaths": 0, "points": 7000, "loot": "waiting"}
        send_flat(p, "claim")
        assert send_flat(p, "claim")[1]["failed"], "once"
        got.update(i for i in p.inventory if i in TOB_UNIQUES)
    assert set(got) == set(TOB_UNIQUES) and got.total() == 300
    assert got.most_common(1)[0][0] == "avernic defender hilt", f"the hilt most of all: {got}"


def test_the_hilt_makes_the_defender():
    p = _guest(avernic_defender_hilt=1)
    assert send_flat(p, "craft avernic defender")[1]["failed"], "a dragon defender too"
    p.add("dragon defender")
    send_flat(p, "craft avernic defender")
    assert p.inventory == {"avernic defender": 1}, p.inventory


def test_the_sanguinesti_staff():
    p = _guest("cow_field", blood_rune=400)
    p.equipment["weapon"], p.style, p.hp = "sanguinesti staff", "magic", 10
    m = new_monster(p, "cow")
    m["hp"] = m["cur"] = 10**4
    assert player_attack(p, m)[3] == 33, "a third of 99 Magic"
    random.seed(2)
    said = "".join(output(resolve_player_hit, p, m) for _ in range(40))
    assert "The staff drinks" in said and p.hp > 10, "it heals"
    assert p.count("blood rune") == 400 - 41 * 2, "two runes a cast"


def test_justiciar_softens_hits():
    p = _guest()
    assert soften(p, "slash", 40) == 40
    p.equipment.update(zip(("head", "body", "legs"), JUSTICIAR, strict=True))
    bonus = p.equip_bonus("dslash")
    assert soften(p, "slash", 40) == 40 - round(40 * bonus / 3000) < 40, "all three pieces"
    p.equipment["head"] = None
    assert soften(p, "slash", 40) == 40, "not two"


def test_no_stage_traps_you():
    for step in _ACTS:
        room = f"tob_{step}"
        assert ROOMS[room]["exits"]["leave"] == "tob_lobby", f"{room} has an exit (no soft-lock)"


def _best(stat, fits):
    """The item with the most of a stat among those that fit."""
    worn = {i: d["equip"] for i, d in ITEMS.items() if d.get("equip")}
    return max((i for i in worn if fits(worn[i])), key=lambda i: worn[i].get(stat, 0))


def test_its_gear_is_the_best():
    assert _best("aslash", lambda e: e.get("two_handed")) == "scythe of vitur", (
        "scythe of vitur is slash BIS (2h)"
    )
    assert _best("str", lambda e: e["slot"] == "body") == "torva platebody", (
        "torva platebody is body BIS"
    )


def test_the_scythe_can_be_wielded():
    g = kitted()
    g.add("scythe of vitur")
    out = do(g, "equip scythe of vitur")
    assert g.equipment.get("weapon") == "scythe of vitur", f"scythe equips at 80/80: {out[:120]}"

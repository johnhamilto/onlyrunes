"""The Fremennik Trials: the draugen, a lyre, a feast; then the boat to Waterbirth."""

from __future__ import annotations

from helpers import champion, do, fight, kitted, output, settle

from onlyrunes.content.fremennik.rellekka import _FREM_NAMES
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, MONSTERS, REGIONS, ROOMS, SHOPS, TRAVEL_HUBS
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def test_the_province_is_on_the_map():
    for rm in (
        "rellekka",
        "rock_crab_coast",
        "neitiznot",
        "waterbirth_island",
        "waterbirth_dungeon",
        "dks_lair",
    ):
        assert rm in ROOMS, f"room {rm} exists"
        assert REGIONS.get(rm) == "Fremennik", f"{rm} in Fremennik region"
    assert ROOMS["seers_village"]["exits"].get("north") == "rellekka", "seers' road north"
    assert TRAVEL_HUBS.get("rellekka") == "rellekka", "rellekka travel hub"
    assert "dagannoth" in DURADEL_TARGETS, "dagannoth on duradel's list"
    assert "helm of neitiznot" in SHOPS["neitiznot"], "neitiznot shop sells the helm"


def test_the_quest():
    p = champion(room="rellekka", food="swordfish")
    out = output(cmd_go, p, "sail")
    assert p.location == "rellekka" and "Fremennik Trials" in out, f"sail refused pre-quest: {out}"

    # the trials, honestly
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "hunt", f"quest starts at hunt: {out}"
    assert "the draugen" in room_monsters(p, "rock_crab_coast"), "draugen spawned on the coast"
    # save/load mid-hunt: the draugen derives from quest state, no respawn code
    blob = player_to_json(p)
    p = player_from_json(blob)
    assert (
        "the draugen" in room_monsters(p, "rock_crab_coast")
        and "the draugen" not in ROOMS["rock_crab_coast"]["monsters"]
    ), "draugen respawns on load"
    p.location = "rock_crab_coast"
    won, _ = fight(p, "the draugen")
    assert won and quest_stage(p, "fremennik_trials") == "hunted", "draugen slain"
    assert "the draugen" not in room_monsters(p, "rock_crab_coast"), "draugen despawned"
    p.location = "rellekka"
    do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "lyre", "song trial assigned"
    out = do(p, "talk olaf")
    assert "maple" in out.lower() and not p.has("lyre"), f"olaf refuses without materials: {out}"
    p.add("maple logs")
    p.add("ball of wool", 2)
    out = do(p, "talk olaf")
    assert (
        p.has("lyre")
        and not p.has("maple logs")
        and p.count("ball of wool") == 0
        and quest_stage(p, "fremennik_trials") == "song"
    ), f"lyre crafted, mats consumed: {out}"
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "feast", f"performance moves to feast: {out}"
    stash = p.count("swordfish")
    p.take("swordfish", stash)  # pockets empty for the refusal check
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "feast", (
        f"feast refused without fish (fish kept): {out}"
    )
    p.add("swordfish", stash)
    qp0 = quest_points(p)
    xp0 = p.skills["fishing"]
    fish0 = p.count("swordfish")
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "complete", f"trials complete: {out}"
    assert quest_points(p) == qp0 + 3, "3 quest points"
    assert p.skills["fishing"] > xp0, "xp awarded"
    assert p.count("swordfish") == fish0 - 3, "exactly 3 swordfish eaten"
    assert any(n.upper() in out for n in _FREM_NAMES), f"fremennik name announced: {out[-300:]}"
    out = output(cmd_go, p, "sail")
    assert p.location == "waterbirth_island", f"waterbirth open after trials: {out}"
    settle(p)


def test_the_journal_says_where_it_starts():
    q = kitted(level=85)
    out = output(cmd_quests, q, "")
    assert "Fremennik Trials" in out, "journal lists the trials"
    assert "start: Brundt the Chieftain" in out, "journal shows the start hint"


def test_the_goals_after_it():
    q = kitted(level=85)
    q.kills = 500
    for k in ALL_QUESTS:
        q.quests[k] = "complete"
    q.barrows_loots = 3
    q.add("rune defender")
    q.bosses = [
        "obor",
        "tztok-jad",
        "general graardor",
        "kree'arra",
        "k'ril tsutsaroth",
        "commander zilyana",
        "kalphite queen",
    ]
    g = next_goal(q)
    assert "Waterbirth" in g, f"goal points at the Kings: {g}"
    q.bosses += [
        "dagannoth rex",
        "dagannoth prime",
        "dagannoth supreme",
        "tzkal-zuk",
        "the nightmare",
        "callisto",
        "venenatis",
        "vet'ion",
        "corporeal beast",
        "vorkath",
        "crystalline hunllef",
        "nex",
        "verzik vitur",
    ]
    q.quests["theatre_of_blood"] = "complete"
    g = next_goal(q)
    assert "99" in g, f"then the 99 chase: {g}"


def test_rock_crabs_suit_beginners():
    m = MONSTERS["rock crab"]
    assert m["hp"] == 50 and m["max_hit"] == 1, "crab stats (hp 50, maxhit 1)"
    lo = Player("Low")
    lo.members = True
    lo.location = "rock_crab_coast"
    won, _ = fight(lo, "rock crab", limit=300)
    assert won, f"fresh character can farm crabs: hp={lo.hp}"


def test_the_helm_of_neitiznot_is_earned():
    ph = champion()
    ph.add("helm of neitiznot")
    ph.quests.pop("fremennik_trials", None)
    out = output(ph.equip_item, "helm of neitiznot", True)
    assert ph.equipment.get("head") != "helm of neitiznot", f"helm refused pre-quest: {out}"
    ph.quests["fremennik_trials"] = "complete"
    output(ph.equip_item, "helm of neitiznot", True)
    assert ph.equipment.get("head") == "helm of neitiznot", "helm worn post-quest"


def test_the_save_keeps_it():
    ps = champion()
    ps.quests["fremennik_trials"] = "complete"
    ps.add("seers ring")
    ps.bosses = ["dagannoth rex"]
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert (
        ps2.quests.get("fremennik_trials") == "complete"
        and ps2.has("seers ring")
        and "dagannoth rex" in ps2.bosses
    ), "quest + ring + boss survive save"

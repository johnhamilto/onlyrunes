"""Tombs of Amascut: the quest, invocations, a whole raid, deaths, rules and treasure."""

from __future__ import annotations

import itertools
import random

import pytest
from helpers import buttons, captured, player, send_flat
from toa_solver import solve

from onlyrunes.content.art import tombs_of_amascut as art
from onlyrunes.content.toa import raid
from onlyrunes.content.toa.beneath_cursed_sands import _DIAL, talk_maisa
from onlyrunes.content.toa.raid import toa_level
from onlyrunes.content.toa.rewards import TOA_UNIQUES
from onlyrunes.content.toa.state import TOA_PATHS, toa
from onlyrunes.content.toa.wardens import _SLAMS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.specials import spec_cost
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.collection_log import log_pages
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")

# what it says when a sign was answered wrongly
MISTAKES = (
    "throws you",
    "bursts for",
    "takes every",
    "burst around",
    "rolls over you",
    "shockwave hits",
    "rock hits you",
    "burns you",
    "drags you",
    "ROAR throws",
    "jaws close",
    "Lightning burns",
    "drink your light",
)
SIGNS_AT_LEAST = {"zebak": 3, "akkha": 3, "ba-ba": 4, "kephri": 2}


def _raider(room="toa_lobby", level=99, invocations=(), **items):
    p = player(room, level, **items)
    p.quests["beneath_cursed_sands"] = "complete"
    p.equipment.update(weapon="guthan's warspear", body="bandos chestplate", legs="bandos tassets")
    p.attack_type = "stab"
    p.raids["toa"] = {"clears": 0, "best": -1, "inv": list(invocations)}
    return p


def test_the_quest():
    p = _raider("sophanem", 61)
    p.quests["beneath_cursed_sands"] = "not_started"
    assert "agility 62" in captured(talk_maisa, p)[1], "needs agility 62"
    p.skills["agility"] = XP_TABLE[62]
    captured(talk_maisa, p)
    p.location = "jaltevas"
    assert "menaphite akh" in room_monsters(p), "the akh waits"
    assert send_flat(p, "go pyramid")[1]["failed"] or p.location == "jaltevas", "sealed"
    assert send_flat(p, "dial " + _DIAL)[1]["failed"], "no dials yet"
    captured(on_kill, p, "menaphite akh")
    fit = [
        "".join(map(str, c))
        for c in itertools.product(range(10), repeat=3)
        if c[0] * 2 + c[1] == 11 and c[1] + c[2] == 8 and c[2] - c[0] == 1
    ]
    assert fit == [_DIAL], f"one code fits: {fit}"
    send_flat(p, "dial " + _DIAL)
    send_flat(p, "go pyramid")
    assert p.location == "toa_lobby", "inside"


def test_invocations_and_supplies():
    p = _raider()
    send_flat(p, "invoke insanity")
    assert set(toa(p)["inv"]) == {"overclocked", "insanity"}, "insanity brings overclocked"
    send_flat(p, "invoke overclocked")
    assert toa(p)["inv"] == [], "and leaves with it"
    send_flat(p, "invoke softcore")
    send_flat(p, "invoke hardcore")
    assert toa(p)["inv"] == ["hardcore run"] and toa_level(toa(p)["inv"]) == 25, "one per group"
    p.inventory = {"shark": 20, "super restore": 9}
    assert send_flat(p, "raid start")[1]["failed"] and not p.raid, "29 supplies are too many"
    p.inventory["shark"] = 19
    send_flat(p, "raid start")
    assert p.location == "toa_nexus" and p.raid["level"] == 25, "28 are fine"
    assert send_flat(p, "invoke none")[1]["failed"] and p.raid["inv"] == ["hardcore run"], (
        "no changing it inside"
    )
    assert send_flat(p, "go wardens")[1]["failed"] and p.location == "toa_nexus", (
        "the Wardens are shut"
    )


def _right_answer(m):
    if m.get("roar"):
        return "jug" if m["roar"]["jugs"] < m["roar"]["need"] else "hide"
    return next(iter(m["tell"]["safe"])) or "attack"


def _wise_command(m):
    """Answer the sign; else step out of Ba-Ba's slam; else attack."""
    if m.get("tell"):
        return _right_answer(m)
    zone = _SLAMS[m["slam"] % 3] if m.get("always") else None
    if zone and m["pos"] == zone:
        return next(z for z in _SLAMS if z != zone)
    return "attack"


def _fight(p, boss, wise=True):
    """Play through the buttons; wise players answer every sign. The signs it showed."""
    send_flat(p, "fight " + boss)
    signs = set()
    for _ in range(900):
        m = p.combat
        if not m:
            break
        p.hp, p.prayer_points = p.max_hp, 99
        tell = m.get("tell")
        if tell:
            signs.add(tell["ask"].split(":")[0][:22])
            offered = buttons(p)
            assert all(c in offered for _l, c in tell["choices"]), (
                f"every answer has a button: {tell}"
            )
        text, _reply = send_flat(p, _wise_command(m) if wise else "attack")
        if tell and wise:
            assert not any(words in text for words in MISTAKES), (
                f"{boss}: the right answer avoids it: {text[-300:]}"
            )
    return signs


def _clear_path(p, path, boss):
    """Solve the puzzle with the page's buttons, then beat the boss."""
    send_flat(p, "go " + path)
    assert boss not in room_monsters(p) and path in p.raid["puzzle"], f"{boss} waits for the puzzle"
    for line in solve(p, path):
        assert line in buttons(p), f"button: {line}: {buttons(p)}"
        send_flat(p, line)
    assert path in p.raid["solved"], f"{path} solved: {p.raid}"
    kinds = _fight(p, boss)
    assert path in p.raid["done"] and p.location == "toa_nexus", (
        f"{boss} beaten: {(p.location, kinds)}"
    )
    assert len(kinds) >= SIGNS_AT_LEAST[boss], f"{boss} showed its signs: {kinds}"


def test_a_whole_raid_reading_the_signs(monkeypatch):
    random.seed(7)
    p = _raider(shark=5)
    send_flat(p, "raid start")
    for path, boss in TOA_PATHS.items():
        _clear_path(p, path, boss)
    assert p.count("honey locust") == 24 and p.count("ambrosia") == 4, f"supplies: {p.inventory}"
    p = player_from_json(player_to_json(p))
    assert p.raid and len(p.raid["done"]) == 4, "a raid survives a save"
    send_flat(p, "go wardens")
    kinds = _fight(p, "the wardens")
    assert p.location == "toa_vault" and toa(p)["clears"] == 1, (
        f"the Wardens fall: {(p.location, kinds)}"
    )
    assert send_flat(p, "go up")[1]["failed"] and p.location == "toa_vault", (
        "the vault holds you until you claim"
    )
    monkeypatch.setattr(raid.Tombs, "unique_chance", lambda _kind, _run: 1)
    send_flat(p, "claim")
    got = [i for i in p.inventory if i in TOA_UNIQUES]
    assert len(got) == 1 and got[0] in p.log_first, f"one treasure, logged: {p.inventory}"
    assert send_flat(p, "claim")[1]["failed"], "once"
    send_flat(p, "go up")
    assert p.raid is None and not p.has("honey locust"), (
        f"outside: raid over, dust gone: {p.inventory}"
    )
    assert "tombs of amascut" in log_pages() and "boss pets" in log_pages(), (
        "the page is in the log"
    )


def test_ignoring_the_signs_is_not_a_dead_end():
    p = _raider()
    send_flat(p, "raid start")
    p.raid["solved"], p.location = list(TOA_PATHS), "toa_apmeken"
    _fight(p, "ba-ba", wise=False)
    assert "apmeken" in p.raid["done"], "ignoring signs is not a dead end"


def _die_to_akkha(p):
    send_flat(p, "raid start")
    p.raid["solved"], p.location = ["het"], "toa_het"
    p.raid["points"] = 1000
    send_flat(p, "fight akkha")
    p.hp, p.autoeat, p.combat["max_hit"], p.combat["attack"] = 1, False, 10**4, 10**6
    send_flat(p, "attack")
    assert p.combat is None and p.hp == 99, f"death: {(p.location, p.raid)}"
    assert p.count("shark") == 3, "things kept"


def test_a_death_costs_points():
    p = _raider(shark=3)
    _die_to_akkha(p)
    assert p.location == "toa_nexus" and p.raid["deaths"] == 1 and p.raid["points"] == 800, (
        f"death, limit False: {(p.location, p.raid)}"
    )


def test_a_hardcore_death_ends_the_raid():
    p = _raider(invocations=("hardcore run",), shark=3)
    _die_to_akkha(p)
    assert p.location == "toa_lobby" and p.raid is None, (
        f"death, limit True: {(p.location, p.raid)}"
    )


def test_a_teleport_ends_the_raid():
    p = _raider(law_rune=5, air_rune=9, fire_rune=9)
    send_flat(p, "raid start")
    send_flat(p, "cast varrock teleport")
    send_flat(p, "raid")
    assert p.location == "varrock_square" and p.raid is None, "a teleport ends the raid"


def test_a_diet_and_draining_specials():
    p = _raider(invocations=("on a diet", "overly draining"), shark=3)
    send_flat(p, "raid start")
    p.hp = 20
    assert (
        send_flat(p, "eat shark")[1]["failed"] and p.count("shark") == 3 and not foods_carried(p)
    ), "no food on a diet"
    assert spec_cost(p, {"cost": 25}) == 100, "specials cost it all"


def test_auto_fights_and_skipping_puzzles_come_later():
    p = _raider(invocations=("ancient haste",))
    p.unlocks = ["auto boss"]
    send_flat(p, "raid start")
    assert "10 times" in boss_auto_block(p, "akkha"), "no auto before ten"
    toa(p).update(clears=10, best=5)
    assert "beaten (5)" in boss_auto_block(p, "akkha"), "nor above your best"
    toa(p)["best"] = 10
    assert boss_auto_block(p, "akkha") is None, "then yes"
    send_flat(p, "go het")
    send_flat(p, "solve")
    assert "het" in p.raid["solved"], "and puzzles can be skipped"


def test_the_shadow():
    p = _raider("cow_field", soul_rune=2, chaos_rune=5)
    p.equipment.update(weapon="tumeken's shadow", amulet="occult necklace")
    p.style = "magic"
    m = new_monster(Player(), "cow")
    bare = ITEMS["occult necklace"]["equip"].get("mdmg", 0)
    atk = captured(player_attack, p, m)[0]
    assert atk[3] == int(34 * (1 + bare * 3 / 100)) and not p.inventory, (
        f"the shadow triples magic damage: {(atk, bare)}"
    )
    assert captured(player_attack, p, m)[0] is None, "no runes, no cast"


def test_the_fang():
    p = _raider("cow_field")
    p.equipment["weapon"] = "osmumten's fang"
    m = new_monster(Player(), "cow")
    m["cur"] = m["hp"] = 10**6
    top = player_attack(p, m)[3]
    hits = []
    for _ in range(300):
        was = m["cur"]
        captured(resolve_player_hit, p, m)
        if was > m["cur"]:
            hits.append(was - m["cur"])
    assert int(top * 0.15) <= min(hits) and max(hits) <= int(top * 0.85), (
        f"the fang hits 15% to 85%: {(min(hits), max(hits), top)}"
    )


def test_art_fits_a_phone():
    pictures = {name: text for name, text in vars(art).items() if name.isupper()}
    for name, text in pictures.items():
        if isinstance(text, str):
            assert max(map(len, text.split("\n"))) <= 42, f"{name} width"

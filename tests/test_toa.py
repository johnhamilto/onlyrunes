"""Tombs of Amascut: the quest, the puzzles, every sign and its answer, deaths, loot."""

import contextlib
import io
import itertools
import json

import pytest

from onlyrunes.content.toa.beneath_cursed_sands import _DIAL, talk_maisa
from onlyrunes.content.toa.puzzles import (
    _WATER_SETS,
    _baboon_worlds,
    _light_path,
    _new_baboons,
    _new_light,
    _new_tiles,
    _press,
)
from onlyrunes.content.toa.raid import unique_chance, toa_level
from onlyrunes.content.toa.rewards import TOA_UNIQUES
from onlyrunes.content.toa.state import TOA_PATHS, toa
from onlyrunes.content.toa.wardens import _SLAMS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.specials import spec_cost
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import ACHIEVEMENTS
from onlyrunes.systems.records.collection_log import log_pages
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.api import player_from_json, player_to_json, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room="toa_lobby", level=99, inv=(), **items):
    p = Player("T")
    p.members, p.location, p.seen = True, room, set(ROOMS)
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp, p.prayer_points, p.achievements = p.max_hp, p.prayer_max(), list(ACHIEVEMENTS)
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    p.quests["beneath_cursed_sands"] = "complete"
    p.equipment.update(weapon="guthan's warspear", body="bandos chestplate", legs="bandos tassets")
    p.attack_type, p.toa = "stab", {"clears": 0, "best": -1, "inv": list(inv)}
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return " ".join(strip_ansi(o["text"]).split()), o


def quiet(f, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        r = f(*args)
    return r, strip_ansi(out.getvalue())


def buttons(p):
    return [x["cmd"] for e in json.loads(web_room_actions(p)) for x in e["actions"]]


def solve(p, path):
    z = p.raid["puzzle"][path]
    if path == "het":
        for combo in itertools.product((0, 1), repeat=6):
            t = json.loads(json.dumps(z))
            for n, c in zip(t["mirrors"], combo):
                if c:
                    t["mirrors"][n][2] = "/" if t["mirrors"][n][2] == "\\" else "\\"
            if _light_path(t)[1] == t["seal"]:
                return [f"turn {n}" for n, c in zip(t["mirrors"], combo) if c]
    if path == "scabaras":
        for r in range(10):
            for c in itertools.combinations(range(9), r):
                t = {"lit": list(z["lit"])}
                for n in c:
                    _press(t, n)
                if all(t["lit"]):
                    return [f"press {n + 1}" for n in c]
    if path == "apmeken":
        return ["accuse " + _baboon_worlds(z)[0]]
    start, seen, todo = (0, 0), {(0, 0): []}, [(0, 0)]
    S, B = z["size"]["small"], z["size"]["big"]
    for s, b in todo:
        if z["goal"] in (s, b):
            return seen[s, b] + ["water"]
        for cmd, t in (
            ("fill small", (S, b)),
            ("fill big", (s, B)),
            ("empty small", (0, b)),
            ("empty big", (s, 0)),
            ("pour small", (s - min(s, B - b), b + min(s, B - b))),
            ("pour big", (s + min(b, S - s), b - min(b, S - s))),
        ):
            if t not in seen:
                seen[t] = seen[s, b] + [cmd]
                todo.append(t)


def fight(p, boss, wise=True):
    """Play through the buttons. Wise: answer every sign from the game's own record."""
    run(p, "fight " + boss)
    kinds = set()
    for _ in range(900):
        m = p.combat
        if not m:
            break
        p.hp, p.prayer_points = p.max_hp, 99
        tell = m.get("tell")
        if tell:
            kinds.add(tell["ask"].split(":")[0][:22])
            offered = buttons(p)
            assert all(c in offered for _l, c in tell["choices"]), (
                "every answer has a button",
                tell,
            )
            if m.get("roar"):
                line = "jug" if m["roar"]["jugs"] < m["roar"]["need"] else "hide"
            else:
                line = next(iter(tell["safe"])) or "attack"
            before = p.max_hp
            t, _o = run(p, line if wise else "attack")
            big = [
                w
                for w in (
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
                if w in t
            ]
            assert not (wise and big), (f"{boss}: the right answer avoids it", t[-300:])
            continue
        if m.get("always") and wise:
            zone = _SLAMS[m["slam"] % 3]
            if m["pos"] == zone:
                run(p, next(z for z in _SLAMS if z != zone))
                continue
        run(p, "attack")
    return kinds


def test_the_quest():
    p = player("sophanem", 61)
    p.quests["beneath_cursed_sands"] = "not_started"
    assert "agility 62" in quiet(talk_maisa, p)[1], "needs agility 62"
    p.skills["agility"] = XP_TABLE[62]
    quiet(talk_maisa, p)
    p.location = "jaltevas"
    assert "menaphite akh" in room_monsters(p), "the akh waits"
    assert run(p, "go pyramid")[1]["failed"] or p.location == "jaltevas", "sealed"
    assert run(p, "dial " + _DIAL)[1]["failed"], "no dials yet"
    quiet(on_kill, p, "menaphite akh")
    fit = [
        "".join(map(str, c))
        for c in itertools.product(range(10), repeat=3)
        if c[0] * 2 + c[1] == 11 and c[1] + c[2] == 8 and c[2] - c[0] == 1
    ]
    assert fit == [_DIAL], ("one code fits", fit)
    run(p, "dial " + _DIAL)
    run(p, "go pyramid")
    assert p.location == "toa_lobby", "inside"
    # --- invocations ---
    run(p, "invoke insanity")
    assert set(toa(p)["inv"]) == {"overclocked", "insanity"}, "insanity brings overclocked"
    run(p, "invoke overclocked")
    assert toa(p)["inv"] == [], "and leaves with it"
    run(p, "invoke softcore")
    run(p, "invoke hardcore")
    assert toa(p)["inv"] == ["hardcore run"] and toa_level(toa(p)["inv"]) == 25, "one per group"
    p.inventory = {"shark": 20, "super restore": 9}
    assert run(p, "raid start")[1]["failed"] and not p.raid, "29 supplies are too many"
    p.inventory["shark"] = 19
    run(p, "raid start")
    assert p.location == "toa_nexus" and p.raid["level"] == 25, "28 are fine"
    assert run(p, "invoke none")[1]["failed"] and p.raid["inv"] == ["hardcore run"], (
        "no changing it inside"
    )
    assert run(p, "go wardens")[1]["failed"] and p.location == "toa_nexus", "the Wardens are shut"
    for _ in range(60):
        z = _new_light()
        names = list(z["mirrors"])
        keep = {n: v[2] for n, v in z["mirrors"].items()}
        ok = _light_path(z)[1] != z["seal"]
        found = False
        for combo in itertools.product("/\\", repeat=6):
            for n, g in zip(names, combo):
                z["mirrors"][n][2] = g
            found = found or _light_path(z)[1] == z["seal"]
        assert ok and found, ("light", keep)
        z = _new_tiles()
        lit = tuple(z["lit"])
        assert not all(lit) and any(
            all(_t["lit"])
            for _t in (
                (lambda t: ([_press(t, n) for n in c], t)[1])({"lit": list(lit)})
                for r in range(6)
                for c in itertools.combinations(range(9), r)
            )
        ), "tiles"
        z = _new_baboons()
        assert len(set(_baboon_worlds(z))) == 1, ("baboons", z)
    for small, big, goals in _WATER_SETS:
        seen, todo = {(0, 0)}, [(0, 0)]
        for s, b in todo:
            for t in (
                (small, b),
                (s, big),
                (0, b),
                (s, 0),
                (s - min(s, big - b), b + min(s, big - b)),
                (s + min(b, small - s), b - min(b, small - s)),
            ):
                if t not in seen:
                    seen.add(t)
                    todo.append(t)
        assert all(any(g in t for t in seen) for g in goals), f"water {small} {big}"


def test_a_whole_raid_by_hand_reading_the_signs():
    p = player(shark=5)
    run(p, "raid start")
    for path, boss in TOA_PATHS.items():
        run(p, "go " + path)
        assert boss not in room_monsters(p) and path in p.raid["puzzle"], (
            f"{boss} waits for the puzzle"
        )
        for line in solve(p, path):
            assert line in buttons(p), (f"button: {line}", buttons(p))
            run(p, line)
        assert path in p.raid["solved"], (f"{path} solved", p.raid)
        kinds = fight(p, boss)
        assert path in p.raid["done"] and p.location == "toa_nexus", (
            f"{boss} beaten",
            (p.location, kinds),
        )
        assert len(kinds) >= {"zebak": 3, "akkha": 3, "ba-ba": 4, "kephri": 2}[boss], (
            f"{boss} showed its signs",
            kinds,
        )
    assert p.count("honey locust") == 24 and p.count("ambrosia") == 4, ("supplies", p.inventory)
    p = player_from_json(player_to_json(p))
    assert p.raid and len(p.raid["done"]) == 4, "a raid survives a save"
    run(p, "go wardens")
    kinds = fight(p, "the wardens")
    assert p.location == "toa_vault" and toa(p)["clears"] == 1, (
        "the Wardens fall",
        (p.location, kinds),
    )
    assert run(p, "go up")[1]["failed"] and p.location == "toa_vault", (
        "the vault holds you until you claim"
    )
    real, unique_chance = unique_chance, lambda r: 1
    held = dict(p.inventory)
    run(p, "claim")
    got = [i for i in p.inventory if i in TOA_UNIQUES]
    assert len(got) == 1 and got[0] in p.log_first, ("one treasure, logged", p.inventory)
    unique_chance = real
    assert run(p, "claim")[1]["failed"], "once"
    run(p, "go up")
    assert p.raid is None and not p.has("honey locust"), (
        "outside: raid over, dust gone",
        p.inventory,
    )
    assert "tombs of amascut" in log_pages() and "boss pets" in log_pages(), (
        "the page is in the log"
    )


def test_held_enter_still_finishes_at_a_price():
    p = player()
    run(p, "raid start")
    p.raid["solved"], p.location = list(TOA_PATHS), "toa_apmeken"
    fight(p, "ba-ba", wise=False)
    assert "apmeken" in p.raid["done"], "ignoring signs is not a dead end"


def test_dying():
    for inv, over in (((), False), (("hardcore run",), True)):
        p = player(inv=inv, shark=3)
        run(p, "raid start")
        p.raid["solved"], p.location = ["het"], "toa_het"
        p.raid["points"] = 1000
        run(p, "fight akkha")
        p.hp, p.autoeat, p.combat["max_hit"], p.combat["attack"] = 1, False, 10**4, 10**6
        run(p, "attack")
        assert (
            p.combat is None
            and p.hp == 99
            and (
                p.location == "toa_lobby" and p.raid is None
                if over
                else p.location == "toa_nexus" and p.raid["deaths"] == 1 and p.raid["points"] == 800
            )
        ), (f"death, limit {over}", (p.location, p.raid))
        assert p.count("shark") == 3, "things kept"
    p = player(law_rune=5, air_rune=9, fire_rune=9)
    run(p, "raid start")
    run(p, "cast varrock teleport")
    run(p, "raid")
    assert p.location == "varrock_square" and p.raid is None, "a teleport ends the raid"


def test_rules():
    p = player(inv=("on a diet", "overly draining"), shark=3)
    run(p, "raid start")
    p.hp = 20
    assert run(p, "eat shark")[1]["failed"] and p.count("shark") == 3 and not foods_carried(p), (
        "no food on a diet"
    )
    assert spec_cost(p, {"cost": 25}) == 100, "specials cost it all"
    p = player(inv=("ancient haste",))
    p.unlocks = ["auto boss"]
    run(p, "raid start")
    assert "10 times" in boss_auto_block(p, "akkha"), "no auto before ten"
    p.toa.update(clears=10, best=5)
    assert "beaten (5)" in boss_auto_block(p, "akkha"), "nor above your best"
    p.toa["best"] = 10
    assert boss_auto_block(p, "akkha") is None, "then yes"
    run(p, "go het")
    run(p, "solve")
    assert "het" in p.raid["solved"], "and puzzles can be skipped"


def test_the_treasures():
    p = player("cow_field", soul_rune=2, chaos_rune=5)
    p.equipment.update(weapon="tumeken's shadow", amulet="occult necklace")
    p.style = "magic"
    m = new_monster(Player(), "cow")
    bare = ITEMS["occult necklace"]["equip"].get("mdmg", 0)
    atk = quiet(player_attack, p, m)[0]
    assert atk[3] == int(34 * (1 + bare * 3 / 100)) and not p.inventory, (
        "the shadow triples magic damage",
        (atk, bare),
    )
    assert quiet(player_attack, p, m)[0] is None, "no runes, no cast"
    p.style, p.equipment["weapon"], p.attack_type = "melee", "osmumten's fang", "stab"
    m["cur"] = m["hp"] = 10**6
    top = player_attack(p, m)[3]
    hits = []
    for _ in range(300):
        was = m["cur"]
        quiet(resolve_player_hit, p, m)
        if was > m["cur"]:
            hits.append(was - m["cur"])
    assert int(top * 0.15) <= min(hits) and max(hits) <= int(top * 0.85), (
        "the fang hits 15% to 85%",
        (min(hits), max(hits), top),
    )


def test_art_fits_a_phone():
    for name, art in vars(a).items():
        if (
            isinstance(art, str)
            and name.isupper()
            and name.split("_")[0]
            in ("KEPHRI", "ZEBAK", "BABA", "AKKHA", "WARDEN", "OBELISK", "SIPHON", "CHEST", "EGGS")
        ):
            assert max(map(len, art.split("\n"))) <= 42, f"{name} width"

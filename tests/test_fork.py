"""Batch smithing, leading 'all' and the Look Up data."""

import contextlib
import io
import json
import os
import random

from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS, ITEMS, MONSTERS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.equipment import cmd_equip
from onlyrunes.systems.combat.auto_gear import _two_handed, auto_kit
from onlyrunes.systems.combat.boss_access import SLAYER_UNLOCKS
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.quickfight import fight_auto
from onlyrunes.systems.skills.slayer_trips import _reachable, door_open
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.api import (
    enable_web,
    player_from_json,
    player_to_json,
    web_autostep,
    web_command,
)
from onlyrunes.web.lookup import web_lookup
from onlyrunes.web.suggest import _suggest, _suggest_chain, web_macros


def player(room, level=99, **inv):
    p = Player("T")
    p.location = room
    p.skills["smithing"] = XP_TABLE[level]
    for k, v in inv.items():
        p.inventory[k.replace("_", " ")] = v
    p.inventory["hammer"] = 1
    return p


def run(p, cmd):
    out = json.loads(web_command(p, cmd))
    text = out["text"]
    while out["auto"]:
        out = json.loads(web_autostep(p))
        text += out["text"]
    return strip_ansi(text)


def sug(p, text):
    r = _suggest(p, text)  # the unguarded version, so errors show
    assert "".join(s[0] for s in r["spans"]) == text, f"spans rejoin {text!r}"
    return r


def kinds(r):
    return [k for t, k in r["spans"] if t.strip()]


def failed(p, cmd):
    return json.loads(web_command(p, cmd))["failed"]


def chain(p, text):
    r = _suggest_chain(p, text)
    assert "".join(s[0] for s in r["spans"]) == text, f"chain spans rejoin {text!r}"
    return r


def auto(foe, room, n, food, lvl=70, off=False, kills=0):
    p = player(room)
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[lvl]
    p.hp = p.max_hp
    p.autoeat = not off
    p.inventory.clear()
    p.inventory.update(food)
    p.equipment["weapon"] = "dragon scimitar"
    p.equipment["body"] = "rune platebody"
    p.kill_log = {foe: kills}
    p.unlocks = ["auto boss"]
    out = json.loads(web_command(p, f"fight {foe} {n}"))
    text = out["text"]
    while out["auto"]:
        out = json.loads(web_autostep(p))
        text += out["text"]
    return p, text


def cmd(p, line):
    out = json.loads(web_command(p, line))
    text = out["text"]
    while out["auto"]:
        out = json.loads(web_autostep(p))
        text += out["text"]
    return strip_ansi(text), out.get("failed")


def kit(foe):
    with contextlib.redirect_stdout(io.StringIO()):
        auto_kit(p, new_monster(Player(), foe))


def test_fork():
    global p
    enable_web()
    ANVIL = next(k for k, r in ROOMS.items() if r.get("anvil") and not r.get("furnace"))
    FURNACE = next(k for k, r in ROOMS.items() if r.get("furnace") and not r.get("members"))
    for cmd in ("smith bronze dagger all", "smith all bronze dagger"):
        p = player(ANVIL, bronze_bar=6)
        run(p, cmd)
        assert p.count("bronze dagger") == 6 and p.count("bronze bar") == 0, (cmd, str(p.inventory))
    p = player(ANVIL, bronze_bar=6)
    run(p, "smith bronze scimitar 2")
    assert p.count("bronze scimitar") == 2 and p.count("bronze bar") == 2, "count"
    run(p, "smith bronze dagger")
    assert p.count("bronze dagger") == 1, "single"
    p = player(ANVIL, level=1, iron_bar=6)
    run(p, "smith iron dagger all")
    assert p.count("iron dagger") == 0 and p.count("iron bar") == 6, "level still required"
    for cmd in ("smelt all bronze bar", "smelt bronze all"):
        p = player(FURNACE, copper_ore=5, tin_ore=4)
        run(p, cmd)
        assert p.count("bronze bar") == 4, (cmd, str(p.inventory))
    for cmd in ("ge sell bronze bar all", "ge sell all bronze bar"):
        p = player("grand_exchange", bronze_bar=5000, iron_bar=7)
        coins = p.coins
        run(p, cmd)
        assert (
            p.count("bronze bar") == 0
            and p.count("iron bar") == 7
            and p.coins == coins + 5000 * int(ITEMS["bronze bar"]["value"] * 0.4)
        ), cmd
    p = player("grand_exchange", bronze_bar=50, iron_bar=7)
    before = dict(p.inventory)
    for cmd in (
        "ge sell all",
        "ge sell all bar",
        "ge sell steel bar all",
        "ge sell nonsense all",
        "ge buy bronze bar all",
    ):
        out = run(p, cmd)
        assert p.inventory == before, (cmd + " changes nothing", out)
    run(p, "ge sell bronze bar 3")
    assert p.count("bronze bar") == 47, "counts still work"
    p = player("grand_exchange", bronze_bar=50, iron_bar=7, bronze_dagger=2)
    for cmd, yes, no in (
        ("inventory bar", ["bronze bar", "iron bar"], ["dagger", "hammer"]),
        ("inv bronze bar", ["bronze bar"], ["iron bar", "dagger"]),
        ("i BRONZE", ["bronze bar", "bronze dagger"], ["iron bar"]),
        ("inventory", ["bronze bar", "iron bar", "hammer"], []),
    ):
        out = run(p, cmd)
        assert all(x in out for x in yes) and not any(x in out for x in no), (cmd, out)
    assert "Nothing you carry" in run(p, "inventory rune"), "no match"
    # --- command box: every suggestion must read back as valid, spans must rejoin ---
    p = player("grand_exchange", mithril_bar=40, bronze_bar=5)
    for text, want in (
        ("ge sell mithril bar all", ["verb", "key", "ok", "num"]),
        ("ge sell all mithril bar", ["verb", "key", "num", "ok"]),
        ("ge sell mith", ["verb", "key", "part"]),
        ("ge sell mithril bar 99", ["verb", "key", "ok", "warn"]),
        ("ge sell gold bar", ["verb", "key", "bad"]),
        ("  Inv  BAR ", ["verb", "ok"]),
        ("xyzzy", ["bad"]),
        ("smith mithril dagger", ["warn", "ok"]),
        ("sme", ["part"]),
    ):
        r = sug(p, text)
        assert kinds(r) == want, (f"colors {text!r}", str(r["spans"]))
    assert sug(p, "ge sell mith")["ghost"] == "ril bar", "completion"
    assert "5,280" in sug(p, "ge sell mithril bar all")["hint"], "preview"
    for room in ROOMS:
        p.location = room
        for verb in ("go", "chop", "mine", "fish", "talk", "fight", "smelt", "goto"):
            for full, _label, _ok in _suggest(p, verb + " ")["suggest"]:
                if "bad" in kinds(_suggest(p, full)):
                    assert False, f"suggestion {full!r} in {room}"
    for cmd, want in (
        ("xyzzy", True),
        ("ge sell gold bar", True),
        ("smith x", True),
        ("ge sell bar", True),
        ("examine zzz", True),
        ("mine", True),
        ("inventory zzz", True),
        ("look", False),
        ("inventory bar", False),
        ("stats", False),
        ("ge sell bronze bar", False),
        ("", False),
        ("style melee", False),
        ("equip bronze sword", False),
        ("examine bronze bar", False),
        ("south", False),
    ):
        p = player("grand_exchange", mithril_bar=40, bronze_bar=5, bronze_sword=1)
        assert failed(p, cmd) is want, f"failed({cmd!r}) is {want}"
    forest = next(k for k, r in ROOMS.items() if "tree" in r.get("trees", []))
    p = player(forest)
    assert not any(failed(p, "chop tree") for _ in range(30)), "an unlucky chop is not a failure"
    # --- the player's own buttons, and several commands in one line ---
    p = player("grand_exchange")
    p.members = True
    web_macros(
        p,
        json.dumps(
            [
                ["Duradel", ["travel brimhaven", "talk duradel"]],
                ["", [" look "]],
                ["empty", []],
                "junk",
                7,
            ]
        ),
    )
    want = [["Duradel", ["travel brimhaven", "talk duradel"]], ["look", ["look"]]]
    assert json.loads(web_macros(p)) == want, ("buttons are cleaned", web_macros(p))
    assert json.loads(web_macros(player_from_json(player_to_json(p)))) == want, "buttons are saved"
    old = json.loads(player_to_json(p))
    del old["macros"]
    q = player("cow_field")
    web_macros(q, json.dumps([["Go", ["look"], True], ["Stop", ["look"], False]]))
    assert json.loads(web_macros(player_from_json(player_to_json(q)))) == [
        ["Go", ["look"], True],
        ["Stop", ["look"]],
    ], "keep-going setting is saved"
    assert web_macros(player_from_json(json.dumps(old))) == "[]", "older saves load"
    where = p.location
    r = chain(p, "travel brimhaven; talk dur")
    assert [s[0] for s in r["suggest"]] == ["travel brimhaven; talk duradel"], (
        "second command is read at the destination",
        str(r),
    )
    assert "bad" not in kinds(chain(p, "travel brimhaven; talk duradel")), "no bad colors"
    assert "bad" in kinds(chain(p, "look; xyzzy")), "unknown command still shows"
    chain(p, "goto bank;;")
    chain(p, ";")
    chain(p, "north; chop ")
    chain(p, "goto bank;;")
    chain(p, ";")
    chain(p, "north; chop ")
    chain(p, "goto bank;;")
    chain(p, ";")
    chain(p, "north; chop ")
    assert p.location == where, "typing moves nobody"
    # --- food: best first, everywhere ---
    p = player("cow_field")
    p.inventory.clear()
    p.inventory.update({"cooked shrimp": 5, "shark": 5, "lobster": 5})
    p.hp = 5
    web_command(p, "eat")
    assert p.count("shark") == 4, ("eat picks the best food", str(p.inventory))
    p.hp = 5
    web_command(p, "eat shrimp")
    assert p.count("cooked shrimp") == 4, "a named food still wins"
    web_command(p, "fight cow")
    acts = json.loads(web_room_actions(p))[0]["actions"]
    assert any(x["cmd"] == "eat shark" for x in acts), (
        "eat button offers the best food",
        str(acts),
    )
    p.hp = 5
    web_command(p, "eat")
    assert p.count("shark") == 3, ("eat in a fight picks the best food", str(p.inventory))
    p.combat = None
    where = next(r for r in ROOMS if "hellhound" in ROOMS[r].get("monsters", []))
    runs = [auto("hellhound", where, 5, {"lobster": 200}) for _ in range(20)]
    assert all("ate " in t for _p, t in runs), "auto-fight eats during fights"
    assert all("slain" not in t for _p, t in runs), "and survives"
    runs = [auto("hellhound", where, 5, {"lobster": 4}, 85) for _ in range(60)]
    assert any("out of food" in t for _p, t in runs), "stops when the food runs out"
    runs = [auto("hellhound", where, 5, {"lobster": 200}, off=True) for _ in range(20)]
    assert not any("ate " in t for _p, t in runs), "autoeat off is respected in fights"
    # --- bosses: auto-fight after ten kills of that boss ---
    p, t = auto(
        "giant mole",
        "mole_lair"
        if "mole_lair" in ROOMS
        else next(r for r in ROOMS if "giant mole" in ROOMS[r].get("monsters", [])),
        5,
        {"shark": 20},
        99,
        kills=9,
    )
    assert "9/10" in t and p.combat is not None, ("nine kills: still a manual fight", t[:300])
    labels = lambda p: [x["label"] for x in json.loads(web_room_actions(p))[0]["actions"]]
    p.combat["cur"] = 1
    while p.combat:
        t = json.loads(web_command(p, "attack"))["text"]
    assert "can be auto-fought!" in t and p.kill_log["giant mole"] == 10, (
        "tenth kill unlocks it",
        t[-300:],
    )
    assert "Auto ×5" in labels(p) and "Auto all" in labels(p), (
        "the button appears",
        str(labels(p)),
    )
    p.kill_log["giant mole"] = 9
    assert "Auto ×5" not in labels(p), "and not before"
    p, t = auto("giant mole", p.location, 7, {"shark": 60}, 99, kills=10)
    assert p.kill_log["giant mole"] == 17 and p.combat is None, (
        "boss runs go on for as long as asked",
        str(p.kill_log),
    )
    q, t = auto(
        "scorpia",
        next(r for r in ROOMS if "scorpia" in ROOMS[r].get("monsters", [])),
        5,
        {"shark": 40},
        99,
        kills=10,
    )
    assert not q.poison and not q.frozen, "no poison left over"
    # --- slayer unlocks ---
    p = player("edgeville")
    p.members = True
    p.slayer_points = 100
    t, bad = cmd(p, "slayerbuy auto")
    assert bad and p.slayer_points == 100, ("an unclear name buys nothing", t)
    cmd(p, "slayerbuy auto boss")
    assert p.slayer_points == 40 and p.unlocks == ["auto boss"], "buying an unlock"
    cmd(p, "slayerbuy auto boss")
    assert p.slayer_points == 40, "never charged twice"
    cmd(p, "slayerbuy slayer ring")
    assert p.slayer_points == 40 and "slayer ring" not in p.unlocks, "too few points"
    t, bad = cmd(p, "slayerbuy mirror")
    assert p.has("mirror shield") and p.slayer_points == 25, ("old rewards still sell", t)
    assert cmd(p, "task go")[1], "task go needs the ring"
    p.unlocks = list(SLAYER_UNLOCKS)
    cmd(p, "auto gear off")
    q = player_from_json(player_to_json(p))
    assert q.unlocks == p.unlocks and q.auto_off == ["auto gear"], "unlocks and switches are saved"
    assert not cmd(p, "auto")[1], "the list is not a failure"
    # the ring
    t, bad = cmd(p, "task new")
    assert p.slayer_task and not bad, ("task new works anywhere", t)
    t, bad = cmd(p, "task new")
    assert bad and "still on the hunt" in t, "task new keeps an unfinished task"
    p.slayer_task = SlayerTask(monster="cow", amount=5, remaining=3)
    t, bad = cmd(p, "task go")
    assert p.location == "cow_field" and not bad, ("task go", t)
    assert not cmd(p, "task go")[1], "task go when there is not a failure"
    t, _ = cmd(p, "fight task all")
    assert "Defeated 3 cow" in t and "TASK COMPLETE" in t, (
        "fight task stops with the task",
        t[-500:],
    )
    p.slayer_task = SlayerTask(monster="bloodveld", amount=5, remaining=5)
    fees = _reachable(p)
    assert all(door_open(p, r) for r in fees if r != "lumbridge_castle"), "quest doors stay shut"
    assert "graardor_arena" not in fees, "kill-count doors stay shut"
    # gear swaps never lose or copy an item, and your own outfit returns
    p = player("cow_field")
    p.members = True
    for s_ in SKILLS:
        p.skills[s_] = XP_TABLE[85]
    p.unlocks = ["auto gear"]
    p.inventory.clear()
    for it in (
        "dragon hunter lance",
        "anti-dragon shield",
        "mirror shield",
        "slayer helmet",
        "earmuffs",
        "zamorakian spear",
        "dragon scimitar",
        "rune kiteshield",
    ):
        p.add(it)
    cmd_equip(p, "dragon scimitar")
    cmd_equip(p, "rune kiteshield")
    mine = (dict(p.equipment), p.attack_type)
    items = lambda p: sorted(
        [i for i, n in p.inventory.items() for _ in range(n)]
        + [i for i in p.equipment.values() if i]
    )
    had = items(p)
    kit("steel dragon")
    assert (
        p.equipment["weapon"] == "dragon hunter lance"
        and p.equipment["shield"] == "anti-dragon shield"
        and p.attack_type == "stab"
    ), "dragon kit"
    kit("basilisk")
    assert (
        p.equipment["shield"] == "mirror shield" and p.equipment["weapon"] == "dragon scimitar"
    ), "basilisk kit"
    for _ in range(300):
        foe = random.choice(list(MONSTERS))
        p.style = random.choice(["melee", "ranged", "magic"])
        p.slayer_task = random.choice([None, SlayerTask(monster=foe, amount=5, remaining=5)])
        kit(foe)
        if items(p) != had or (_two_handed(p.equipment["weapon"]) and p.equipment["shield"]):
            assert False, (f"swap for {foe}", str(p.equipment))
            break
        if random.random() < 0.1:
            p = player_from_json(player_to_json(p))
    p.style, p.slayer_task = "melee", None
    kit("cow")
    assert (dict(p.equipment), p.attack_type) == mine, (
        "your own outfit comes back",
        str(p.equipment),
    )
    # prayer and potions
    p, t = auto("hellhound", where, 5, {"lobster": 50, "prayer potion": 5, "super strength": 3}, 70)
    assert p.count("super strength") == 3, "nothing is drunk without the unlock"
    q = player(where)
    q.members = True
    for s_ in SKILLS:
        q.skills[s_] = XP_TABLE[70]
    q.hp, q.prayer_points = q.max_hp, q.prayer_max()
    q.inventory.update({"lobster": 50, "super strength": 3, "prayer potion": 9})
    q.unlocks = ["auto prayer", "auto potions"]
    q.active_prayers = ["rock skin"]
    points = q.prayer_points
    cmd(q, "fight hellhound 3")
    assert q.prayer_points < points and q.count("super strength") == 2, "prayed and boosted"
    assert q.active_prayers == ["rock skin"], ("your prayers come back", str(q.active_prayers))
    # Barrows
    p = player("barrows_mounds")
    p.members = True
    for s_ in SKILLS:
        p.skills[s_] = XP_TABLE[99]
    p.hp = p.max_hp
    p.inventory.update({"spade": 1, "shark": 100})
    p.equipment.update({"weapon": "abyssal whip", "body": "rune platebody"})
    p.attack_type = "slash"
    assert cmd(p, "dig auto")[1] and not p.barrows, "Barrows needs the unlock"
    p.unlocks = ["auto boss"]
    p.kill_log = {b: 10 for b in BROTHERS}
    t, bad = cmd(p, "dig auto")
    assert len(p.barrows) == 6 and "loot" in t, ("dig auto clears the mounds", t[-300:])
    assert "CHEST" in cmd(p, "loot")[0], "then the chest opens"
    # --- on task, an open-ended auto-fight ends with the task ---
    for left, ask, want in (
        (28, "auto all", 28),
        (28, "auto", 28),
        (28, "auto 50", 50),
        (28, "10", 10),
    ):
        p = player(where)
        p.members = True
        for s_ in SKILLS:
            p.skills[s_] = XP_TABLE[99]
        p.hp = p.max_hp
        p.equipment.update({"weapon": "abyssal whip", "body": "rune platebody"})
        p.attack_type = "slash"
        p.inventory["shark"] = 50
        p.slayer_task = SlayerTask(monster="hellhound", amount=30, remaining=left)
        web_command(p, f"fight hellhound {ask}")
        assert p.auto["count"] == want, (f"count with {left} left, asking {ask}", str(p.auto))
    p.auto, p.slayer_task = None, SlayerTask(monster="cow", amount=30, remaining=30)
    web_command(p, "fight hellhound all")
    assert p.auto["count"] is None, "off task it has no end"
    # --- exits of two words ---
    p = player("ancient_prison")
    p.members = True
    p.gwd_kc = {"ancient": 40}
    assert kinds(_suggest_chain(p, "frozen door")) == ["verb"], "two-word exit is colored"
    t, bad = cmd(p, "frozen door")
    assert p.location == "nex_lair" and not bad, ("two-word exit opens", t)
    p = player("cow_field")
    p.stat_drain = {"attack": 9}
    fight_auto(p, "cow")
    assert not p.stat_drain, "drains end with an auto-fight kill"
    d = json.loads(web_lookup())
    assert len(d["items"]) == len(ITEMS) - 1, "every item listed"
    placed = {m for r in ROOMS.values() for m in r.get("monsters") or []}
    assert {m[0] for m in d["monsters"]} == placed & set(MONSTERS), "placed monsters listed"
    listed = {s for k in d["skills"] for s in k.split(", ")}
    assert listed == set(SKILLS) - {"hitpoints"}, (
        "every trainable skill",
        str(set(SKILLS) ^ listed),
    )
    assert all(len(r) == 4 and r[2] > 0 for _n, rows in d["skills"].values() for r in rows), (
        "rows complete"
    )
    ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    for f in ("index.html", "favicon.png", "favicon-32.png"):
        assert (
            open(os.path.join(ROOT, f), "rb").read()
            == open(os.path.join(ROOT, "site", f), "rb").read()
        ), f"top-level {f} matches site/ (run build_site.sh)"

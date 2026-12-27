"""The December 2026 batch: barrages, fish, harpoons, bonfires, capes, graceful, pets."""

import contextlib
import io
import json
import random

import pytest

from onlyrunes.core.player import Player, cape_perk, racked
from onlyrunes.core.tables import ITEMS, MONSTERS, PETS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.monster_turn import ring_of_life
from onlyrunes.systems.combat.victory import on_kill, victory
from onlyrunes.systems.house.cape_rack import CAPE_PERKS
from onlyrunes.systems.records.achievements import ACHIEVEMENTS
from onlyrunes.systems.records.guide import _item_guide
from onlyrunes.systems.world.energy import GRACE, graceful, step_energy
from onlyrunes.web.api import player_from_json, player_to_json, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room="lumbridge_castle", level=99, **items):
    p = Player("T")
    p.members, p.location, p.seen = True, room, set(ROOMS)
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp, p.prayer_points, p.achievements = p.max_hp, p.prayer_max(), list(ACHIEVEMENTS)
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return " ".join(strip_ansi(o["text"]).split()), o


def quiet(f, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*args)


def lucky(f, value=0.0):
    real, random.random = random.random, lambda: value
    try:
        return f()
    finally:
        random.random = real


def test_barrages():
    p = player("soul_altar", 90, rune_essence=1)
    run(p, "craftrune")
    assert p.has("soul rune"), "soul rune"
    p = player(water_rune=6, blood_rune=2, death_rune=4)
    p.spellbook = "ancient"
    run(p, "autocast ice barrage")
    p.style = "magic"
    m = new_monster(Player(), "cow")
    m["defence"] = 1
    atk = quiet(player_attack, p, m)
    assert p.autocast == "ice barrage" and atk[3] == 30 and not p.inventory, (
        "ice barrage",
        (p.autocast, atk),
    )
    assert quiet(player_attack, p, m) is None, "no runes, no cast"


def test_fish_by_name_by_tool_by_level():
    p = player("fishing_guild", harpoon=1, small_fishing_net=1)
    for want in ("tuna", "swordfish", "shark", "monkfish"):
        lucky(lambda: run(p, "fish " + want))
        assert p.count("raw " + want) == 1, ("fish " + want, p.inventory)
    lucky(lambda: run(p, "fish harpoon"))
    assert p.count("raw shark") == 2, ("a tool gives its best fish", p.inventory)
    assert run(player("fishing_guild", harpoon=1), "fish monkfish")[1]["failed"], (
        "no net, no monkfish"
    )
    assert "82" in run(player("mos_le_harmless", 81, fishing_rod=1), "fish")[0], "level"
    for room, tool, fish in (
        ("tai_bwo_wannai", "karambwan vessel", "karambwan"),
        ("mos_le_harmless", "fishing rod", "anglerfish"),
        ("wilderness_wastes", "lobster pot", "dark crab"),
    ):
        p = player(room)
        p.inventory[tool] = 1
        lucky(lambda: run(p, "fish"))
        assert p.has("raw " + fish), (fish, p.inventory)
    p = player(anglerfish=1)
    p.hp = 95
    run(p, "eat anglerfish")
    assert p.hp == 117, ("anglerfish goes over", p.hp)


def test_harpoon_speed():
    for lvl, items, line, want in (
        (60, {"dragon_harpoon": 1}, "tuna", 400),
        (61, {"dragon_harpoon": 1}, "tuna", 333),
        (99, {"harpoon": 1, "dragon_harpoon": 1, "crystal_harpoon": 1}, "shark", 296),
        (99, {"crystal_harpoon": 1, "lobster_pot": 1}, "lobster", 400),
    ):
        p = player("fishing_guild", lvl, **items)
        assert run(p, f"fish {line} all")[1]["beat"] == want, (
            f"harpoon {lvl} {line}",
            run(p, "stop"),
        )
    p = player(dragon_harpoon=1, crystal_shard=39)
    assert run(p, "craft crystal harpoon")[1]["failed"] and p.has("dragon harpoon"), (
        "one shard short"
    )
    p.add("crystal shard")
    run(p, "craft crystal harpoon")
    assert p.inventory == {"crystal harpoon": 1}, ("sung", p.inventory)


def test_bonfires():
    p = player(tinderbox=1, magic_logs=6, oak_logs=4)
    assert run(p, "bonfire oak")[1]["failed"] and p.count("oak logs") == 4, "four are too few"
    run(p, "bonfire magic")
    assert p.max_hp == 104 and p.hp == 104 and p.count("magic logs") == 1, (
        "warm",
        (p.max_hp, p.hp),
    )
    p.add("magic logs", 9)
    run(p, "bonfire magic")
    assert p.max_hp == 104, "it does not stack"
    p = player_from_json(player_to_json(p))
    assert p.max_hp == 104 and p.bonfire["left"] == 60, "saved"
    p.bonfire["left"] = 1
    quiet(victory, p, new_monster(Player(), "cow"))
    assert p.max_hp == 99 and p.hp <= 99 and p.bonfire is None, ("it ends after its kills", p.hp)
    assert run(player(level=59, tinderbox=1, yew_logs=5), "bonfire yew")[1]["failed"], "level"


def test_capes_worn_on_the_rack_or_neither():
    p = player(
        "your_house",
        rune_bar=0,
        runecrafting_cape=1,
        smithing_cape=1,
        runite_ore=1,
        coal=4,
        cooking_cape=1,
    )
    assert run(p, "rack all")[1]["failed"] and p.has("smithing cape"), "no rack yet"
    assert not cape_perk(p, "smithing"), "a carried cape does nothing"
    p.house = ["cape rack", "forge"]
    run(p, "rack all")
    assert sorted(racked(p)) == ["cooking", "runecrafting", "smithing"] and not p.has(
        "cooking cape"
    ), ("all hang at once", p.home)
    p = player_from_json(player_to_json(p))
    lucky(lambda: run(p, "smelt rune bar"), 0.5)
    assert p.count("rune bar") == 1 and not p.has("coal"), ("half the coal", p.inventory)
    p.location = "air_altar"
    p.add("rune essence", 28)
    lucky(lambda: run(p, "craftrune"), 0.5)
    assert p.count("air rune") == 84 + 8, ("10% more runes, anywhere", p.inventory)
    p.location = "your_house"
    run(p, "unrack smithing")
    assert p.has("smithing cape") and not cape_perk(p, "smithing"), "and back"
    p.equipment["cape"] = "agility cape"
    bare = player()
    assert step_energy(p) == step_energy(bare) * 0.75, "worn works too"
    p = player("varrock_square", raw_shark=1, cooking_cape=0)
    p.equipment["cape"], p.fire = "cooking cape", {"room": "varrock_square", "left": 9}
    lucky(lambda: run(p, "cook raw shark"))
    assert p.has("shark"), ("never burns", p.inventory)
    p = player("lumbridge_forest", rune_axe=1)
    p.equipment["cape"] = "woodcutting cape"
    lucky(lambda: run(p, "chop oak"))
    assert p.count("oak logs") == 2, ("an extra log", p.inventory)
    p = player("varrock_square", diamond=0, uncut_diamond=1, chisel=1)
    p.equipment["cape"] = "crafting cape"
    lucky(lambda: run(p, "cut diamond"))
    assert p.count("uncut diamond") == 1 and p.count("diamond") == 1, (
        "the gem is kept, once",
        p.inventory,
    )
    p = player("lumbridge_castle")
    p.equipment["cape"], p.hp = "defence cape", 5
    assert quiet(ring_of_life, p) and p.equipment["cape"] == "defence cape", "life saved, cape kept"
    assert set(CAPE_PERKS) == set(SKILLS), "every skill has a perk"


def test_graceful():
    p = player("draynor_village")
    p.lap = ("draynor_village", 6)
    lucky(lambda: run(p, "agility"))
    assert p.count("mark of grace") == 1, ("a mark for a lap", p.inventory)
    lucky(lambda: run(p, "agility"))
    assert p.count("mark of grace") == 1, "not for an obstacle"
    p.location, p.inventory["mark of grace"] = "burthorpe", 259
    for s in GRACE:
        run(p, "grace " + s)
    assert p.count("graceful hood") == 1 and not p.has("graceful cape"), (
        "one mark short of the set",
        p.inventory,
    )
    p.add("graceful cape")
    run(p, "equip graceful")
    assert abs(graceful(p) - 0.30) < 1e-9 and not p.has("graceful hood"), (
        "the full set",
        p.equipment,
    )


def test_pets():
    p = player("zulrah_shrine")
    lucky(lambda: quiet(on_kill, p, "zulrah"))
    lucky(lambda: quiet(on_kill, p, "zulrah"))
    assert p.count("pet snakeling") == 1 and "pet snakeling" in p.log_first, "one pet, in the log"
    run(p, "pet snake")
    p = player_from_json(player_to_json(p))
    assert "Pet snakeling is with you" in run(p, "look")[0], "it follows"
    assert "not a pet" in run(p, "pet vorki")[0], "a pet you lack"
    assert all(MONSTERS[b].get("boss") for b in PETS), (
        "every pet has a boss",
        [b for b in PETS if not MONSTERS[b].get("boss")],
    )


def test_nothing_comes_from_the_grand_exchange_alone():
    only = []
    for i in ITEMS:
        g = _item_guide(i) or {}
        if (
            not g.get("make")
            and all(str(x).startswith("Grand Exchange") for x in g.get("get") or [])
            and i != "coins"
        ):
            only.append(i)
    assert not only, ("every item has a first source", only)
    p = player(ruby_amulet=1, ruby_ring=1, cosmic_rune=2, fire_rune=10)
    run(p, "enchant ruby amulet")
    assert p.has("amulet of strength") and p.has("ruby ring"), (
        "an amulet, not the ring",
        p.inventory,
    )
    p = player("varrock_square", coins=1500)
    run(p, "buy staff of air")
    assert p.has("staff of air") and not p.coins, ("the new shops sell", p.inventory)

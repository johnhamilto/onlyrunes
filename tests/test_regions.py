"""Regional gap-fill: mole, chaos temple, fishing choice, picks, yews."""

import contextlib
import io
import json

from onlyrunes.content.morytania.barrows import cmd_dig
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.skills.fishing import cmd_fish
from onlyrunes.systems.skills.gathering import cmd_chop
from onlyrunes.systems.skills.prayer import cmd_bury
from onlyrunes.systems.world.farmyard import cmd_pick
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.actions import web_room_actions


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def settle(pl):
    """Fight out any ambush so the test can proceed."""
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 300:
        guard += 1
        run(dispatch, pl, "attack")


def test_regions():
    p = Player("Tester")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[90]
    p.hp = p.max_hp
    p.members = True
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    p.add("swordfish", 100)
    # --- pickables ---
    p.location = "karamja_port"
    out = run(dispatch, p, "pick banana 5")
    assert p.count("banana") == 5, ("banana batch picking", out)
    p.location = "seers_village"
    run(cmd_pick, p, "")
    assert p.has("flax"), "flax pickable at seers"
    p.location = "falador_east"
    run(cmd_pick, p, "")
    assert p.has("cabbage"), "cabbage patch works"
    p.location = "lumbridge_farm"
    run(cmd_pick, p, "")
    assert p.has("grain"), "wheat still picks grain"
    # --- fishing: new spots + tool choice ---
    p.add("lobster pot")
    p.add("harpoon")
    p.add("small fishing net")
    p.add("lobster pot")
    p.add("harpoon")
    p.add("small fishing net")
    p.add("lobster pot")
    p.add("harpoon")
    p.add("small fishing net")
    p.location = "karamja_port"
    got = False
    for _ in range(40):
        run(cmd_fish, p, "lobster")
        if p.has("raw lobster"):
            got = True
            break
    assert got, "musa point lobsters by name"
    out = run(cmd_fish, p, "boot")
    assert "Spots:" in out, ("unknown fish lists spots", out)
    p.location = "draynor_village"
    got = False
    for _ in range(30):
        run(cmd_fish, p, "")
        if p.has("raw shrimp") or p.has("raw anchovies"):
            got = True
            break
    assert got, "draynor net fishing"
    # --- edgeville yews ---
    p.location = "edgeville"
    p.add("rune axe")
    got = False
    for _ in range(40):
        run(cmd_chop, p, "yew")
        if p.has("yew logs"):
            got = True
            break
    assert got, "edgeville yews"
    # --- chaos temple ---
    p.location = "wilderness_edge"
    run(cmd_go, p, "north")
    settle(p)
    out = run(cmd_go, p, "temple")
    settle(p)
    assert p.location == "chaos_temple", ("chaos temple reachable", out)
    p.add("big bones")
    xp0 = p.skills["prayer"]
    out = run(cmd_bury, p, "big bones")
    assert p.skills["prayer"] - xp0 == int(15 * 1.5) * XP_RATE, (
        "chaos altar +50%",
        f"gained {p.skills['prayer'] - xp0}",
    )
    assert "green dragon" in ROOMS["deep_wilderness"]["monsters"], "green dragons in deep wild"
    # --- giant mole ---
    p.location = "falador_square"
    run(cmd_go, p, "park")
    out = run(cmd_dig, p, "")
    assert "spade" in out and p.location == "falador_park", ("dig needs spade at park", out)
    p.add("spade")
    out = run(cmd_dig, p, "")
    assert p.location == "mole_lair", ("dig enters mole lair", out)
    p.hp = p.max_hp
    run(dispatch, p, "fight giant mole")
    n = 0
    saw_burrow = False
    while p.combat is not None and p.hp > 0 and n < 300:
        out = run(dispatch, p, "attack" if p.hp > 40 or not p.has("swordfish") else "eat swordfish")
        saw_burrow = saw_burrow or "burrows away" in out
        n += 1
    assert p.combat is None and p.hp > 0, ("giant mole slain", f"hp={p.hp} n={n}")
    assert saw_burrow, "mole burrow-heal seen"
    assert p.has("mole claw") and p.has("mole skin"), "mole drops"
    assert "whack_a_mole" in earned_achievements(p), "whack-a-mole achievement"
    # --- look + web chips ---
    p.location = "karamja_port"
    out = run(cmd_look, p, "")
    assert "'pick': banana" in out, ("look lists picks", out)
    chips = json.loads(web_room_actions(p))
    assert any(c["actions"][0]["label"] == "Pick" for c in chips), (
        "web Pick chip",
        str([c["name"] for c in chips]),
    )

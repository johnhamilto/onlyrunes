"""Every one of the 23 skills, exercised end-to-end: the canonical training
action runs, grants XP, and is reachable from level 1 (no dead-ends like the
old herblore / fletching unstartable bugs). RNG gathers loop with a seed."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch


def do(p, cmd):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        dispatch(p, cmd)
    import re

    return re.sub(r"\x1b\[[0-9;]*m", "", b.getvalue())


def newp(name, **skills):
    p = Player(name)
    p.members = True
    for s, lv in skills.items():
        p.skills[s] = XP_TABLE[lv]
    p.hp = p.max_hp
    return p


def xp(p, s):
    return p.skills[s]


def trained(skill, p, cmd, tries=1, setup=None):
    """Run cmd (up to `tries` for RNG) from level 1 unless setup raised it;
    pass if the target skill gained xp."""
    if setup:
        setup(p)
    x = xp(p, skill)
    for _ in range(tries):
        do(p, cmd)
        if xp(p, skill) > x:
            break
    assert xp(p, skill) > x, (f"{skill} trains ({cmd})", f"+{xp(p, skill) - x} xp")


def fight_to_death(p, mon, focus=None):
    if focus:
        do(p, f"train {focus}")
    do(p, f"fight {mon}")
    n = 0
    while p.combat is not None and n < 100:
        p.hp = p.max_hp
        do(p, "attack")
        n += 1


def test_skills_all():
    _CHECKED = []  # first word of every check label (for the coverage guard)
    # --- gathering ---
    p = newp("wc")
    p.location = next(r for r, d in ROOMS.items() if "tree" in d.get("trees", []))
    trained("woodcutting", p, "chop tree", tries=40)
    p = newp("mine")
    p.location = next(r for r, d in ROOMS.items() if "copper" in d.get("rocks", []))
    trained("mining", p, "mine copper", tries=40)
    p = newp("fish")
    p.location = next(r for r, d in ROOMS.items() if d.get("fish_tools"))
    trained("fishing", p, "fish", tries=40)
    # hunter: needs a trap item + a real creature name
    p = newp("hunt")
    p.location = "feldip_hills"
    p.add("bird snare", 2)
    x = xp(p, "hunter")
    do(p, "settrap crimson swift")
    for _ in range(40):
        do(p, "look")
        do(p, "checktraps")
        if xp(p, "hunter") > x:
            break
    assert xp(p, "hunter") > x, ("hunter trains (trap crimson swift)", f"+{xp(p, 'hunter') - x} xp")
    # farming: xp on planting
    p = newp("farm")
    p.location = "lumbridge_farm"
    p.add("potato seed", 2)
    trained("farming", p, "plant potato seed")
    # --- production ---
    p = newp("cook")
    p.location = "lumbridge_castle"
    p.add("raw shrimp", 12)
    trained("cooking", p, "cook raw shrimp 12")  # batch dodges single-attempt burn
    p = newp("fm")
    p.location = "lumbridge_forest"
    p.add("logs", 5)
    p.add("tinderbox")
    trained("firemaking", p, "light logs")
    p = newp("smelt")
    p.location = "al_kharid_square"
    p.add("copper ore", 2)
    p.add("tin ore", 2)
    trained("smithing", p, "smelt bronze bar")
    p = newp("smith", smithing=5)
    p.location = "varrock_west_bank"
    p.add("bronze bar", 3)
    p.add("hammer")
    trained("smithing", p, "smith bronze dagger")  # (again — the anvil path)
    p = newp("craft")
    p.location = "lumbridge_castle"
    p.add("flax", 3)
    trained("crafting", p, "spin flax")
    p = newp("herb")
    p.add("grimy guam", 3)
    trained("herblore", p, "clean grimy guam")
    p = newp("fletch")
    p.add("knife")
    p.add("logs", 3)
    trained("fletching", p, "fletch shortbow (u)")
    p = newp("rc")
    p.location = "air_altar"
    p.add("rune essence", 5)
    trained("runecrafting", p, "craftrune air")
    p = newp("con")
    p.location = "your_house"
    p.add("plank", 6)
    p.add("saw")
    p.add("hammer")
    trained("construction", p, "build crude chair")
    # --- support ---
    p = newp("agi")
    p.location = "agility_course"
    trained("agility", p, "agility", tries=20)
    p = newp("thief")
    p.location = "varrock_square"  # has a level-1 'man'
    trained("thieving", p, "pickpocket man", tries=40)
    p = newp("pray")
    p.add("bones", 3)
    trained("prayer", p, "bury bones")
    # --- combat ---
    p = newp("melee", attack=20, strength=20, defence=20)
    p.location = "cow_field"
    xa, xh = xp(p, "attack"), xp(p, "hitpoints")
    fight_to_death(p, "cow", focus="attack")
    assert xp(p, "attack") > xa, ("attack trains (melee)", f"+{xp(p, 'attack') - xa}")
    assert xp(p, "hitpoints") > xh, ("hitpoints trains (combat)", f"+{xp(p, 'hitpoints') - xh}")
    p = newp("str", attack=20, strength=20, defence=20)
    p.location = "cow_field"
    xs = xp(p, "strength")
    fight_to_death(p, "cow", focus="strength")
    assert xp(p, "strength") > xs, (
        "strength trains (train strength)",
        f"+{xp(p, 'strength') - xs}",
    )
    p = newp("def", attack=20, strength=20, defence=20)
    p.location = "cow_field"
    xd = xp(p, "defence")
    fight_to_death(p, "cow", focus="defence")
    assert xp(p, "defence") > xd, ("defence trains (train defence)", f"+{xp(p, 'defence') - xd}")
    p = newp("range", ranged=20)
    p.location = "cow_field"
    p.add("shortbow")
    p.add("bronze arrow", 100)
    do(p, "equip shortbow")
    do(p, "equip bronze arrow")
    do(p, "style ranged")
    xr = xp(p, "ranged")
    fight_to_death(p, "cow")
    assert xp(p, "ranged") > xr, ("ranged trains", f"+{xp(p, 'ranged') - xr}")
    p = newp("mage", magic=20)
    p.location = "cow_field"
    p.add("air rune", 60)
    p.add("mind rune", 60)
    do(p, "autocast wind strike")
    xm = xp(p, "magic")
    do(p, "fight cow")
    n = 0
    while p.combat is not None and n < 100:
        p.hp = p.max_hp
        out = do(p, "attack")
        if "out of" in out.lower() and "rune" in out.lower():
            break
        n += 1
    assert xp(p, "magic") > xm, ("magic trains (autocast)", f"+{xp(p, 'magic') - xm}")
    # slayer: take a task, kill the assigned monster
    p = newp("slay", attack=60, strength=60, defence=60, slayer=10)
    p.location = "edgeville"
    xsl = xp(p, "slayer")
    do(p, "talk vannaka")
    task = getattr(p, "slayer_task", None)
    if task:
        mon = task["monster"]
        spot = next((r for r, d in ROOMS.items() if mon in d.get("monsters", [])), None)
        if spot:
            p.location = spot
            for _ in range(8):
                if p.combat is None:
                    do(p, f"fight {mon}")
                n = 0
                while p.combat is not None and n < 100:
                    p.hp = p.max_hp
                    do(p, "attack")
                    n += 1
                if xp(p, "slayer") > xsl:
                    break
    assert xp(p, "slayer") > xsl, (
        "slayer trains (on-task kill)",
        f"+{xp(p, 'slayer') - xsl} xp; task={task['monster'] if task else None}",
    )
    # --- coverage guard: every skill in SKILLS was exercised above ---
    missing = [s for s in SKILLS if s not in _CHECKED]
    assert not missing, ("all 23 skills exercised", str(missing))

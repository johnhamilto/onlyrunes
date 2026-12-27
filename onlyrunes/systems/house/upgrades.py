"""House upgrades: what they need, what they add to the house, and their costs."""

from __future__ import annotations

from onlyrunes.core.player import Player, has_upgrade
from onlyrunes.core.tables import HOUSE_UPGRADES, ROOMS, Room, command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.core.xp import SKILLS

MASTERY_LEVEL = 90
NEST_ACTIONS, NEST_CAP = 60, 5
MOUNT_KILLS, MOUNT_COST = 25, 50_000
PORTAL_KILLS = 10
DUNGEON_KILLS = 25
DUNGEON_COST = {"easy": 2_000, "medium": 10_000, "hard": 50_000, "elite": 150_000}
FUSE_COST = 100_000


def room_view(p: Player) -> Room:
    """The room as THIS player finds it: their own house has what they built."""
    r = ROOMS[p.location]
    if p.location != "your_house" or not p.house:
        return r
    r = dict(r)
    if has_upgrade(p, "garden"):
        r["patches"] = ["allotment", "herb"]
    if has_upgrade(p, "fish pond"):
        r["fish_tools"] = ["net", "rod", "fly", "cage", "harpoon", "reef", "vessel", "deep", "dark"]
    if has_upgrade(p, "vault"):
        r["bank"] = r["ge"] = True
    if has_upgrade(p, "forge"):
        r["furnace"] = True
    for built, flag in (
        ("workbench", "anvil"),
        ("kitchen range", "range"),
        ("chapel altar", "prayer_altar"),
    ):
        if built in p.house:
            r[flag] = True
    return r


def upgrade_short(p: Player, name: str) -> tuple[list[str], list[str]]:
    """What is still missing for an upgrade, as (levels, materials)."""
    lvl, skills, mats, _xp, _perk = HOUSE_UPGRADES[name]
    need = [f"construction {lvl}"] if p.base_lvl("construction") < lvl else []
    for s, n in skills.items():
        if s == "any":
            have = sum(p.base_lvl(k) >= MASTERY_LEVEL for k in SKILLS if k != "construction")
            if have < n:
                need.append(f"{n} other skills at {MASTERY_LEVEL} ({have}/{n})")
        elif p.base_lvl(s) < n:
            need.append(f"{s} {n}")
    return need, [f"{q - p.count(i):,} more {i}" for i, q in mats.items() if not p.has(i, q)]


@command("upgrades", "upgrade")
def cmd_upgrades(p: Player, arg: str) -> None:
    want = arg.strip().lower()
    name = next((n for n in HOUSE_UPGRADES if want and want in n), None)
    if want and not name:
        say("No such upgrade. 'upgrades' lists them.", "grey")
        return
    if name:
        _lvl, _skills, mats, _xp, perk = HOUSE_UPGRADES[name]
        banner(name.title(), color="brown", line_color="brown")
        say(f"  {perk[0].upper() + perk[1:]}.", "bcyan")
        if has_upgrade(p, name):
            say("  Built.", "bgreen")
            return
        print("  Materials: " + ", ".join(f"{q:,} {i}" for i, q in mats.items()))
        need, short = upgrade_short(p, name)
        say(
            "  Still needs: " + ", ".join(need + short) + "."
            if need + short
            else f"  Ready: 'build {name}' at home.",
            "byellow" if need + short else "bgreen",
        )
        return
    banner("House upgrades", color="brown", line_color="brown")
    for n, (lvl, skills, _m, _x, perk) in HOUSE_UPGRADES.items():
        need, short = upgrade_short(p, n)
        others = ", ".join(
            f"{s} {v}" if s != "any" else f"{v} other skills at {MASTERY_LEVEL}"
            for s, v in skills.items()
        )
        print(
            "  "
            + (paint("✓ ", "bgreen") if has_upgrade(p, n) else "  ")
            + paint(n, "grey" if has_upgrade(p, n) else "bgreen" if not need else "bwhite")
            + paint(f"  {lvl}, {others}", "grey")
        )
        print("      " + paint(perk, "bcyan"))
    say(
        "  Green names are ones your levels allow. 'upgrades <name>' shows the "
        "cost, 'build <name>' builds it.",
        "grey",
    )


def need_home(p: Player, upgrade: str) -> bool:
    """True (and says why) when an upgrade's command cannot be used here."""
    if not has_upgrade(p, upgrade):
        say(f"You need the {upgrade} for that ('upgrades {upgrade}').", "byellow")
    elif p.location != "your_house":
        say(f"The {upgrade} is at your house.", "byellow")
    else:
        return False
    return True


def plank_xp(p: Player, xp: float) -> float:
    return xp * 1.05 if p.carpentry["outfit"] else xp

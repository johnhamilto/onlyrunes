"""Prayers and curses, changing between the two books, and burying bones."""

from __future__ import annotations

from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import CURSES, ITEMS, PRAYERS, ROOMS, command
from onlyrunes.core.term import banner, col, link, paint, say
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.world.membership import ALTARS


def _recharge(p: Player) -> None:
    if not (ROOMS[p.location].get("prayer_altar") or house_perk(p, "chapel altar")):
        say("You need a prayer altar (e.g. Lumbridge Church) to recharge.")
        return
    p.prayer_points = p.prayer_max()
    say(f"You pray at the altar. Prayer points restored to {int(p.prayer_points)}.", "bmagenta")
    if p.location in ALTARS:
        ALTARS[p.location](p)


def _list_prayers(p: Player) -> None:
    banner("Prayer", color="bmagenta")
    print(
        "  "
        + paint(f"Prayer level {p.lvl('prayer')}", "bmagenta")
        + paint(f"   Points: {int(p.prayer_points)}/{p.prayer_max()}", "white")
    )
    if p.active_prayers:
        print("  " + paint("Active: " + ", ".join(p.active_prayers), "bmagenta", "bold"))
    say()
    known = [n for n, row in PRAYERS.items() if p.lvl("prayer") >= row[0] and in_book(p, n)]
    for name in known:
        mark = "x" if name in p.active_prayers else " "
        name_cell = col(f"[{mark}] " + link(name, "go", f"pray {name}"), 25)
        level = col(f"(lvl {PRAYERS[name][0]})", 9)
        print(f"  {name_cell}{level}{prayer_words(name)}")
    if not known:
        say("  You haven't unlocked any prayers yet (bury bones to train).", "grey")
    say("\n  'pray <name>' to toggle · 'pray off' · 'pray recharge' at an altar.", "grey")


def _toggle_prayer(p: Player, name: str) -> None:
    lvl = PRAYERS[name][0]
    if p.lvl("prayer") < lvl:
        say(f"You need prayer level {lvl} to use {name}.")
        return
    if not in_book(p, name):
        say(
            f"{name.title()} is in your other prayer book. ("
            + ("'pray normal'" if p.prayer_book == "curses" else "'pray curses'")
            + " at the altar of Senntisten or your chapel altar)",
            "byellow",
        )
        return
    if name in p.active_prayers:
        p.active_prayers.remove(name)
        say(f"You deactivate {name}.", "grey")
        return
    if p.prayer_points <= 0:
        say("You have no prayer points left. Recharge at an altar.", "bmagenta")
        return
    out = [n for n in p.active_prayers if _prayers_clash(n, name)]
    p.active_prayers = [n for n in p.active_prayers if n not in out] + [name]
    say(f"You activate {name}." + (f" ({', '.join(out)} off)" if out else ""), "bmagenta", "bold")


@command("pray", "prayer", "prayers")
def cmd_pray(p: Player, arg: str) -> bool | None:
    want = arg.strip().lower()
    p.prayer_points = min(p.prayer_points, p.prayer_max())
    if want in ("recharge", "altar", "restore"):
        _recharge(p)
        return None
    if want in ("curses", "ancient curses", "normal", "regular"):
        return _swap_prayer_book(p, "curses" if "curses" in want else "normal")
    if want in ("off", "none", "clear"):
        p.active_prayers = []
        say("You close your mind and deactivate all prayers.", "grey")
        return None
    # players say 'ranged'; the old gods say 'missiles'
    want = (
        want.replace("protect from ranged", "protect from missiles")
        .replace("protect from range", "protect from missiles")
        .replace("deflect ranged", "deflect missiles")
    )
    if not want:
        _list_prayers(p)
    elif want in PRAYERS:
        _toggle_prayer(p, want)
    else:
        say(f"There's no prayer called '{want}'. Type 'pray' to list them.")
    return None


@command("bury", repeats=True)
def cmd_bury(p: Player, arg: str) -> bool | None:
    bone = arg.strip().lower() or "bones"
    if bone not in ITEMS or "bury" not in ITEMS[bone]:
        # bury any bones
        bone = "big bones" if p.has("big bones") else "bones"
    if not p.has(bone):
        say("You have no bones to bury.")
        return None
    p.take(bone)
    skill, xp = ITEMS[bone]["bury"]
    say(f"You dig a hole and bury the {bone}.")
    if ROOMS[p.location].get("chaos_altar"):
        xp = int(xp * 1.5)
        say("The chaos altar drinks the offering greedily. (+50% xp)", "purple")
    p.gain_xp(skill, xp)
    return True


_BIG = {"turmoil", "anguish", "torment"}
_PRAYER_WORDS = {
    "redemption": "below 10% health, heals and uses all your prayer points",
    "sap warrior": "melee monsters lose up to 10% accuracy",
    "sap ranger": "ranged monsters lose up to 10% accuracy",
    "sap mage": "magic monsters lose up to 10% accuracy",
    "sap defence": "the monster loses up to 10% defence",
    "leech energy": "each hit gives 1 run energy",
    "leech special": "each hit gives 2 special energy",
    "soul split": "heals a quarter of the damage you deal",
}


def overhead(name: str) -> bool:
    """Only one of these can hang over your head at a time."""
    return bool(PRAYERS[name][3]) or name in ("redemption", "soul split")


def in_book(p: Player, name: str) -> bool:
    return (name in CURSES) == (p.prayer_book == "curses")


def prayer_words(name: str) -> str:
    _lvl, _drain, boost, prot = PRAYERS[name]
    words = [
        f"+{v * 100:.0f}% "
        + {
            "rstr": "ranged damage",
            "mdmg": "magic damage",
            "ranged": "ranged" if "rstr" in boost else "ranged and its damage",
        }.get(k, k)
        for k, v in boost.items()
    ]
    if prot:
        words.append(
            f"halves {prot} damage" + (", and sends a tenth of it back" if name in CURSES else "")
        )
    if name.startswith("leech") and boost:
        words.append("grows to +10% as you hit, and takes 10% from the monster")
    if name in _BIG:
        words.append("the monster loses up to 10% defence")
    return ", ".join(words) or _PRAYER_WORDS[name]


def _curse_kind(name: str) -> str:
    return "big" if name in _BIG else name.split()[0]


def _prayers_clash(a: str, b: str) -> bool:
    """Two prayers that cannot run together: the newer one wins."""
    kinds = {_curse_kind(a), _curse_kind(b)}
    return (
        (overhead(a) and overhead(b))
        or bool(set(PRAYERS[a][2]) & set(PRAYERS[b][2]))
        or (len(kinds) == 2 and kinds <= {"sap", "leech", "big"})
    )


def _swap_prayer_book(p: Player, want: str) -> bool | None:
    if quest_stage(p, "temple_senntisten") != "complete":
        say(
            "You only know the regular prayers. (Quest: The Temple at Senntisten, "
            "Ali the Wise in Nardah)",
            "byellow",
        )
        return None
    if want == p.prayer_book:
        say(
            f"You are already using {'the curses' if want == 'curses' else 'regular prayers'}.",
            "grey",
        )
        return None
    if p.location != "senntisten" and not house_perk(p, "chapel altar"):
        say(
            "You can change prayer books at the altar of Senntisten, or at your own chapel altar.",
            "byellow",
        )
        return None
    p.prayer_book, p.active_prayers = want, []
    say(
        "You turn to "
        + ("the ANCIENT CURSES." if want == "curses" else "the regular prayers.")
        + " ('pray' lists them)",
        "bmagenta",
        "bold",
    )
    return True

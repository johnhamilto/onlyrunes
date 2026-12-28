"""Potions: the recipes for the higher ones, and what drinking each does."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, POTIONS, Monster, command
from onlyrunes.core.term import say
from onlyrunes.systems.character.consumables import (
    BREW_HEAL,
    POTION_KILLS,
    heal_top,
    potion_on,
    swallow,
)


def _potions_carried(p: Player) -> list[str]:
    return [i for i in p.inventory if ITEMS.get(i, {}).get("potion")]


def _boost_amount(p: Player, skill: str, tier: int) -> int:
    base = p.base_lvl(skill)
    if skill in ("ranged", "magic"):
        return 4 + int(base * 0.10)
    return (5 + int(base * 0.15)) if tier >= 1 else (3 + int(base * 0.10))


def _potion_named(name: str, pots: list[str]) -> str:
    """The potion a player means: with no name the first, else the only one that starts so."""
    if not name:
        return pots[0]
    starts = [pot for pot in pots if pot.startswith(name)]
    return starts[0] if name not in POTIONS and len(starts) == 1 else name


@command("drink")
@extensible
def cmd_drink(p: Player, arg: str) -> None:
    name = arg.strip().lower()
    pots = _potions_carried(p)
    if not name and not pots:
        say("You have no potions to drink. Brew some with Herblore.", "grey")
        return
    name = _potion_named(name, pots)
    if name not in pots:
        say(f"You have no {name} to drink.", "grey")
        return
    kind, target, tier = POTIONS[name]["effect"]
    p.take(name)
    if kind in ("fire", "brew") or target in ("stats", "all") or (kind == "cure" and tier):
        if not _drink_effect(p, name, kind, target, tier):
            p.add(name)
    elif kind == "boost":
        _drink_boost(p, name, target, tier)
    elif kind == "restore" and target == "prayer":
        amt = int(p.prayer_max() * 0.3) + 7
        p.prayer_points = min(p.prayer_max(), p.prayer_points + amt)
        say(
            f"You drink the {name}. Prayer points: {int(p.prayer_points)}/{int(p.prayer_max())}.",
            "bwhite",
            "bold",
        )
    elif kind == "restore" and target == "energy":
        p.run_energy = min(100, p.run_energy + (80 if tier else 40))
        say(f"You drink the {name}. Run energy: {int(p.run_energy)}/100.", "lime")
    elif kind == "cure" and target == "poison":
        p.poison = 0
        say(f"You drink the {name}. The poison is neutralised.", "bgreen")


def _drink_boost(p: Player, name: str, target: str | tuple[str, ...], tier: int) -> None:
    """Raise one skill, or every skill of a combined potion."""
    skills = target if isinstance(target, tuple) else (target,)
    for s in skills:
        p.stat_boost[s] = max(p.stat_boost.get(s, 0), _boost_amount(p, s, tier))
    if isinstance(target, tuple):
        boosts = ", ".join(f"{s} +{p.stat_boost[s]}" for s in skills)
        say(f"You drink the {name}. Boosted: {boosts}.", "lime", "bold")
    else:
        amt = _boost_amount(p, target, tier)
        say(f"You drink the {name}. Your {target} is boosted by {amt}!", "lime", "bold")


_SUPERS = ("attack", "strength", "defence")
# (what kind, which skill or stats, strength)
Effect = tuple[str, str | tuple[str, ...], int]
# potion: (level, xp, value, effect, (herb, second) or everything it needs, what it does)
HIGH_POTIONS: dict[str, tuple[int, float, int, Effect, tuple[str, str] | dict[str, int], str]] = {
    "restore potion": (
        22,
        62.5,
        100,
        ("restore", "stats", 0),
        ("harralander", "red spiders' eggs"),
        "restores drained combat stats",
    ),
    "superantipoison": (
        48,
        106.3,
        200,
        ("cure", "poison", 1),
        ("irit leaf", "unicorn horn dust"),
        f"cures poison and keeps it away for {POTION_KILLS} kills",
    ),
    "super energy": (
        52,
        117.5,
        200,
        ("restore", "energy", 1),
        ("avantoe", "mort myre fungus"),
        "restores 80% run energy",
    ),
    "super restore": (
        63,
        142.5,
        600,
        ("restore", "all", 0),
        ("snapdragon", "red spiders' eggs"),
        "restores every drained stat, and prayer by half your level + 10",
    ),
    "antifire": (
        69,
        157.5,
        500,
        ("fire", "fire", 0),
        ("lantadyme", "dragon scale dust"),
        "cuts dragonfire to a third, or to nothing with a dragonfire "
        f"shield, for {POTION_KILLS} kills",
    ),
    "ranging potion": (
        72,
        162.5,
        500,
        ("boost", "ranged", 1),
        ("dwarf weed", "wine of zamorak"),
        "boosts ranged",
    ),
    "magic potion": (
        76,
        172.5,
        500,
        ("boost", "magic", 1),
        ("lantadyme", "potato cactus"),
        "boosts magic",
    ),
    "saradomin brew": (
        81,
        180,
        1200,
        ("brew", "hitpoints", 0),
        ("toadflax", "bird's nest"),
        f"heals {BREW_HEAL}, even above your maximum, and boosts defence; counts as food",
    ),
    "super combat": (
        90,
        150,
        1500,
        ("boost", _SUPERS, 1),
        {"torstol": 1, "super attack": 1, "super strength": 1, "super defence": 1},
        "a super attack, strength and defence in one",
    ),
    "super antifire": (
        92,
        130,
        2500,
        ("fire", "superfire", 0),
        {"antifire": 1, "superior dragon bones": 1},
        f"no dragonfire damage at all for {POTION_KILLS} kills",
    ),
    "overload": (
        96,
        300,
        1500,
        ("boost", _SUPERS + ("ranged", "magic"), 1),
        {"torstol": 1, "super combat": 1, "ranging potion": 1, "magic potion": 1},
        "every combat boost in one drink",
    ),
}


def brew_needs(name: str) -> dict[str, int]:
    r = POTIONS[name]
    needs: dict[str, int] | None = r.get("needs")
    return needs or {r["herb"]: 1, r["second"]: 1, "vial of water": 1}


def _drink_effect(p: Player, name: str, kind: str, target: str, tier: int) -> bool:
    """The effects that came with the higher potions. Returns False, with the
    bottle still full, when it would do nothing."""
    if kind == "restore":
        drained = {s: n for s, n in p.stat_drain.items() if n > 0}
        if not drained and (target == "stats" or p.prayer_points >= p.prayer_max()):
            say(f"Nothing to restore. You keep the {name}.", "grey")
            return False
        p.stat_drain = (
            {}
            if target == "all"
            else {
                s: n - (10 + p.base_lvl(s) * 3 // 10)
                for s, n in drained.items()
                if n > 10 + p.base_lvl(s) * 3 // 10
            }
        )
        text = "Your stats are restored" if not p.stat_drain else "Your stats recover"
        if target == "all":
            p.prayer_points = min(p.prayer_max(), p.prayer_points + int(p.prayer_max() * 0.5) + 10)
            text += f". Prayer points: {int(p.prayer_points)}/{int(p.prayer_max())}"
        say(f"You drink the {name}. {text}.", "lime", "bold")
    elif kind == "fire" or kind == "cure":
        p.poison = 0 if kind == "cure" else p.poison
        p.potion_kills = dict(p.potion_kills, **{target: POTION_KILLS})
        say(
            f"You drink the {name}. {'Dragonfire' if kind == 'fire' else 'Poison'} "
            f"protection for {POTION_KILLS} kills.",
            "orange" if kind == "fire" else "bgreen",
        )
    elif kind == "brew":
        if p.hp >= heal_top(p, name):
            say(f"You can't hold any more health. You keep the {name}.", "grey")
            return False
        p.add(name)  # cmd_drink took it; swallow takes it again
        swallow(p, name)
        say(f"You drink the {name}. (HP: {p.hp}/{p.max_hp})", "lime", "bold")
    return True


_COMBAT_POTIONS = (
    "super strength",
    "super attack",
    "super defence",
    "strength potion",
    "attack potion",
    "defence potion",
)


def _wanted_potions(p: Player, m: Monster) -> Iterator[str]:
    """Potions that would help in this fight, the most urgent first."""
    if p.poison > 0:
        yield from ("superantipoison", "antipoison")
    if max(p.stat_drain.values(), default=0) >= 5:
        yield from ("super restore", "restore potion")
    if p.prayer_points < p.prayer_max() * 0.4:
        yield from ("prayer potion", "super restore")
    if m.get("fiery") and not potion_on(p, "fire") and not potion_on(p, "superfire"):
        yield from ("super antifire", "antifire")
    if not any(v > 0 for v in p.stat_boost.values()):
        yield "overload"
        yield {"ranged": "ranging potion", "magic": "magic potion"}.get(p.style, "super combat")
        yield from _COMBAT_POTIONS


def handy_potion(p: Player, m: Monster) -> str | None:
    """The potion worth a button in this fight, or the first one carried."""
    pots = [i for i in _potions_carried(p) if "heal" not in ITEMS[i]]
    return next((i for i in _wanted_potions(p, m) if i in pots), next(iter(pots), None))

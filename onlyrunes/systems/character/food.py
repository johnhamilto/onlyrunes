"""Food."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import paint, say
from onlyrunes.systems.character.consumables import foods_carried, heal_top, swallow


@command("eat")
@extensible
def cmd_eat(p: Player, arg: str) -> None:
    item = arg.strip().lower()
    foods = foods_carried(p)
    if not item:
        if not foods:
            say("You have no food.")
            return
        item = foods[0]
    if "heal" not in ITEMS.get(item, {}):
        # 'eat trout' should find your cooked trout
        near = [f for f in foods if item in f]
        if near:
            item = near[0]
        else:
            say(f"You can't eat {item}.")
            return
    if p.hp >= heal_top(p, item):
        say("You're already at full health — save the food.", "grey")
        return
    if not p.has(item):
        say(f"You have no {item}.")
        return
    swallow(p, item)
    say(f"You eat the {item}. (HP: {p.hp}/{p.max_hp})")


def autoeat_bite(p: Player) -> str | None:
    """Reflex-eat when badly hurt in interactive combat ('autoeat' toggles)."""
    if p.duel and p.duel["rule"] == "no food":
        return None
    food = next(iter(foods_carried(p)), None)
    if not food:
        return None
    swallow(p, food)
    note = ""
    seen = p.tips_seen
    if seen is None:
        seen = p.tips_seen = []
    if "autoeat" not in seen:
        seen.append("autoeat")
        note = " 'autoeat off' to disable."
    print("  " + paint(f"(autoeat: you wolf down a {food} — hp {p.hp}/{p.max_hp}.{note})", "lime"))
    return food


@command("autoeat")
def cmd_autoeat(p: Player, arg: str) -> None:
    a = arg.strip().lower()
    if a in ("on", "off"):
        p.autoeat = a == "on"
    elif a:
        say("'autoeat on' or 'autoeat off'.", "grey")
        return
    else:
        p.autoeat = not p.autoeat
    say(
        "Autoeat is "
        + (
            "ON — you'll reflexively eat when badly hurt in combat."
            if p.autoeat
            else "OFF — you eat only when you say so."
        ),
        "bcyan",
    )

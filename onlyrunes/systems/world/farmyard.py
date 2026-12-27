"""Farm work without a skill: eggs, milk, wool, grain and flour."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, command
from onlyrunes.core.term import say


@command("collect")
@extensible
def cmd_collect(p: Player, _a: str) -> None:
    if p.location != "lumbridge_farm":
        say("There are no eggs here.")
        return
    p.add("egg")
    say("You take a fresh egg from the chicken coop.")


@command("milk")
def cmd_milk(p: Player, _a: str) -> None:
    if p.location not in ("lumbridge_farm",):
        say("There's no cow to milk here.")
        return
    if not p.has("bucket"):
        say("You need an empty bucket.")
        return
    p.take("bucket")
    p.add("bucket of milk")
    say("You milk the cow, filling your bucket.")


@command("pick", repeats=True)
def cmd_pick(p: Player, arg: str) -> bool | None:
    picks = ROOMS[p.location].get("pick", [])
    if not picks:
        say("There's nothing to pick here.")
        return None
    want = arg.strip().lower()
    item = next((i for i in picks if want and want in i), None if want else picks[0])
    if not item:
        say(f"No {want} to pick here. You can pick: {', '.join(picks)}")
        return None
    p.add(item)
    say("You pick some wheat, gathering grain." if item == "grain" else f"You pick some {item}.")
    return True


@command("mill")
def cmd_mill(p: Player, _a: str) -> None:
    if p.location != "windmill":
        say("You need a windmill.")
        return
    if not p.has("grain"):
        say("You have no grain.")
        return
    if not p.has("pot"):
        say("You need an empty pot to catch the flour.")
        return
    p.take("grain")
    p.take("pot")
    p.add("pot of flour")
    say("You grind the grain into a pot of flour.")


@command("shear")
def cmd_shear(p: Player, _a: str) -> None:
    if p.location not in ("lumbridge_farm", "cow_field"):
        say("There are no sheep here.")
        return
    if not p.find_tool("shears"):
        say("You need shears.")
        return
    p.add("wool")
    say("You shear a sheep and collect some wool.")

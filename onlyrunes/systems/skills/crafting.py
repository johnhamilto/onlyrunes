"""Crafting: spinning, tanning, leather, and a few one-of-a-kind pieces."""

from __future__ import annotations

from collections.abc import Callable

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.skills.jewellery import JEWELLERY, craft_jewellery


@command("spin", repeats=True)
def cmd_spin(p: Player, arg: str) -> bool | None:
    r = ROOMS[p.location]
    if not r.get("spinning_wheel"):
        say("You need a spinning wheel (Lumbridge Castle, Crafting Guild).")
        return None
    want = arg.strip().lower()
    # flax -> bow string (Crafting); wool -> ball of wool
    if (want in ("flax", "bow string", "bowstring")) or (
        not want and p.has("flax") and not p.has("wool")
    ):
        if not p.has("flax"):
            say("You have no flax to spin.")
            return None
        p.take("flax")
        p.add("bow string")
        say("You spin the flax into a bow string.", "bcyan")
        p.gain_xp("crafting", 15)
        return True
    if not p.has("wool"):
        say("You have no wool (or flax) to spin.")
        return None
    p.take("wool")
    p.add("ball of wool")
    say("You spin the wool into a ball of wool.")
    p.gain_xp("crafting", 2.5)
    return True


# hide -> (leather product, coin fee per hide). Content adds the dragonhides.
TAN_HIDES: dict[str, tuple[str, int]] = {"cowhide": ("leather", 1)}


@command("tan", repeats=True)
def cmd_tan(p: Player, arg: str) -> bool | None:
    r = ROOMS[p.location]
    if not r.get("tanner"):
        say("You need a tanner (Al Kharid, Crafting Guild).")
        return None
    want = arg.strip().lower()
    hide = want if want in TAN_HIDES else next((h for h in TAN_HIDES if p.has(h)), None)
    if not hide or not p.has(hide):
        say("You have no hide to tan. Tannable: " + ", ".join(TAN_HIDES))
        return None
    leather, fee = TAN_HIDES[hide]
    if not p.has("coins", fee):
        say(f"The tanner charges {fee} coin(s) per {hide}.")
        return None
    p.take(hide)
    p.take("coins", fee)
    p.add(leather)
    say(f"The tanner turns your {hide} into {leather}.")
    return True


# product -> (material, qty, crafting level, xp).  Needs a needle + thread.
CRAFT_RECIPES: dict[str, tuple[str, int, int, float]] = {"leather body": ("leather", 1, 1, 25)}


@command("craft", repeats=True)
@extensible
def cmd_craft(p: Player, arg: str) -> bool | None:
    name = arg.strip().lower()
    name = {"body": "leather body", "leather": "leather body"}.get(name, name)
    if "trident" in name:  # magic fang + trident of the seas
        if not (p.has("magic fang") and p.has("trident of the seas")):
            say("The swamp trident takes a magic fang AND a trident of the seas.")
            return None
        if p.lvl("crafting") < 59:
            say("You need crafting level 59 to set the fang.")
            return None
        p.take("magic fang")
        p.take("trident of the seas")
        p.add("trident of the swamp")
        p.gain_xp("crafting", 300)
        say(
            "You seat the magic fang in the trident's head — TRIDENT OF THE SWAMP.",
            "bgreen",
            "bold",
        )
        return True
    if name in JEWELLERY:
        return craft_jewellery(p, name)
    rec = CRAFT_RECIPES.get(name)
    if not rec:
        say(
            "You can craft: " + ", ".join(CRAFT_RECIPES) + ". (Also 'spin' wool/flax, 'tan' hides.)"
        )
        say(
            "At a furnace, with a gold bar: "
            + ", ".join(JEWELLERY)
            + " ('cut' uncut gems with a chisel first).",
            "grey",
        )
        return None
    mat, qty, lvl, xp = rec
    if p.lvl("crafting") < lvl:
        say(f"You need crafting level {lvl} to make {name}.")
        return None
    if not p.find_tool("needle"):
        say("You need a needle.")
        return None
    if not p.has("thread"):
        say("You need thread.")
        return None
    if not p.has(mat, qty):
        say(f"You need {qty}x {mat}.")
        return None
    p.take(mat, qty)
    p.take("thread")
    p.add(name)
    say(f"You stitch together {name}.")
    p.gain_xp("crafting", xp)
    return True


CRYSTAL_HARPOON = {"dragon harpoon": 1, "crystal shard": 40}


@cmd_craft.around
def _craft_crystal_harpoon(
    inner: Callable[[Player, str], bool | None], p: Player, arg: str
) -> bool | None:
    if "harpoon" not in arg.lower():
        return inner(p, arg)
    if p.lvl("crafting") < 76:
        say("You need crafting level 76 to sing a crystal harpoon.", "byellow")
        return None
    short = [f"{q - p.count(i)} more {i}" for i, q in CRYSTAL_HARPOON.items() if not p.has(i, q)]
    if short:
        say("For a crystal harpoon you still need: " + ", ".join(short) + ".", "byellow")
        return None
    for i, q in CRYSTAL_HARPOON.items():
        p.take(i, q)
    p.add("crystal harpoon")
    say("The shards climb the dragon harpoon and close over it: CRYSTAL HARPOON.", "bcyan", "bold")
    p.gain_xp("crafting", 1000)
    return True

"""What the gathering and making capes do: a little more made, or materials kept."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Protocol

from onlyrunes.core.player import Player, cape_perk
from onlyrunes.core.tables import ITEMS, POTIONS, ROCKS, RUNECRAFT
from onlyrunes.core.term import say
from onlyrunes.systems.commands.repeat import changes
from onlyrunes.systems.house.building import cmd_build
from onlyrunes.systems.house.cape_rack import some_more
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.systems.skills.farming import cmd_farm
from onlyrunes.systems.skills.fishing import cmd_fish
from onlyrunes.systems.skills.fletching import FLETCH_AMMO, cmd_fletch
from onlyrunes.systems.skills.gathering import cmd_chop, cmd_mine
from onlyrunes.systems.skills.herblore import cmd_brew
from onlyrunes.systems.skills.jewellery import GEM_CUT, cmd_cutgem
from onlyrunes.systems.skills.patches import cmd_harvest
from onlyrunes.systems.skills.runecraft import cmd_craftrune


def _gathered(skill: str, item: str) -> bool:
    if skill == "woodcutting":
        return item.endswith("logs")
    if skill == "fishing":
        return item.startswith("raw ")
    if skill == "mining":
        return item in {v[0] for v in ROCKS.values()} or item in GEM_CUT
    if skill == "runecrafting":
        return item in RUNECRAFT
    if skill == "herblore":
        return item in POTIONS
    if skill == "fletching":
        return item in FLETCH_AMMO
    return skill == "farming" and "seed" not in item and item not in ("acorn", "coins")


Command = Callable[[Player, str], bool | None]


class Perk(Protocol):
    """A layer around a command: it gets the command itself first."""

    def __call__(self, plain: Command, /, p: Player, arg: str) -> bool | None: ...


def _with_cape(skill: str) -> Perk:
    """A command's cape perk: a little more made, or materials kept."""

    def perk(plain: Command, /, p: Player, arg: str) -> bool | None:
        if not cape_perk(p, skill):
            return plain(p, arg)
        before = dict(p.inventory)
        r = plain(p, arg)
        used, made = changes(p, before)
        if skill in ("crafting", "construction"):
            keep = {
                i: q
                for i, q in used.items()
                if ITEMS[i]["value"] <= 5000
                and i != "coins"
                and (skill == "crafting" or i.endswith("plank"))
            }
            if r and keep and random.random() < 0.10:
                for i, q in keep.items():
                    p.add(i, q)
                say(f"Your {skill} cape saves the materials.", "bgreen")
            return r
        for i, q in made.items():
            if _gathered(skill, i):
                more = q * (random.random() < 0.10) if skill == "fletching" else some_more(q)
                if more:
                    p.add(i, more)
                    say(f"Your {skill} cape gives {more} more {i}.", "bgreen")
        return r

    return perk


for _skill, _cmd in (
    ("woodcutting", cmd_chop),
    ("fishing", cmd_fish),
    ("mining", cmd_mine),
    ("runecrafting", cmd_craftrune),
    ("herblore", cmd_brew),
    ("fletching", cmd_fletch),
    ("crafting", cmd_craft),
    ("crafting", cmd_cutgem),
    ("farming", cmd_farm),
    ("farming", cmd_harvest),
    ("construction", cmd_build),
):
    _cmd.around(_with_cape(_skill))

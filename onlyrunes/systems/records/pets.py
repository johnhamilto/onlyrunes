"""Boss pets: a rare drop from each boss, one of which can follow you."""

from __future__ import annotations

import random
from collections.abc import Callable

from onlyrunes.core.player import Player
from onlyrunes.core.tables import PETS, command
from onlyrunes.core.term import say
from onlyrunes.systems.combat.victory import AFTER_SLAYER, on_kill
from onlyrunes.systems.records.collection_log import LOG_PAGES, LogPage, log_loot, log_pages
from onlyrunes.systems.world.look import cmd_look

PET_CHANCE = 1 / 500


@on_kill.listen(order=AFTER_SLAYER)
def _maybe_drop_pet(p: Player, target: str) -> None:
    pet = PETS.get(target)
    if pet and pet not in p.owned and random.random() < PET_CHANCE:
        p.add(pet)
        log_loot(p, pet, 1, target)
        say(f"Something small is following you: {pet.upper()}! ('pet {pet}')", "gold", "bold")


@command("pet", "pets")
def cmd_pet(p: Player, arg: str) -> None:
    want = arg.strip().lower()
    own = [i for i in PETS.values() if p.has(i) or p.bank.get(i)]
    if want in ("off", "none"):
        p.pet = None
        say("You walk alone.", "grey")
        return
    pet = next((i for i in own if want and want in i), None)
    if not pet:
        say(
            (f"'{want}' is not a pet of yours. " if want else "")
            + "Your pets: "
            + (
                ", ".join(own)
                or f"none. Each boss has one, about 1 in {round(1 / PET_CHANCE)} kills"
            )
            + ".",
            "bcyan",
        )
        return
    p.pet = pet
    say(f"{pet[0].upper() + pet[1:]} follows you.", "bgreen")


@cmd_look.around
def _look_with_pet(inner: Callable[[Player, str], None], p: Player, arg: str) -> None:
    inner(p, arg)
    pet = p.pet
    if pet:
        say(f"  {pet[0].upper() + pet[1:]} is with you.", "grey")


@log_pages.around
def _add_pet_page(inner: Callable[[], dict[str, LogPage]]) -> dict[str, LogPage]:
    if not LOG_PAGES:
        inner()
        # last, so that a boss's own page is found first
        LOG_PAGES["boss pets"] = {
            "section": "bosses",
            "from": list(PETS),
            "items": {pet: [(boss, PET_CHANCE)] for boss, pet in PETS.items()},
        }
    return LOG_PAGES

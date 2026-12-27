"""Bank workers."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS, command
from onlyrunes.core.term import banner, paint, say
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.farming import SEEDS, best_seed, crop_name, farm_gate
from onlyrunes.systems.world.clock import time_passes

# People you hire once, who then work from your bank. Each entry in BANK_WORK
# is called once per player action. Gardeners are the first kind.

# place: (name, farming level, fee). They keep beds of their own next to yours,
# one for each crop patch in the place, and leave trees to you.
GARDENERS = {
    "lumbridge_farm": ("Fayeth", 5, 500),
    "falador_park": ("Elstan", 20, 5000),
    "catherby": ("Dantaera", 35, 25000),
    "ardougne": ("Kragen", 50, 75000),
    "canifis": ("Lyra", 65, 200000),
    "your_house": ("Alain", 80, 500000),
}


def _gardener_beds(room: str) -> list[str]:
    kinds = ["allotment", "herb"] if room == "your_house" else ROOMS[room]["patches"]
    return [t for t in kinds if t != "tree"]


def _garden_work(p: Player) -> None:
    now = p.actions
    for beds in p.gardeners.values():
        for ptype, crop in beds.items():
            if crop and now - crop["at"] >= SEEDS[crop["seed"]][2]:
                _t, _l, _g, product, lo, hi, _x = SEEDS[crop["seed"]]
                qty = random.randint(lo, hi)
                p.bank[product] = p.bank.get(product, 0) + qty
                p.garden_haul[product] = p.garden_haul.get(product, 0) + qty
                crop = beds[ptype] = None
            if not crop:
                seed = best_seed(p, ptype, p.bank)
                if seed:
                    p.bank[seed] -= 1
                    if not p.bank[seed]:
                        del p.bank[seed]
                    beds[ptype] = {"seed": seed, "at": now}


BANK_WORK = [_garden_work]


@time_passes.listen(order=0)
def _bank_work(p: Player) -> None:
    for job in BANK_WORK:
        job(p)


def gardener_haul(p: Player) -> None:
    """Say what came in since the last look."""
    haul = p.garden_haul
    if haul:
        say(
            "  Your gardeners put in your bank: "
            + ", ".join(f"{q:,} {i}" for i, q in haul.items())
            + ".",
            "bgreen",
        )
        p.garden_haul = {}


def gardener_report(p: Player) -> None:
    mine = p.gardeners
    if not mine:
        say(
            "  Gardeners plant the seeds in your bank and bring the harvest there. "
            "'gardeners' lists who you can hire.",
            "grey",
        )
        return
    for room, beds in mine.items():
        work = []
        for t, crop in beds.items():
            left = crop and max(0, SEEDS[crop["seed"]][2] - p.actions + crop["at"])
            work.append(f"{crop_name(crop['seed'])} (~{left})" if crop else f"no {t} seeds")
        print(
            "  "
            + paint(f"{GARDENERS[room][0]:9}", "bcyan")
            + paint(f"{ROOMS[room]['name']}: " + ", ".join(work), "grey")
        )
    seeds = sum(q for i, q in p.bank.items() if i in SEEDS and SEEDS[i][0] != "tree")
    say(
        f"  {seeds:,} seeds left in the bank for them ('deposit seeds' adds yours). "
        "They only plant what you could.",
        "grey",
    )
    gardener_haul(p)


@command("gardeners", "gardener")
def cmd_gardeners(p: Player, _a: str) -> None:
    if not farm_gate(p):
        return
    banner("Gardeners", color="green", line_color="green")
    mine = p.gardeners
    for room, (name, lvl, fee) in GARDENERS.items():
        if room not in mine:
            print(
                "  "
                + paint(f"{name:9}", "bwhite" if p.lvl("farming") >= lvl else "grey")
                + paint(
                    f"{ROOMS[room]['name']}: farming {lvl}, {fee:,} coins"
                    + (" (needs the garden)" if room == "your_house" else ""),
                    "grey",
                )
            )
    say("  Go there and 'hire gardener'. You pay once.", "grey")
    if mine:
        gardener_report(p)


@command("hire")
def cmd_hire(p: Player, arg: str) -> bool | None:
    if not farm_gate(p):
        return None
    who = GARDENERS.get(p.location)
    if not who or not room_view(p).get("patches"):
        say("There's no gardener here to hire. 'gardeners' lists them.", "grey")
        return None
    name, lvl, fee = who
    if p.location in p.gardeners:
        say(f"{name} already works for you.", "grey")
        return None
    if not arg.strip():
        say(
            f'{name}: "{fee:,} coins, once, and farming {lvl} so you know good '
            "work when you see it. Bank your seeds and I'll plant them in my own "
            f"beds and bank the harvest.\" ('hire gardener')",
            "bgreen",
        )
        return None
    if p.lvl("farming") < lvl:
        say(f"{name} works for farmers of level {lvl} and up.", "byellow")
        return None
    if not p.has("coins", fee):
        say(f"{name} asks {fee:,} coins. You have {p.coins:,}.", "byellow")
        return None
    p.take("coins", fee)
    p.gardeners[p.location] = {t: None for t in _gardener_beds(p.location)}
    say(
        f"{name} shakes your hand. Seeds in your bank will now be planted here, "
        "and the harvest goes to your bank.",
        "bgreen",
        "bold",
    )
    return True

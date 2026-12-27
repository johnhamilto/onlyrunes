"""Run energy: what a room costs, how it comes back, and how graceful clothes help."""

from __future__ import annotations

from onlyrunes.core.player import Player, cape_perk, has_upgrade, house_perk
from onlyrunes.systems.world.clock import time_passes


def step_energy(p: Player) -> float:
    """Run energy for one room: 8 at Agility 1, 3 at 99."""
    return (
        (8 - 5 * (min(99, p.lvl("agility")) - 1) / 98)
        * (0.75 if has_upgrade(p, "practice beams") else 1)
        * (0.75 if cape_perk(p, "agility") else 1)
        * (1 - graceful(p))
    )


def _energy_regen(p: Player) -> float:
    """Run energy back per action: 1 at Agility 1, 3 at 99."""
    return (1 + 2 * (min(99, p.lvl("agility")) - 1) / 98) * (1 + graceful(p))


@time_passes.listen(order=10)
def _catch_breath(p: Player) -> None:
    if p.run_energy < 100:
        p.run_energy = min(100, p.run_energy + _energy_regen(p))


def free_travel(p: Player) -> bool:
    return house_perk(p, "jewellery box")


def can_run(p: Player) -> bool:
    return p.run_energy >= step_energy(p)


# Old School's prices and its 30% faster energy. Here the full set also makes each
# room cost 30% less, since clothes have no weight in this game.
GRACE = {
    "hood": (35, "head"),
    "top": (55, "body"),
    "legs": (60, "legs"),
    "gloves": (30, "gloves"),
    "boots": (40, "boots"),
    "cape": (40, "cape"),
}


def graceful(p: Player) -> float:
    """The share of the graceful bonus worn: 0 to 0.30, a third of it for the set."""
    n = sum(p.equipment.get(slot) == f"graceful {s}" for s, (_n, slot) in GRACE.items())
    return n / len(GRACE) * 0.20 + (0.10 if n == len(GRACE) else 0)

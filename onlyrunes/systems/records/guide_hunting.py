"""What the item guide says about hunting: traps, falcons, bird houses and the herbiboar."""

from __future__ import annotations

from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.skills.birdhouses import BIRD_HOUSES
from onlyrunes.systems.skills.falconry import FALCONRY
from onlyrunes.systems.skills.herbiboar import herbiboar_herbs
from onlyrunes.systems.skills.hunter import HUNT, ground_name


@guide_rows.listen(order=31)
def _guide_hunting(guide: ItemGuide) -> None:
    for name, prey in HUNT.items():
        how = f"'settrap {name}', hunter {prey.level}: {ground_name(prey.ground)}"
        guide.put(prey.trap, "use", how)
        for item in prey.loot:
            guide.put(item, "get", how)
    for kebbit, (level, _xp, fur) in FALCONRY.items():
        guide.put(fur, "get", f"'falcon {kebbit}', hunter {level}: Piscatoris Falconry")
    for logs, (crafting, _cxp, hunter, _xp, _nests) in BIRD_HOUSES.items():
        guide.put(
            logs,
            "use",
            f"'birdhouse {logs}' on Fossil Island, hunter {hunter}, crafting {crafting}",
        )
    for item in ("bird's nest", "feather", "raw bird meat"):
        guide.put(item, "get", "bird houses on Fossil Island")
    for herb in herbiboar_herbs(None):
        guide.put(herb, "get", "herbiboars ('track'), hunter 80: Mushroom Forest")

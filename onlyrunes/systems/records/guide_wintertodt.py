"""What the item guide says about the Wintertodt's crates."""

from __future__ import annotations

from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.wintertodt.supplies import SUPPLIES, UNIQUES


@guide_rows.listen(order=32)
def _guide_crates(guide: ItemGuide) -> None:
    for item, chance in UNIQUES.items():
        guide.put(item, "get", f"the Wintertodt's supply crates, 1 in {round(1 / chance)} each")
    for skill, rows in SUPPLIES.items():
        for level, item, _low, _high in rows:
            guide.put(item, "get", f"the Wintertodt's supply crates, {skill} {level}")

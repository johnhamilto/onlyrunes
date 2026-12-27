"""How to train woodcutting, mining and fishing."""

from __future__ import annotations

from onlyrunes.core.tables import FISH, ROCKS, TREES
from onlyrunes.core.training import Guide, trains
from onlyrunes.systems.skills.fishing import FISH_SPOTS
from onlyrunes.web.lookup.wording import where


@trains("woodcutting")
def _woodcutting() -> Guide:
    return (
        ["XP is per log cut. Better axes chop faster in repeated runs."],
        [(lv, "chop " + t, xp, where("trees", t)) for t, (_i, lv, xp) in TREES.items()],
    )


@trains("mining")
def _mining() -> Guide:
    return (
        ["XP is per ore. Better pickaxes mine faster in repeated runs."],
        [(lv, "mine " + t, xp, where("rocks", t)) for t, (_i, lv, xp) in ROCKS.items()],
    )


@trains("fishing")
def _fishing() -> Guide:
    return (
        [
            "Each fish needs the tool shown in brackets. 'fish <name>' picks one.",
            "A dragon harpoon (61) or crystal harpoon (71) catches faster at harpoon spots.",
        ],
        [
            (
                lv,
                f"fish {f.replace('raw ', '')} ({FISH_SPOTS[tool][1]})",
                xp,
                where("fish_tools", tool),
            )
            for tool, fish in FISH.items()
            for f, lv, xp in fish
        ],
    )

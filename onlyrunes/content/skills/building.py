"""The Varrock sawmill and the plot for your own house."""

from __future__ import annotations

from onlyrunes.core.tables import REGIONS, ROOMS

ROOMS.update(
    {
        "sawmill": dict(
            name="Varrock Sawmill",
            desc="A creaking mill north of the Grand Exchange. The operator "
            "saws logs into planks for a fee. ('saw logs [n]' — plain 25gp, "
            "oak 60gp, teak 125gp, mahogany 375gp)",
            exits={"south": "grand_exchange"},
        ),
        "your_house": dict(
            name="Your House",
            desc="Your own plot on the edge of Rimmington. What it becomes is "
            "up to you. ('build' to see what you can add)",
            exits={"out": "rimmington"},
        ),
    }
)
ROOMS["grand_exchange"]["exits"]["mill"] = "sawmill"
ROOMS["grand_exchange"]["desc"] += " A sawmill creaks to the north ('mill')."
ROOMS["rimmington"]["exits"]["house"] = "your_house"
ROOMS["rimmington"]["desc"] += " Your house plot sits west of the village ('house')."
REGIONS.update({"sawmill": "Varrock", "your_house": "Rimmington"})

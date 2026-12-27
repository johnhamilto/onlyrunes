"""Record the expected results: python3 tests/golden/record.py [path to the game]."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parents[2]))

import adventure
import play

if __name__ == "__main__":
    adventure.enable_web()
    # the page asks for this first, before anything is played
    (play.EXPECTED / "lookup.txt").write_text(play.digest(adventure.web_lookup()) + "\n")
    for scenario in play.SCENARIOS:
        lines = play.record(adventure, scenario)
        (play.EXPECTED / f"{scenario.name}.tsv").write_text("\n".join(lines) + "\n")
    print(f"recorded {len(play.SCENARIOS)} playthroughs")

"""Record the expected results again: python3 tests/golden/record.py

Only do this after a change that is meant to alter what the game says or does, and say
which in the commit. tests/test_golden.py compares every later version with these files.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parents[2]), str(Path(__file__).parents[1])]

if __name__ == "__main__":
    from golden import play
    from onlyrunes.web import api

    api.enable_web()
    (play.EXPECTED / "lookup.txt").write_text(play.digest(api.web_lookup()) + "\n")
    for scenario in play.SCENARIOS:
        lines = play.record(api, scenario)
        (play.EXPECTED / f"{scenario.name}.tsv").write_text("\n".join(lines) + "\n")
    print(f"recorded {len(play.SCENARIOS)} playthroughs")

"""The teleport spell to your house."""

from __future__ import annotations

from onlyrunes.core.tables import SPELLS

# Old School's other city teleports, now that they save time.
SPELLS.update(
    {
        "house teleport": {
            "type": "tele",
            "dest": "your_house",
            "lvl": 40,
            "xp": 30,
            "runes": {"air rune": 1, "earth rune": 1, "law rune": 1},
        },
        "camelot teleport": {
            "type": "tele",
            "dest": "seers_village",
            "lvl": 45,
            "xp": 55.5,
            "runes": {"air rune": 5, "law rune": 1},
        },
        "ardougne teleport": {
            "type": "tele",
            "dest": "ardougne",
            "lvl": 51,
            "xp": 61,
            "runes": {"water rune": 2, "law rune": 2},
        },
        "watchtower teleport": {
            "type": "tele",
            "dest": "yanille",
            "lvl": 58,
            "xp": 68,
            "runes": {"earth rune": 2, "law rune": 2},
        },
        "trollheim teleport": {
            "type": "tele",
            "dest": "trollheim",
            "lvl": 61,
            "xp": 68,
            "runes": {"fire rune": 2, "law rune": 2},
        },
    }
)

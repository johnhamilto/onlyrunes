"""Achievements for filling the collection log."""

from __future__ import annotations

from onlyrunes.systems.records.achievements import ACHIEVEMENTS

# --- achievements -------------------------------------------------------------------
ACHIEVEMENTS.update(
    {
        "log_page": ("Page Turner", "Finish a page of your collection log."),
        "log_half": ("Curator", "Fill half of your collection log."),
        "log_full": ("Completionist", "Fill every slot in your collection log."),
    }
)

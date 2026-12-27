"""Shared wording for the training notes."""

from __future__ import annotations

from onlyrunes.core.tables import ROOMS


def where(key: str, val: bool | str) -> str:
    """The places that have this: `where("trees", "oak")`, `where("range", True)`."""
    found = []
    for r in ROOMS.values():
        v = r.get(key)
        if ((v is True and val is True) or (isinstance(v, (list, tuple)) and val in v)) and r[
            "name"
        ] not in found:
            found.append(r["name"])
    return ", ".join(found)


def mats(d: dict[str, int]) -> str:
    return ", ".join(f"{q} {i}" for i, q in d.items())

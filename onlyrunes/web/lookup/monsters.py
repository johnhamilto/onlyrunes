"""Every monster that lives somewhere, for the Look Up panel."""

from __future__ import annotations

from onlyrunes.core.tables import MONSTERS, ROOMS, SLAYER_TARGETS, Monster
from onlyrunes.systems.records.examine import drop_rarity
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS, TURAEL_TARGETS


def _homes() -> dict[str, list[str]]:
    """{monster: [room names]} for everything that lives in a room. Monsters
    that only appear in quests and scripted fights are left out on purpose."""
    homes: dict[str, list[str]] = {}
    for room in ROOMS.values():
        for name in room.get("monsters") or []:
            if name in MONSTERS and room["name"] not in homes.setdefault(name, []):
                homes[name].append(room["name"])
    return homes


def _details(m: Monster, rooms: list[str]) -> list[str]:
    lines = [
        f"Hitpoints {m['hp']}, max hit {m['max_hit']}, attacks with "
        + "/".join(m.get("atktype", ["crush"]))
    ]
    weak = m.get("weakness") or m.get("weak")
    if weak:
        lines.append(f"Weak to {weak}")
    if m.get("slayer_req"):
        lines.append(f"Needs slayer {m['slayer_req']}")
    lines.append("Found at: " + ", ".join(rooms))
    drops = []
    for item, low, high, chance in sorted(m["drops"], key=lambda drop: -drop[3]):
        amount = f" {low}-{high}" if high > low else f" x{low}" if low > 1 else ""
        drops.append(f"{item}{amount} ({drop_rarity(chance)[0]})")
    if drops:
        lines.append("Drops: " + ", ".join(drops))
    return lines


def _tags(name: str) -> str:
    """Which slayer masters assign it (t, v, d), and b for a boss."""
    masters = {"t": TURAEL_TARGETS, "v": SLAYER_TARGETS, "d": DURADEL_TARGETS}
    return "".join(letter for letter, pool in masters.items() if name in pool) + (
        "b" if MONSTERS[name].get("boss") else ""
    )


def monsters() -> list[list[int | str]]:
    """[name, level, tags, members only, details], by level."""
    rows = [
        [
            name,
            MONSTERS[name].get("level", 0),
            _tags(name),
            int(bool(MONSTERS[name].get("members"))),
            "|".join(_details(MONSTERS[name], rooms)),
        ]
        for name, rooms in _homes().items()
    ]
    return sorted(rows, key=lambda row: (row[1], row[0]))

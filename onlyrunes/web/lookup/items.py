"""Every item, for the Look Up panel."""

from __future__ import annotations

from onlyrunes.core.tables import ALL_QUESTS, EFFECT_NOTES, ITEMS, Item
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.records.guide import guide_lines

# Built from the live tables, so new content shows up without extra work.
_BONUSES = {
    "Attack": {
        "astab": "stab",
        "aslash": "slash",
        "acrush": "crush",
        "arange": "ranged",
        "amagic": "magic",
    },
    "Defence": {
        "dstab": "stab",
        "dslash": "slash",
        "dcrush": "crush",
        "drange": "ranged",
        "dmagic": "magic",
    },
    "Bonus": {
        "str": "strength",
        "rstr": "ranged strength",
        "mdmg": "magic damage",
        "prayer": "prayer",
    },
}


def _worn(eq: Item) -> list[str]:
    """What wearing it does, a line for each kind of bonus."""
    lines = [eq["slot"].capitalize() + (" (two-handed)" if eq.get("two_handed") else "")]
    for title, labels in _BONUSES.items():
        bits = [f"{label} {eq[key]:+d}" for key, label in labels.items() if eq.get(key)]
        if bits:
            lines.append(f"{title}: " + ", ".join(bits))
    if eq.get("req"):
        lines.append("Needs " + ", ".join(f"{n} {skill}" for skill, n in eq["req"].items()))
    if eq.get("quest"):
        quest: str = eq["quest"]
        lines.append("Quest-locked: " + ALL_QUESTS.get(quest, quest))
    return lines


def _details(name: str, item: Item) -> list[str]:
    lines = [f"Heals {item['heal']}"] if item.get("heal") else []
    if item.get("equip"):
        lines += _worn(item["equip"])
    special = SPECIAL_ATTACKS.get(name)
    if special:
        lines.append(f"Special: {special['name']} ({special['cost']}%), {special['desc']}")
    if name in EFFECT_NOTES:
        lines.append("Effect: " + EFFECT_NOTES[name])
    return lines + [f"{title}: {row}" for title, row in guide_lines(name)]


def _category(name: str, item: Item) -> str:
    """The letter that page/js/lookup.js filters by."""
    slot = (item.get("equip") or {}).get("slot")
    for letter, fits in (
        ("w", slot in ("weapon", "ammo")),
        ("a", slot and not item.get("tool")),
        ("f", item.get("heal") or item.get("potion")),
        ("r", name.endswith(" rune")),
        ("t", item.get("tool")),
        ("s", name.endswith("seed")),
    ):
        if fits:
            return letter
    return "m"


def items() -> list[list[int | str]]:
    """[name, value, category, members only, details] for every item."""
    return [
        [
            name,
            item["value"],
            _category(name, item),
            int(bool(item.get("members"))),
            "|".join(_details(name, item)),
        ]
        for name, item in sorted(ITEMS.items())
        if name != "coins"
    ]

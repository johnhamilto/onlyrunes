"""'examine' for items and monsters, and the bestiary of everything you have slain."""

from __future__ import annotations

from typing import Any

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, EFFECT_NOTES, ITEMS, MONSTERS, SPELLS, command
from onlyrunes.core.term import banner, col, paint, say
from onlyrunes.systems.character.spells import examine_spell
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.records.collection_log import log_count, log_note, log_pages
from onlyrunes.systems.records.guide import say_guide


def item_rarity_color(name: str) -> str:
    """Colour an item by its market value (loot-rarity flavour)."""
    v = ITEMS.get(name, {}).get("value", 0)
    if name == "coins":
        return "gold"
    if v >= 8000:
        return "gold"
    if v >= 1500:
        return "bmagenta"
    if v >= 300:
        return "bblue"
    if v >= 50:
        return "bgreen"
    return "white"


def drop_rarity(chance: float) -> tuple[str, str]:
    """Bucket a drop chance into a coloured rarity label."""
    if chance >= 1.0:
        return ("always", "white")
    if chance >= 0.5:
        return ("common", "bgreen")
    if chance >= 0.15:
        return ("uncommon", "bcyan")
    if chance >= 0.04:
        return ("rare", "bmagenta")
    return ("very rare", "gold")


def _examine_monster(p: Player, name: str) -> None:
    m = MONSTERS[name]
    killed = p.kill_log.get(name, 0)
    title = name.title()
    if m.get("level"):
        title += f"  —  combat level {m['level']}"
    banner(title, color="bred")
    print(
        "  "
        + paint(f"Hitpoints {m['hp']}", "bred")
        + paint(f"    Max hit {m['max_hit']}", "white")
        + paint(f"    Attacks with {'/'.join(m.get('atktype', ['crush']))}", "grey")
    )
    weak = m.get("weakness") or m.get("weak")
    if weak:
        print("  " + paint(f"Weakness: {weak}", "byellow"))
    print(
        "  "
        + paint(f"Slain: {killed}", "bcyan")
        + (paint("   [members]", "bmagenta") if m.get("members") else "")
        + (paint("   [BOSS]", "bred", "bold") if m.get("boss") else "")
    )
    page = next((n for n, pg in log_pages().items() if name in pg["from"]), None)
    if page:
        got = log_pages()[page]["items"]
        print(
            "  " + paint(f"Collection log: {log_count(p, got)}/{len(got)} ('log {page}')", "bcyan")
        )
    say("  Drops:", "grey")
    for item, lo, hi, chance in sorted(m["drops"], key=lambda d: -d[3]):
        rlabel, rcolor = drop_rarity(chance)
        qty = f"{lo}-{hi}" if hi > lo else f"{lo}"
        print(
            "    "
            + paint(f"{item} ", item_rarity_color(item))
            + paint(f"x{qty}", "grey")
            + paint(f"  ({rlabel})", rcolor)
        )


_BONUS_LABELS = {
    "astab": "stab",
    "aslash": "slash",
    "acrush": "crush",
    "amagic": "atk-mage",
    "arange": "atk-rng",
    "str": "str",
    "rstr": "rng-str",
    "mdmg": "mage-dmg%",
    "dstab": "def-stab",
    "dslash": "def-slash",
    "dcrush": "def-crush",
    "dmagic": "def-mage",
    "drange": "def-rng",
    "prayer": "prayer",
}


def _equip_facts(eq: dict[str, Any]) -> list[str]:
    facts = ["slot " + eq["slot"]]
    if eq.get("two_handed"):
        facts.append("two-handed")
    facts += [f"{label} {eq[stat]:+d}" for stat, label in _BONUS_LABELS.items() if eq.get(stat)]
    facts += [f"needs {skill} {req}" for skill, req in eq.get("req", {}).items()]
    if eq.get("quest"):
        facts.append(f"quest-locked: {ALL_QUESTS.get(eq['quest'], eq['quest'])}")
    return facts


def _examine_item(p: Player, name: str) -> None:
    info = ITEMS[name]
    facts = [f"value {info['value']}"]
    if "heal" in info:
        facts.append(f"heals {info['heal']}")
    if "equip" in info:
        facts += _equip_facts(info["equip"])
    if info.get("members"):
        facts.append("members")
    say(f"{name}: " + ", ".join(facts))
    sp = SPECIAL_ATTACKS.get(name)
    if sp:
        say(f"  special: {sp['name']} ({sp['cost']}%) — {sp['desc']}", "teal")
    note = EFFECT_NOTES.get(name)
    if note:
        say(f"  effect: {note}", "bmagenta")
    if log_note(p, name):
        say("  " + log_note(p, name), "bcyan")
    if name != "coins":
        say_guide(name)


@command("examine", "inspect")
def cmd_examine(p: Player, arg: str) -> None:
    name = arg.strip().lower()
    if not name:
        say("Examine what? (an item, a creature or a spell)")
        return
    if name not in MONSTERS and name not in ITEMS and name not in SPELLS:
        # forgiving lookup: unique substring match (creatures first)
        hits = [m for m in MONSTERS if name in m] or [i for i in ITEMS if name in i]
        hits = hits or [spell for spell in SPELLS if name in spell]
        if len(hits) > 1:
            say("Which one? " + ", ".join(sorted(hits)[:8]))
            return
        name = hits[0] if hits else name
    if name in SPELLS:
        examine_spell(p, name)
    elif name in MONSTERS:
        _examine_monster(p, name)
    elif name in ITEMS:
        _examine_item(p, name)
    else:
        say("No such item, creature or spell to examine.")


@command("bestiary", "kills", "killlog")
def cmd_bestiary(p: Player, _a: str) -> None:
    log = {k: v for k, v in p.kill_log.items() if v > 0}
    total = p.kills
    banner(f"Bestiary  —  {total:,} kills", color="bred")
    if not log:
        say("  You haven't slain anything yet. Go forth and fight!", "grey")
        return
    say(f"  {len(log)} unique creatures slain.", "grey")
    for name, n in sorted(log.items(), key=lambda kv: -kv[1]):
        is_boss = MONSTERS.get(name, {}).get("boss")
        mark = paint(" ☠", "bred") if is_boss else ""
        print("  " + paint(f"{col(name, 22)}", "white") + paint(f"x{n}", "bcyan") + mark)
    say("\n  Tip: 'examine <creature>' shows stats, weakness and drops.", "grey")

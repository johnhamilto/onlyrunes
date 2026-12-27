"""Examine."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, EFFECT_NOTES, ITEMS, MONSTERS, command
from onlyrunes.core.term import banner, paint, say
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
    log = p.kill_log
    killed = log.get(name, 0)
    title = name.title()
    if m.get("level"):
        title += f"  —  combat level {m['level']}"
    banner(title, color="bred", line_color="red")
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


@command("examine", "inspect")
def cmd_examine(p: Player, arg: str) -> bool | None:
    name = arg.strip().lower()
    if not name:
        say("Examine what? (an item or a creature)")
        return None
    if name not in MONSTERS and name not in ITEMS:
        # forgiving lookup: unique substring match (creatures first)
        hits = [m for m in MONSTERS if name in m] or [i for i in ITEMS if name in i]
        if len(hits) == 1:
            name = hits[0]
        elif len(hits) > 1:
            say("Which one? " + ", ".join(sorted(hits)[:8]))
            return None
    if name in MONSTERS:
        return _examine_monster(p, name)
    if name not in ITEMS:
        say("No such item or creature to examine.")
        return None
    info = ITEMS[name]
    bits = [f"value {info['value']}"]
    if "heal" in info:
        bits.append(f"heals {info['heal']}")
    if "equip" in info:
        eq = info["equip"]
        bits.append("slot " + eq["slot"])
        if eq.get("two_handed"):
            bits.append("two-handed")
        labels = [
            ("astab", "stab"),
            ("aslash", "slash"),
            ("acrush", "crush"),
            ("amagic", "atk-mage"),
            ("arange", "atk-rng"),
            ("str", "str"),
            ("rstr", "rng-str"),
            ("mdmg", "mage-dmg%"),
            ("dstab", "def-stab"),
            ("dslash", "def-slash"),
            ("dcrush", "def-crush"),
            ("dmagic", "def-mage"),
            ("drange", "def-rng"),
            ("prayer", "prayer"),
        ]
        for f, lbl in labels:
            if eq.get(f):
                bits.append(f"{lbl} {eq[f]:+d}")
        for skill, req in eq.get("req", {}).items():
            bits.append(f"needs {skill} {req}")
        if eq.get("quest"):
            bits.append(f"quest-locked: {ALL_QUESTS.get(eq['quest'], eq['quest'])}")
    if info.get("members"):
        bits.append("members")
    say(f"{name}: " + ", ".join(bits))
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
    return None


@command("bestiary", "kills", "killlog")
def cmd_bestiary(p: Player, _a: str) -> None:
    log = {k: v for k, v in p.kill_log.items() if v > 0}
    total = p.kills
    banner(f"Bestiary  —  {total:,} kills", color="bred", line_color="red")
    if not log:
        say("  You haven't slain anything yet. Go forth and fight!", "grey")
        return
    say(f"  {len(log)} unique creatures slain.", "grey")
    for name, n in sorted(log.items(), key=lambda kv: -kv[1]):
        is_boss = MONSTERS.get(name, {}).get("boss")
        mark = paint(" ☠", "bred") if is_boss else ""
        print("  " + paint(f"{name:22}", "white") + paint(f"x{n}", "bcyan") + mark)
    say("\n  Tip: 'examine <creature>' shows stats, weakness and drops.", "grey")

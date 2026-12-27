"""The character pages: 'stats', 'inventory', 'equipment' and 'me'."""

from __future__ import annotations

from onlyrunes.core.gear import EQUIP_SLOTS
from onlyrunes.core.parsing import resolve_skill
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, BOSSES, ITEMS, ROOMS, command
from onlyrunes.core.term import banner, bar_meter, col, link, paint, say, session
from onlyrunes.core.xp import MEMBERS_SKILLS, SKILLS, xp_progress
from onlyrunes.systems.combat.foes import STYLE_COLOR
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.records.achievements import ACHIEVEMENTS
from onlyrunes.systems.records.collection_log import log_count, log_items, log_pages, log_rank
from onlyrunes.systems.records.goals import next_goal

# skill -> theme colour for the stats screen
SKILL_COLOR = {
    "attack": "bred",
    "strength": "bred",
    "defence": "bred",
    "hitpoints": "bred",
    "ranged": "bgreen",
    "prayer": "bwhite",
    "magic": "bblue",
    "cooking": "orange",
    "woodcutting": "bgreen",
    "fishing": "bcyan",
    "firemaking": "orange",
    "crafting": "brown",
    "smithing": "grey",
    "mining": "brown",
    "runecrafting": "bmagenta",
    "thieving": "purple",
    "agility": "lime",
    "slayer": "teal",
    "herblore": "lime",
    "fletching": "bcyan",
    "farming": "green",
    "construction": "brown",
    "hunter": "orange",
}


def _show_skill_detail(p: Player, skill: str) -> None:
    xp = p.skills[skill]
    lvl, into, span, to_next = xp_progress(xp)
    color = SKILL_COLOR.get(skill, "white")
    banner(f"{skill.title()} — level {p.lvl(skill)}", color=color)
    print(
        "  "
        + paint(f"Total XP: {xp:,}", "white")
        + (paint("   (members skill)", "bmagenta") if skill in MEMBERS_SKILLS else "")
    )
    if lvl >= 99:
        say("  Mastered — level 99!", "gold", "bold")
    else:
        print(
            "  "
            + paint(f"L{lvl} ", "grey")
            + bar_meter(into, span, 24, fill_color=color)
            + paint(f" L{lvl + 1}", "grey")
        )
        say(f"  {to_next:,} xp to level {lvl + 1}.", "bcyan")
    boost = p.stat_boost.get(skill, 0)
    drain = p.stat_drain.get(skill, 0)
    if boost:
        say(f"  Temporarily boosted +{boost}.", "lime")
    if drain:
        say(f"  Temporarily drained -{drain}.", "bblue")


@command("stats", "skills")
def cmd_stats(p: Player, arg: str = "") -> None:
    skill = resolve_skill(arg)
    if (arg or "").strip():
        if skill:
            _show_skill_detail(p, skill)
            return
        say("No such skill. Type 'stats' for the overview, or 'stats <skill>' for detail.", "grey")
        return
    banner(f"{p.name} — Combat level {p.combat_level()}", color="gold")
    print(
        "  "
        + paint("Hitpoints ", "white")
        + bar_meter(p.hp, p.max_hp, 22)
        + paint(f"   Coins: {p.coins:,}", "gold")
    )
    style_str = paint(p.style, STYLE_COLOR.get(p.style, "white"), "bold")
    if p.style == "magic":
        style_str += paint(f" ({p.autocast})", "grey")
    print(
        "  "
        + paint("Style: ", "white")
        + style_str
        + paint("    Run energy ", "white")
        + bar_meter(int(p.run_energy), 100, 16, fill_color="lime")
        + (paint("   [member]", "bmagenta") if p.members else "")
    )
    say()
    total = 0
    total_xp = 0
    cols = []
    for s in SKILLS:
        total += p.lvl(s)
        total_xp += p.skills[s]
        label = col(link(s, "go", f"stats {s}"), 12)
        label = label if session.web else paint(label, SKILL_COLOR.get(s, "white"))
        cols.append(f"{label}{paint(f'{p.lvl(s):2}', 'bwhite', 'bold')}")
    across = 2 if session.web else 3
    for i in range(0, len(cols), across):
        print("  " + "".join(col(c) for c in cols[i : i + across]).rstrip())
    print(
        "\n  "
        + paint(f"Total level: {total}", "gold", "bold")
        + paint(f"    Total XP: {total_xp:,}", "white")
    )
    print("  " + paint("Tip: 'stats <skill>' shows xp and progress to the next level.", "grey"))


@command("inventory", "inv", "i")
def cmd_inventory(p: Player, arg: str) -> None:
    banner("Inventory", color="bgreen")
    if not p.inventory:
        say("Empty.")
        return
    want = arg.strip().lower()  # 'inventory bar' lists matching items
    items = sorted((i, q) for i, q in p.inventory.items() if all(w in i for w in want.split()))
    if want and not items:
        say(f"Nothing you carry matches '{want}'.", "grey")
        return
    if want:
        total = sum(ITEMS.get(i, {}).get("value", 0) * q for i, q in items)
        print(
            paint(
                f"  {len(items)} item type(s) matching '{want}'  ·  {total:,} gp in total", "grey"
            )
        )
    else:
        print(paint(f"  {len(items)} item type(s)  ·  {p.coins:,} coins", "grey"))
    for item, q in items:
        qty = f" x{q}" if q > 1 else ""
        worth = ITEMS.get(item, {}).get("value", 0) * q
        print(
            "  "
            + col(link(item, "item", f"item:{item}") + paint(qty, "grey"))
            + paint(f"({worth:,} gp)" if worth >= 50 else "", "grey")
        )


@command("equipment", "worn")
def cmd_equipment(p: Player, _a: str) -> None:
    banner("Worn Equipment")
    for slot in EQUIP_SLOTS:
        worn = p.equipment[slot]
        print(f"  {col(slot, 7)}" + (link(worn, "item", f"item:{worn}") if worn else "(empty)"))
    eb = p.equip_bonus
    say("")
    print(
        "  "
        + paint("Attack ", "white")
        + paint(
            f"stab {eb('astab'):+d}  slash {eb('aslash'):+d}  "
            f"crush {eb('acrush'):+d}  magic {eb('amagic'):+d}  "
            f"ranged {eb('arange'):+d}",
            "bcyan",
        )
    )
    print(
        "  "
        + paint("Defence", "white")
        + paint(
            f" stab {eb('dstab'):+d}  slash {eb('dslash'):+d}  "
            f"crush {eb('dcrush'):+d}  magic {eb('dmagic'):+d}  "
            f"ranged {eb('drange'):+d}",
            "byellow",
        )
    )
    print(
        "  "
        + paint("Other  ", "white")
        + paint(
            f" melee-str {eb('str'):+d}  ranged-str {eb('rstr'):+d}  "
            f"magic-dmg {eb('mdmg'):+d}%  prayer {eb('prayer'):+d}",
            "grey",
        )
    )
    print(
        "  "
        + paint(f"Melee stance: {p.attack_type}  (change with 'style stab|slash|crush')", "grey")
    )


@command("me", "character", "profile")
def cmd_me(p: Player, _a: str) -> None:
    """One-screen character dashboard."""
    banner(f"{p.name} — Combat level {p.combat_level()}", color="gold")
    total = sum(p.lvl(s) for s in SKILLS)
    txp = sum(p.skills[s] for s in SKILLS)
    done = sum(1 for k in ALL_QUESTS if quest_stage(p, k) == "complete")
    ach = len(p.achievements)
    bosses = p.bosses
    bank_val = sum(ITEMS.get(i, {}).get("value", 0) * q for i, q in p.bank.items())
    task = p.slayer_task
    task_str = (
        f"  ·  task: {task.remaining}/{task.amount} {task.monster}s"
        if task and task.remaining
        else ""
    )
    log = log_items()
    pages = sum(log_count(p, g["items"]) == len(g["items"]) for g in log_pages().values())
    rows = [
        ("Total level", f"{total}   ({txp:,} xp)"),
        ("Quests", f"{done}/{len(ALL_QUESTS)} complete  ·  {quest_points(p)} quest points"),
        ("Achievements", f"{ach}/{len(ACHIEVEMENTS)} unlocked"),
        (
            "Collection",
            f"{log_count(p, log)}/{len(log)} items  \u00b7  {pages}/"
            f"{len(log_pages())} pages" + (f"  \u00b7  {log_rank(p)}" if log_rank(p) else ""),
        ),
        ("Combat", f"{p.kills:,} kills  ·  {len(bosses)}/{len(BOSSES)} bosses slain"),
        ("Slayer", f"level {p.lvl('slayer')}  ·  {p.slayer_points} points{task_str}"),
        ("Barrows", f"{p.barrows_loots} chest(s) looted"),
        ("Wealth", f"{p.coins:,} coins held  ·  bank worth ~{bank_val:,} gp"),
        ("Location", ROOMS[p.location]["name"] + ("  ·  member" if p.members else "")),
    ]
    for k, v in rows:
        print("  " + paint(f"{col(k, 13)}", "byellow") + paint(v, "white"))
    first = p.log_first
    if first:
        say("  Latest log find: " + list(first)[-1], "grey")
    if bosses:
        say("  Bosses: " + ", ".join(sorted(bosses)), "grey")
    print("  " + paint(col("Next up", 13), "bcyan", "bold") + paint(next_goal(p), "bcyan"))
    say("  ('stats' for skills, 'quests', 'achievements', 'bestiary', 'log')", "grey")

"""Collection log."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BARROWS_GEAR, ITEMS, MONSTERS, command
from onlyrunes.core.term import banner, bar_meter, paint, say
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.records.defenders import DEFENDER_ORDER, DRAGON_DEFENDER_CHANCE

# p.loot_log   {item: how many monsters, chests and minigames gave} (all loot)
# p.log_first  {item: [where, kill count]} for log items, in the order found
# p.log_last   {page: kill count at its last log item}, for the dry streak
# As in Old School, an item counts everywhere it is listed once it is found.
LOG_SECTIONS = ("bosses", "raids", "minigames", "monsters")
# Boss drops above 1 in 10 that still belong in the log.
_LOG_ALSO = {
    "godsword shard",
    "odium shard",
    "malediction shard",
    "mole claw",
    "mole skin",
    "god cape",
    "god staff",
}
_LOG_ONCE = {"elvarg", "galvek"}  # quest fights that cannot be repeated
_LOG_GROUPS = {
    "dagannoth rex": "dagannoth kings",
    "dagannoth prime": "dagannoth kings",
    "dagannoth supreme": "dagannoth kings",
    "iron dragon": "metal dragons",
    "steel dragon": "metal dragons",
    "mithril dragon": "metal dragons",
    "rune dragon": "metal dragons",
    "adamant dragon": "metal dragons",
    "kolodion": "mage arena",
    "verzik vitur": "theatre of blood",
}
# Share of the log needed for each rank, best first (Old School's rank names).
LOG_RANKS = (
    (0.9, "Gilded"),
    (0.8, "Dragon"),
    (0.65, "Rune"),
    (0.5, "Adamant"),
    (0.4, "Mithril"),
    (0.3, "Black"),
    (0.2, "Steel"),
    (0.1, "Iron"),
    (0.05, "Bronze"),
)
LOG_PAGES = {}


@extensible
def log_pages() -> dict[str, dict[str, Any]]:
    """{page: {"section", "from": [monsters], "items": {item: [(source, chance)]}}}"""
    if LOG_PAGES:
        return LOG_PAGES
    pages = {}

    def put(page: str, section: str, source: str, item: str, chance: float) -> None:
        pg = pages.setdefault(page, {"section": section, "from": [], "items": {}})
        if source not in pg["from"]:
            pg["from"].append(source)
        pg["items"].setdefault(item, []).append((source, chance))

    for m, d in MONSTERS.items():
        if m in _LOG_ONCE:
            continue
        for item, _lo, _hi, c in d.get("drops") or []:
            if d.get("boss"):
                keep = 0 < c <= 0.1 or item in _LOG_ALSO
            else:
                keep = 0 < c <= 0.05 and (item == "giant key" or ITEMS[item]["value"] >= 2000)
            if keep:
                put(
                    _LOG_GROUPS.get(m, m),
                    "raids" if m == "verzik vitur" else "bosses" if d.get("boss") else "monsters",
                    m,
                    item,
                    c,
                )
    for item in BARROWS_GEAR:
        put("barrows", "minigames", "barrows", item, 0.30 / len(BARROWS_GEAR))
    put("fight caves", "minigames", "tztok-jad", "fire cape", 1)
    put("inferno", "minigames", "tzkal-zuk", "infernal cape", 1)
    for item in DEFENDER_ORDER:
        put(
            "warriors' guild",
            "minigames",
            "cyclops",
            item,
            DRAGON_DEFENDER_CHANCE if item == "dragon defender" else 0.20,
        )
    put("pyramid plunder", "minigames", "pyramid plunder", "pharaoh's sceptre", 0.04)
    LOG_PAGES.update(sorted(pages.items()))
    return LOG_PAGES


def log_items() -> set[str]:
    return {i for pg in log_pages().values() for i in pg["items"]}


def _source_kills(p: Player, source: str) -> int:
    if source == "barrows":
        return p.barrows_loots
    return p.kill_log.get(source, 0)


def _page_kills(p: Player, page: str) -> int:
    return sum(_source_kills(p, s) for s in log_pages()[page]["from"])


def log_count(p: Player, items: dict[str, list[tuple[str, float]]] | set[str]) -> int:
    """How many of these log items the player has found."""
    return sum(1 for i in items if i in p.log_first)


def log_rank(p: Player) -> str:
    items = log_items()
    share = log_count(p, items) / len(items)
    return next((name for need, name in LOG_RANKS if share >= need), "")


def log_loot(p: Player, item: str, qty: int, source: str) -> None:
    """Called wherever loot is handed out. Records it, and announces the first
    of each log item. An auto-fight hides its own text, so it repeats
    p.log_news afterwards."""
    if item == "coins" or qty <= 0:
        return
    p.loot_log[item] = p.loot_log.get(item, 0) + qty
    if item not in log_items():
        return
    pages = log_pages()
    mine = [n for n, pg in pages.items() if item in pg["items"]]
    for n in mine:
        if source in pages[n]["from"]:
            p.log_last[n] = _page_kills(p, n)
    if item in p.log_first:
        return
    rank = log_rank(p)
    p.log_first[item] = [source, _source_kills(p, source)]
    news = [
        (f"\u2605 COLLECTION LOG: {item} ({log_count(p, log_items())}/{len(log_items())})", "gold")
    ]
    for n in mine:
        have, of = log_count(p, pages[n]["items"]), len(pages[n]["items"])
        if have == of:
            news.append((f"\u2605 PAGE COMPLETE: {n} ({of}/{of})", "bgreen"))
        elif source in pages[n]["from"]:
            news.append((f"  {n}: {have}/{of}", "bcyan"))
    if log_rank(p) != rank:
        news.append((f"\u2605 COLLECTION RANK: {log_rank(p)}", "bmagenta"))
    for text, color in news:
        print("  " + paint(text, color, "bold"))
    p.log_news = p.log_news + news


# --- reading it -------------------------------------------------------------------
def _log_score(have: int, of: int) -> str:
    return paint(f"{have}/{of}", "bgreen" if have == of else "byellow" if have else "grey")


def _log_kills_text(p: Player, page: str) -> str:
    n = _page_kills(p, page)
    what = {"barrows": "chest"}.get(page, "kill")
    return f"{n:,} {what}{'s' if n != 1 else ''}" if n else ""


def _log_section(p: Player, section: str) -> None:
    pages = {n: pg for n, pg in log_pages().items() if pg["section"] == section}
    items = {i for pg in pages.values() for i in pg["items"]}
    banner(f"Log: {section}  ({log_count(p, items)}/{len(items)})", color="gold")
    for n, pg in pages.items():
        have, of = log_count(p, pg["items"]), len(pg["items"])
        print(
            "  "
            + paint(
                f"{n:27}",
                "bgreen" if have == of else "bwhite" if have or _page_kills(p, n) else "grey",
            )
            + " " * (5 - len(f"{have}/{of}"))
            + _log_score(have, of)
            + paint("  " + _log_kills_text(p, n), "grey")
        )
    say("  'log <name>' opens a page.", "grey")


def _log_page(p: Player, page: str) -> None:
    pg = log_pages()[page]
    have, of = log_count(p, pg["items"]), len(pg["items"])
    banner(f"Log: {page}  ({have}/{of})", color="bgreen" if have == of else "gold")
    kills = _page_kills(p, page)
    if kills:
        last = p.log_last.get(page)
        print(
            "  "
            + paint(_log_kills_text(p, page), "bcyan")
            + paint("" if last is None else f"  ({kills - last:,} since the last log item)", "grey")
        )
    first = p.log_first
    for i, sources in pg["items"].items():
        if i in first:
            where, at = first[i]
            print(
                "  "
                + paint(f"\u2713 {i}", "bgreen")
                + paint(f" x{p.loot_log.get(i, 1):,}", "white")
                + paint(
                    f"  first: {where}"
                    + (
                        f", kill {at:,}"
                        if at and where != "barrows"
                        else f", chest {at:,}"
                        if at
                        else ""
                    ),
                    "grey",
                )
            )
            continue
        miss = 1.0
        for s, c in sources:
            miss *= (1 - c) ** _source_kills(p, s)
        best = max(c for _s, c in sources)
        if page == "warriors' guild":
            note, miss = f"1 in {round(1 / best)}, one tier at a time", 1.0
        else:
            note = "sure to drop" if best >= 1 else f"1 in {round(1 / best):,}"
        if len(pg["from"]) > 1:
            note += " from " + ", ".join(s for s, _c in sources)
        print(
            "  "
            + paint(f"\u00b7 {i}", "white")
            + paint(
                f"  {note}"
                + (f"; {1 - miss:.0%} would have it by now" if miss < 0.995 and best < 1 else ""),
                "grey",
            )
        )


def _log_missing(p: Player) -> None:
    rows = []
    for n, pg in log_pages().items():
        left = [i for i in pg["items"] if i not in p.log_first]
        if left and (len(left) < len(pg["items"]) or _page_kills(p, n)):
            rows.append((len(left), n, left))
    banner("Log: closest to done", color="gold")
    if not rows:
        say("  No page is started yet. 'log bosses' lists them.", "grey")
    for _k, n, left in sorted(rows)[:10]:
        say(
            f"  {n}: "
            + ", ".join(left[:4])
            + (f" and {len(left) - 4} more" if len(left) > 4 else ""),
            "white",
        )


def _log_recent(p: Player) -> None:
    first = p.log_first
    banner("Log: latest finds", color="gold")
    if not first:
        say("  Nothing yet.", "grey")
    for i in list(first)[::-1][:12]:
        where, at = first[i]
        print(
            "  "
            + paint(i, "bwhite")
            + paint(
                f"  {where}"
                + (f", {'chest' if where == 'barrows' else 'kill'} {at:,}" if at else ""),
                "grey",
            )
        )


@command("log", "clog", "collection")
def cmd_log(p: Player, arg: str) -> bool | None:
    want = " ".join(arg.lower().split())
    pages, items = log_pages(), log_items()
    if want in LOG_SECTIONS:
        return _log_section(p, want)
    if want in ("missing", "next"):
        return _log_missing(p)
    if want in ("recent", "latest"):
        return _log_recent(p)
    if want:
        mine = {m: n for n, pg in reversed(pages.items()) for m in pg["from"]}
        for pool in (pages, mine, items):
            hits = [want] if want in pool else [n for n in pool if want in n]
            opened = sorted({mine.get(h, h) if pool is mine else h for h in hits})
            if len(opened) > 1:
                say("Which one? " + ", ".join(opened[:12]), "grey")
                return None
            if opened and pool is items:
                item = opened[0]
                n = p.loot_log.get(item, 0)
                say(
                    f"{item}: "
                    + (f"{n:,} found" if item in (p.log_first) else "not found yet")
                    + ".",
                    "bwhite",
                )
                say("  Pages: " + ", ".join(k for k in pages if item in pages[k]["items"]), "grey")
                return None
            if opened:
                return _log_page(p, opened[0])
        say(f"No such log page or item: {want}. ('log' lists the sections.)")
        return None
    have, rank = log_count(p, items), log_rank(p)
    banner(f"Collection log  ({have}/{len(items)})", color="gold")
    done = sum(log_count(p, pg["items"]) == len(pg["items"]) for pg in pages.values())
    print("  " + bar_meter(have, len(items), 18) + paint(f"   {done}/{len(pages)} pages", "white"))
    nxt = next(((need, r) for need, r in LOG_RANKS[::-1] if have < need * len(items)), None)
    print(
        "  "
        + paint(f"Rank: {rank or 'none yet'}", "bmagenta")
        + (
            paint(f"   {-(-nxt[0] * len(items) // 1) - have:.0f} more for {nxt[1]}", "grey")
            if nxt
            else ""
        )
    )
    for s in LOG_SECTIONS:
        got = {i for pg in pages.values() if pg["section"] == s for i in pg["items"]}
        print("   " + paint(f"log {s:10}", "bcyan") + " " + _log_score(log_count(p, got), len(got)))
    print("   " + paint("log missing", "bcyan") + paint("   pages closest to done", "grey"))
    print("   " + paint("log recent", "bcyan") + paint("    your latest finds", "grey"))
    for m in room_monsters(p):
        n = next((k for k, pg in pages.items() if m in pg["from"]), None)
        if n:
            print(
                "   "
                + paint(f"log {n}", "bcyan")
                + "  "
                + _log_score(log_count(p, pages[n]["items"]), len(pages[n]["items"]))
                + paint("  (here)", "grey")
            )
    return None


def log_note(p: Player, item: str) -> str:
    """For 'examine <item>'."""
    if item not in log_items():
        return ""
    n = p.loot_log.get(item, 0)
    return "collection log: " + (
        f"found, {n:,} in all" if item in (p.log_first) else "not found yet"
    )


@earned_achievements.around
def _log_earned_achievements(inner: Callable[..., Any], p: Player) -> set[str]:
    got = inner(p)
    first = p.log_first
    if first:
        items = log_items()
        have = log_count(p, items)
        if any(all(i in first for i in pg["items"]) for pg in log_pages().values()):
            got.add("log_page")
        if have * 2 >= len(items):
            got.add("log_half")
        if have == len(items):
            got.add("log_full")
    return got

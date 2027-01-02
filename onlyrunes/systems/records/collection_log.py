"""Collection log: which monsters and minigames give which rare items, and what you found."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BARROWS_GEAR, ITEMS, MONSTERS, command
from onlyrunes.core.term import banner, bar_meter, col, link, paint, say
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
#: page -> (what counts as a go at it, {item: chance}), for minigames that list their own
MINIGAME_UNIQUES: dict[str, tuple[str, dict[str, float]]] = {}
LogPage = dict[str, Any]  # "section", "from": [monsters], "items": {item: [(source, chance)]}
LOG_PAGES: dict[str, LogPage] = {}  # filled by the first call of log_pages


def _put_minigames(put: Callable[[str, str, str, str, float], None]) -> None:
    for item in BARROWS_GEAR:
        put("barrows", "minigames", "barrows", item, 0.30 / len(BARROWS_GEAR))
    put("fight caves", "minigames", "tztok-jad", "fire cape", 1)
    put("mage arena", "bosses", "kolodion", "imbued god cape", 1)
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
    for page, (source, rare) in MINIGAME_UNIQUES.items():
        for item, chance in rare.items():
            put(page, "minigames", source, item, chance)


@extensible
def log_pages() -> dict[str, LogPage]:
    if LOG_PAGES:
        return LOG_PAGES
    pages: dict[str, LogPage] = {}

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
                put(_LOG_GROUPS.get(m, m), "bosses" if d.get("boss") else "monsters", m, item, c)
    _put_minigames(put)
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
                f"{col(n, 27)}",
                "bgreen" if have == of else "bwhite" if have or _page_kills(p, n) else "grey",
            )
            + " " * (5 - len(f"{have}/{of}"))
            + _log_score(have, of)
            + paint("  " + _log_kills_text(p, n), "grey")
        )
    say("  'log <name>' opens a page.", "grey")


def _found_line(p: Player, item: str) -> str:
    where, at = p.log_first[item]
    kill = "" if not at else f", chest {at:,}" if where == "barrows" else f", kill {at:,}"
    return (
        paint(f"\u2713 {item}", "bgreen")
        + paint(f" x{p.loot_log.get(item, 1):,}", "white")
        + paint(f"  first: {where}{kill}", "grey")
    )


def _missing_line(p: Player, page: str, item: str) -> str:
    """An item still to find: its odds, and how many players would have it by now."""
    pg = log_pages()[page]
    sources = pg["items"][item]
    miss = 1.0  # the chance of no luck in all the kills so far
    for s, c in sources:
        miss *= (1 - c) ** _source_kills(p, s)
    best = max(c for _s, c in sources)
    if page == "warriors' guild":
        note, miss = f"1 in {round(1 / best)}, one tier at a time", 1.0
    else:
        note = "sure to drop" if best >= 1 else f"1 in {round(1 / best):,}"
    if len(pg["from"]) > 1:
        note += " from " + ", ".join(s for s, _c in sources)
    if miss < 0.995 and best < 1:
        note += f"; {1 - miss:.0%} would have it by now"
    return paint(f"\u00b7 {item}", "white") + paint(f"  {note}", "grey")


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
    for i in pg["items"]:
        print("  " + (_found_line(p, i) if i in p.log_first else _missing_line(p, page, i)))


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


def _log_item(p: Player, item: str) -> None:
    found = f"{p.loot_log.get(item, 0):,} found" if item in p.log_first else "not found yet"
    say(f"{item}: {found}.", "bwhite")
    pages = [name for name, pg in log_pages().items() if item in pg["items"]]
    say("  Pages: " + ", ".join(pages), "grey")


def _log_search(p: Player, want: str) -> None:
    """Open the page with this name or monster, or say which pages list this item."""
    pages, items = log_pages(), log_items()
    page_of = {m: n for n, pg in reversed(pages.items()) for m in pg["from"]}
    for pool in (pages, page_of, items):
        hits = [want] if want in pool else [n for n in pool if want in n]
        opened = sorted({page_of.get(h, h) if pool is page_of else h for h in hits})
        if len(opened) > 1:
            say("Which one? " + ", ".join(opened[:12]), "grey")
            return
        if opened:
            (_log_item if pool is items else _log_page)(p, opened[0])
            return
    say(f"No such log page or item: {want}. ('log' lists the sections.)")


def _rank_line(p: Player) -> str:
    of, have, rank = len(log_items()), log_count(p, log_items()), log_rank(p)
    line = paint(f"Rank: {rank or 'none yet'}", "bmagenta")
    for need, name in reversed(LOG_RANKS):
        if have < need * of:
            return line + paint(f"   {-(-need * of // 1) - have:.0f} more for {name}", "grey")
    return line


def _log_overview(p: Player) -> None:
    pages, items = log_pages(), log_items()
    have = log_count(p, items)
    banner(f"Collection log  ({have}/{len(items)})", color="gold")
    done = sum(log_count(p, pg["items"]) == len(pg["items"]) for pg in pages.values())
    print("  " + bar_meter(have, len(items), 18) + paint(f"   {done}/{len(pages)} pages", "white"))
    print("  " + _rank_line(p))
    for s in LOG_SECTIONS:
        got = {i for pg in pages.values() if pg["section"] == s for i in pg["items"]}
        print(
            "   "
            + paint(col(link(f"log {s}", "go", f"log {s}"), 15), "bcyan")
            + _log_score(log_count(p, got), len(got))
        )
    print(
        "   "
        + paint(col(link("log missing", "go", "log missing"), 15), "bcyan")
        + paint("pages closest to done", "grey")
    )
    print(
        "   "
        + paint(col(link("log recent", "go", "log recent"), 15), "bcyan")
        + paint("your latest finds", "grey")
    )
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


@command("log", "clog", "collection")
def cmd_log(p: Player, arg: str) -> None:
    want = " ".join(arg.lower().split())
    if want in LOG_SECTIONS:
        _log_section(p, want)
    elif want in ("missing", "next"):
        _log_missing(p)
    elif want in ("recent", "latest"):
        _log_recent(p)
    elif want:
        _log_search(p, want)
    else:
        _log_overview(p)


def log_note(p: Player, item: str) -> str:
    """The line that 'examine <item>' shows, or nothing for an item outside the log."""
    if item not in log_items():
        return ""
    n = p.loot_log.get(item, 0)
    return "collection log: " + (f"found, {n:,} in all" if item in p.log_first else "not found yet")


@earned_achievements.around
def _log_earned_achievements(inner: Callable[[Player], set[str]], p: Player) -> set[str]:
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

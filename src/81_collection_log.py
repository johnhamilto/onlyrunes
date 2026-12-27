# ===========================================================================
#  COLLECTION LOG
# ===========================================================================
# p.loot_log   {item: how many monsters, chests and minigames gave} (all loot)
# p.log_first  {item: [where, kill count]} for log items, in the order found
# p.log_last   {page: kill count at its last log item}, for the dry streak
# As in Old School, an item counts everywhere it is listed once it is found.

LOG_SECTIONS = ("bosses", "raids", "minigames", "monsters")
# Boss drops above 1 in 10 that still belong in the log.
_LOG_ALSO = {"godsword shard", "odium shard", "malediction shard", "mole claw",
             "mole skin", "god cape", "god staff"}
_LOG_ONCE = {"elvarg", "galvek"}        # quest fights that cannot be repeated
_LOG_GROUPS = {"dagannoth rex": "dagannoth kings", "dagannoth prime": "dagannoth kings",
               "dagannoth supreme": "dagannoth kings",
               "iron dragon": "metal dragons", "steel dragon": "metal dragons",
               "mithril dragon": "metal dragons", "rune dragon": "metal dragons",
               "adamant dragon": "metal dragons", "kolodion": "mage arena",
               "verzik vitur": "theatre of blood"}
# Share of the log needed for each rank, best first (Old School's rank names).
LOG_RANKS = ((0.9, "Gilded"), (0.8, "Dragon"), (0.65, "Rune"), (0.5, "Adamant"),
             (0.4, "Mithril"), (0.3, "Black"), (0.2, "Steel"), (0.1, "Iron"),
             (0.05, "Bronze"))
_LOG_PAGES = {}


def _log_pages():
    """{page: {"section", "from": [monsters], "items": {item: [(source, chance)]}}}"""
    if _LOG_PAGES:
        return _LOG_PAGES
    pages = {}

    def put(page, section, source, item, chance):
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
                keep = 0 < c <= 0.05 and (item == "giant key" or
                                          ITEMS[item]["value"] >= 2000)
            if keep:
                put(_LOG_GROUPS.get(m, m), "raids" if m == "verzik vitur" else
                    "bosses" if d.get("boss") else "monsters", m, item, c)
    for item in BARROWS_GEAR:
        put("barrows", "minigames", "barrows", item, 0.30 / len(BARROWS_GEAR))
    put("fight caves", "minigames", "tztok-jad", "fire cape", 1)
    put("inferno", "minigames", "tzkal-zuk", "infernal cape", 1)
    for item in DEFENDER_ORDER:
        put("warriors' guild", "minigames", "cyclops", item, 0.20)
    put("pyramid plunder", "minigames", "pyramid plunder", "pharaoh's sceptre", 0.04)
    _LOG_PAGES.update(sorted(pages.items()))
    return _LOG_PAGES


def _log_items():
    return {i for pg in _log_pages().values() for i in pg["items"]}


def _source_kills(p, source):
    if source == "barrows":
        return getattr(p, "barrows_loots", 0)
    return (getattr(p, "kill_log", None) or {}).get(source, 0)


def _page_kills(p, page):
    return sum(_source_kills(p, s) for s in _log_pages()[page]["from"])


def _log_count(p, items):
    """How many of these log items the player has found."""
    return sum(1 for i in items if i in (getattr(p, "log_first", None) or {}))


def _log_rank(p):
    items = _log_items()
    share = _log_count(p, items) / len(items)
    return next((name for need, name in LOG_RANKS if share >= need), "")


def _log_loot(p, item, qty, source):
    """Called wherever loot is handed out. Records it, and announces the first
    of each log item. An auto-fight hides its own text, so it repeats
    p.log_news afterwards."""
    if item == "coins" or qty <= 0:
        return
    p.loot_log = getattr(p, "loot_log", None) or {}
    p.loot_log[item] = p.loot_log.get(item, 0) + qty
    if item not in _log_items():
        return
    p.log_first = getattr(p, "log_first", None) or {}
    p.log_last = getattr(p, "log_last", None) or {}
    pages = _log_pages()
    mine = [n for n, pg in pages.items() if item in pg["items"]]
    for n in mine:
        if source in pages[n]["from"]:
            p.log_last[n] = _page_kills(p, n)
    if item in p.log_first:
        return
    rank = _log_rank(p)
    p.log_first[item] = [source, _source_kills(p, source)]
    news = [(f"\u2605 COLLECTION LOG: {item} ({_log_count(p, _log_items())}"
             f"/{len(_log_items())})", "gold")]
    for n in mine:
        have, of = _log_count(p, pages[n]["items"]), len(pages[n]["items"])
        if have == of:
            news.append((f"\u2605 PAGE COMPLETE: {n} ({of}/{of})", "bgreen"))
        elif source in pages[n]["from"]:
            news.append((f"  {n}: {have}/{of}", "bcyan"))
    if _log_rank(p) != rank:
        news.append((f"\u2605 COLLECTION RANK: {_log_rank(p)}", "bmagenta"))
    for text, color in news:
        print("  " + paint(text, color, "bold"))
    p.log_news = (getattr(p, "log_news", None) or []) + news


def _log_backfill(p):
    """An older save: credit what the player still owns, or has made from a log
    item, if they have beaten something that gives it."""
    p.loot_log, p.log_first, p.log_last = {}, {}, {}
    owned = {}
    for i, q in [*p.inventory.items(), *p.bank.items(),
                 *((i, 1) for i in p.equipment.values() if i),
                 *((i, 1) for i in (_home(p)["fused"] or []))]:
        owned[i] = owned.get(i, 0) + q
    made_from = {}
    for _cmd, made, _n, needs, *_r in _recipes():
        made_from.setdefault(made, {}).update(needs)
    todo = list(owned.items())
    while todo:                         # a godsword was a blade was three shards
        made, q = todo.pop()
        for part, n in made_from.get(made, {}).items():
            if part in _log_items() or part in made_from and "godsword" in part:
                owned[part] = owned.get(part, 0) + n * q
                todo.append((part, n * q))
    for i, boss in (("fire cape", "tztok-jad"), ("infernal cape", "tzkal-zuk")):
        if boss in p.bosses:
            owned[i] = max(1, owned.get(i, 0))
    best = max((n for n, d in enumerate(DEFENDER_ORDER) if owned.get(d)), default=-1)
    for d in DEFENDER_ORDER[:best + 1]:         # they were earned in order
        owned[d] = owned.get(d, 1)
    for pg in _log_pages().values():
        for i, sources in pg["items"].items():
            if owned.get(i) and i not in p.log_first and any(
                    _source_kills(p, s) or s in p.bosses or s == "pyramid plunder"
                    for s, _c in sources):
                p.log_first[i] = ["", 0]
                p.loot_log[i] = owned[i]


# --- reading it -------------------------------------------------------------------
def _log_score(have, of):
    return paint(f"{have}/{of}", "bgreen" if have == of else
                 "byellow" if have else "grey")


def _log_kills_text(p, page):
    n = _page_kills(p, page)
    what = {"barrows": "chest"}.get(page, "kill")
    return f"{n:,} {what}{'s' if n != 1 else ''}" if n else ""


def _log_section(p, section):
    pages = {n: pg for n, pg in _log_pages().items() if pg["section"] == section}
    items = {i for pg in pages.values() for i in pg["items"]}
    banner(f"Log: {section}  ({_log_count(p, items)}/{len(items)})", color="gold")
    for n, pg in pages.items():
        have, of = _log_count(p, pg["items"]), len(pg["items"])
        print("  " + paint(f"{n:27}", "bgreen" if have == of else
                           "bwhite" if have or _page_kills(p, n) else "grey")
              + " " * (5 - len(f"{have}/{of}")) + _log_score(have, of)
              + paint("  " + _log_kills_text(p, n), "grey"))
    say("  'log <name>' opens a page.", "grey")


def _log_page(p, page):
    pg = _log_pages()[page]
    have, of = _log_count(p, pg["items"]), len(pg["items"])
    banner(f"Log: {page}  ({have}/{of})", color="bgreen" if have == of else "gold")
    kills = _page_kills(p, page)
    if kills:
        last = (getattr(p, "log_last", None) or {}).get(page)
        print("  " + paint(_log_kills_text(p, page), "bcyan") + paint(
            "" if last is None else f"  ({kills - last:,} since the last log item)",
            "grey"))
    first = getattr(p, "log_first", None) or {}
    for i, sources in pg["items"].items():
        if i in first:
            where, at = first[i]
            print("  " + paint(f"\u2713 {i}", "bgreen")
                  + paint(f" x{p.loot_log.get(i, 1):,}", "white")
                  + paint(f"  first: {where}" + (f", kill {at:,}" if at and
                          where != "barrows" else f", chest {at:,}" if at else "")
                          if where else "  found before the log", "grey"))
            continue
        miss = 1.0
        for s, c in sources:
            miss *= (1 - c) ** _source_kills(p, s)
        best = max(c for _s, c in sources)
        if page == "warriors' guild":
            note, miss = "1 in 5, one tier at a time", 1.0
        else:
            note = "sure to drop" if best >= 1 else f"1 in {round(1 / best):,}"
        if len(pg["from"]) > 1:
            note += " from " + ", ".join(s for s, _c in sources)
        print("  " + paint(f"\u00b7 {i}", "white") + paint(
            f"  {note}" + (f"; {1 - miss:.0%} would have it by now"
                           if miss < 0.995 and best < 1 else ""), "grey"))


def _log_missing(p):
    rows = []
    for n, pg in _log_pages().items():
        left = [i for i in pg["items"] if i not in (getattr(p, "log_first", None) or {})]
        if left and (len(left) < len(pg["items"]) or _page_kills(p, n)):
            rows.append((len(left), n, left))
    banner("Log: closest to done", color="gold")
    if not rows:
        say("  No page is started yet. 'log bosses' lists them.", "grey")
    for _k, n, left in sorted(rows)[:10]:
        say(f"  {n}: " + ", ".join(left[:4])
            + (f" and {len(left) - 4} more" if len(left) > 4 else ""), "white")


def _log_recent(p):
    first = getattr(p, "log_first", None) or {}
    banner("Log: latest finds", color="gold")
    if not first:
        say("  Nothing yet.", "grey")
    for i in list(first)[::-1][:12]:
        where, at = first[i]
        print("  " + paint(i, "bwhite") + paint(
            f"  {where}" + (f", {'chest' if where == 'barrows' else 'kill'} {at:,}"
                            if at else "") if where else "  found before the log", "grey"))


def cmd_log(p, arg):
    want = " ".join(arg.lower().split())
    pages, items = _log_pages(), _log_items()
    if want in LOG_SECTIONS:
        return _log_section(p, want)
    if want in ("missing", "next"):
        return _log_missing(p)
    if want in ("recent", "latest"):
        return _log_recent(p)
    if want:
        mine = {m: n for n, pg in pages.items() for m in pg["from"]}
        for pool in (pages, mine, items):
            hits = [want] if want in pool else [n for n in pool if want in n]
            opened = sorted({mine.get(h, h) if pool is mine else h for h in hits})
            if len(opened) > 1:
                say("Which one? " + ", ".join(opened[:12]), "grey")
                return
            if opened and pool is items:
                item = opened[0]
                n = (getattr(p, "loot_log", None) or {}).get(item, 0)
                say(f"{item}: " + (f"{n:,} found" if item in (
                    getattr(p, "log_first", None) or {}) else "not found yet") + ".", "bwhite")
                say("  Pages: " + ", ".join(k for k in pages
                                            if item in pages[k]["items"]), "grey")
                return
            if opened:
                return _log_page(p, opened[0])
        say(f"No such log page or item: {want}. ('log' lists the sections.)")
        return
    have, rank = _log_count(p, items), _log_rank(p)
    banner(f"Collection log  ({have}/{len(items)})", color="gold")
    done = sum(_log_count(p, pg["items"]) == len(pg["items"]) for pg in pages.values())
    print("  " + bar_meter(have, len(items), 18) + paint(
        f"   {done}/{len(pages)} pages", "white"))
    nxt = next(((need, r) for need, r in LOG_RANKS[::-1] if have < need * len(items)), None)
    print("  " + paint(f"Rank: {rank or 'none yet'}", "bmagenta") + (paint(
        f"   {-(-nxt[0] * len(items) // 1) - have:.0f} more for {nxt[1]}", "grey")
        if nxt else ""))
    for s in LOG_SECTIONS:
        got = {i for pg in pages.values() if pg["section"] == s for i in pg["items"]}
        print("   " + paint(f"log {s:10}", "bcyan") + " "
              + _log_score(_log_count(p, got), len(got)))
    print("   " + paint("log missing", "bcyan") + paint("   pages closest to done", "grey"))
    print("   " + paint("log recent", "bcyan") + paint("    your latest finds", "grey"))
    for m in _room_monsters(p):
        n = next((k for k, pg in pages.items() if m in pg["from"]), None)
        if n:
            print("   " + paint(f"log {n}", "bcyan") + "  " + _log_score(
                _log_count(p, pages[n]["items"]), len(pages[n]["items"]))
                + paint("  (here)", "grey"))


for _v in ("log", "clog", "collection"):
    HANDLERS[_v] = cmd_log


def _log_note(p, item):
    """For 'examine <item>'."""
    if item not in _log_items():
        return ""
    n = (getattr(p, "loot_log", None) or {}).get(item, 0)
    return "collection log: " + (f"found, {n:,} in all" if item in (
        getattr(p, "log_first", None) or {}) else "not found yet")


# --- achievements -------------------------------------------------------------------
ACHIEVEMENTS.update({
    "log_page": ("Page Turner", "Finish a page of your collection log."),
    "log_half": ("Curator", "Fill half of your collection log."),
    "log_full": ("Completionist", "Fill every slot in your collection log."),
})
_earned_before_log = _earned_achievements


def _earned_achievements(p):                        # noqa: F811 (wraps prior)
    got = _earned_before_log(p)
    first = getattr(p, "log_first", None)
    if first:
        items = _log_items()
        have = _log_count(p, items)
        if any(all(i in first for i in pg["items"]) for pg in _log_pages().values()):
            got.add("log_page")
        if have * 2 >= len(items):
            got.add("log_half")
        if have == len(items):
            got.add("log_full")
    return got

"""Exchange."""

from __future__ import annotations

import difflib

from onlyrunes.core.parsing import ASKED, parse_item_qty, resolve_named
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import banner, say
from onlyrunes.systems.economy.shops import resale
from onlyrunes.systems.house.upgrades import room_view


@command("ge")
def cmd_ge(p: Player, arg: str) -> None:
    if not room_view(p).get("ge"):
        say("You must be at the Grand Exchange. ('goto ge' knows the way; it's north of Varrock.)")
        return
    arg = arg.strip().lower()
    if not arg:
        banner("Grand Exchange")
        say("Buy anything you have had before, at full value. Sell anything for 40%.")
        say("Use: ge buy <item> [n]  |  ge sell <item> [n|all]")
        return
    action, rest = (arg.split(" ", 1) + [""])[:2]
    # 'ge sell bronze bar all' / 'ge sell all bronze bar': the whole stack
    words = rest.split()
    sell_all = action == "sell" and "all" in (words[:1] + words[-1:])
    if sell_all:
        rest = " ".join(words[1:] if words[0] == "all" else words[:-1])
        if not rest:
            say("Sell all of which item? e.g. 'ge sell bronze bar all'")
            return
    item, qty = parse_item_qty(rest)
    if item not in ITEMS:
        # selling matches what you carry first; buying matches the catalogue
        pool = p.inventory if action == "sell" else ITEMS
        found = resolve_named(item, pool)
        if found is ASKED:
            return
        if not found:
            close = difflib.get_close_matches(item, list(ITEMS), 1, 0.75)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            say(f"No such item: {item}.{hint}")
            return
        item = found
    if sell_all:
        qty = p.count(item)
        if not qty:
            say(f"You don't have any {item}.")
            return
    price = ITEMS[item]["value"] * qty if action == "buy" else resale(item) * qty
    if action == "buy":
        if ITEMS[item].get("no_ge"):
            say(f"Nobody sells {item}. You have to earn it.", "byellow")
            return
        if item not in p.owned:
            say(
                f"You have never had {item}. Get the first one yourself, and then you "
                f"can buy more here. ('examine {item}' says where)",
                "byellow",
            )
            return
        if not p.has("coins", price):
            say(f"That costs {price:,} coins; you can't afford it. (You have {p.coins:,}.)")
            return
        p.take("coins", price)
        p.add(item, qty)
        say(f"Bought {item} x{qty} for {price:,} coins.")
    elif action == "sell":
        if not p.has(item, qty):
            say(f"You don't have {qty}x {item}.")
            return
        p.take(item, qty)
        p.add("coins", price)
        say(f"Sold {item} x{qty} for {price:,} coins.")
    else:
        say("Use: ge buy <item> [n] | ge sell <item> [n|all]")

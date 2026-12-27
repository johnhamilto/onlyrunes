"""Shops: 'shop', 'buy' and 'sell'."""

from __future__ import annotations

from onlyrunes.core.parsing import ASKED, parse_item_qty, resolve_named
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, ROOMS, SHOPS, command
from onlyrunes.core.term import banner, col, link, paint, say, session


@command("shop", "store")
def cmd_shop(p: Player, _a: str) -> None:
    shop = ROOMS[p.location].get("shop")
    if not shop:
        say("There's no shop here. ('goto shop' finds the nearest.)")
        return
    banner(f"Shop — {shop}")
    print(
        "  "
        + paint(f"Your coins: {p.coins:,}", "gold")
        + paint("   (shops pay 40% of value when you sell)", "grey")
    )
    for item, price in SHOPS[shop].items():
        affordable = "bwhite" if p.coins >= price else "grey"
        print(
            "  "
            + paint(link(item, "item", f"item:{item}"), affordable)
            + col("", max(1, 22 - len(item)))
            + paint(f"{price:,} coins", "gold" if p.coins >= price else "grey")
        )
    if not session.web:
        say("\nUse: buy <item> [n] | sell <item> [n]")


@command("buy")
def cmd_buy(p: Player, arg: str) -> None:
    shop = ROOMS[p.location].get("shop")
    if not shop:
        say("There's no shop here. ('goto shop' finds the nearest.)")
        return
    item, qty = parse_item_qty(arg)
    if item not in SHOPS[shop]:
        found = resolve_named(item, SHOPS[shop])  # 'buy scim' works
        if found is ASKED:
            return
        if not found:
            say("The shopkeeper doesn't sell that. ('shop' lists the stock.)")
            return
        item = found
    if qty < 1:
        say("How many? For example: buy bread 5")
        return
    cost = SHOPS[shop][item] * qty
    if not p.has("coins", cost):
        say(f"That costs {cost:,} coins; you can't afford it. (You have {p.coins:,}.)")
        return
    p.take("coins", cost)
    p.add(item, qty)
    say(f"You buy {item} x{qty} for {cost:,} coins.")


def resale(item: str) -> int:
    """What a shop or the Grand Exchange pays for one."""
    return max(1, int(ITEMS.get(item, {}).get("value", 1) * 0.4))


@command("sell")
def cmd_sell(p: Player, arg: str) -> None:
    shop = ROOMS[p.location].get("shop")
    if not shop:
        say("There's no shop here. ('goto shop' finds the nearest.)")
        return
    item, qty = parse_item_qty(arg)
    if item not in p.inventory:
        found = resolve_named(item, p.inventory)  # 'sell beef' works
        if found is ASKED:
            return
        if found:
            item = found
    if not p.has(item, qty):
        say(f"You don't have {qty}x {item}.")
        return
    if qty < 1:
        say("How many? For example: sell bread 5")
        return
    price = resale(item) * qty
    p.take(item, qty)
    p.add("coins", price)
    say(f"You sell {item} x{qty} for {price:,} coins.")

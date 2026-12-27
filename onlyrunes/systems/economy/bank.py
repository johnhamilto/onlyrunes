"""The bank: 'bank', 'deposit' and 'withdraw'; also 'drop'."""

from __future__ import annotations

from onlyrunes.core.parsing import ASKED, resolve_named
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, command
from onlyrunes.core.term import banner, col, link, paint, say, session
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.records.examine import item_rarity_color
from onlyrunes.systems.skills.farming import SEEDS
from onlyrunes.systems.skills.gardeners import gardener_haul


# --- banking, shops, GE ---------------------------------------------------
@command("bank")
def cmd_bank(p: Player, arg: str = "") -> None:
    if not room_view(p).get("bank"):
        say("There's no bank here. ('goto bank' knows the way.)")
        return
    total = sum(ITEMS.get(i, {}).get("value", 0) * q for i, q in p.bank.items())
    banner(f"Bank of Gielinor — {len(p.bank)} stack(s), worth ~{total:,} gp")
    gardener_haul(p)
    if not p.bank:
        say("Your bank is empty.")
    else:
        flt = (arg or "").strip().lower()
        items = sorted(p.bank.items(), key=lambda kv: -ITEMS.get(kv[0], {}).get("value", 0) * kv[1])
        shown = [(i, q) for i, q in items if flt in i] if flt else items
        if flt and not shown:
            say(f"  Nothing in the bank matches '{flt}'.", "grey")
        for item, q in shown[:40]:
            worth = ITEMS.get(item, {}).get("value", 0) * q
            print(
                "  "
                + col(paint(link(item, "item", f"item:{item}") + f" x{q}", item_rarity_color(item)))
                + paint(f"({worth:,} gp)" if worth else "", "grey")
            )
        if len(shown) > 40:
            say(f"  ...and {len(shown) - 40} more — narrow it down with 'bank <name>'.", "grey")
    if not session.web:
        say("\nUse: deposit <item> [n|all] | withdraw <item> [n|all] | deposit all | bank <filter>")


@command("deposit")
def cmd_deposit(p: Player, arg: str) -> None:
    if not room_view(p).get("bank"):
        say("There's no bank here. ('goto bank' knows the way.)")
        return
    arg = arg.strip().lower()
    if arg in ("all", ""):
        moved = 0
        for item in list(p.inventory):
            q = p.inventory[item]
            p.bank[item] = p.bank.get(item, 0) + q
            del p.inventory[item]
            moved += 1
        say(f"You deposit everything ({moved} stacks).")
        return
    if arg in ("seeds", "seeds all"):
        seeds = {i: q for i, q in p.inventory.items() if i in SEEDS}
        for i, q in seeds.items():
            p.take(i, q)
            p.bank[i] = p.bank.get(i, 0) + q
        say(
            "Deposited " + ", ".join(f"{q:,} {i}" for i, q in seeds.items()) + "."
            if seeds
            else "You carry no seeds."
        )
        return
    parts = arg.rsplit(" ", 1)
    if len(parts) == 2 and (parts[1].isdigit() or parts[1] == "all"):
        item, qarg = parts
    else:
        item, qarg = arg, "all"
    if not p.has(item):
        found = resolve_named(item, p.inventory)  # 'deposit trout' works
        if found is ASKED:
            return
        if not found:
            say(f"You have no {item}.")
            return
        item = found
    q = p.count(item) if qarg == "all" else min(int(qarg), p.count(item))
    p.take(item, q)
    p.bank[item] = p.bank.get(item, 0) + q
    say(f"Deposited {item} x{q}.")


@command("withdraw")
def cmd_withdraw(p: Player, arg: str) -> None:
    if not room_view(p).get("bank"):
        say("There's no bank here. ('goto bank' knows the way.)")
        return
    arg = arg.strip().lower()
    parts = arg.rsplit(" ", 1)
    if len(parts) == 2 and (parts[1].isdigit() or parts[1] == "all"):
        item, qarg = parts
    else:
        item, qarg = arg, "1"
    if p.bank.get(item, 0) <= 0:
        found = resolve_named(item, p.bank)  # 'withdraw trout' works
        if found is ASKED:
            return
        if not found:
            say(f"You have no {item} in the bank.")
            return
        item = found
    q = p.bank[item] if qarg == "all" else min(int(qarg), p.bank[item])
    p.bank[item] -= q
    if p.bank[item] <= 0:
        del p.bank[item]
    p.add(item, q)
    say(f"Withdrew {item} x{q}.")


@command("drop", "discard")
def cmd_drop(p: Player, arg: str) -> None:
    a = arg.strip().lower()
    if not a:
        say("Drop what? ('drop <item> [n|all]')")
        return
    parts = a.rsplit(" ", 1)
    if len(parts) == 2 and (parts[1].isdigit() or parts[1] == "all"):
        item, qarg = parts
    else:
        item, qarg = a, "1"
    if not p.has(item):
        found = resolve_named(item, p.inventory)  # 'drop beef' works
        if found is ASKED:
            return
        if not found:
            say(f"You have no {item}.")
            return
        item = found
    q = p.count(item) if qarg == "all" else min(int(qarg), p.count(item))
    p.take(item, q)
    say(
        f"You drop {item} x{q}."
        + (
            " A seagull swoops in to inspect it."
            if "karamja" in p.location or "sarim" in p.location
            else ""
        )
    )

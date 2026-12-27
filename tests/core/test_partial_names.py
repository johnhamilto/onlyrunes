"""Part of an item's name is enough: wearing, banking, dropping, buying, selling."""

from __future__ import annotations

from helpers import do

from onlyrunes.core.player import Player
from onlyrunes.core.xp import XP_TABLE


def test_wearing():
    p = Player("Fumbles")
    p.skills["attack"] = XP_TABLE[40]
    p.add("rune scimitar")
    p.add("amulet of strength")
    out = do(p, "equip scim")
    assert p.equipment["weapon"] == "rune scimitar", f"'equip scim' finds the rune scimitar: {out}"
    out = do(p, "equip amulet")
    assert p.equipment["amulet"] == "amulet of strength", f"'equip amulet' finds the amulet: {out}"
    out = do(p, "unequip scim")
    assert p.equipment["weapon"] is None and p.has("rune scimitar"), (
        f"'unequip scim' works by item name: {out}"
    )
    p.add("bronze scimitar")
    out = do(p, "equip scim")
    assert "Which one?" in out and "rune scimitar" in out, f"ambiguous equip asks which: {out}"


def test_the_bank():
    p = Player("Banker")
    p.location = "draynor_village"
    p.add("cooked trout", 6)
    out = do(p, "deposit trout 4")
    assert p.bank.get("cooked trout") == 4, f"'deposit trout' finds cooked trout: {out}"
    out = do(p, "withdraw trout 2")
    assert p.bank.get("cooked trout") == 2 and p.count("cooked trout") == 4, (
        f"'withdraw trout' finds it in the bank: {out}"
    )


def test_dropping():
    p = Player("Dropper")
    p.add("raw beef", 3)
    out = do(p, "drop beef 2")
    assert p.count("raw beef") == 1, f"'drop beef' finds raw beef: {out}"


def test_shops():
    q = Player("Shopper")
    q.location = "al_kharid_square"  # scimitar shop
    q.inventory["coins"] = 2
    out = do(q, "buy bronze scim")
    assert "You have 2" in out, f"shop shortfall shows held coins: {out}"
    q.inventory["coins"] = 500
    out = do(q, "buy bronze scim")
    assert q.has("bronze scimitar"), f"'buy bronze scim' resolves in shop stock: {out}"
    q.add("raw beef", 2)
    out = do(q, "sell beef")
    assert q.count("raw beef") == 1, f"'sell beef' resolves from your pack: {out}"


def test_the_grand_exchange():
    g = Player("Trader")
    g.location = "grand_exchange"
    g.inventory["coins"] = 20
    g.owned.add("swordfish")
    out = do(g, "ge buy swrdfish")
    assert "swordfish" in out, f"GE typo suggests the item: {out}"
    out = do(g, "ge buy swordfish 100")
    assert "You have 20" in out, f"GE shortfall shows held coins: {out}"
    g.inventory["coins"] = 5000
    out = do(g, "ge buy swordfish 3")
    assert g.count("swordfish") == 3, f"GE buy works with plenty: {out}"
    g.add("cowhide", 5)
    out = do(g, "ge sell cowh 5")
    assert not g.has("cowhide"), f"'ge sell cowh' resolves from your pack: {out}"

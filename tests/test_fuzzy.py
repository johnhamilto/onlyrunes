"""QoL batch 2: partial item names resolve everywhere (equip, bank, drop,
shops, GE), autocast is level-gated, goto takes the road to unvisited
cities, and service refusals teach 'goto'."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import TRAVEL_HUBS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch


def do(p, cmd):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dispatch(p, cmd)
    return buf.getvalue()


def test_equip_unequip_by_partial_name():
    p = Player("Fumbles")
    p.skills["attack"] = XP_TABLE[40]
    p.add("rune scimitar")
    p.add("amulet of strength")
    out = do(p, "equip scim")
    assert p.equipment["weapon"] == "rune scimitar", ("'equip scim' finds the rune scimitar", out)
    out = do(p, "equip amulet")
    assert p.equipment["amulet"] == "amulet of strength", ("'equip amulet' finds the amulet", out)
    out = do(p, "unequip scim")
    assert p.equipment["weapon"] is None and p.has("rune scimitar"), (
        "'unequip scim' works by item name",
        out,
    )
    p.add("bronze scimitar")
    out = do(p, "equip scim")
    assert "Which one?" in out and "rune scimitar" in out, ("ambiguous equip asks which", out)
    # --- bank fuzz ---
    p.location = "draynor_village"
    p.add("cooked trout", 6)
    out = do(p, "deposit trout 4")
    assert p.bank.get("cooked trout") == 4, ("'deposit trout' finds cooked trout", out)
    out = do(p, "withdraw trout 2")
    assert p.bank.get("cooked trout") == 2 and p.count("cooked trout") == 4, (
        "'withdraw trout' finds it in the bank",
        out,
    )
    # --- drop fuzz ---
    p.add("raw beef", 3)
    out = do(p, "drop beef 2")
    assert p.count("raw beef") == 1, ("'drop beef' finds raw beef", out)


def test_shop_buy_sell_fuzz_honest_shortfall():
    q = Player("Shopper")
    q.location = "al_kharid_square"  # scimitar shop
    q.inventory["coins"] = 2
    out = do(q, "buy bronze scim")
    assert "You have 2" in out, ("shop shortfall shows held coins", out)
    q.inventory["coins"] = 500
    out = do(q, "buy bronze scim")
    assert q.has("bronze scimitar"), ("'buy bronze scim' resolves in shop stock", out)
    q.add("raw beef", 2)
    out = do(q, "sell beef")
    assert q.count("raw beef") == 1, ("'sell beef' resolves from your pack", out)


def test_ge_fuzz_typo_suggestion_shortfall():
    g = Player("Trader")
    g.location = "grand_exchange"
    g.inventory["coins"] = 20
    g.owned.add("swordfish")
    out = do(g, "ge buy swrdfish")
    assert "swordfish" in out, ("GE typo suggests the item", out)
    out = do(g, "ge buy swordfish 100")
    assert "You have 20" in out, ("GE shortfall shows held coins", out)
    g.inventory["coins"] = 5000
    out = do(g, "ge buy swordfish 3")
    assert g.count("swordfish") == 3, ("GE buy works with plenty", out)
    g.add("cowhide", 5)
    out = do(g, "ge sell cowh 5")
    assert not g.has("cowhide"), ("'ge sell cowh' resolves from your pack", out)


def test_autocast_is_level_gated():
    s = Player("Sparks")
    out = do(s, "autocast fire blast")
    assert s.autocast != "fire blast" and "need magic level" in out.lower(), (
        "autocast refuses spells above your level",
        out,
    )
    assert "wind strike" in out, ("refusal lists what you CAN cast", out)
    s.skills["magic"] = XP_TABLE[60]  # fire blast needs 59
    out = do(s, "autocast fire blast")
    assert s.autocast == "fire blast", ("autocast allows it once levelled", out)


def test_goto_takes_the_road_to_unvisited_cities():
    t = Player("Roadie")
    out = do(t, "goto varrock")
    assert t.location == TRAVEL_HUBS["varrock"] and "road" in out, (
        "'goto varrock' travels there on a fresh character",
        out[:300],
    )
    t.combat = None
    out = do(t, "goto ardougne")
    assert t.location != TRAVEL_HUBS.get("ardougne", "x") or t.members, (
        "members city stays gated via travel rules",
        out,
    )


def test_refusals_teach_goto():
    u = Player("Lost")
    u.location = "cow_field"
    out = do(u, "bank")
    assert "goto bank" in out, ("bank refusal teaches goto", out)
    out = do(u, "smith dagger")
    assert "goto anvil" in out, ("anvil refusal teaches goto", out)
    out = do(u, "smelt bronze bar")
    assert "goto furnace" in out, ("furnace refusal teaches goto", out)
    out = do(u, "ge buy swordfish")
    assert "goto ge" in out, ("GE refusal teaches goto", out)
    out = do(u, "shop")
    assert "goto shop" in out, ("shop refusal teaches goto", out)

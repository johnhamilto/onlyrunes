"""Wearing items, and choosing a combat style and spell."""

from __future__ import annotations

from onlyrunes.core.gear import AKEY, EQUIP_SLOTS
from onlyrunes.core.hooks import extensible
from onlyrunes.core.parsing import ASKED, resolve_named
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, SPELLS, command
from onlyrunes.core.term import paint, say


@command("equip", "wield", "wear")
@extensible
def cmd_equip(p: Player, arg: str) -> None:
    item = arg.strip().lower()
    if not item:
        say("Equip what?")
        return
    if item not in p.inventory:  # 'equip scim' finds rune scimitar
        wearable = [i for i in p.inventory if ITEMS.get(i, {}).get("equip")]
        found = resolve_named(item, wearable)
        if found is ASKED:
            return
        if found:
            item = found
    p.equip_item(item)


@command("unequip", "remove")
def cmd_unequip(p: Player, arg: str) -> None:
    slot = arg.strip().lower()
    if slot not in EQUIP_SLOTS:
        # accept the worn item's name too: 'unequip scimitar'
        worn = {v: k for k, v in p.equipment.items() if v}
        found = resolve_named(slot, worn)
        if found is ASKED:
            return
        if found:
            slot = worn[found]
        else:
            say(f"Slots: {', '.join(EQUIP_SLOTS)} — or name the worn item.")
            return
    p.unequip(slot)


@command("style")
def cmd_style(p: Player, arg: str) -> None:
    s = arg.strip().lower()
    if s in ("stab", "slash", "crush"):  # melee attack stance
        p.attack_type = s
        p.style = "melee"
        wpn = p.equipment.get("weapon")
        bonus = ITEMS.get(wpn, {}).get("equip", {}).get(AKEY[s], 0) if wpn else 0
        note = (
            ""
            if bonus > 0
            else paint("  (your weapon isn't suited to that — accuracy will suffer)", "grey")
        )
        say(
            f"You switch to a {s}bing stance."
            if s == "stab"
            else f"You switch to a {s}ing stance.",
            "bcyan",
        )
        if note:
            print(note)
        return
    if s in ("melee", "ranged", "magic"):
        p.style = s
        extra = ""
        if s == "melee":
            extra = f" (attack type: {p.attack_type})"
        say(f"Combat style set to {s}.{extra}")
        if s == "magic":
            # auto-pick the strongest spell you can cast, unless the player
            # has deliberately chosen something beyond the starter spell
            book = p.spellbook
            castable = [
                n
                for n, d in SPELLS.items()
                if d["type"] == "combat"
                and d.get("book", "standard") == book
                and p.lvl("magic") >= d["lvl"]
            ]
            cur = SPELLS.get(p.autocast)
            if castable and (not cur or p.autocast == "wind strike"):
                p.autocast = max(castable, key=lambda n: SPELLS[n]["max"])
                say(f"  (Autocasting {p.autocast} — 'autocast <spell>' to change.)", "grey")
        return
    say(f"Current style: {p.style} (melee type: {p.attack_type}).", "bcyan")
    say("Choose a style: melee, ranged, magic — or a melee stance: stab, slash, crush.", "grey")


@command("autocast")
def cmd_autocast(p: Player, arg: str) -> None:
    spell = arg.strip().lower()
    book = p.spellbook
    if spell not in SPELLS or SPELLS[spell]["type"] != "combat":
        combat_spells = [
            s
            for s in SPELLS
            if SPELLS[s]["type"] == "combat" and SPELLS[s].get("book", "standard") == book
        ]
        say(f"Combat spells ({book} book): " + ", ".join(combat_spells))
        return
    if SPELLS[spell].get("book", "standard") != book:
        say(
            f"{spell.title()} belongs to the "
            f"{SPELLS[spell].get('book', 'standard')} spellbook — swap "
            "books at its altar.",
            "byellow",
        )
        return
    if p.lvl("magic") < SPELLS[spell]["lvl"]:
        can = [
            s
            for s in SPELLS
            if SPELLS[s]["type"] == "combat"
            and SPELLS[s].get("book", "standard") == book
            and p.lvl("magic") >= SPELLS[s]["lvl"]
        ]
        say(
            f"You need magic level {SPELLS[spell]['lvl']} to cast {spell}."
            + (f" You can cast: {', '.join(can)}." if can else ""),
            "byellow",
        )
        return
    p.autocast = spell
    p.style = "magic"
    say(f"You will autocast {spell}. Style set to magic.")

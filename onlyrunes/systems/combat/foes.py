"""A monster made ready to fight, and how to name it in a sentence."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, Monster
from onlyrunes.core.term import paint, say

STYLE_COLOR = {"melee": "bred", "ranged": "bgreen", "magic": "bblue"}


#: bosses that are called by what they are; the others have a name of their own
_KINDS = {
    "king black dragon",
    "giant mole",
    "kalphite queen",
    "chaos elemental",
    "corporeal beast",
    "kraken",
    "thermonuclear smoke devil",
    "abyssal sire",
    "grotesque guardians",
    "fragment of seren",
    "crystalline hunllef",
    "jungle demon",
    "culinaromancer",
}


def the(m: Monster) -> str:
    """'the cow', 'the nightmare' and 'General Graardor'."""
    name: str = m["name"]
    if name.startswith("the "):
        return name
    if m.get("boss") and name not in _KINDS:
        return " ".join(w if w == "the" else w[0].upper() + w[1:] for w in name.split())
    return "the " + name


@extensible
def new_monster(p: Player, mname: str) -> Monster:
    m = dict(MONSTERS[mname])
    m["cur"] = m["hp"]
    m["name"] = mname
    return m


@extensible
def foe_loses(p: Player, m: Monster, dmg: int) -> None:
    """Damage to a monster from anything but your own swing, such as Vengeance."""
    m["cur"] -= dmg
    refuses_to_die(p, m)


def refuses_to_die(p: Player, m: Monster) -> None:
    """At no health, some monsters change form, and some need a tool to finish them."""
    if m["cur"] <= 0 and m.get("transform") and not m.get("phase2"):
        m["phase2"] = True
        m["cur"] = m["hp"]
        if m.get("transform_flies"):
            m["flying"] = True
        say(
            m.get(
                "transform_msg",
                "The carapace SPLITS — the Kalphite Queen sheds her shell and takes wing, reborn!",
            ),
            "bmagenta",
            "bold",
        )
    if m["cur"] <= 0 and m.get("finisher") and not p.has(m["finisher"]):
        m["cur"] = max(1, int(m["hp"] * 0.3))
        print(
            "  "
            + paint(
                f"{the(m)[0].upper()}{the(m)[1:]} starts to crumble \u2014 "
                f"then its stone knits back together! "
                f"(finish it with a {m['finisher']})",
                "byellow",
            )
        )

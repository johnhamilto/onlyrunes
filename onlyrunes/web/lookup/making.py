"""How to train the skills that make things."""

from __future__ import annotations

from onlyrunes.core.tables import (
    COOK_XP,
    FIRE_LEVELS,
    HERBS,
    ITEMS,
    POTIONS,
    RAW_TO_COOKED,
    ROOMS,
    RUNECRAFT,
    SMELT,
    SMITH_BARS,
    SMITH_METAL_LVL,
)
from onlyrunes.core.training import Guide, Row, trains
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES
from onlyrunes.systems.skills.firemaking import BONFIRE_KILLS, BONFIRE_LOGS
from onlyrunes.systems.skills.fletching import FLETCH_CUT, FLETCH_STRING
from onlyrunes.systems.skills.jewellery import GEM_CUT, JEWELLERY
from onlyrunes.systems.skills.potions import brew_needs
from onlyrunes.systems.skills.tools import smith_level
from onlyrunes.web.lookup.wording import mats, where


@trains("cooking")
def _cooking() -> Guide:
    return (
        [
            "Use a range or a fire. Burnt food gives no cooked item.",
            "Ranges: " + where("range", True) + ".",
        ],
        [(RAW_TO_COOKED[n][2], "cook " + n, xp, "") for n, xp in COOK_XP.items()],
    )


@trains("firemaking")
def _firemaking() -> Guide:
    return (
        [
            "Needs a tinderbox.",
            f"'bonfire <logs>' burns {BONFIRE_LOGS} logs for more maximum hitpoints, "
            "up to 5.6%. Your level sets how much, the logs set how many kills: "
            + ", ".join(f"{i} {n}" for i, n in BONFIRE_KILLS.items())
            + ".",
            "From level 50, a round against the Wintertodt gives more, and supplies for other "
            "skills. Its camp is a boat from Port Sarim ('camp').",
        ],
        [
            (FIRE_LEVELS.get(n, 1), "light " + n, it["log_fm_xp"], "")
            for n, it in ITEMS.items()
            if "log_fm_xp" in it
        ],
    )


@trains("smithing")
def _smithing() -> Guide:
    rows: list[Row] = [
        (
            lv,
            "smelt " + bar,
            xp,
            mats(ores)
            + (". Half are ruined without a ring of forging" if bar == "iron bar" else ""),
        )
        for bar, (ores, lv, xp) in SMELT.items()
    ]
    for metal, base in SMITH_METAL_LVL.items():
        for kind, nbars in SMITH_BARS.items():
            if f"{metal} {kind}" in ITEMS:
                rows.append(
                    (
                        smith_level(metal, kind),
                        f"smith {metal} {kind}",
                        nbars * (12 + base // 3),
                        f"{nbars} {metal} bar" + ("s" if nbars > 1 else ""),
                    )
                )
    return (
        [
            "Smelt at a furnace: " + where("furnace", True) + ".",
            "Smith at an anvil with a hammer: " + where("anvil", True) + ".",
            "Add all to make as many as you can, for example smith bronze dagger all.",
            "Every item of one metal gives the same XP per bar.",
        ],
        rows,
    )


@trains("crafting")
def _crafting() -> Guide:
    rows: list[Row] = [
        (lv, "craft " + n, xp, f"{q} {mat}")
        for n, (mat, q, lv, xp) in CRAFT_RECIPES.items()
        if mat.endswith("leather")
    ]
    rows += [
        (lv, "craft " + n, xp, "gold bar" + (f" and {gem}" if gem else "") + ", at a furnace")
        for n, (gem, lv, xp) in JEWELLERY.items()
    ]
    rows += [(lv, "cut " + n.replace("uncut ", ""), xp, n) for n, (_g, lv, xp) in GEM_CUT.items()]
    return (["Some rare monster drops can also be crafted. They are left out here."], rows)


@trains("herblore")
def _herblore() -> Guide:
    return (
        [],
        [(lv, "clean " + n, xp, "") for n, (_c, lv, xp) in HERBS.items()]
        + [
            (
                r["lvl"],
                "brew " + n,
                r["xp"],
                mats({i: q for i, q in brew_needs(n).items() if i != "vial of water"}),
            )
            for n, r in POTIONS.items()
        ],
    )


@trains("fletching")
def _fletching() -> Guide:
    return (
        ["Bow strings are spun from flax, which grows at " + where("pick", "flax") + "."],
        [
            (lv, "fletch " + bow, float(xp), logs)
            for logs, bows in FLETCH_CUT.items()
            for bow, lv, xp in bows
        ]
        + [
            (lv, "string " + bow, float(xp), f"{un} and a bow string")
            for un, (bow, lv, xp) in FLETCH_STRING.items()
        ],
    )


@trains("runecrafting")
def _runecrafting() -> Guide:
    altars = {r["altar"]: r["name"] for r in ROOMS.values() if r.get("altar")}
    return (
        [
            "XP is per essence. Each 'craftrune' uses up to 28.",
            "Mine essence at " + where("rocks", "rune essence") + ". Each swing gives 1, "
            "plus 1 more for every 10 Mining levels.",
        ],
        [(lv, n, xp, altars.get(n.replace(" rune", ""), "")) for n, (lv, xp) in RUNECRAFT.items()],
    )

"""What can follow the commands for making things."""

from __future__ import annotations

from onlyrunes.content.quests.animal_magnetism import AVA_DEVICES, ava_short
from onlyrunes.core.completions import Offer, completes
from onlyrunes.core.player import Player, house_perk
from onlyrunes.core.tables import (
    COOK_XP,
    FIRE_LEVELS,
    HERBS,
    ITEMS,
    POTIONS,
    RAW_TO_COOKED,
    RUNECRAFT,
    SMELT,
    SMITH_BARS,
    SMITH_METAL_LVL,
)
from onlyrunes.systems.house.building import SAW
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, TAN_HIDES
from onlyrunes.systems.skills.firemaking import BONFIRE_KILLS, BONFIRE_LOGS
from onlyrunes.systems.skills.fletching import FLETCH_AMMO, FLETCH_CUT, FLETCH_STRING, ammo_mats
from onlyrunes.systems.skills.jewellery import ENCHANT, JEWELLERY
from onlyrunes.systems.skills.potions import brew_needs
from onlyrunes.systems.skills.smithing import smelt_needs
from onlyrunes.systems.skills.tools import smith_level
from onlyrunes.systems.world.energy import GRACE
from onlyrunes.web.completions.wording import have, recipe


@completes("cook")
def _cook(p: Player, _verb: str) -> list[Offer]:
    return [
        (i, *recipe(p, "cooking", RAW_TO_COOKED[i][2], {i: 1}, xp))
        for i, xp in COOK_XP.items()
        if i in RAW_TO_COOKED
    ]


@completes("grace")
def _grace(p: Player, _verb: str) -> list[Offer]:
    return [
        (s, f"{n} marks. You have {p.count('mark of grace')}", p.has("mark of grace", n))
        for s, (n, _slot) in GRACE.items()
    ]


@completes("bonfire")
def _bonfire(p: Player, _verb: str) -> list[Offer]:
    return [
        (
            i,
            *recipe(
                p,
                "firemaking",
                FIRE_LEVELS.get(i, 1),
                {i: BONFIRE_LOGS},
                BONFIRE_LOGS * ITEMS[i]["log_fm_xp"],
            ),
        )
        for i in BONFIRE_KILLS
    ]


@completes("light")
def _light(p: Player, _verb: str) -> list[Offer]:
    return [
        (i, *recipe(p, "firemaking", FIRE_LEVELS.get(i, 1), {i: 1}, d["log_fm_xp"]))
        for i, d in ITEMS.items()
        if "log_fm_xp" in d
    ]


@completes("bury", "worship")
def _bury(p: Player, verb: str) -> list[Offer]:
    return [
        (i, *recipe(p, "prayer", 1, {i: 1}, d["bury"][1] * (2.5 if verb == "worship" else 1)))
        for i, d in ITEMS.items()
        if "bury" in d
    ]


@completes("smelt")
def _smelt(p: Player, _verb: str) -> list[Offer]:
    return [
        (b, *recipe(p, "smithing", need, smelt_needs(p, b), xp))
        for b, (_o, need, xp) in SMELT.items()
    ]


@completes("smith")
def _smith(p: Player, _verb: str) -> list[Offer]:
    return [
        (
            f"{m} {k}",
            *recipe(p, "smithing", smith_level(m, k), {f"{m} bar": n}, n * (12 + base // 3)),
        )
        for m, base in SMITH_METAL_LVL.items()
        for k, n in SMITH_BARS.items()
        if f"{m} {k}" in ITEMS
    ]


@completes("craft")
def _craft(p: Player, _verb: str) -> list[Offer]:
    r = room_view(p)
    return [
        (n, *recipe(p, "crafting", need, {mat: q}, xp))
        for n, (mat, q, need, xp) in CRAFT_RECIPES.items()
    ] + [
        (n, *recipe(p, "crafting", need, {"gold bar": 1, **({gem: 1} if gem else {})}, xp))
        for n, (gem, need, xp) in JEWELLERY.items()
        if r.get("furnace")
    ]


@completes("fletch")
def _fletch(p: Player, _verb: str) -> list[Offer]:
    return [
        (b, *recipe(p, "fletching", need, {logs: 1}, xp))
        for logs, bows in FLETCH_CUT.items()
        for b, need, xp in bows
    ] + (
        [(n, *recipe(p, "fletching", d[0], ammo_mats(n), d[3])) for n, d in FLETCH_AMMO.items()]
        if house_perk(p, "fletching bench")
        else []
    )


@completes("string")
def _string(p: Player, _verb: str) -> list[Offer]:
    return [
        (b, *recipe(p, "fletching", need, {un: 1, "bow string": 1}, xp))
        for un, (b, need, xp) in FLETCH_STRING.items()
    ]


@completes("spin")
def _spin(p: Player, _verb: str) -> list[Offer]:
    return have(p, ["wool", "flax"])


@completes("tan")
def _tan(p: Player, _verb: str) -> list[Offer]:
    return have(p, TAN_HIDES, lambda i: f"{TAN_HIDES[i][1]} coins each. You have {p.count(i):,}")


@completes("clean")
def _clean(p: Player, _verb: str) -> list[Offer]:
    return [(g, *recipe(p, "herblore", need, {g: 1}, xp)) for g, (_h, need, xp) in HERBS.items()]


@completes("brew")
def _brew(p: Player, _verb: str) -> list[Offer]:
    return [
        (n, *recipe(p, "herblore", d["lvl"], brew_needs(n), d["xp"])) for n, d in POTIONS.items()
    ]


@completes("enchant")
def _enchant(p: Player, _verb: str) -> list[Offer]:
    return [
        (b, *recipe(p, "magic", need, {b: 1, **runes}, xp))
        for b, (_m, need, xp, runes) in ENCHANT.items()
    ]


@completes("saw")
def _saw(p: Player, _verb: str) -> list[Offer]:
    return have(p, SAW, lambda i: f"{SAW[i][1]} coins each. You have {p.count(i):,}")


@completes("craftrune")
def _craftrune(p: Player, _verb: str) -> list[Offer] | None:
    if not (house_perk(p, "rune altar")):
        return None
    return [
        (
            n[:-5],
            "" if p.lvl("runecrafting") >= d[0] else f"Needs runecrafting {d[0]}",
            p.lvl("runecrafting") >= d[0],
        )
        for n, d in RUNECRAFT.items()
    ]


@completes("ava")
def _ava(p: Player, _verb: str) -> list[Offer]:
    return [
        (d, "Needs " + ", ".join(short) if short else "Ready to make", not short)
        for d in AVA_DEVICES
        for short in [ava_short(p, d)]
    ]

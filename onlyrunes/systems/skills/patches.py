"""Working a farming patch: planting, watering and harvesting."""

from __future__ import annotations

import random
from collections.abc import Callable

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import say, session
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.farming import (
    SEEDS,
    WATER_XP,
    Crop,
    cmd_farm,
    crop_name,
    crop_xp,
    farm_gate,
    find_seed,
    patch_seed,
    patch_state,
    plant_xp,
    seeds_for,
)
from onlyrunes.systems.skills.gardeners import gardener_report


def _seed_to_plant(p: Player, want: str, patches: list[str]) -> str | None:
    """The seed named, or without a name the first one held that fits a patch here."""
    if want:
        if want in SEEDS:  # "acorn" and the like have no "seed" in the name
            return want
        seed = want if want.endswith(" seed") else want + " seed"
        return seed if seed in SEEDS else next((s for s in SEEDS if seed in s), None)
    return next((s for s in SEEDS if p.has(s) and SEEDS[s][0] in patches), None)


@command("plant", "sow")
def cmd_plant(p: Player, arg: str) -> bool | None:
    if not farm_gate(p):
        return None
    patches = room_view(p).get("patches", [])
    if not patches:
        say(
            "There's no farming patch here. (Lumbridge farm, Falador Park, "
            "Catherby, Ardougne, Canifis)",
            "grey",
        )
        return None
    want = arg.strip().lower()
    seed = _seed_to_plant(p, want, patches)
    if not seed:
        have = ", ".join(s for s in SEEDS if p.has(s))
        say(
            "Plant what? You have: "
            + (
                have
                or "no seeds (seed stall in Draynor, farming shop in Falador Park, "
                "or monster drops)."
            ),
            "bcyan",
        )
        return None
    ptype, lvl, grow, *_rest = SEEDS[seed]
    if ptype not in patches:
        say(f"No {ptype} patch here for {seed}.", "byellow")
        return None
    pid = f"{p.location}:{ptype}"
    crop = p.farm.get(pid)
    if crop:
        ready, left = patch_state(p, crop)
        say(
            f"The {ptype} patch already grows {crop['seed'].replace(' seed', '')}"
            + (" — it's READY ('harvest')." if ready else f" (~{left} actions to go)."),
            "byellow",
        )
        return None
    if p.lvl("farming") < lvl:
        say(f"You need farming level {lvl} to plant {seed}.", "byellow")
        return None
    if not p.has(seed):
        say(f"You have no {seed}.", "byellow")
        return None
    p.take(seed)
    p.farm[pid] = {"seed": seed, "at": p.actions}
    say(
        f"You sow the {seed} into the {ptype} patch. It will be ready in "
        f"about {grow} actions — go adventure and come back!",
        "green",
    )
    p.gain_xp("farming", plant_xp(seed))
    return True


@command("harvest")
@extensible
def cmd_harvest(p: Player, arg: str) -> bool | None:
    if not farm_gate(p):
        return None
    patches = room_view(p).get("patches", [])
    if not patches:
        say("There's no farming patch here.", "grey")
        return None
    want = arg.strip().lower()
    grown = [
        (t, crop)
        for t in patches
        if want in t and (crop := p.farm.get(f"{p.location}:{t}")) is not None
    ]
    if not grown:
        say(
            "Nothing is planted here."
            if not want
            else f"Nothing growing in a '{want}' patch here.",
            "grey",
        )
        return None
    harvested = False
    for ptype, crop in grown:
        ready, left = patch_state(p, crop)
        name = crop["seed"].replace(" seed", "")
        if not ready:
            say(f"The {name} isn't ready — about {left} actions to go.", "byellow")
            continue
        _pick_crop(p, ptype, crop)
        _say_what_fits(p, ptype)
        harvested = True
    return True if harvested else None


@cmd_farm.around
def _farm_here(inner: Callable[[Player, str], bool | None], p: Player, arg: str) -> bool | None:
    """One command for a patch: sow it, water it while it grows, and pick it
    once it is ready. Sowing again is the next action, so you can choose another seed."""
    want = " ".join(arg.lower().split())
    if not want:
        inner(p, "")
        if p.members:
            gardener_report(p)
        return None
    if not farm_gate(p):
        return None
    patches = room_view(p).get("patches", [])
    if not patches:
        say("There's no farming patch here. ('farm' lists them.)", "grey")
        return None
    if want in ("allotment", "herb", "tree"):
        ptype, seed = want, patch_seed(p, want)
    else:
        seed = find_seed(p, want, patches)
        if not seed:
            say(f"No such seed: {want}.")
            return None
        ptype = SEEDS[seed][0]
    if ptype not in patches:
        say(
            f"There's no {ptype} patch here. This place has: " + ", ".join(patches) + ".", "byellow"
        )
        return None
    return _work_patch(p, ptype, seed)


def _work_patch(p: Player, ptype: str, seed: str | None) -> bool | None:
    """Water what grows here, pick what is ready, or sow the seed in an empty patch."""
    crop = p.farm.get(f"{p.location}:{ptype}")
    if crop and not patch_state(p, crop)[0]:
        _water(p, ptype, crop)
        return False
    if crop:
        _pick_crop(p, ptype, crop)
        _say_what_fits(p, ptype)
        return True
    if seed and p.lvl("farming") < SEEDS[seed][1]:
        say(f"You need farming level {SEEDS[seed][1]} to plant {seed}.", "byellow")
        return None
    if seed and p.take(seed):
        p.farm[f"{p.location}:{ptype}"] = {"seed": seed, "at": p.actions}
        say(
            f"You plant the {seed}. (~{SEEDS[seed][2]} actions; 'farm {ptype}' again waters it)",
            "green",
        )
        p.gain_xp("farming", plant_xp(seed))
        return True
    say(
        f"You have no {seed or ptype + ' seeds you can plant'}. Seeds come from "
        "the shop in Falador Park, the Draynor stall, bird's nests, monsters "
        "and Wyson.",
        "byellow",
    )
    return None


def _say_what_fits(p: Player, ptype: str) -> None:
    """After a harvest: the seeds you hold for the empty patch, best first."""
    held = seeds_for(p, ptype, p.inventory)
    if held:
        choices = ", ".join(f"'farm {crop_name(seed)}'" for seed in held[:5])
        say(f"The {ptype} patch is empty. You can plant: {choices}.", "grey")
    else:
        say(f"The {ptype} patch is empty, and you have no more seeds for it.", "grey")


def _water(p: Player, ptype: str, crop: Crop) -> None:
    crop["at"] -= 1  # this action counts twice for it
    left = max(0, patch_state(p, crop)[1] - 1)
    session.step_note = f"watered {crop_name(crop['seed'])}, {left} to go"
    say(f"You water the {crop_name(crop['seed'])}. (~{left} actions to go)", "green")
    if ptype != "tree":
        p.gain_xp("farming", SEEDS[crop["seed"]][6] * WATER_XP)


def _pick_crop(p: Player, ptype: str, crop: Crop) -> None:
    _t, _l, _g, product, lo, hi, _x = SEEDS[crop["seed"]]
    qty = random.randint(lo, hi)
    p.add(product, qty)
    del p.farm[f"{p.location}:{ptype}"]
    p.crops = p.crops + (1 if ptype == "tree" else qty)
    say(
        f"The {crop_name(crop['seed'])} tree is fully grown. You take {qty} {product}."
        if ptype == "tree"
        else f"You harvest {qty}x {product} from the {ptype} patch!",
        "bgreen",
    )
    p.gain_xp("farming", crop_xp(crop["seed"], qty))

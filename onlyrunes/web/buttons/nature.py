"""Buttons for trees, rocks, water, crops and animals."""

from __future__ import annotations

from collections.abc import Iterator

from onlyrunes.content.asgarnia.wyson import MOLE_PARTS
from onlyrunes.core.buttons import Button, Group, room_buttons
from onlyrunes.core.player import Player
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.farming import SEEDS, crop_name, patch_seed, patch_state, seeds_for
from onlyrunes.systems.skills.gardeners import GARDENERS

_ANIMALS: dict[str, list[tuple[str, str, str, tuple[str, ...]]]] = {
    "lumbridge_farm": [
        ("chicken coop", "thing", "collect", ("coop", "hens", "eggs")),
        ("dairy cow", "npc", "milk", ("cow", "cows")),
        ("wheat field", "thing", "pick", ("wheat",)),
        ("sheep", "npc", "shear", ()),
    ],
    "cow_field": [("sheep", "npc", "shear", ())],
    "windmill": [("hopper", "thing", "mill", ())],
}


@room_buttons(order=20)
def _gathering(p: Player) -> Iterator[Group]:
    room = room_view(p)
    for tree in room.get("trees", []):
        name = "trees" if tree == "tree" else f"{tree} trees"
        yield Group(
            name, "thing", [f"chop {tree}", f"chop {tree} all"], words=(tree, f"{tree}s", "trees")
        )
    for rock in room.get("rocks", []):
        yield Group(
            f"{rock.removesuffix(' rock')} rocks",
            "thing",
            [f"mine {rock}", f"mine {rock} all"],
            words=(rock,),
        )
    if room.get("fish_tools"):
        yield Group(
            "fishing spot",
            "thing",
            ["fish", "fish all"],
            words=("fishing spots", "fishing", "fish", "anglers", "fishermen"),
        )


@room_buttons(order=40)
def _plants(p: Player) -> Iterator[Group]:
    for item in room_view(p).get("pick", []):
        yield Group(item, "thing", [f"pick {item}"])


def _patch(p: Player, kind: str) -> Group:
    crop, seed = p.farm.get(f"{p.location}:{kind}"), patch_seed(p, kind)
    farm = f"farm {crop_name(seed)}" if seed else f"farm {kind}"
    name, note = f"{kind} patch", "empty"
    buttons: list[Button] = ["farm"]
    if crop:
        ready, left = patch_state(p, crop)
        grown = crop_name(crop["seed"])
        note = f"{grown}, ready" if ready else f"{grown}, about {left} actions left"
        verb = "pick" if ready else "water"
        return Group(name, "thing", [(f"{verb} {grown}", farm), f"{farm} all"], note)
    if seed:
        held = [crop_name(one) for one in seeds_for(p, kind, p.inventory)]
        buttons = [*((f"plant {one}", f"farm {one}") for one in held), f"{farm} all"]
    return Group(name, "thing", [*buttons], note)


@room_buttons(order=41)
def _patches(p: Player) -> Iterator[Group]:
    for kind in room_view(p).get("patches", []):
        yield _patch(p, kind)


@room_buttons(order=42)
def _gardeners(p: Player) -> Iterator[Group]:
    if p.location in GARDENERS and p.members:
        name, level, fee = GARDENERS[p.location]
        button: Button = "hire"
        if p.location in p.gardeners:
            button = "gardeners"
        elif p.lvl("farming") >= level and p.has("coins", fee):
            button = (f"hire gardener ({fee:,} gp)", "hire gardener")
        yield Group(name, "npc", [button])
    parts = sum(p.count(i) for i in MOLE_PARTS)
    if p.location == "falador_park" and parts:
        yield Group("Wyson the gardener", "npc", ["wyson all"], words=("Wyson",))
    if room_view(p).get("bank") and p.gardeners and any(p.has(seed) for seed in SEEDS):
        yield Group("your seeds", "thing", ["deposit seeds"])


@room_buttons(order=80)
def _animals(p: Player) -> Iterator[Group]:
    for name, kind, command, words in _ANIMALS.get(p.location, []):
        yield Group(name, kind, [command], words=words)

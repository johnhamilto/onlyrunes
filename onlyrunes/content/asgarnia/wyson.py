"""Wyson the gardener, who trades seed nests for mole claws and skins."""

from __future__ import annotations

import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import NPC_NAMES, QUEST_TALK, ROOMS, command
from onlyrunes.core.term import say
from onlyrunes.systems.commands.repeat import split_count
from onlyrunes.systems.records.guide import ItemGuide, guide_rows
from onlyrunes.systems.skills.farming import SEEDS

MOLE_PARTS = ("mole claw", "mole skin")
# seed: (weight, how many)
WYSON_NEST = {
    "sweetcorn seed": (100, 3),
    "watermelon seed": (120, 3),
    "acorn": (80, 1),
    "tarromin seed": (60, 2),
    "ranarr seed": (60, 1),
    "willow seed": (50, 1),
    "harralander seed": (55, 1),
    "toadflax seed": (50, 1),
    "avantoe seed": (40, 1),
    "snapdragon seed": (30, 1),
    "lantadyme seed": (24, 1),
    "dwarf weed seed": (20, 1),
    "torstol seed": (15, 1),
    "irit seed": (45, 1),
    "kwuarm seed": (35, 1),
    "maple seed": (30, 1),
    "cadantine seed": (25, 1),
    "yew seed": (14, 1),
    "magic seed": (6, 1),
}


def talk_wyson(p: Player) -> None:
    n = sum(p.count(i) for i in MOLE_PARTS)
    say(
        'Wyson: "That mole ruined my lawn. Bring me its claws and skins and '
        "I'll give you a nest of seeds for each.\"",
        "bgreen",
    )
    say(f"  You carry {n:,}. 'wyson all' trades them.", "grey")


@command("wyson")
def cmd_wyson(p: Player, arg: str) -> bool | None:
    if p.location != "falador_park":
        say("Wyson works in Falador Park.", "grey")
        return None
    want, n = split_count(arg)
    have = sum(p.count(i) for i in MOLE_PARTS)
    if want and not any(want in i for i in MOLE_PARTS):
        say("Wyson only wants mole claws and mole skins.", "grey")
        return None
    parts = [i for i in MOLE_PARTS if not want or want in i]
    n = have if n is None else n
    got: dict[str, int] = {}
    used = 0
    for i in parts:
        q = min(p.count(i), n - used)
        if q > 0:
            p.take(i, q)
            used += q
    if not used:
        say("You have no mole parts. The Giant Mole is under the hill ('dig').", "byellow")
        return None
    for s in random.choices(
        list(WYSON_NEST), [w for w, quest_stage in WYSON_NEST.values()], k=used
    ):
        got[s] = got.get(s, 0) + WYSON_NEST[s][1]
    for s, q in got.items():
        p.add(s, q)
    p.add("bird's nest", used)
    say(
        f"Wyson takes {used:,} mole part{'s' if used != 1 else ''}. In the nests: "
        + ", ".join(f"{q:,} {s}" for s, q in sorted(got.items(), key=lambda x: -SEEDS[x[0]][1]))
        + f". You keep the empty nest{'s' if used != 1 else ''}.",
        "bgreen",
    )
    return True


@guide_rows.listen(order=40)
def _guide_wyson(guide: ItemGuide) -> None:
    for i in WYSON_NEST:
        guide.put(i, "get", "Wyson in Falador Park, for mole claws and skins")
    for i in MOLE_PARTS:
        guide.put(i, "use", "'wyson all' in Falador Park: a nest of seeds for each")


QUEST_TALK["wyson"] = talk_wyson
NPC_NAMES["wyson"] = "Wyson the gardener"
ROOMS["falador_park"]["npc"] = "wyson"
ROOMS["falador_park"]["desc"] += " Wyson, the head gardener, glares at the molehill."

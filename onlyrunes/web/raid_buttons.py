"""Raid buttons."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from onlyrunes.content.toa.puzzles import BABOONS, puzzle
from onlyrunes.content.toa.raid import toa_level
from onlyrunes.content.toa.state import TOA_AUTO_CLEARS, raid, toa
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.web.actions import web_room_actions


def _toa_fight_buttons(m: Monster) -> list[dict[str, str]]:
    return [
        {"label": label, "cmd": c}
        for label, c in (m.get("tell") or {}).get("choices", [])
        + ([] if m.get("siphon") else m.get("always") or [])
    ]


@web_room_actions.around
def _toa_web_room_actions(inner: Callable[..., Any], player: Player) -> str:
    out = json.loads(inner(player))
    if player.combat is not None:
        extra = _toa_fight_buttons(player.combat) if player.combat.get("toa") else []
        out[0]["actions"] = extra + out[0]["actions"]
        return json.dumps(out)
    button = lambda name, *acts: {
        "name": name,
        "kind": "service",
        "actions": [{"label": label, "cmd": c} for label, c in acts],
    }
    here = []
    if player.location == "toa_lobby":
        here = [
            button(
                f"raid level {toa_level(toa(player)['inv'])}",
                ("Start raid", "raid start"),
                ("Invocations", "invoke"),
            )
        ]
    elif player.location == "jaltevas" and quest_stage(player, "beneath_cursed_sands") == "door":
        here = [button("three dials", ("Look", "dial"))]
    elif raid(player):
        path, z = puzzle(player)
        if player.location == "toa_vault" and player.raid["loot"] == "waiting":
            here = [button("sarcophagus", ("Open", "claim"))]
        elif path == "het":
            here = [
                button(
                    "mirrors",
                    *[(f"{n.upper()} {v[2]}", f"turn {n}") for n, v in z["mirrors"].items()],
                )
            ]
        elif path == "scabaras":
            here = [
                button(
                    "tiles",
                    *[(f"{n}{'*' if z['lit'][n - 1] else ''}", f"press {n}") for n in range(1, 10)],
                )
            ]
        elif path == "apmeken":
            here = [button("accuse", *[(b.capitalize(), f"accuse {b}") for b in BABOONS])]
        elif path == "crondis":
            here = [
                button(
                    f"{jar} jar",
                    ("Fill", f"fill {jar}"),
                    ("Empty", f"empty {jar}"),
                    ("Pour over", f"pour {jar}"),
                )
                for jar in ("small", "big")
            ]
            here.append(button("the palm", ("Water it", "water")))
        if path and toa(player)["clears"] >= TOA_AUTO_CLEARS:
            here.append(button("shortcut", ("Solve", "solve")))
        if player.location == "toa_nexus":
            here = [button("raid", ("Status", "raid"), ("Leave raid", "raid leave"))]
    return json.dumps(here + out)

"""Actions."""

from __future__ import annotations

import json
from typing import Any

from onlyrunes.content.asgarnia.wyson import MOLE_PARTS
from onlyrunes.content.quests.animal_magnetism import ava_actions
from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player, has_upgrade
from onlyrunes.core.tables import BROTHERS, MONSTERS, NPC_NAMES, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.combat.boss_access import boss_auto_block
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.house.building import FURNITURE, SAW
from onlyrunes.systems.house.comforts import meals_ready
from onlyrunes.systems.house.contracts import CARPENTERS
from onlyrunes.systems.house.portal import portal_rooms
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.skills.farming import SEEDS, crop_name, patch_seed, patch_state
from onlyrunes.systems.skills.gardeners import GARDENERS
from onlyrunes.systems.skills.nests import nests_ready
from onlyrunes.systems.skills.potions import handy_potion


@extensible
def web_room_actions(player: Player) -> str:
    """Interactable entities in the current room, for clickable UI chips."""
    # in interactive combat, show the combat moves instead of room entities
    if player.combat is not None:
        m = player.combat
        foods = foods_carried(player)
        pots = [i for i in [handy_potion(player, m)] if i]
        acts = [{"label": "Attack", "cmd": "attack"}]
        sp = SPECIAL_ATTACKS.get(player.equipment.get("weapon"))
        if sp:
            e = int(player.spec_energy)
            acts.append({"label": f"⚡ {sp['name']} ({e}%)", "cmd": "spec"})
        if foods:
            acts.append(
                {"label": "Eat " + foods[0].replace("saradomin ", ""), "cmd": f"eat {foods[0]}"}
            )
        if pots:
            acts.append(
                {"label": "Drink " + pots[0].replace(" potion", ""), "cmd": f"drink {pots[0]}"}
            )
        acts.append({"label": "Pray", "cmd": "pray"})
        acts.append({"label": "Examine", "cmd": f"examine {m['name']}"})
        acts.append({"label": "Flee", "cmd": "flee"})
        return json.dumps([{"name": f"fighting {m['name']}", "kind": "monster", "actions": acts}])
    r = room_view(player)
    out = []
    for m in room_monsters(player):
        boss = MONSTERS[m].get("boss")  # bosses: auto after enough kills
        out.append(
            {
                "name": m,
                "kind": "monster",
                "actions": [{"label": "Attack", "cmd": f"fight {m}"}]
                + (
                    [{"label": "Auto ×5", "cmd": f"fight {m} auto 5"}]
                    if not boss or not boss_auto_block(player, m)
                    else []
                )
                + (
                    [{"label": "Auto all", "cmd": f"fight {m} auto all"}]
                    if not boss or not boss_auto_block(player, m)
                    else []
                )
                + [{"label": "Examine", "cmd": f"examine {m}"}],
            }
        )
    for t in r.get("trees", []):
        label = "tree" if t == "tree" else f"{t} tree"
        out.append(
            {
                "name": label,
                "kind": "tree",
                "actions": [
                    {"label": "Chop", "cmd": f"chop {t}"},
                    {"label": "All", "cmd": f"chop {t} all"},
                ],
            }
        )
    for rock in r.get("rocks", []):
        out.append(
            {
                "name": f"{rock} rocks",
                "kind": "rock",
                "actions": [
                    {"label": "Mine", "cmd": f"mine {rock}"},
                    {"label": "All", "cmd": f"mine {rock} all"},
                ],
            }
        )
    if r.get("fish_tools"):
        out.append(
            {
                "name": "fishing spot",
                "kind": "fish",
                "actions": [{"label": "Fish", "cmd": "fish"}, {"label": "All", "cmd": "fish all"}],
            }
        )
    npc = r.get("npc")
    if npc:
        keys = npc if isinstance(npc, list) else [npc]
        for k in keys:
            nm = NPC_NAMES.get(k, "someone to talk to")
            out.append(
                {
                    "name": nm,
                    "kind": "npc",
                    "actions": [
                        {"label": "Talk", "cmd": f"talk {nm}" if len(keys) > 1 else "talk"}
                    ],
                }
            )
    for tgt in r.get("pickpocket", []):
        out.append(
            {
                "name": tgt,
                "kind": "npc",
                "actions": [{"label": "Pickpocket", "cmd": f"pickpocket {tgt}"}],
            }
        )
    for stall in r.get("stalls", []):
        out.append(
            {
                "name": stall,
                "kind": "gather",
                "actions": [{"label": "Steal", "cmd": f"steal {stall}"}],
            }
        )
    for item in r.get("pick", []):
        out.append(
            {"name": item, "kind": "gather", "actions": [{"label": "Pick", "cmd": f"pick {item}"}]}
        )
    out += _farm_actions(player)
    if r.get("agility_course"):
        out.append(
            {
                "name": "obstacle course",
                "kind": "gather",
                "actions": [{"label": "Run a lap", "cmd": "agility"}],
            }
        )
    if r.get("fight_caves"):
        if player.cave_wave:
            out.append(
                {
                    "name": f"wave {player.cave_wave}",
                    "kind": "monster",
                    "actions": [{"label": "Next wave", "cmd": "next"}],
                }
            )
        else:
            out.append(
                {
                    "name": "the Fight Caves",
                    "kind": "monster",
                    "actions": [{"label": "Challenge", "cmd": "challenge"}],
                }
            )
    if r.get("inferno"):
        if player.inferno_wave:
            out.append(
                {
                    "name": f"wave {player.inferno_wave}",
                    "kind": "monster",
                    "actions": [{"label": "Next wave", "cmd": "next"}],
                }
            )
        else:
            out.append(
                {
                    "name": "the Inferno",
                    "kind": "monster",
                    "actions": [{"label": "Challenge", "cmd": "challenge"}],
                }
            )
    if player.location == "edgeville" and player.members:
        out.append(
            {
                "name": "slayer rewards",
                "kind": "npc",
                "actions": [{"label": "Browse", "cmd": "slayerbuy"}],
            }
        )
    if r.get("barrows"):
        slain = set(player.barrows)
        left = [b for b in BROTHERS if b not in slain]
        if left:
            nm = left[0].split(" ")[0]
            out.append(
                {
                    "name": f"burial mounds ({len(left)} left)",
                    "kind": "monster",
                    "actions": [{"label": f"Dig ({nm})", "cmd": "dig"}]
                    + (
                        [{"label": "Auto", "cmd": "dig auto"}]
                        if not any(boss_auto_block(player, b) for b in left)
                        else []
                    ),
                }
            )
        else:
            out.append(
                {
                    "name": "the crypt chest",
                    "kind": "gather",
                    "actions": [{"label": "Loot chest", "cmd": "loot"}],
                }
            )
    # location-specific gathering
    specials = {
        "lumbridge_farm": [
            ("chicken coop", [("Collect egg", "collect")]),
            ("cow", [("Milk", "milk")]),
            ("wheat field", [("Pick", "pick")]),
            ("sheep", [("Shear", "shear")]),
        ],
        "cow_field": [("sheep", [("Shear", "shear")])],
        "windmill": [("hopper", [("Mill flour", "mill")])],
    }
    for name, acts in specials.get(player.location, []):
        out.append(
            {
                "name": name,
                "kind": "gather",
                "actions": [{"label": lbl, "cmd": cmd} for lbl, cmd in acts],
            }
        )
    if player.members:
        out += _carpentry_actions(player) + ava_actions(player)
    # services
    svc = [
        ("bank", "Bank", "bank"),
        ("shop", "Shop", "shop"),
        ("ge", "Grand Exchange", "ge"),
        ("range", "Cook", "cook"),
        ("furnace", "Smelt", "smelt"),
        ("anvil", "Smith", "smith"),
        ("spinning_wheel", "Spin", "spin"),
        ("tanner", "Tan", "tan"),
    ]
    for flag, label, cmd in svc:
        if r.get(flag):
            out.append(
                {"name": label, "kind": "service", "actions": [{"label": label, "cmd": cmd}]}
            )
    if r.get("prayer_altar"):
        out.append(
            {
                "name": "prayer altar",
                "kind": "service",
                "actions": [{"label": "Recharge prayer", "cmd": "pray recharge"}],
            }
        )
    if player.location in set(TRAVEL_HUBS.values()):
        out.append(
            {
                "name": "rest spot",
                "kind": "service",
                "actions": [{"label": "Rest (restore energy)", "cmd": "rest"}],
            }
        )
    return json.dumps(out)


def _carpentry_actions(p: Player) -> list[dict[str, Any]]:
    """Page buttons for the sawmill, your house and the contract offices."""
    out = []
    if p.location == "sawmill":
        out = [
            {
                "name": logs,
                "kind": "gather",
                "actions": [{"label": "Saw all", "cmd": f"saw {logs} all"}],
            }
            for logs in SAW
            if p.has(logs)
        ]
    elif p.location == "your_house":
        can = [
            (xp, n)
            for n, (lvl, mats, xp, _d) in FURNITURE.items()
            if p.lvl("construction") >= lvl and all(p.has(i, q) for i, q in mats.items())
        ]
        out = [
            {
                "name": "your house",
                "kind": "service",
                "actions": [{"label": "Plans", "cmd": "build"}]
                + (
                    [{"label": f"Build {max(can)[1]}s", "cmd": f"build {max(can)[1]} all"}]
                    if can
                    else []
                ),
            }
        ] + _home_actions(p)
    elif p.location in CARPENTERS:
        job = p.carpentry["job"]
        act = (
            ("New job", "contract new")
            if not job
            else ("Fix", "contract fix")
            if job["town"] == p.location
            else ("Go to job", "contract go")
        )
        out = [
            {
                "name": CARPENTERS[p.location][1],
                "kind": "npc",
                "actions": [
                    {"label": act[0], "cmd": act[1]},
                    {"label": "Contracts", "cmd": "contract"},
                ],
            }
        ]
    return out


def _farm_actions(p: Player) -> list[dict[str, Any]]:
    """Page buttons for the patches, the gardener and Wyson."""
    out = []
    for ptype in room_view(p).get("patches", []):
        crop = p.farm.get(f"{p.location}:{ptype}")
        seed = patch_seed(p, ptype)
        what = f"farm {crop_name(seed)}" if seed else f"farm {ptype}"
        if crop:
            ready, left = patch_state(p, crop)
            name = f"{crop_name(crop['seed'])} " + ("ready" if ready else f"~{left}")
            acts = [("Pick" if ready else "Water", what), ("All", what + " all")]
        elif seed:
            name, acts = (
                f"{ptype} patch",
                [(f"Plant {crop_name(seed)}", what), ("All", what + " all")],
            )
        else:
            name, acts = f"{ptype} patch", [("No seeds", "farm")]
        out.append((name, acts))
    if p.location in GARDENERS and p.members:
        name, lvl, fee = GARDENERS[p.location]
        hired = p.location in p.gardeners
        can = p.lvl("farming") >= lvl and p.has("coins", fee)
        out.append(
            (
                name,
                [
                    ("Report", "gardeners")
                    if hired
                    else (f"Hire ({fee:,})", "hire gardener")
                    if can
                    else ("Hire?", "hire")
                ],
            )
        )
    if p.location == "falador_park" and any(p.has(i) for i in MOLE_PARTS):
        out.append((f"mole parts {sum(p.count(i) for i in MOLE_PARTS)}", [("Trade", "wyson all")]))
    if room_view(p).get("bank") and p.gardeners and any(p.has(s) for s in SEEDS):
        out.append(("seeds", [("Bank them", "deposit seeds")]))
    return [
        {"name": n, "kind": "gather", "actions": [{"label": l, "cmd": c} for l, c in acts]}
        for n, acts in out
    ]


# commands that only list things when typed alone
HOME_LISTS = ("upgrades", "upgrade", "mount", "dungeon", "portal")


def _home_actions(p: Player) -> list[dict[str, Any]]:
    """Page buttons for whatever the player has built, one group per room so
    that they wrap on a narrow screen."""
    acts = [("projects", "Upgrades", "upgrades")]
    if nests_ready(p):
        acts.append(("bird table", f"Nests ({nests_ready(p)})", "nests"))
    if has_upgrade(p, "restoration pool"):
        acts.append(("pool", "Bathe", "bathe"))
    if has_upgrade(p, "pantry") and meals_ready(p) and p.hp < p.max_hp + 10:
        acts.append(("pantry", "Feast", "feast"))
    if has_upgrade(p, "servant") and any(p.has(l) for l in SAW):
        acts.append(("servant", "Saw logs", "servant"))
    if has_upgrade(p, "rune altar") and p.has("rune essence"):
        acts.append(("rune altar", "Craft", "craftrune all"))
    if has_upgrade(p, "cape rack"):
        acts.append(
            (
                "cape rack",
                "Hang capes" if any(p.has(f"{s} cape") for s in SKILLS) else "Look",
                "rack all" if any(p.has(f"{s} cape") for s in SKILLS) else "rack",
            )
        )
    out = [{"name": n, "kind": "service", "actions": [{"label": l, "cmd": c}]} for n, l, c in acts]
    if has_upgrade(p, "boss portals"):
        out += [
            {"name": b, "kind": "service", "actions": [{"label": "Portal", "cmd": f"portal {b}"}]}
            for b in portal_rooms(p)
        ]
    return out

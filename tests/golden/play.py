"""Seeded playthroughs, recorded through the same functions the web page calls.

A scenario is a starting save plus a seed. Most let a seeded player press the
buttons, take the suggestions and type the commands the game itself offers, so they
reach nearly every system. Every reply and every resulting save is compared.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import random
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NamedTuple

from onlyrunes.systems.combat.fight import start_combat

HERE = Path(__file__).parent
SAVES = HERE / "saves"
EXPECTED = HERE / "expected"
ROOMS, FOES, BUSY, TALKERS, STAGES, RAID = json.loads((HERE / "places.json").read_text())

THEATRE = {
    "maiden": "the maiden",
    "bloat": "pestilent bloat",
    "nylocas": "nylocas vasilias",
    "sotetseg": "sotetseg",
    "xarpus": "xarpus",
    "verzik": "verzik vitur",
}


def _raid_for(monster: str) -> dict[str, Any] | None:
    """A run in which this boss is waiting."""
    if monster in ("kephri", "akkha", "ba-ba", "zebak", "the wardens"):
        return dict(json.loads(json.dumps(RAID)))
    acts = list(THEATRE.values())
    if monster not in acts:
        return None
    done = list(THEATRE)[: acts.index(monster)]
    run = {"raid": "tob", "stages": [[[act], 1] for act in THEATRE], "inv": [], "level": 1}
    return run | {"done": done, "deaths": 0, "points": 1000 * len(done), "loot": None}


class Scenario(NamedTuple):
    name: str
    save: str
    seed: int
    steps: int
    script: tuple[str, ...] = ()


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def normal(save: str) -> str:
    return json.dumps(json.loads(save), sort_keys=True)


def _choices(api: Any, player: Any, picker: random.Random, verbs: list[str]) -> str:
    """One command: a button, a suggestion, a place to go, or a bare verb."""
    roll = picker.random()
    buttons = [a["cmd"] for e in json.loads(api.web_room_actions(player)) for a in e["actions"]]
    if roll < 0.55 and buttons:
        return picker.choice(buttons)
    if roll < 0.90:
        verb = picker.choice(verbs)
        offered = json.loads(api.web_suggest(player, verb + " "))["suggest"]
        if offered:
            line: str = picker.choice(offered)[0]
            return line + picker.choice(["", "", " 3", " all", " auto 2"])
        return verb
    if roll < 0.95:
        return picker.choice(["", "n", "s", "e", "w", "stop", "look", "1", "2", "xyzzy"])
    status = json.loads(api.web_status(player))
    return "goto " + str(
        picker.choice(
            ["bank", "ge", "shop", "furnace", "anvil", "range", status.get("location", "bank")]
        )
    )


def _snapshot(api: Any, player: Any, reload: bool) -> tuple[str, str]:
    """What the page shows, and the save (loading it back must change nothing new)."""
    panel = [api.web_status(player), api.web_panel(player), api.web_room_actions(player)]
    state = normal(api.player_to_json(player))
    if reload:
        state += normal(api.player_to_json(api.player_from_json(state)))
    return json.dumps(panel), state


def _step(api: Any, player: Any, command: str, reload: bool = False) -> list[str]:
    """One command and up to six automatic ones: [command, text, page, save]."""
    reply = json.loads(api.web_command(player, command))
    texts = [reply["text"]]
    flags = json.dumps([reply["auto"], reply["failed"], reply.get("beat"), reply["alive"]])
    for _ in range(6):
        if not reply["auto"]:
            break
        reply = json.loads(api.web_autostep(player))
        texts.append(reply["text"])
    if player.hp <= 0:
        player.hp = 1
    panel, state = _snapshot(api, player, reload)
    return [command, "\n".join(texts), flags + panel, state]


def _wander(api: Any, player: Any, scenario: Scenario) -> Iterator[list[str]]:
    picker = random.Random(scenario.seed * 7 + 1)
    verbs = json.loads(api.web_commands())
    verbs = [v if isinstance(v, str) else v[0] for v in verbs]
    verbs = sorted(v for v in verbs if v not in ("quit", "exit", "q", "save", "load", "maxme"))
    for step in range(len(scenario.script) or scenario.steps):
        command = scenario.script[step] if scenario.script else _choices(api, player, picker, verbs)
        yield _step(api, player, command, step % 40 == 39)


def _tour_rooms(api: Any, player: Any, scenario: Scenario) -> Iterator[list[str]]:
    """Stand in every place in turn; look, search, and talk quests along."""
    bag = dict(player.inventory)
    for room in ROOMS:
        player.location, player.combat = room, None
        player.inventory, player.hp = dict(bag), player.max_hp
        for command in (
            "look",
            "search",
            *["talk"] * scenario.steps,
            "shop",
            "chop",
            "mine",
            "fish",
            "steal",
            "pickpocket",
            "agility",
            "craftrune",
            "settrap",
            "pray",
        ):
            yield _step(api, player, command)


def _tour_monsters(api: Any, player: Any, scenario: Scenario) -> Iterator[list[str]]:
    """Fight everything where it lives, answering at random with the fight's own buttons."""
    picker = random.Random(scenario.seed)
    bag, worn = dict(player.inventory), dict(player.equipment)
    for room, monster in FOES:
        player.location, player.combat, player.inventory = room, None, dict(bag)
        player.equipment, player.hp = dict(worn), player.max_hp
        player.prayer_points = player.prayer_max()
        player.raid = _raid_for(monster) or player.raid
        yield _step(api, player, f"fight {monster}")
        if player.combat is None:
            with contextlib.redirect_stdout(io.StringIO()) as intro:
                start_combat(player, monster)
            yield [f"start {monster}", intro.getvalue(), "", ""]
        for _ in range(scenario.steps):
            if player.combat is None:
                break
            buttons = [
                a["cmd"] for e in json.loads(api.web_room_actions(player)) for a in e["actions"]
            ]
            quiet = [b for b in buttons if b.split()[0] not in ("flee", "run")]
            yield _step(api, player, "attack" if picker.random() < 0.5 else picker.choice(quiet))


def _tour_verbs(api: Any, player: Any, scenario: Scenario) -> Iterator[list[str]]:
    """Every command bare and with what the box suggests for it, in busy places."""
    picker = random.Random(scenario.seed)
    bag, bank = dict(player.inventory), dict(player.bank)
    verbs = json.loads(api.web_commands())
    verbs = sorted(
        {v if isinstance(v, str) else v[0] for v in verbs} - {"quit", "exit", "q", "save", "load"}
    )
    for verb in verbs:
        for place in picker.sample(BUSY, 3):
            player.location, player.combat, player.hp = place, None, player.max_hp
            player.inventory, player.bank = dict(bag), dict(bank)
            offers = []
            for typed in (verb[:2], verb, verb + " ", verb + " r", verb + " an", verb + " ra 3"):
                shown = api.web_suggest(player, typed)
                yield [f"type {typed}", shown, "", ""]
                offers += [row[0] for row in json.loads(shown)["suggest"]]
            yield _step(api, player, verb)
            for line in picker.sample(offers, min(scenario.steps, len(offers))):
                yield _step(api, player, line)


def _tour_quests(api: Any, player: Any, scenario: Scenario) -> Iterator[list[str]]:
    """Put each quest at each stage, then ask everyone about it."""
    bag = dict(player.inventory)
    for quest, stages in STAGES.items():
        for stage in stages:
            player.quests, player.inventory = {quest: stage}, dict(bag)
            yield _step(api, player, "quests")
            yield _step(api, player, "goal")
            for room in TALKERS:
                player.location, player.combat = room, None
                player.quests = {quest: stage}
                shown = _step(api, player, "talk")
                if player.quests != {quest: stage} or room in stages[stage]:
                    yield shown


STYLES = {
    "tour-verbs": _tour_verbs,
    "tour-quests": _tour_quests,
    "tour-rooms": _tour_rooms,
    "tour-fights": _tour_monsters,
}


def record(api: Any, scenario: Scenario, full: bool = False) -> list[str]:
    """Play a scenario and return one line a step: command, reply, page, save."""
    api.enable_web()
    random.seed(scenario.seed)
    player = api.player_from_json((SAVES / f"{scenario.save}.json").read_text())
    play = STYLES.get(scenario.name.rsplit("-", 1)[0], _wander)
    return [
        "\t".join([command, *(parts if full else map(digest, parts))])
        for command, *parts in play(api, player, scenario)
    ]


SCRIPTED = [
    Scenario(
        "combat",
        "new",
        1,
        0,
        (
            "look",
            "stats",
            "west",
            "fight cow",
            *["attack"] * 14,
            "fight cow auto 3",
            "inventory",
            "bury bones",
            "style ranged",
            "train strength",
            "fight cow auto all",
            "stop",
            "me",
            "bestiary",
            "log",
        ),
    ),
    Scenario(
        "skilling",
        "mid",
        2,
        0,
        (
            "goto lumbridge forest",
            *[""] * 3,
            "chop oak 5",
            "chop oak",
            "light oak logs",
            "goto al kharid mine",
            *[""] * 3,
            "mine iron 5",
            "goto furnace",
            "smelt iron bar all",
            "goto anvil",
            "smith iron dagger all",
            "goto draynor village",
            "fish",
            "fish all",
            "stop",
            "cook raw shrimp",
            "inventory",
            "stats mining",
            "goto essence mine",
            "mine 20",
            "goto air altar",
            "craftrune",
        ),
    ),
    Scenario(
        "quests",
        "mid",
        3,
        0,
        (
            "quests",
            "goto lumbridge castle",
            "talk",
            "talk cook",
            "goto lumbridge farm",
            "milk",
            "pick egg",
            "goto windmill",
            "pick grain",
            "mill",
            "goto lumbridge castle",
            "talk cook",
            "goto draynor manor",
            "talk ava",
            "talk witch",
            "goto nardah",
            "talk",
            "goto digsite",
            "talk",
            "goal",
            "task",
            "quests",
        ),
    ),
    Scenario(
        "raid",
        "raider",
        4,
        0,
        (
            "raid",
            "invoke",
            "invoke stay vigilant",
            "raid start",
            "raid",
            "scabaras",
            "press 1",
            "press 5",
            "press 9",
            "solve",
            "fight kephri",
            *["attack"] * 40,
            "eat",
            "flee",
            "flee",
            "back",
            "het",
            "solve",
            "fight akkha auto",
            "raid",
            "raid leave",
        ),
    ),
    Scenario(
        "theatre",
        "raider",
        6,
        0,
        (
            "goto ver sinhaza",
            "talk",
            "theatre",
            "raid",
            "raid start hardest",
            "raid start entry",
            "raid",
            "onward",
            "fight the maiden",
            *["attack", "step", "attack", "crush"] * 14,
            "onward",
            "fight pestilent bloat",
            *["attack", "left", "back"] * 12,
            "raid",
            "claim",
            "raid leave",
            "raid start",
            "raid leave",
            "log theatre",
            "use avernic defender hilt",
        ),
    ),
    Scenario(
        "hunter",
        "rich",
        8,
        0,
        (
            "goto feldip hunting grounds",
            "shop",
            "buy box trap 5",
            "settrap red chinchompa all",
            "check",
            "savannah",
            "settrap moonlight antelope",
            "settrap sunlight antelope all",
            "look",
            *["rest"] * 3,
            "check",
            "goto piscatoris falconry",
            "talk",
            "falcon",
            "buy falconer's glove",
            "falcon dashing 20",
            "falcon",
            "goto fossil island",
            "birdhouse",
            "birdhouse magic all",
            "birdhouse yew all",
            "forest",
            "track",
            *["track seaweed", "track log", "track rock", "track mud", "track smelly"] * 4,
            "fletch moonlight antler bolts",
            "examine black chinchompa",
            "use kebbit spike",
        ),
    ),
    Scenario(
        "wintertodt",
        "rich",
        9,
        0,
        (
            "goto port sarim",
            "camp",
            "talk",
            "shop",
            "buy knife",
            "buy hammer",
            "north",
            "feed",
            "wintertodt",
            *["chop", "fletch", "feed", "step", "repair", "lift", "light", "eat"] * 8,
            "wintertodt",
            "chop",
            "chop all",
            "south",
            "log wintertodt",
            "use tome of fire",
        ),
    ),
    Scenario(
        "thief",
        "rich",
        10,
        0,
        (
            "goto burthorpe",
            "den",
            "crack",
            "crack 20",
            "maze",
            *["maze crawl", "maze jump", "maze wait", "maze climb", "maze pick"] * 6,
            "goto ardougne",
            "pickpocket",
            "pickpocket knight 10",
            "pickpocket hero 10",
            "pickpocket master farmer 10",
            "goto mor ul rek",
            "pickpocket tzhaar-hur 20",
            "redeem uncut onyx",
            "craft amulet of fury",
            "goto ver sinhaza",
            "pickpocket vyre 20",
            "use blood shard",
            "log rogues",
        ),
    ),
    Scenario(
        "house",
        "rich",
        5,
        0,
        (
            "upgrades",
            "bank",
            "rack all",
            "rack",
            "bathe",
            "feast",
            "servant",
            "farm",
            "nests",
            "dummy hellhound",
            "mount kraken",
            "fuse",
            "craftrune blood",
            "portal kraken",
            "look",
            "fight kraken auto 3",
            "drink prayer potion",
            "me",
        ),
    ),
]
SAVES_FOR_PLAY = (
    "new",
    "low",
    "mid",
    "high",
    "rich",
    "raider",
    "caster",
    "archer",
    "quester",
    "desert",
    "inraid",
    "morytania",
    "north",
    "karamja",
    "elf",
)
SCENARIOS = (
    SCRIPTED
    + [
        Scenario(f"{save}-{seed}", save, seed, 160)
        for save in SAVES_FOR_PLAY
        for seed in (11, 12, 13, 14)
    ]
    + [
        Scenario("tour-rooms-new", "new", 21, 2),
        Scenario("tour-rooms-quester", "quester", 22, 4),
        Scenario("tour-rooms-high", "high", 23, 2),
        Scenario("tour-rooms-elf", "elf", 24, 2),
        Scenario("tour-fights-high", "high", 25, 14),
        Scenario("tour-fights-caster", "caster", 26, 14),
        Scenario("tour-fights-archer", "archer", 27, 14),
        Scenario("tour-fights-raider", "raider", 28, 40),
        Scenario("tour-verbs-rich", "rich", 29, 3),
        Scenario("tour-verbs-mid", "mid", 30, 2),
        Scenario("tour-verbs-high", "high", 31, 2),
        Scenario("tour-quests-rich", "rich", 32, 0),
    ]
)

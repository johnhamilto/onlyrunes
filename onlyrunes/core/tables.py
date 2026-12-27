"""Tables: what the game is made of. content modules fill them as they load."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

Command = Callable[..., Any]  # (player, what was typed after the verb)
Item = dict[str, Any]
Monster = dict[str, Any]
Room = dict[str, Any]
ITEMS: dict[str, Item] = {}  # every item, by name
MONSTERS: dict[str, Monster] = {}  # every monster, by name
ROOMS: dict[str, Room] = {}  # every place, by its key
SHOPS: dict[str, dict[str, int]] = {}  # shop -> item -> price
SPELLS: dict[str, dict[str, Any]] = {}  # combat and travel spells
PRAYERS: dict[
    str, tuple[int, float, dict[str, float], str | None]
] = {}  # prayer -> level, drain, boosts, what it protects from
CURSES: dict[str, tuple[int, float, dict[str, float], str | None]] = {}  # the other prayer book
TREES: dict[str, tuple[str, int, int]] = {}  # tree -> logs, level, xp
ROCKS: dict[str, tuple[str, int, int]] = {}  # rock -> ore, level, xp
FISH: dict[str, list[tuple[str, int, int]]] = {}  # spot -> [(raw fish, level, xp)]
SMELT: dict[str, tuple[dict[str, int], int, float]] = {}  # bar -> ores, level, xp
SMITH_BARS: dict[str, int] = {}  # piece -> bars it takes
SMITH_METAL_LVL: dict[str, int] = {}  # metal -> Smithing level
RUNECRAFT: dict[str, tuple[int, float]] = {}  # rune -> level, xp
FIRE_LEVELS: dict[str, int] = {}  # logs -> Firemaking level
PICKPOCKET: dict[str, Any] = {}
SLAYER_TARGETS: list[str] = []  # Vannaka's assignments
HERBS: dict[str, tuple[str, int, float]] = {}  # grimy herb -> clean herb, level, xp
POTIONS: dict[str, dict[str, Any]] = {}  # potion -> recipe
RAW_TO_COOKED: dict[str, tuple[str, str, int]] = {}  # raw food -> cooked, burnt, level
COOK_XP: dict[str, float] = {}
MONSTER_ART: dict[str, str] = {}
FAMILY_ART: list[
    tuple[tuple[str, ...], str]
] = []  # art by a word in the name, for monsters without their own
BOSS_INTRO: dict[str, Callable[[str], list[str]]] = {}  # boss -> the frames that open the fight
BOSS_DEATH: dict[str, Callable[[str], list[str]]] = {}  # boss -> the frames of its death
MONSTER_TURNS: dict[
    str, Callable[..., object]
] = {}  # monster -> what it does with its turn, instead of an ordinary hit
MONSTER_EFFECTS: dict[str, Callable[..., Any]] = {}  # monster -> what its hits also do
BOSSES: set[str] = set()
QUEST_TALK: dict[str, Callable[..., Any]] = {}  # npc key -> what talking to them does
QUEST_SPAWNS: list[tuple[str, str, Callable[..., bool]]] = []  # (room, monster, when it is there)
ALL_QUESTS: dict[str, str] = {}  # quest key -> title
QUEST_HINTS: dict[str, dict[str, str]] = {}  # quest -> stage -> what to do next
QUEST_STARTS: dict[str, str] = {}  # quest -> who starts it
QUEST_POINTS: dict[str, int] = {}
NPC_NAMES: dict[str, str] = {}  # npc key -> name
REGIONS: dict[str, str] = {}  # room -> region of the map
TRAVEL_HUBS: dict[str, str] = {}  # name -> room, for 'travel'
BROTHERS: dict[str, str] = {}  # the six in the Barrows -> how they fight
BARROWS_GEAR: list[str] = []
EFFECT_NOTES: dict[str, str] = {}  # item -> what it does, for 'examine'
PETS: dict[str, str] = {}  # boss -> pet
# upgrade -> level, other skills, materials, xp, what it does
HOUSE_UPGRADES: dict[str, tuple[int, dict[str, int], dict[str, int], int, str]] = {}


def add_item(name: str, value: int = 1, **kw: Any) -> None:
    ITEMS[name] = {"value": value, **kw}


def add_quest(
    key: str,
    title: str,
    *,
    npc: str,
    starts: str,
    points: int,
    hints: dict[str, str],
    talk: Callable[..., Any],
) -> None:
    """Add a quest whose giver is called `npc`; put `key` in a room's "npc" list.

    `hints` says what to do next at each stage: `Player.quests[key]` holds the stage,
    and "complete" ends it."""
    ALL_QUESTS[key], NPC_NAMES[key], QUEST_STARTS[key] = title, npc, starts
    QUEST_POINTS[key], QUEST_HINTS[key], QUEST_TALK[key] = points, hints, talk


# --- commands ---------------------------------------------------------------
HANDLERS: dict[str, Command] = {}  # verb -> what it does
BATCHABLE: set[str] = set()  # verbs that take a count, or 'all'


def command[C: Command](*verbs: str, repeats: bool | tuple[str, ...] = False) -> Callable[[C], C]:
    """Register a function (player, argument) under each verb.

    `repeats` lets a count follow the command: True, or the verbs it holds for."""

    def register(fn: C) -> C:
        for verb in verbs:
            if verb in HANDLERS:
                raise ValueError(f"two commands are called '{verb}'")
            HANDLERS[verb] = fn
        BATCHABLE.update(verbs if repeats is True else repeats or ())
        return fn

    return register


def npcs_in(room: str) -> list[str]:
    now = ROOMS[room].get("npc") or []
    return now if isinstance(now, list) else [now]


def mob(
    hp: int,
    attack: int,
    defence: int,
    max_hit: int,
    drops: list[tuple[str, int, int, float]],
    weak: str | None = None,
    members: bool = False,
    boss: bool = False,
) -> Monster:
    return {
        "hp": hp,
        "attack": attack,
        "defence": defence,
        "max_hit": max_hit,
        "drops": drops,
        "weak": weak,
        "members": members,
        "boss": boss,
    }


def add_mob(
    name: str,
    s: dict[str, Any],
    drops: list[tuple[str, int, int, float]],
    members: bool = False,
    rank: str = "hard",
) -> None:
    m = mob(s["hp"], s["att"], s["def"], s["maxhit"], drops, members=members)
    m["rank"] = rank
    m["level"] = s.get("cb")
    m["abonus"] = s.get("abonus", 0)
    m["atktype"] = s.get("atktype", ["crush"])
    m["weakness"] = s.get("weak", "crush")
    m["dbonus"] = {
        "stab": s["dstab"],
        "slash": s["dslash"],
        "crush": s["dcrush"],
        "magic": s["dmagic"],
        "ranged": s["drange"],
    }
    MONSTERS[name] = m

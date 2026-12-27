# ===========================================================================
#  TABLES: what the game is made of. Content modules fill them as they load.
# ===========================================================================
Item = dict[str, Any]
Monster = dict[str, Any]
Room = dict[str, Any]
ITEMS: dict[str, Item] = {}    # every item, by name
MONSTERS: dict[str, Monster] = {}    # every monster, by name
ROOMS: dict[str, Room] = {}    # every place, by its key
SHOPS: dict[str, dict[str, int]] = {}    # shop -> item -> price
SPELLS: dict[str, Any] = {}    # combat and travel spells
PRAYERS: dict[str, tuple[int, float, dict[str, float], str | None]] = {}    # prayer -> level, drain, boosts, what it protects from
TREES: dict[str, Any] = {}
ROCKS: dict[str, Any] = {}
FISH: dict[str, Any] = {}    # spot -> [(raw fish, level, xp)]
SMELT: dict[str, Any] = {}    # bar -> ores, level, xp
SMITH_BARS: dict[str, int] = {}    # piece -> bars it takes
SMITH_METAL_LVL: dict[str, int] = {}    # metal -> Smithing level
RUNECRAFT: dict[str, tuple[int, float]] = {}    # rune -> level, xp
FIRE_LEVELS: dict[str, int] = {}    # logs -> Firemaking level
PICKPOCKET: dict[str, Any] = {}
SLAYER_TARGETS: list[str] = []    # Vannaka's assignments
HERBS: dict[str, tuple[str, int, float]] = {}    # grimy herb -> clean herb, level, xp
POTIONS: dict[str, Any] = {}    # potion -> recipe
RAW_TO_COOKED: dict[str, tuple[str, str, int]] = {}    # raw food -> cooked, burnt, level
COOK_XP: dict[str, float] = {}
MONSTER_ART: dict[str, str] = {}
_FAMILY_ART: list[tuple[tuple[str, ...], str]] = []    # art by a word in the name, for monsters without their own
BOSS_INTRO: dict[str, Callable[[], None]] = {}    # boss -> what plays when the fight starts
BOSS_DEATH: dict[str, Callable[[], None]] = {}    # boss -> what plays when it dies
BOSS_TURN: dict[str, Callable[..., Any]] = {}    # boss -> its whole turn, instead of an ordinary hit
MONSTER_EFFECTS: dict[str, Callable[..., Any]] = {}    # monster -> what its hits also do
_BOSSES: set[str] = set()
QUEST_TALK: dict[str, Callable[..., Any]] = {}    # npc key -> what talking to them does
QUEST_SPAWNS: list[tuple[str, str, Callable[..., bool]]] = []    # (room, monster, when it is there)
ALL_QUESTS: dict[str, str] = {}    # quest key -> title
QUEST_HINTS: dict[str, Any] = {}    # quest -> stage -> what to do next
QUEST_STARTS: dict[str, str] = {}    # quest -> who starts it
QUEST_POINTS: dict[str, int] = {}
NPC_NAMES: dict[str, str] = {}    # npc key -> name
REGIONS: dict[str, str] = {}    # room -> region of the map
TRAVEL_HUBS: dict[str, str] = {}    # name -> room, for 'travel'
BROTHERS: dict[str, str] = {}    # the six in the Barrows -> how they fight
BARROWS_GEAR: list[str] = []
EFFECT_NOTES: dict[str, str] = {}    # item -> what it does, for 'examine'
PETS: dict[str, str] = {}    # boss -> pet
HOUSE_UPGRADES: dict[str, Any] = {}    # upgrade -> level, other skills, materials, xp, what it does


def add_item(name, value=1, **kw):
    ITEMS[name] = {"value": value, **kw}


# --- commands ---------------------------------------------------------------
HANDLERS: dict[str, Callable[..., Any]] = {}      # verb -> what it does


BATCHABLE: set[str] = set()                       # verbs that take a count, or 'all'


def command(*verbs, repeats=False):
    """Register a function (player, argument) under each verb.

    `repeats` lets a count follow the command: True, or the verbs it holds for."""
    def register(fn):
        for verb in verbs:
            if verb in HANDLERS:
                raise ValueError(f"two commands are called '{verb}'")
            HANDLERS[verb] = fn
        BATCHABLE.update(verbs if repeats is True else repeats or ())
        return fn
    return register


def npcs_in(room):
    now = ROOMS[room].get("npc") or []
    return now if isinstance(now, list) else [now]

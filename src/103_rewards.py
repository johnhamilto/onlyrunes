
# ===========================================================================
#  SKILL CAPE PERKS AND THE CAPE RACK
# ===========================================================================
# A perk works while the cape is worn, or from anywhere once it hangs on the rack
# in your house.
CAPE_PERKS = {
    "attack": "special attacks cost 10% less energy",
    "strength": "+1 max melee hit",
    "defence": "works as a ring of life that does not break",
    "hitpoints": "each kill heals twice as much",
    "ranged": "works as Ava's accumulator",
    "prayer": "prayers drain 10% slower",
    "magic": "10% chance to keep the runes",
    "cooking": "you never burn food",
    "woodcutting": "10% chance of an extra log",
    "fishing": "10% chance of an extra fish",
    "firemaking": "bonfires last 50% longer",
    "crafting": "10% chance to keep the materials",
    "smithing": "smelting uses half the coal",
    "mining": "10% chance of an extra ore",
    "runecrafting": "10% more runes",
    "agility": "running costs 25% less energy",
    "herblore": "10% chance of an extra potion",
    "thieving": "10% better chance to succeed",
    "slayer": "10% more Slayer points",
    "farming": "10% more from every harvest",
    "fletching": "10% chance of double ammo",
    "construction": "10% chance to keep the planks",
    "hunter": "one more trap",
}
for _s, _perk in CAPE_PERKS.items():
    EFFECT_NOTES[f"{_s} cape"] = _perk + ", while worn or on your cape rack"
HOUSE_UPGRADES["cape rack"] = (78, {"any": 1}, {"mahogany plank": 25, "gold bar": 10, "coins": 250000},
                               3500, "skill capes on it work everywhere, all at once ('rack')")


def _racked(p):
    return (getattr(p, "home", None) or {}).get("capes") or []


def _cape(p, skill):
    """Is this skill cape's perk working?"""
    return p.equipment.get("cape") == f"{skill} cape" or skill in _racked(p)


def _some_more(n, share=0.10):
    """A share of n, with the fraction as a chance."""
    whole = int(n * share + 1e-9)
    return whole + (random.random() < n * share - whole)


def cmd_rack(p, arg):
    if not _has_upgrade(p, "cape rack"):
        say("You need a cape rack in your house. ('upgrades cape rack' shows the cost)", "byellow")
        return
    want = arg.strip().lower().replace(" cape", "")
    if not want:
        banner("Cape rack", color="gold", line_color="brown")
        for s in SKILLS:
            up = s in _racked(p)
            print("  " + paint(("✓ " if up else "  ") + f"{s:13}", "bgreen" if up else "grey")
                  + paint(CAPE_PERKS[s], "bcyan" if up else "grey"))
        say("  'rack all' hangs every skill cape you carry. 'unrack <skill>' takes one "
            "down.", "grey")
        return
    if p.location != "your_house":
        say("Your cape rack is at home.", "byellow")
        return
    held = [s for s in SKILLS if p.has(f"{s} cape") and s not in _racked(p)
            and (want == "all" or want in s)]
    if not held:
        say("You carry no skill cape to hang" + ("" if want == "all" else f" for '{want}'") + ".",
            "byellow")
        return
    for s in held:
        p.take(f"{s} cape")
    _home(p)["capes"] = [*_racked(p), *held]
    say("On the rack: " + ", ".join(f"{s} ({CAPE_PERKS[s]})" for s in held) + ".", "gold")
    return True


def cmd_unrack(p, arg):
    want = arg.strip().lower().replace(" cape", "")
    if p.location != "your_house" or want not in _racked(p):
        say("Take down which cape? On the rack at home: " + (", ".join(_racked(p)) or "none") + ".",
            "byellow")
        return
    _home(p)["capes"] = [s for s in _racked(p) if s != want]
    p.add(f"{want} cape")
    say(f"You take the {want} cape down.")
    return True


HANDLERS.update({"rack": cmd_rack, "unrack": cmd_unrack})


def _gathered(skill, item):
    if skill == "woodcutting":
        return item.endswith("logs")
    if skill == "fishing":
        return item.startswith("raw ")
    if skill == "mining":
        return item in {v[0] for v in ROCKS.values()} or item in GEM_CUT
    if skill == "runecrafting":
        return item in RUNECRAFT
    if skill == "herblore":
        return item in POTIONS
    if skill == "fletching":
        return item in FLETCH_AMMO
    return skill == "farming" and "seed" not in item and item not in ("acorn", "coins")


def _with_cape(skill, plain):
    """The command with its cape perk: a little more made, or materials kept."""
    def command(p, arg):
        if not _cape(p, skill):
            return plain(p, arg)
        before = dict(p.inventory)
        r = plain(p, arg)
        used, made = _changes(p, before)
        if skill in ("crafting", "construction"):
            keep = {i: q for i, q in used.items() if ITEMS[i]["value"] <= 5000 and i != "coins"
                    and (skill == "crafting" or i.endswith("plank"))}
            if r and keep and random.random() < 0.10:
                for i, q in keep.items():
                    p.add(i, q)
                say(f"Your {skill} cape saves the materials.", "bgreen")
            return r
        for i, q in made.items():
            if _gathered(skill, i):
                more = q * (random.random() < 0.10) if skill == "fletching" else _some_more(q)
                if more:
                    p.add(i, more)
                    say(f"Your {skill} cape gives {more} more {i}.", "bgreen")
        return r
    return command


def _dress_commands():
    for skill, verb in (("woodcutting", "chop"), ("fishing", "fish"), ("mining", "mine"),
                        ("runecrafting", "craftrune"), ("herblore", "brew"),
                        ("fletching", "fletch"), ("crafting", "craft"), ("crafting", "cut"),
                        ("farming", "farm"), ("farming", "harvest"), ("construction", "build")):
        plain = HANDLERS[verb]
        new = _with_cape(skill, plain)
        for v in [v for v, f in HANDLERS.items() if f is plain]:
            HANDLERS[v] = new


_dress_commands()

# ===========================================================================
#  MARKS OF GRACE AND GRACEFUL CLOTHES
# ===========================================================================
# Old School's prices and its 30% faster energy. Here the full set also makes each
# room cost 30% less, since clothes have no weight in this game.
GRACE = {"hood": (35, "head"), "top": (55, "body"), "legs": (60, "legs"),
         "gloves": (30, "gloves"), "boots": (40, "boots"), "cape": (40, "cape")}
MARK_CHANCE = 0.20
add_item("mark of grace", 1, members=True, no_ge=True)
EFFECT_NOTES["mark of grace"] = "from finished rooftop laps. Grace in Burthorpe takes them"
for _s, (_n, _slot) in GRACE.items():
    add_item(f"graceful {_s}", 1, members=True, no_ge=True, equip={"slot": _slot})
    EFFECT_NOTES[f"graceful {_s}"] = "the full set makes running 30% cheaper and energy return 30% faster"


def _graceful(p):
    """The share of the graceful bonus worn: 0 to 0.30, a third of it for the set."""
    n = sum(p.equipment.get(slot) == f"graceful {s}" for s, (_n, slot) in GRACE.items())
    return n / len(GRACE) * 0.20 + (0.10 if n == len(GRACE) else 0)


def cmd_grace(p, arg):
    if p.location != "burthorpe":
        say("Grace trades graceful clothes for marks of grace in Burthorpe. Finished "
            "rooftop laps give marks.", "grey")
        return
    want = arg.strip().lower().replace("graceful ", "")
    if want not in GRACE:
        say(f"Grace: \"Marks for clothes, dear.\" You have {p.count('mark of grace')}. "
            + ", ".join(f"{s} {n}" for s, (n, _x) in GRACE.items())
            + ". ('grace hood' buys one)", "bcyan")
        return
    cost = GRACE[want][0]
    if not p.take("mark of grace", cost):
        say(f"Grace: \"That is {cost} marks. You have {p.count('mark of grace')}.\"", "byellow")
        return
    p.add(f"graceful {want}")
    say(f"Grace hands you the graceful {want}. ('equip graceful' puts all of it on)", "bgreen")
    return True


HANDLERS["grace"] = cmd_grace
QUEST_TALK["grace"] = lambda p: cmd_grace(p, "")
NPC_NAMES["grace"] = "Grace"
ROOMS["burthorpe"]["npc"] = _npcs("burthorpe") + ["grace"]
ROOMS["burthorpe"]["desc"] += " GRACE sits on a roof, buying marks."

_lap_plain = cmd_agility


def cmd_agility(p, arg):                            # noqa: F811 (wraps prior)
    r = _lap_plain(p, arg)
    if r and p.location in ROOFTOPS and getattr(p, "lap", ("", 1))[1] == 0 \
            and p.location == p.lap[0] and random.random() < MARK_CHANCE:
        p.add("mark of grace")
        say("A mark of grace glints on the last ledge.", "byellow")
    return r


for _v in [v for v, f in HANDLERS.items() if f is _lap_plain]:
    HANDLERS[_v] = cmd_agility

_equip_one = cmd_equip


def cmd_equip(p, arg):                              # noqa: F811 (wraps prior)
    if arg.strip().lower() != "graceful":
        return _equip_one(p, arg)
    own = [f"graceful {s}" for s in GRACE if p.has(f"graceful {s}")]
    if not own:
        say("You carry no graceful clothes. (Grace in Burthorpe has them)", "byellow")
        return
    for i in own:
        p.equip_item(i, silent=True)
    say("You put on: " + ", ".join(own) + ".", "bgreen")


for _v in [v for v, f in HANDLERS.items() if f is _equip_one]:
    HANDLERS[_v] = cmd_equip

# ===========================================================================
#  BOSS PETS
# ===========================================================================
PET_CHANCE = 1 / 500
PETS = {
    "king black dragon": "prince black dragon", "obor": "little obor",
    "giant mole": "baby mole", "general graardor": "general graardor jr",
    "kree'arra": "kree'arra jr", "k'ril tsutsaroth": "k'ril tsutsaroth jr",
    "commander zilyana": "zilyana jr", "kalphite queen": "kalphite princess",
    "dagannoth rex": "dagannoth rex jr", "dagannoth prime": "dagannoth prime jr",
    "dagannoth supreme": "dagannoth supreme jr", "the nightmare": "little nightmare",
    "callisto": "callisto cub", "venenatis": "venenatis spiderling",
    "vet'ion": "vet'ion jr", "scorpia": "scorpia's offspring",
    "chaos elemental": "chaos elemental jr", "corporeal beast": "pet dark core",
    "kraken": "pet kraken", "cerberus": "hellpuppy",
    "thermonuclear smoke devil": "pet smoke devil", "abyssal sire": "abyssal orphan",
    "grotesque guardians": "noon", "zulrah": "pet snakeling", "vorkath": "vorki",
    "crystalline hunllef": "youngllef", "zalcano": "smolcano", "verzik vitur": "lil' zik",
    "tztok-jad": "tzrek-jad", "tzkal-zuk": "jal-nib-rek", "nex": "nexling",
}
for _boss, _pet in PETS.items():
    if _pet not in ITEMS:
        add_item(_pet, 1, members=True, no_ge=True)
    ITEMS[_pet]["no_ge"] = True
    EFFECT_NOTES[_pet] = f"a pet from {_boss}. 'pet {_pet}' lets it follow you"
MONSTERS["nex"]["drops"] = [d for d in MONSTERS["nex"]["drops"] if d[0] != "nexling"]
_quest_kill_petless = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _quest_kill_petless(p, target)
    pet = PETS.get(target)
    if pet and pet not in p.owned and random.random() < PET_CHANCE:
        p.add(pet)
        _log_loot(p, pet, 1, target)
        say(f"Something small is following you: {pet.upper()}! ('pet {pet}')", "gold", "bold")


def cmd_pet(p, arg):
    want = arg.strip().lower()
    own = [i for i in PETS.values() if p.has(i) or p.bank.get(i)]
    if want in ("off", "none"):
        p.pet = None
        say("You walk alone.", "grey")
        return
    pet = next((i for i in own if want and want in i), None)
    if not pet:
        say((f"'{want}' is not a pet of yours. " if want else "")
            + "Your pets: " + (", ".join(own) or "none. Each boss has one, about 1 in "
                               f"{round(1 / PET_CHANCE)} kills") + ".", "bcyan")
        return
    p.pet = pet
    say(f"{pet[0].upper() + pet[1:]} follows you.", "bgreen")


HANDLERS["pet"] = HANDLERS["pets"] = cmd_pet
_look_petless = cmd_look


def cmd_look(p, arg):                               # noqa: F811 (wraps prior)
    r = _look_petless(p, arg)
    pet = getattr(p, "pet", None)
    if pet:
        say(f"  {pet[0].upper() + pet[1:]} is with you.", "grey")
    return r


for _v in [v for v, f in HANDLERS.items() if f is _look_petless]:
    HANDLERS[_v] = cmd_look
_log_pages_petless = _log_pages


def _log_pages():                                   # noqa: F811 (wraps prior)
    if not _LOG_PAGES:
        _log_pages_petless()
        # last, so that a boss's own page is found first
        _LOG_PAGES["boss pets"] = {"section": "bosses", "from": list(PETS), "items": {
            pet: [(boss, PET_CHANCE)] for boss, pet in PETS.items()}}
    return _LOG_PAGES

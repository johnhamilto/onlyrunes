# ===========================================================================
#  FARMING, SECOND PASS: 'farm <seed>', trees, gardeners and Wyson
# ===========================================================================

# Seeds nobody sells. A tree's last number is the XP for the whole tree, where
# a crop's is per item picked. Levels and XP are Old School's.
_NEW_SEEDS = {
    "irit seed": (("herb", 44, 65, "grimy irit", 3, 5, 48.5), 60),
    "kwuarm seed": (("herb", 56, 65, "grimy kwuarm", 3, 5, 78), 200),
    "cadantine seed": (("herb", 67, 70, "grimy cadantine", 3, 5, 120), 300),
    "harralander seed": (("herb", 26, 60, "grimy harralander", 3, 5, 24), 20),
    "toadflax seed": (("herb", 38, 65, "grimy toadflax", 3, 5, 38.5), 60),
    "avantoe seed": (("herb", 50, 65, "grimy avantoe", 3, 5, 61.5), 90),
    "snapdragon seed": (("herb", 62, 70, "grimy snapdragon", 3, 5, 98.5), 500),
    "lantadyme seed": (("herb", 73, 70, "grimy lantadyme", 3, 5, 151.5), 300),
    "dwarf weed seed": (("herb", 79, 75, "grimy dwarf weed", 3, 5, 192), 300),
    "torstol seed": (("herb", 85, 75, "grimy torstol", 3, 5, 224.5), 800),
    "acorn": (("tree", 15, 240, "oak logs", 10, 20, 467.3), 50),
    "willow seed": (("tree", 30, 360, "willow logs", 10, 20, 1456.5), 200),
    "maple seed": (("tree", 45, 480, "maple logs", 10, 20, 3403.4), 1000),
    "yew seed": (("tree", 60, 600, "yew logs", 10, 20, 7069.9), 8000),
    "magic seed": (("tree", 75, 720, "magic logs", 10, 20, 13768.3), 25000),
}
for _s, (_row, _v) in _NEW_SEEDS.items():
    SEEDS[_s] = _row
    add_item(_s, _v, members=True, no_ge=True)
_SEED_ALIAS = {"oak": "acorn", "oak seed": "acorn", "oak tree": "acorn"}
WATER_XP = 0.5              # of the crop's XP per item, for each watering

for _rm in ("lumbridge_farm", "varrock_square", "falador_park", "taverley",
            "tree_gnome_stronghold"):
    ROOMS[_rm].setdefault("patches", [])
    ROOMS[_rm]["patches"] = ROOMS[_rm]["patches"] + ["tree"]
    ROOMS[_rm]["desc"] += " There is room to grow a tree here."

_NEST_LOOT += [("acorn", 10), ("willow seed", 6), ("maple seed", 3),
               ("harralander seed", 5), ("toadflax seed", 3), ("avantoe seed", 2),
               ("snapdragon seed", 1), ("lantadyme seed", 1),
               ("dwarf weed seed", 1), ("torstol seed", 0.5),
               ("irit seed", 3), ("kwuarm seed", 2), ("cadantine seed", 1),
               ("yew seed", 1), ("magic seed", 0.5)]
for _mob, _seed, _ch in (("chaos druid", "irit seed", 0.05),
                         ("aberrant spectre", "irit seed", 0.08),
                         ("aberrant spectre", "kwuarm seed", 0.06),
                         ("aberrant spectre", "cadantine seed", 0.04)):
    MONSTERS[_mob]["drops"].append((_seed, 1, 1, _ch))


def _crop_name(seed):
    return "oak" if seed == "acorn" else seed.replace(" seed", "")


def _plant_xp(seed):
    xp = SEEDS[seed][6]
    return xp / 100 if SEEDS[seed][0] == "tree" else max(4, xp // 2)


def _crop_xp(seed, qty):
    return SEEDS[seed][6] * (1 if SEEDS[seed][0] == "tree" else qty)


def _best_seed(p, ptype, store):
    """The highest-level seed of this kind in a store that the player can plant."""
    own = [s for s in SEEDS if store.get(s, 0) > 0 and SEEDS[s][0] == ptype
           and p.lvl("farming") >= SEEDS[s][1]]
    return max(own, key=lambda s: SEEDS[s][1], default=None)


def _patch_seed(p, ptype):
    """What 'farm <patch>' would sow: the crop in it again, or the best held."""
    crop = getattr(p, "farm", {}).get(f"{p.location}:{ptype}")
    if crop and p.has(crop["seed"]):
        return crop["seed"]
    return _best_seed(p, ptype, p.inventory)


def _find_seed(p, want, patches):
    want = _SEED_ALIAS.get(want, want)
    if want in SEEDS:
        return want
    hits = [s for s in SEEDS if want in s]
    return min(hits, key=lambda s: (SEEDS[s][0] not in patches, not p.has(s),
                                    not s.startswith(want)), default=None)


_farm_list = cmd_farm


def cmd_farm(p, arg):                               # noqa: F811 (wraps prior)
    """One command for a patch: sow it, water it while it grows, and once it is
    ready pick it and sow again."""
    want = " ".join(arg.lower().split())
    if not want:
        _farm_list(p, "")
        if getattr(p, "members", False):
            _gardener_report(p)
        return
    if not _farm_gate(p):
        return
    patches = _room_view(p).get("patches", [])
    if not patches:
        say("There's no farming patch here. ('farm' lists them.)", "grey")
        return
    if want in ("allotment", "herb", "tree"):
        ptype, seed = want, _patch_seed(p, want)
    else:
        seed = _find_seed(p, want, patches)
        if not seed:
            say(f"No such seed: {want}.")
            return
        ptype = SEEDS[seed][0]
    if ptype not in patches:
        say(f"There's no {ptype} patch here. This place has: "
            + ", ".join(patches) + ".", "byellow")
        return
    if seed and p.lvl("farming") < SEEDS[seed][1]:
        say(f"You need farming level {SEEDS[seed][1]} to plant {seed}.", "byellow")
        return
    pid = f"{p.location}:{ptype}"
    crop = p.farm.get(pid)
    if crop and not _patch_state(p, crop)[0]:
        crop["at"] -= 1                 # this action counts twice for it
        left = max(0, _patch_state(p, crop)[1] - 1)
        _STEP_NOTE[0] = f"watered {_crop_name(crop['seed'])}, {left} to go"
        say(f"You water the {_crop_name(crop['seed'])}. (~{left} actions to go)",
            "green")
        if ptype != "tree":
            p.gain_xp("farming", SEEDS[crop["seed"]][6] * WATER_XP)
        return False
    if crop:
        _pick_crop(p, ptype, crop)
    if not seed or not p.has(seed):
        if crop:
            say("You have no more seeds for it.", "grey")
            return True
        say(f"You have no {seed or ptype + ' seeds you can plant'}. Seeds come from "
            "the shop in Falador Park, the Draynor stall, bird's nests, monsters "
            "and Wyson.", "byellow")
        return
    p.take(seed)
    p.farm[pid] = {"seed": seed, "at": getattr(p, "actions", 0)}
    say(f"You plant the {seed}. (~{SEEDS[seed][2]} actions; 'farm {ptype}' again "
        "waters it)", "green")
    p.gain_xp("farming", _plant_xp(seed))
    return True


def _pick_crop(p, ptype, crop):
    _t, _l, _g, product, lo, hi, _x = SEEDS[crop["seed"]]
    qty = random.randint(lo, hi)
    p.add(product, qty)
    del p.farm[f"{p.location}:{ptype}"]
    p.crops = getattr(p, "crops", 0) + (1 if ptype == "tree" else qty)
    say(f"The {_crop_name(crop['seed'])} tree is fully grown. You take {qty} "
        f"{product}." if ptype == "tree" else
        f"You harvest {qty}x {product} from the {ptype} patch!", "bgreen")
    p.gain_xp("farming", _crop_xp(crop["seed"], qty))


HANDLERS["farm"] = HANDLERS["patches"] = cmd_farm
BATCHABLE.add("farm")

# ===========================================================================
#  BANK WORKERS
# ===========================================================================
# People you hire once, who then work from your bank. Each entry in BANK_WORK
# is called once per player action. Gardeners are the first kind.

# place: (name, farming level, fee). They keep beds of their own next to yours,
# one for each crop patch in the place, and leave trees to you.
GARDENERS = {
    "lumbridge_farm": ("Fayeth", 5, 500),
    "falador_park": ("Elstan", 20, 5000),
    "catherby": ("Dantaera", 35, 25000),
    "ardougne": ("Kragen", 50, 75000),
    "canifis": ("Lyra", 65, 200000),
    "your_house": ("Alain", 80, 500000),
}


def _gardener_beds(room):
    kinds = ["allotment", "herb"] if room == "your_house" else ROOMS[room]["patches"]
    return [t for t in kinds if t != "tree"]


def _garden_work(p):
    now = getattr(p, "actions", 0)
    for beds in (getattr(p, "gardeners", None) or {}).values():
        for ptype, crop in beds.items():
            if crop and now - crop["at"] >= SEEDS[crop["seed"]][2]:
                _t, _l, _g, product, lo, hi, _x = SEEDS[crop["seed"]]
                qty = random.randint(lo, hi)
                p.bank[product] = p.bank.get(product, 0) + qty
                p.garden_haul = getattr(p, "garden_haul", None) or {}
                p.garden_haul[product] = p.garden_haul.get(product, 0) + qty
                crop = beds[ptype] = None
            if not crop:
                seed = _best_seed(p, ptype, p.bank)
                if seed:
                    p.bank[seed] -= 1
                    if not p.bank[seed]:
                        del p.bank[seed]
                    beds[ptype] = {"seed": seed, "at": now}


BANK_WORK = [_garden_work]


def _bank_work(p):
    for job in BANK_WORK:
        job(p)


def _gardener_haul(p):
    """Say what came in since the last look."""
    haul = getattr(p, "garden_haul", None)
    if haul:
        say("  Your gardeners put in your bank: "
            + ", ".join(f"{q:,} {i}" for i, q in haul.items()) + ".", "bgreen")
        p.garden_haul = {}


def _gardener_report(p):
    mine = getattr(p, "gardeners", None) or {}
    if not mine:
        say("  Gardeners plant the seeds in your bank and bring the harvest there. "
            "'gardeners' lists who you can hire.", "grey")
        return
    for room, beds in mine.items():
        work = []
        for t, crop in beds.items():
            left = crop and max(0, SEEDS[crop["seed"]][2]
                                - getattr(p, "actions", 0) + crop["at"])
            work.append(f"{_crop_name(crop['seed'])} (~{left})" if crop
                        else f"no {t} seeds")
        print("  " + paint(f"{GARDENERS[room][0]:9}", "bcyan") + paint(
            f"{ROOMS[room]['name']}: " + ", ".join(work), "grey"))
    seeds = sum(q for i, q in p.bank.items() if i in SEEDS and SEEDS[i][0] != "tree")
    say(f"  {seeds:,} seeds left in the bank for them ('deposit seeds' adds yours). "
        "They only plant what you could.", "grey")
    _gardener_haul(p)


def cmd_gardeners(p, _a):
    if not _farm_gate(p):
        return
    banner("Gardeners", color="green", line_color="green")
    mine = getattr(p, "gardeners", None) or {}
    for room, (name, lvl, fee) in GARDENERS.items():
        if room not in mine:
            print("  " + paint(f"{name:9}", "bwhite" if p.lvl("farming") >= lvl
                               else "grey") + paint(
                f"{ROOMS[room]['name']}: farming {lvl}, {fee:,} coins"
                + (" (needs the garden)" if room == "your_house" else ""), "grey"))
    say("  Go there and 'hire gardener'. You pay once.", "grey")
    if mine:
        _gardener_report(p)


def cmd_hire(p, arg):
    if not _farm_gate(p):
        return
    who = GARDENERS.get(p.location)
    if not who or not _room_view(p).get("patches"):
        say("There's no gardener here to hire. 'gardeners' lists them.", "grey")
        return
    name, lvl, fee = who
    p.gardeners = getattr(p, "gardeners", None) or {}
    if p.location in p.gardeners:
        say(f"{name} already works for you.", "grey")
        return
    if not arg.strip():
        say(f"{name}: \"{fee:,} coins, once, and farming {lvl} so you know good "
            "work when you see it. Bank your seeds and I'll plant them in my own "
            f"beds and bank the harvest.\" ('hire gardener')", "bgreen")
        return
    if p.lvl("farming") < lvl:
        say(f"{name} works for farmers of level {lvl} and up.", "byellow")
        return
    if not p.has("coins", fee):
        say(f"{name} asks {fee:,} coins. You have {p.coins:,}.", "byellow")
        return
    p.take("coins", fee)
    p.gardeners[p.location] = {t: None for t in _gardener_beds(p.location)}
    say(f"{name} shakes your hand. Seeds in your bank will now be planted here, "
        "and the harvest goes to your bank.", "bgreen", "bold")
    return True


HANDLERS["hire"] = cmd_hire
HANDLERS["gardeners"] = HANDLERS["gardener"] = cmd_gardeners

# ===========================================================================
#  WYSON: mole parts for seed nests
# ===========================================================================
MOLE_PARTS = ("mole claw", "mole skin")
# seed: (weight, how many)
WYSON_NEST = {
    "sweetcorn seed": (100, 3), "watermelon seed": (120, 3), "acorn": (80, 1),
    "tarromin seed": (60, 2), "ranarr seed": (60, 1), "willow seed": (50, 1),
    "harralander seed": (55, 1), "toadflax seed": (50, 1), "avantoe seed": (40, 1),
    "snapdragon seed": (30, 1), "lantadyme seed": (24, 1),
    "dwarf weed seed": (20, 1), "torstol seed": (15, 1),
    "irit seed": (45, 1), "kwuarm seed": (35, 1), "maple seed": (30, 1),
    "cadantine seed": (25, 1), "yew seed": (14, 1), "magic seed": (6, 1),
}


def talk_wyson(p):
    n = sum(p.count(i) for i in MOLE_PARTS)
    say("Wyson: \"That mole ruined my lawn. Bring me its claws and skins and "
        "I'll give you a nest of seeds for each.\"", "bgreen")
    say(f"  You carry {n:,}. 'wyson all' trades them.", "grey")


def cmd_wyson(p, arg):
    if p.location != "falador_park":
        say("Wyson works in Falador Park.", "grey")
        return
    want, n = _split_count(arg)
    have = sum(p.count(i) for i in MOLE_PARTS)
    if want and not any(want in i for i in MOLE_PARTS):
        say("Wyson only wants mole claws and mole skins.", "grey")
        return
    parts = [i for i in MOLE_PARTS if not want or want in i]
    n = have if n is None else n
    got, used = {}, 0
    for i in parts:
        q = min(p.count(i), n - used)
        if q > 0:
            p.take(i, q)
            used += q
    if not used:
        say("You have no mole parts. The Giant Mole is under the hill ('dig').",
            "byellow")
        return
    for s in random.choices(list(WYSON_NEST), [w for w, _q in WYSON_NEST.values()],
                            k=used):
        got[s] = got.get(s, 0) + WYSON_NEST[s][1]
    for s, q in got.items():
        p.add(s, q)
    p.add("bird's nest", used)
    say(f"Wyson takes {used:,} mole part{'s' if used != 1 else ''}. In the nests: "
        + ", ".join(f"{q:,} {s}" for s, q in sorted(
            got.items(), key=lambda x: -SEEDS[x[0]][1]))
        + f". You keep the empty nest{'s' if used != 1 else ''}.", "bgreen")
    return True


HANDLERS["wyson"] = cmd_wyson
QUEST_TALK["wyson"] = talk_wyson
NPC_NAMES["wyson"] = "Wyson the gardener"
ROOMS["falador_park"]["npc"] = "wyson"
ROOMS["falador_park"]["desc"] += " Wyson, the head gardener, glares at the molehill."


def _farm_actions(p):
    """Page buttons for the patches, the gardener and Wyson."""
    out = []
    for ptype in _room_view(p).get("patches", []):
        crop = getattr(p, "farm", {}).get(f"{p.location}:{ptype}")
        seed = _patch_seed(p, ptype)
        what = f"farm {_crop_name(seed)}" if seed else f"farm {ptype}"
        if crop:
            ready, left = _patch_state(p, crop)
            name = f"{_crop_name(crop['seed'])} " + ("ready" if ready else f"~{left}")
            acts = [("Pick" if ready else "Water", what), ("All", what + " all")]
        elif seed:
            name, acts = f"{ptype} patch", [(f"Plant {_crop_name(seed)}", what),
                                            ("All", what + " all")]
        else:
            name, acts = f"{ptype} patch", [("No seeds", "farm")]
        out.append((name, acts))
    if p.location in GARDENERS and getattr(p, "members", False):
        name, lvl, fee = GARDENERS[p.location]
        hired = p.location in (getattr(p, "gardeners", None) or {})
        can = p.lvl("farming") >= lvl and p.has("coins", fee)
        out.append((name, [("Report", "gardeners") if hired else
                           (f"Hire ({fee:,})", "hire gardener") if can else
                           ("Hire?", "hire")]))
    if p.location == "falador_park" and any(p.has(i) for i in MOLE_PARTS):
        out.append((f"mole parts {sum(p.count(i) for i in MOLE_PARTS)}",
                    [("Trade", "wyson all")]))
    if _room_view(p).get("bank") and getattr(p, "gardeners", None) \
            and any(p.has(s) for s in SEEDS):
        out.append(("seeds", [("Bank them", "deposit seeds")]))
    return [{"name": n, "kind": "gather",
             "actions": [{"label": l, "cmd": c} for l, c in acts]} for n, acts in out]

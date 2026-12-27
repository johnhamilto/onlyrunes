# ===========================================================================
#  HIGHER HERBS AND POTIONS
# ===========================================================================
# Levels, ingredients and XP are Old School's, except the overload. Nothing
# here can be bought before you have had one: seeds are in 81_farming.py, and every
# second ingredient is picked, dropped or found in a nest.
for _h, (_leaf, _lvl, _xp, _v) in {
        "grimy toadflax": ("toadflax", 30, 8, 60),
        "grimy avantoe": ("avantoe", 48, 10, 90),
        "grimy snapdragon": ("snapdragon", 59, 12, 250),
        "grimy lantadyme": ("lantadyme", 67, 13, 200),
        "grimy dwarf weed": ("dwarf weed", 70, 14, 220),
        "grimy torstol": ("torstol", 75, 15, 400)}.items():
    HERBS[_h] = (_leaf, _lvl, _xp)
    add_item(_h, _v, members=True, no_ge=True)
    add_item(_leaf, _v, members=True, no_ge=True)
for _i, _v in (("red spiders' eggs", 40), ("mort myre fungus", 60),
               ("dragon scale dust", 150), ("wine of zamorak", 200),
               ("potato cactus", 120)):
    add_item(_i, _v, members=True, no_ge=True)
for _rm, _i in (("varrock_sewers", "red spiders' eggs"),
                ("mort_myre", "mort myre fungus"),
                ("chaos_temple", "wine of zamorak"),
                ("kalphite_hive", "potato cactus")):
    ROOMS[_rm]["pick"] = ROOMS[_rm].get("pick", []) + [_i]
    ROOMS[_rm]["desc"] += f" You could pick some {_i} here."
for _mob, _i, _ch in (("deadly red spider", "red spiders' eggs", 0.5),
                      ("aberrant spectre", "grimy avantoe", 0.12),
                      ("gargoyle", "grimy lantadyme", 0.08),
                      ("abyssal demon", "grimy snapdragon", 0.08)):
    MONSTERS[_mob]["drops"].append((_i, 1, 2, _ch))

BREW_HEAL = 32
POTION_KILLS = 5            # how long antifire and poison immunity last
_SUPERS = ("attack", "strength", "defence")
# "needs" replaces the usual herb + second + vial of water.
_HIGH_POTIONS = {
    "restore potion": (22, 62.5, 100, ("restore", "stats", 0),
                       ("harralander", "red spiders' eggs"),
                       "restores drained combat stats"),
    "superantipoison": (48, 106.3, 200, ("cure", "poison", 1),
                        ("irit leaf", "unicorn horn dust"),
                        f"cures poison and keeps it away for {POTION_KILLS} kills"),
    "super energy": (52, 117.5, 200, ("restore", "energy", 1),
                     ("avantoe", "mort myre fungus"), "restores 80% run energy"),
    "super restore": (63, 142.5, 600, ("restore", "all", 0),
                      ("snapdragon", "red spiders' eggs"),
                      "restores every drained stat, and prayer by half your level + 10"),
    "antifire": (69, 157.5, 500, ("fire", "fire", 0),
                 ("lantadyme", "dragon scale dust"),
                 "cuts dragonfire to a third, or to nothing with a dragonfire "
                 f"shield, for {POTION_KILLS} kills"),
    "ranging potion": (72, 162.5, 500, ("boost", "ranged", 1),
                       ("dwarf weed", "wine of zamorak"), "boosts ranged"),
    "magic potion": (76, 172.5, 500, ("boost", "magic", 1),
                     ("lantadyme", "potato cactus"), "boosts magic"),
    "saradomin brew": (81, 180, 1200, ("brew", "hitpoints", 0),
                       ("toadflax", "bird's nest"),
                       f"heals {BREW_HEAL}, even above your maximum, and boosts "
                       "defence; counts as food"),
    "super combat": (90, 150, 1500, ("boost", _SUPERS, 1),
                     {"torstol": 1, "super attack": 1, "super strength": 1,
                      "super defence": 1}, "a super attack, strength and defence in one"),
    "super antifire": (92, 130, 2500, ("fire", "superfire", 0),
                       {"antifire": 1, "superior dragon bones": 1},
                       f"no dragonfire damage at all for {POTION_KILLS} kills"),
    "overload": (96, 300, 1500, ("boost", _SUPERS + ("ranged", "magic"), 1),
                 {"torstol": 1, "super combat": 1, "ranging potion": 1,
                  "magic potion": 1}, "every combat boost in one drink"),
}
for _n, (_lvl, _xp, _v, _eff, _mats, _note) in _HIGH_POTIONS.items():
    POTIONS[_n] = {"lvl": _lvl, "xp": _xp, "value": _v, "effect": _eff}
    if isinstance(_mats, dict):
        POTIONS[_n]["needs"] = _mats
    else:
        POTIONS[_n]["herb"], POTIONS[_n]["second"] = _mats
    add_item(_n, _v, members=True, no_ge=True, potion=True,
             **({"heal": BREW_HEAL} if _n == "saradomin brew" else {}))
    EFFECT_NOTES[_n] = _note
POTIONS["overload"]["makes"] = 4


def _brew_needs(name):
    r = POTIONS[name]
    return r.get("needs") or {r["herb"]: 1, r["second"]: 1, "vial of water": 1}


def _heal_top(p, food):
    """How far this food can heal: a brew or an anglerfish goes past the
    maximum."""
    return p.max_hp + (p.max_hp * 15 // 100 + 2 if food == "saradomin brew"
                       else 22 if food == "anglerfish" else 0)


def _swallow(p, food):
    """Eat one, by hand or by reflex."""
    p.take(food)
    p.hp = max(p.hp, min(_heal_top(p, food), p.hp + ITEMS[food]["heal"]))
    if food == "saradomin brew":
        p.stat_boost["defence"] = max(p.stat_boost.get("defence", 0),
                                      p.base_lvl("defence") // 5 + 2)


def _potion_on(p, kind):
    return (getattr(p, "potion_kills", None) or {}).get(kind, 0) > 0


def _potions_wear_off(p):
    """Called once per kill."""
    left = getattr(p, "potion_kills", None)
    if left:
        p.potion_kills = {k: n - 1 for k, n in left.items() if n > 1}


def _drink_effect(p, name, kind, target, tier):
    """The effects that came with the higher potions. Returns False, with the
    bottle still full, when it would do nothing."""
    if kind == "restore":
        drained = {s: n for s, n in p.stat_drain.items() if n > 0}
        if not drained and (target == "stats" or p.prayer_points >= p.prayer_max()):
            say(f"Nothing to restore. You keep the {name}.", "grey")
            return False
        p.stat_drain = {} if target == "all" else {
            s: n - (10 + p.base_lvl(s) * 3 // 10) for s, n in drained.items()
            if n > 10 + p.base_lvl(s) * 3 // 10}
        text = "Your stats are restored" if not p.stat_drain else "Your stats recover"
        if target == "all":
            p.prayer_points = min(p.prayer_max(), p.prayer_points
                                  + int(p.prayer_max() * 0.5) + 10)
            text += f". Prayer points: {int(p.prayer_points)}/{int(p.prayer_max())}"
        say(f"You drink the {name}. {text}.", "lime", "bold")
    elif kind == "fire" or kind == "cure":
        p.poison = 0 if kind == "cure" else getattr(p, "poison", 0)
        p.potion_kills = dict(getattr(p, "potion_kills", None) or {},
                              **{target: POTION_KILLS})
        say(f"You drink the {name}. {'Dragonfire' if kind == 'fire' else 'Poison'} "
            f"protection for {POTION_KILLS} kills.", "orange" if kind == "fire" else "bgreen")
    elif kind == "brew":
        if p.hp >= _heal_top(p, name):
            say(f"You can't hold any more health. You keep the {name}.", "grey")
            return False
        p.add(name)             # cmd_drink took it; _swallow takes it again
        _swallow(p, name)
        say(f"You drink the {name}. (HP: {p.hp}/{p.max_hp})", "lime", "bold")
    return True


def _handy_potion(p, m):
    """The potion worth a button in this fight, or the first one carried."""
    pots = [i for i in p.inventory if ITEMS.get(i, {}).get("potion")
            and "heal" not in ITEMS[i]]
    first = lambda *names: next((n for n in names if n in pots), None)
    drain = max((getattr(p, "stat_drain", None) or {}).values(), default=0)
    main = {"ranged": "ranging potion", "magic": "magic potion"}.get(p.style, "super combat")
    boosted = any(v > 0 for v in p.stat_boost.values())
    return (getattr(p, "poison", 0) > 0 and first("superantipoison", "antipoison")
            or drain >= 5 and first("super restore", "restore potion")
            or p.prayer_points < p.prayer_max() * 0.4
            and first("prayer potion", "super restore")
            or m["name"] in _FIRE_BREATHERS and not _potion_on(p, "fire")
            and not _potion_on(p, "superfire") and first("super antifire", "antifire")
            or not boosted and first("overload", main, "super strength", "super attack",
                                     "super defence", "strength potion", "attack potion",
                                     "defence potion")
            or next(iter(pots), None))

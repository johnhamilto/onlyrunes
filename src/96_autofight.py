# ===========================================================================
#  SLAYER UNLOCKS: auto-fight upgrades and the slayer ring
# ===========================================================================
# Bought once with slayer points ('slayerbuy') and kept in the save as
# p.unlocks. 'auto' lists them and switches the helpers on and off.

SLAYER_UNLOCKS = {
    "auto boss": (60, "auto-fight any boss you have beaten "
                      f"{BOSS_AUTO_KILLS} times"),
    "auto prayer": (60, "auto-fights use the right protection prayer"),
    "slayer ring": (75, "'task go' teleports to your task, 'task new' gets "
                        "one from anywhere"),
    "auto gear": (40, "swaps in carried gear that suits the monster"),
    "auto potions": (30, "auto-fights drink the boosts, prayer potions, "
                         "restores, antifire and antipoison you carry"),
}
SLAYER_REWARDS.update(SLAYER_UNLOCKS)
AUTO_BOSS_DRAIN = 2         # prayers drain this much faster in auto boss fights
_AUTO_TOGGLES = {"prayer": "auto prayer", "potions": "auto potions",
                 "gear": "auto gear"}

# The dragon-hunter weapons promise a bonus against anything draconic; these
# older dragons were missing the flag that grants it.
for _d in ("green dragon", "red dragon", "bronze dragon", "iron dragon",
           "steel dragon", "king black dragon", "elvarg"):
    MONSTERS[_d]["dragon"] = True
_FIRE_BREATHERS = {n for n, _m in MONSTERS.items() if _m.get("dragonfire")} \
    | {"king black dragon", "elvarg", "galvek", "vorkath"}
AUTO_RESTORE_AT = 10        # levels drained before an auto-fight spends a restore
for _d in _FIRE_BREATHERS:
    MONSTERS[_d]["drops"].append(("dragon scale dust", 1, 3, 1.0))


def _owns(p, unlock):
    return unlock in (getattr(p, "unlocks", None) or [])


def _auto_on(p, unlock):
    """Bought, and not switched off."""
    return _owns(p, unlock) and unlock not in (getattr(p, "auto_off", None) or [])


def _boss_auto_block(p, boss):
    """Why this boss cannot be auto-fought yet, or None."""
    kc = _boss_kills(p, boss)
    if kc < BOSS_AUTO_KILLS:
        return (f"it can't be auto-fought until you have beaten it "
                f"{BOSS_AUTO_KILLS} times ({kc}/{BOSS_AUTO_KILLS})")
    if not _owns(p, "auto boss"):
        return ("it can't be auto-fought without the AUTO BOSS unlock "
                f"({SLAYER_UNLOCKS['auto boss'][0]} slayer points, from "
                "Vannaka in Edgeville)")
    return None


def cmd_auto(p, arg):
    """'auto' lists the auto-fight unlocks; 'auto prayer off' switches one."""
    parts = arg.lower().split()
    if parts:
        name = next((k for k in _AUTO_TOGGLES
                     if k.startswith(parts[0].rstrip("s"))), None)
        if not name or parts[1:] not in ([], ["on"], ["off"]):
            say("'auto prayer off', 'auto potions on', 'auto gear off'... "
                "'auto' alone lists them.", "grey")
            return False
        unlock = _AUTO_TOGGLES[name]
        if not _owns(p, unlock):
            say(f"You need the {unlock} unlock first "
                f"({SLAYER_UNLOCKS[unlock][0]} slayer points, from Vannaka in "
                "Edgeville).", "byellow")
            return False
        off = [u for u in (getattr(p, "auto_off", None) or []) if u != unlock]
        on = parts[1] == "on" if parts[1:] else not _auto_on(p, unlock)
        p.auto_off = off if on else off + [unlock]
        say(f"{unlock.capitalize()} is {'ON' if on else 'OFF'}.", "bcyan")
        return
    banner("Slayer unlocks", color="teal", line_color="teal")
    print("  " + paint(f"Your points: {p.slayer_points}", "white"))
    for name, (cost, desc) in SLAYER_UNLOCKS.items():
        state = (f"{cost} pts" if not _owns(p, name) else
                 "on" if _auto_on(p, name) else "off")
        print(f"  {name:13} " + paint(f"{state:>6}", "bgreen" if state == "on"
                                      else "teal") + "  " + paint(desc, "grey"))
    say("  Buy them from Vannaka in Edgeville: 'slayerbuy <name>'. Switch one "
        "with 'auto prayer off'.", "grey")
    say(f"  Prayers drain {AUTO_BOSS_DRAIN}x as fast when auto-fighting "
        "bosses.", "grey")


_buy_other_reward = cmd_slayerbuy


def cmd_slayerbuy(p, arg):                          # noqa: F811 (wraps prior)
    want = arg.strip().lower()
    hits = [want] if want in SLAYER_REWARDS else \
        [n for n in SLAYER_REWARDS if want and want in n]
    if len(hits) > 1 and p.location == "edgeville":
        say("Which one? " + ", ".join(hits), "grey")
        return False
    if not hits or hits[0] not in SLAYER_UNLOCKS or p.location != "edgeville" \
            or not getattr(p, "members", False):
        return _buy_other_reward(p, hits[0] if hits else arg)
    name = hits[0]
    if _owns(p, name):
        say(f"You already have the {name} unlock.", "grey")
        return False
    cost = SLAYER_UNLOCKS[name][0]
    if p.slayer_points < cost:
        say(f"You need {cost} slayer points ({p.slayer_points} held). "
            "Complete tasks to earn more.", "byellow")
        return False
    p.slayer_points -= cost
    p.unlocks = list(getattr(p, "unlocks", None) or []) + [name]
    say(f"UNLOCKED: {name.upper()} — {SLAYER_UNLOCKS[name][1]}.", "teal", "bold")
    say(f"  {p.slayer_points} points left. 'auto' lists your unlocks.", "grey")


HANDLERS["auto"] = cmd_auto
HANDLERS["slayerbuy"] = HANDLERS["rewards"] = cmd_slayerbuy


# --- auto prayer and auto potions (called from _fight_auto) -----------------
def _worth_it(p, m):
    """Weak monsters are not worth prayer points or potions."""
    return m.get("boss") or m["max_hit"] * 10 >= p.max_hp


def _note_threat(m, kind, weight):
    """Remember which attack styles a boss has shown in this fight."""
    seen = m.setdefault("threat", {})
    seen[kind] = seen.get(kind, 0) + weight


def _threat(m):
    """The attack style to protect against, from what a player could see."""
    if m["name"].startswith("verac"):
        return None                       # his flail goes through prayer
    if m["name"] in BROTHERS:
        t = BROTHERS[m["name"]]
    elif m.get("zul_form"):
        t = _ZULRAH_FORMS[m["zul_form"]]["atype"]
    elif m.get("nex_phase"):
        t = "magic" if m["nex_phase"] in ("smoke", "shadow") else "ranged"
    elif m.get("threat"):
        t = max(m["threat"], key=m["threat"].get)
    else:
        t = m.get("hun_style") or _monster_atk_type(m)
    return t if t in ("magic", "ranged") else "melee"


def _auto_pray(p, m):
    if not _auto_on(p, "auto prayer") or p.prayer_points <= 0 \
            or not _worth_it(p, m):
        return
    want = next((n for n, (lvl, _d, _b, prot) in PRAYERS.items()
                 if prot and prot == _threat(m) and p.lvl("prayer") >= lvl
                 and _in_book(p, n)), None)
    if "soul split" in p.active_prayers:    # your choice over a deflect curse
        return
    keep = [n for n in p.active_prayers if n not in _OVERHEAD or not want]
    keep = [n for n in keep if not PRAYERS[n][3]]
    p.active_prayers = keep + ([want] if want else [])


def _auto_drink(p, pot):
    cmd_drink(p, pot)
    drank = getattr(p, "auto_drank", None)
    if drank is not None:
        drank[pot] = drank.get(pot, 0) + 1


def _auto_boost(p, m):
    """Before the fight: one boost per combat skill that has none."""
    if not _auto_on(p, "auto potions"):
        return
    if m["name"] in _FIRE_BREATHERS and not _potion_on(p, "fire") \
            and not _potion_on(p, "superfire"):
        pot = next((n for n in ("super antifire", "antifire") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
    if not _worth_it(p, m):
        return
    skills = {"ranged": ("ranged", "defence"), "magic": ("magic", "defence")}.get(
        p.style, ("attack", "strength", "defence"))
    if p.stat_boost.get(skills[0], 0) <= 0:
        pot = next((n for n in ("overload", "super combat") if p.has(n)
                    and skills[0] in POTIONS[n]["effect"][1]), None)
        if pot:
            _auto_drink(p, pot)
    for skill in skills:
        if p.stat_boost.get(skill, 0) <= 0:
            pot = next((n for n in (f"super {skill}", f"{skill} potion", {
                "ranged": "ranging potion"}.get(skill, "")) if p.has(n)), None)
            if pot:
                _auto_drink(p, pot)


def _auto_sip(p, m):
    """During the fight. True if the turn went on a drink, as it does when you
    drink by hand."""
    if not _auto_on(p, "auto potions"):
        return False
    praying = p.active_prayers or (_auto_on(p, "auto prayer") and _worth_it(p, m)
                                   and _threat(m) and p.lvl("prayer") >= 37)
    if praying and p.prayer_points <= p.prayer_max() * 0.25 \
            and (p.has("prayer potion") or p.has("super restore")):
        _auto_drink(p, "prayer potion" if p.has("prayer potion") else "super restore")
        return True
    if max((p.stat_drain or {}).values(), default=0) >= AUTO_RESTORE_AT:
        pot = next((n for n in ("restore potion", "super restore") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
            return True
    if getattr(p, "poison", 0) >= 4:
        pot = next((n for n in ("superantipoison", "antipoison") if p.has(n)), None)
        if pot:
            _auto_drink(p, pot)
            return True
    return False


# --- auto gear --------------------------------------------------------------
def _can_wear(p, item):
    info = ITEMS.get(item, {})
    eq = info.get("equip")
    return bool(eq) and not (info.get("members") and not getattr(p, "members", False)) \
        and all(p.lvl(s) >= n for s, n in eq.get("req", {}).items()) \
        and (not eq.get("quest") or p.quests.get(eq["quest"]) == "complete")


def _two_handed(item):
    return bool(item and ITEMS[item]["equip"].get("two_handed"))


def _melee_value(p, m, weapon):
    """(average damage per swing before misses are rolled, best stance)"""
    worn, stance = p.equipment, getattr(p, "attack_type", "slash")
    p.equipment = dict(worn, weapon=weapon)
    best = (-1, stance)
    for t in ("stab", "slash", "crush"):
        p.attack_type = t
        _k, _t, att, hit = _player_attack(p, m)
        if m.get("dragon") and weapon and ITEMS[weapon]["equip"].get("dragon_bane"):
            att, hit = att * 1.2, hit * 1.25
        if m.get("carapace") and t != "crush":
            hit /= 2
        if m.get("corporeal") and "spear" not in (weapon or ""):
            hit /= 2
        foe = (m["defence"] + 9) * (m.get("dbonus", {}).get(t, 0) + 64)
        best = max(best, (_accuracy(att, foe) * hit, t), key=lambda b: b[0])
    p.equipment, p.attack_type = worn, stance
    return best


def _suited_gear(p, m, base, stance):
    """The base outfit with pieces swapped for this monster, and the stance."""
    want = dict(base)
    pool = [i for i in sorted(set(p.inventory) | set(filter(None, p.equipment.values())))
            if _can_wear(p, i)]
    have = lambda *names: next((n for n in names if n in pool), None)
    slot_of = lambda i: ITEMS[i]["equip"]["slot"]
    name = m["name"]
    task = getattr(p, "slayer_task", None) or {}
    on_task = task.get("remaining", 0) > 0 and task.get("monster") == name
    helm = None
    if name in ("banshee", "aberrant spectre") or on_task:
        helm = have("slayer helmet")
    if not helm and name == "banshee":
        helm = have("earmuffs")
    if not helm and on_task:
        helm = have("black mask")
    if helm:
        want["head"] = helm
    shield = have("dragonfire ward", "anti-dragon shield") \
        if name in _FIRE_BREATHERS else \
        have("mirror shield") if name == "basilisk" else None
    if p.style == "melee":
        def value(w):
            return _melee_value(p, m, w)[0]
        arms = [i for i in pool if slot_of(i) == "weapon"
                and "arange" not in ITEMS[i]["equip"]]
        special = [w for w in arms
                   if (m.get("dragon") and ITEMS[w]["equip"].get("dragon_bane"))
                   or (m.get("corporeal") and "spear" in w) or m.get("carapace")]
        now = want.get("weapon")
        best = max([now] + special, key=value)
        if shield and _two_handed(best):    # is a free hand worth the swap?
            one = max((w for w in arms if not _two_handed(w)), key=value,
                      default=None)
            if one and value(one) >= value(best) * 0.6:
                best = one
        if best != now or m.get("carapace"):
            want["weapon"], stance = best, _melee_value(p, m, best)[1]
    elif p.style == "ranged" and m.get("dragon"):
        bow = next((i for i in pool if slot_of(i) == "weapon"
                    and "arange" in ITEMS[i]["equip"]
                    and ITEMS[i]["equip"].get("dragon_bane")
                    and _best_ammo(p, i)), None)
        want["weapon"] = bow or want.get("weapon")
    if _two_handed(want.get("weapon")):
        want["shield"] = None
    elif shield:
        want["shield"] = shield
    return want, stance


def _auto_kit(p, m):
    """Before a fight: undo the last swap, then swap for this monster. Your own
    outfit is remembered, so it comes back at the next fight."""
    if not _auto_on(p, "auto gear") or getattr(p, "duel", None):
        return
    worn, stance = dict(p.equipment), getattr(p, "attack_type", "slash")
    base = dict(worn)
    last = getattr(p, "kit_base", None) or {}
    for slot, (mine, swapped) in last.get("slots", {}).items():
        # a slot you changed yourself since then is left alone
        if worn.get(slot) == swapped and (mine is None or p.has(mine)):
            base[slot] = mine
            if slot == "weapon":
                stance = last["stance"]
    if _two_handed(base.get("weapon")) and base.get("shield"):
        base["shield"] = None
    want, new_stance = _suited_gear(p, m, base, stance)
    p.kit_base = {"stance": stance, "slots": {
        s: [base.get(s), want.get(s)] for s in want if want.get(s) != base.get(s)}}
    changed = [s for s in want if want.get(s) != worn.get(s)]
    for s in changed:
        if worn.get(s):
            p.add(worn[s])
    for s in changed:
        if want.get(s):
            p.take(want[s])
        p.equipment[s] = want.get(s)
    p.attack_type = new_stance
    if changed:
        say("  (auto gear: " + (", ".join(want[s] for s in changed if want[s])
                                or "back to your own kit") + ")", "teal")


# --- Barrows: 'dig auto' ------------------------------------------------------
def _brothers_left(p):
    return [b for b in BROTHERS if b not in set(getattr(p, "barrows", []))]


_dig_by_hand = cmd_dig


def cmd_dig(p, arg):                                # noqa: F811 (wraps prior)
    words = arg.lower().split()
    if p.location != "barrows_mounds" or not (set(words) & {"auto", "all"}):
        return _dig_by_hand(p, arg)
    left = _brothers_left(p)
    if not left:
        return _dig_by_hand(p, "")
    if not p.find_tool("spade"):
        say("You need a spade (general store).", "byellow")
        return False
    for b in left:
        why = _boss_auto_block(p, b)
        if why:
            say(f"You can't auto-fight the brothers yet. {b.title()}: {why}.",
                "bmagenta")
            return False
    _start_auto(p, left[0], len(left), barrows=True)


HANDLERS["dig"] = cmd_dig


# --- the slayer ring: 'task go' and 'task new' --------------------------------
_MASTERS = {"turael": talk_turael, "vannaka": talk_slayer_master,
            "duradel": talk_duradel}


def _door_open(p, room):
    """Could this player walk through the door? Doors that take a key or a
    god's kill count must be opened by hand."""
    r = ROOMS[room]
    ql, sl, gl = r.get("qlock"), r.get("stat_lock"), r.get("gear_lock")
    worn = set(filter(None, p.equipment.values()))
    return not (r.get("key") or r.get("kc_lock")
                or (r.get("members") and not getattr(p, "members", False))
                or (ql and _q(p, ql[0]) not in ql[1])
                or (sl and sum(p.lvl(s) for s in sl[0]) < sl[1])
                or (gl and any(not any(a in worn for a in i.split("|"))
                               for i in gl[0])))


def _reachable(p):
    """{room: entry fees on the way} for every room you could walk to."""
    todo = ["lumbridge_castle"] + [r for r in TRAVEL_HUBS.values()
                                   if _door_open(p, r)]
    fees = {r: 0 for r in todo}
    for room in todo:
        for to in ROOMS[room]["exits"].values():
            if to in ROOMS and to not in fees and _door_open(p, to):
                fees[to] = fees[room] + (ROOMS[to].get("fee") or (0,))[0]
                todo.append(to)
    return fees


def _task_places(p, mon):
    """[(room, fee)] where the monster lives and you may go, calmest first."""
    fees = _reachable(p)
    seen = getattr(p, "seen", None) or set()
    rooms = [r for r in ROOMS if r in fees and mon in _room_monsters(p, r)]
    return [(r, fees[r]) for r in sorted(rooms, key=lambda r: (
        REGIONS.get(r) == "Wilderness", bool(ROOMS[r].get("hostile")), fees[r],
        r not in seen, ROOMS[r]["name"]))]


def _task_go(p, where):
    t = getattr(p, "slayer_task", None)
    if not t or t["remaining"] <= 0:
        say("You have no slayer task. 'task new' gets one.", "byellow")
        return False
    mon = t["monster"]
    places = _task_places(p, mon)
    if not places:
        homes = sorted({r["name"] for r in ROOMS.values()
                        if mon in r.get("monsters", [])})
        say(f"The ring can't take you to a {mon} yet: {', '.join(homes[:4])} "
            "is behind a quest, level or gear requirement you don't meet.",
            "byellow")
        return False
    picks = [x for x in places if where in ROOMS[x[0]]["name"].lower()]
    if not picks:
        say(f"No {mon}s there. Try: "
            + ", ".join(ROOMS[r]["name"] for r, _f in places), "grey")
        return False
    if any(r == p.location for r, _f in picks):
        say(f"You are already among the {mon}s.", "grey")
        return
    room, fee = picks[0]
    if fee and not p.has("coins", fee):
        say(f"Entry to {ROOMS[room]['name']} costs {fee} coins — you can't "
            "pay.", "byellow")
        return False
    if fee:
        p.take("coins", fee)
        say(f"You pay the {fee} coin entry fee.", "grey")
    if getattr(p, "cave_wave", 0) or getattr(p, "inferno_wave", 0):
        p.cave_wave = p.inferno_wave = 0
        say("You leave — your run is abandoned.", "byellow")
    if getattr(p, "plunder_tier", 0):
        p.plunder_tier = 0
    p.location = room
    getattr(p, "seen", set()).add(room)
    say(f"The slayer ring flares, and you land among the {mon}s.", "teal", "bold")
    others = [ROOMS[r]["name"] for r, _f in places if r != room]
    if others:
        say("  (Also at: " + ", ".join(others[:4])
            + ". 'task go <place>' picks one.)", "grey")
    cmd_look(p, "")
    _maybe_ambush(p)


def _task_new(p, who):
    t = getattr(p, "slayer_task", None)
    busy = t and t["remaining"] > 0
    master = next((m for m in _MASTERS if who and m.startswith(who)), None)
    if who and not master:
        say("Masters: Turael, Vannaka, Duradel.", "grey")
        return False
    if not master:
        master = "duradel" if p.combat_level() >= 100 and p.lvl("slayer") >= 50 \
            else "vannaka"
    _MASTERS[master](p)
    return False if busy or p.slayer_task is t else None


def cmd_task_ring(p, arg):
    parts = arg.strip().lower().split(maxsplit=1)
    if not parts:
        cmd_task(p, "")
        if _owns(p, "slayer ring"):
            say("  Slayer ring: 'task go' teleports to your task, 'task new' "
                "gets one. 'fight task all' fights it.", "teal")
        return
    act, rest = parts[0], parts[1] if parts[1:] else ""
    if act not in ("go", "new"):
        say("'task', 'task go [place]' or 'task new [master]'.", "grey")
        return False
    if not _owns(p, "slayer ring"):
        say("You need the SLAYER RING unlock "
            f"({SLAYER_UNLOCKS['slayer ring'][0]} slayer points, from Vannaka "
            "in Edgeville).", "byellow")
        return False
    return _task_go(p, rest) if act == "go" else _task_new(p, rest)


HANDLERS["task"] = cmd_task_ring

# ===========================================================================
#  ANIMAL MAGNETISM: Ava's ammo-saving backpacks
# ===========================================================================
# Requirements, stats and upgrade costs follow Old School RuneScape. A few of
# the original quest's errands are shortened.

# device: (ranged level, share of ammo saved)
add_item("ava's attractor", 999, members=True, no_ge=True, equip={
    "slot": "cape", "arange": 2, "ammo_save": 0.60,
    "req": {"ranged": 30}, "quest": "animal_magnetism"})
add_item("ava's accumulator", 999, members=True, no_ge=True, equip={
    "slot": "cape", "arange": 4, "dslash": 1, "dmagic": 4, "ammo_save": 0.72,
    "req": {"ranged": 50}, "quest": "animal_magnetism"})
add_item("ava's assembler", 4999, members=True, no_ge=True, equip={
    "slot": "cape", "arange": 8, "rstr": 2, "dstab": 1, "dslash": 1,
    "dcrush": 1, "dmagic": 8, "drange": 2, "ammo_save": 0.80,
    "req": {"ranged": 70}, "quest": "animal_magnetism"})
for _i in ("ava's attractor", "ava's accumulator", "ava's assembler"):
    EFFECT_NOTES[_i] = (f"keeps {ITEMS[_i]['equip']['ammo_save']:.0%} of the "
                        "arrows and bolts you fire")
for _i, _note in {
        "undead chicken": "it glares. Ava wants two",
        "bar magnet": "five iron bars, all pointing the same way",
        "blessed axe": "cuts wood that will not stay dead",
        "undead twigs": "they wriggle",
        "research notes": "a grid of nine buttons, A to I. 'translate' reads it"}.items():
    add_item(_i, 1, no_ge=True)
    EFFECT_NOTES[_i] = _note

ALL_QUESTS["animal_magnetism"] = "Animal Magnetism"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["animal_magnetism"] = 1
QUEST_STARTS["animal_magnetism"] = "Ava, Draynor Manor"
NPC_NAMES.update({"animal_magnetism": "Ava", "am_malcolm": "Malcolm",
                  "am_witch": "the Witch"})
QUEST_HINTS["animal_magnetism"] = {
    "chickens": "Ava needs 2 undead chickens. Malcolm keeps them near Port "
                "Phasmatys, and wants 4 bones",
    "magnet": "bring the Witch in Draynor Manor 5 iron bars and a hammer",
    "axe": "Turael in Taverley can bless a mithril axe. Bring a holy symbol",
    "twigs": "chop the undead tree at Draynor Manor ('chop undead tree') and "
             "take the twigs to Ava",
    "notes": "work out Ava's notes ('translate' reads them)",
    "pattern": "bring Ava 1 leather for the harness",
}


def _npcs(room):
    now = ROOMS[room].get("npc") or []
    return now if isinstance(now, list) else [now]


ROOMS["draynor_manor"]["npc"] = _npcs("draynor_manor") + ["animal_magnetism", "am_witch"]
ROOMS["port_phasmatys"]["npc"] = _npcs("port_phasmatys") + ["am_malcolm"]

_AM_SKILLS = {"slayer": 18, "crafting": 19, "ranged": 30, "woodcutting": 35}
_AM_QUESTS = ("restless_ghost", "ernest_chicken", "priest_in_peril")


def _am_stage(p, stage=None):
    if stage:
        p.quests["animal_magnetism"] = stage
        say("  (Next: " + QUEST_HINTS["animal_magnetism"][stage] + ".)", "grey")
    return _q(p, "animal_magnetism")


def talk_ava(p):
    stage = _am_stage(p)
    if stage == "complete":
        return cmd_ava(p, "")
    if stage == "not_started":
        if not getattr(p, "members", False):
            say("Ava: \"Members only, I'm afraid. ('membership' unlocks it.)\"", "bmagenta")
            return
        short = [f"{s} {n}" for s, n in _AM_SKILLS.items() if p.base_lvl(s) < n] \
            + [ALL_QUESTS[q] for q in _AM_QUESTS if _q(p, q) != "complete"]
        if short:
            say("Ava: \"I have an idea for something wonderful, but not for a "
                "beginner. Come back with: " + ", ".join(short) + ".\"", "bmagenta")
            return
        banner("Quest Start: Animal Magnetism", color="purple", line_color="bmagenta")
        say("Ava: \"Picture a backpack that catches your arrows after you "
            "fire them. I need something undead to power it. Chickens are "
            "small. Bring me two.\"")
        _am_stage(p, "chickens")
    elif stage == "chickens" and p.has("undead chicken", 2):
        p.take("undead chicken", 2)
        say("Ava: \"Perfectly horrid! Now a magnet. The Witch next door knows "
            "how to make one.\"")
        _am_stage(p, "magnet")
    elif stage == "magnet" and p.has("bar magnet"):
        p.take("bar magnet")
        say("Ava: \"Strong. Next I want wood from the undead tree outside, but "
            "no normal axe will hold its edge. Turael could bless one.\"")
        _am_stage(p, "axe")
    elif stage == "twigs" and p.has("undead twigs"):
        p.take("undead twigs")
        p.add("research notes")
        say("Ava: \"Still moving, good. These notes say which buttons to press "
            "on the device. I can't make sense of them. Can you?\"")
        _am_stage(p, "notes")
    elif stage == "pattern" and p.has("leather"):
        p.take("leather")
        if p.has("blessed axe"):
            p.take("blessed axe")
        p.quests["animal_magnetism"] = "complete"
        gift = "ava's accumulator" if p.base_lvl("ranged") >= 50 else "ava's attractor"
        p.add(gift)
        show_art(ART_QUEST, "gold", center=True)
        banner("QUEST COMPLETE: Animal Magnetism", color="byellow", line_color="gold")
        say(f"Ava straps the clucking device to your back. You receive {gift}: "
            f"{EFFECT_NOTES[gift]}. 'equip {gift}' wears it.", "bgreen")
        for skill, xp in (("crafting", 1000), ("fletching", 1000),
                          ("slayer", 1000), ("woodcutting", 2500)):
            p.gain_xp(skill, xp)
    else:
        say("Ava: \"Not yet: " + QUEST_HINTS["animal_magnetism"][stage] + ".\"")


def talk_malcolm(p):
    if _am_stage(p) != "chickens" or p.has("undead chicken", 2):
        say("Malcolm: \"Mind the chickens. They're dead, but they still peck.\"")
    elif not p.has("bones", 4):
        say(f"Malcolm: \"Two chickens? Four bones, for the Ectofuntus.\" "
            f"({p.count('bones')}/4 bones)")
    else:
        p.take("bones", 4)
        p.add("undead chicken", 2)
        say("Malcolm stuffs two undead chickens into your pack. They object. "
            "(-4 bones)", "bgreen")


def talk_am_witch(p):
    if _am_stage(p) != "magnet" or p.has("bar magnet"):
        say("The Witch: \"Experiments, dear. Don't touch anything.\"")
    elif not p.has("iron bar", 5) or not p.find_tool("hammer"):
        say("The Witch: \"For a magnet I need five iron bars and a hammer.\" "
            f"({p.count('iron bar')}/5 iron bars)")
    else:
        p.take("iron bar", 5)
        p.add("bar magnet")
        say("The Witch lines the bars up with north and you hammer until they "
            "pull at your buckles. You have a bar magnet.", "bgreen")


_turael_tasks = QUEST_TALK["turael"]


def talk_turael_axe(p):
    if _am_stage(p) != "axe":
        return _turael_tasks(p)
    if not p.has("mithril axe") or not (
            p.has("holy symbol") or p.equipment.get("amulet") == "holy symbol"):
        say("Turael: \"Ava's tree? Bring me a mithril axe, and a holy symbol "
            "to bless it with. Meanwhile...\"")
        return _turael_tasks(p)
    p.take("mithril axe")
    p.add("blessed axe")
    say("Turael murmurs over the axe until it glows. The holy symbol is yours "
        "to keep. (-1 mithril axe, +1 blessed axe)", "bgreen")
    _am_stage(p, "twigs")


QUEST_TALK.update({"animal_magnetism": talk_ava, "am_malcolm": talk_malcolm,
                   "am_witch": talk_am_witch, "turael": talk_turael_axe})

_chop_living = cmd_chop


def cmd_chop(p, arg):                               # noqa: F811 (wraps prior)
    if p.location != "draynor_manor" or "undead" not in (arg.lower() or "undead"):
        return _chop_living(p, arg)
    if _am_stage(p) != "twigs" or p.has("undead twigs"):
        say("The undead tree creaks. You have no reason to cut it.", "grey")
        return
    if not p.has("blessed axe"):
        say("Your axe bounces off. Only a blessed axe will bite.", "byellow")
        return
    p.add("undead twigs")
    say("The blessed axe bites. You gather some undead twigs.", "bgreen")
    p.gain_xp("woodcutting", 25)
    return True


HANDLERS["chop"] = cmd_chop

# --- Ava's notes: three of nine buttons ----------------------------------------
_AM_ANSWER = frozenset("BFG")


def cmd_translate(p, arg):
    if _am_stage(p) != "notes" or not p.has("research notes"):
        say("You have nothing to translate.", "grey")
        return
    guess = [c for c in arg.upper() if c.isalpha()]
    if not guess:
        banner("Ava's research notes", color="purple", line_color="bmagenta")
        for row in ("A B C", "D E F", "G H I"):
            print("      " + paint(row, "byellow"))
        say("  Press exactly three buttons.")
        say("  One in every row, and one in every column.")
        say("  Exactly one of the three is a corner, and it is in the bottom row.")
        say("  D stays up.")
        say("  'translate ABC' presses A, B and C.", "grey")
        return
    if frozenset(guess) != _AM_ANSWER or len(guess) != 3:
        say("The device clucks and spits the buttons back out. That isn't it.", "byellow")
        return
    p.take("research notes")
    say("The buttons stay down and the device hums. Ava claps. \"Now it only "
        "needs a harness.\"", "bgreen")
    _am_stage(p, "pattern")
    return True


HANDLERS["translate"] = cmd_translate

# --- the devices, once the quest is done -----------------------------------------
# device: (ranged level, arrows, how many, older device, coins instead of it)
AVA_DEVICES = {
    "attractor": (30, None, 0, None, 999),
    "accumulator": (50, "steel arrow", 75, "ava's attractor", 999),
    "assembler": (70, "mithril arrow", 75, "ava's accumulator", 4999),
}


def _ava_short(p, which):
    """What is still missing for a device, as a list."""
    lvl, arrow, n, old, coins = AVA_DEVICES[which]
    short = [f"ranged {lvl}"] if p.base_lvl("ranged") < lvl else []
    if arrow and not p.has(arrow, n):
        short.append(f"{n - p.count(arrow)} more {arrow}s")
    if which == "assembler":
        if _q(p, "dragon_slayer_2") != "complete":
            short.append("Dragon Slayer II")
        if not p.has("vorkath's head"):
            short.append("Vorkath's head")
    if not (old and (p.has(old) or p.equipment.get("cape") == old)) \
            and not p.has("coins", coins):
        short.append(f"{coins:,} coins" + (f" or {old}" if old else ""))
    return short


def cmd_ava(p, arg):
    if p.location != "draynor_manor":
        say("Ava works in Draynor Manor.", "grey")
        return
    if _am_stage(p) != "complete":
        return talk_ava(p)
    which = next((d for d in AVA_DEVICES if arg.strip() and
                  arg.lower().replace("ava's", "").strip() in d), None)
    if not which:
        say("Ava: \"What can I build you?\"")
        for d in AVA_DEVICES:
            lvl, arrow, n, old, coins = AVA_DEVICES[d]
            cost = (["Vorkath's head"] if d == "assembler" else []) \
                + ([f"{n} {arrow}s"] if arrow else []) \
                + [f"{old} or {coins:,} coins" if old else f"{coins:,} coins"]
            keeps = ITEMS["ava's " + d]["equip"]["ammo_save"]
            print("  " + paint(f"{d:12}", "bwhite") + paint(
                f"ranged {lvl}, keeps {keeps:.0%}", "bcyan") + "  " + paint(" + ".join(cost), "grey"))
        say("  'ava accumulator' or 'ava assembler' makes one.", "grey")
        return
    short = _ava_short(p, which)
    if short:
        say(f"Ava: \"For the {which} I still need: " + ", ".join(short) + ".\"", "byellow")
        return
    _lvl, arrow, n, old, coins = AVA_DEVICES[which]
    if arrow:
        p.take(arrow, n)
    if which == "assembler":
        p.take("vorkath's head")
    worn = old and p.equipment.get("cape") == old
    if old and p.has(old):
        p.take(old)
        worn = False
    elif not worn:
        p.take("coins", coins)
    new = f"ava's {which}"
    if worn:
        p.equipment["cape"] = new
    else:
        p.add(new)
    say(f"Ava hands you {new}: {EFFECT_NOTES[new]}."
        + (" It goes straight on your back." if worn else ""), "bgreen")


HANDLERS["ava"] = cmd_ava


def _ava_actions(p):
    """Page buttons for the undead tree, the notes and the upgrades."""
    if p.location != "draynor_manor":
        return []
    stage, acts = _am_stage(p), []
    if stage == "twigs" and not p.has("undead twigs"):
        acts = [("Chop undead tree", "chop undead tree")]
    elif stage == "notes":
        acts = [("Read notes", "translate")]
    elif stage == "complete":
        acts = [(f"Make {d}", f"ava {d}") for d in ("accumulator", "assembler")
                if not _ava_short(p, d)]
    return [{"name": "Ava's workshop", "kind": "gather", "actions": [
        {"label": l, "cmd": c} for l, c in acts]}] if acts else []

# ===========================================================================
#  PRAYERS ABOVE 43, AND THE ANCIENT CURSES
# ===========================================================================
# The regular prayers follow Old School. The curses, and the quest that opens
# them, come from RuneScape (The Temple at Senntisten), shortened; their levels
# are RuneScape's, their strength is set for this game.
# name: (level, drain a round, {boost}, protects against)
PRAYERS.update({
    "hawk eye": (26, 0.30, {"ranged": 0.10}, None),
    "mystic lore": (27, 0.30, {"magic": 0.10, "mdmg": 0.01}, None),
    "eagle eye": (44, 0.60, {"ranged": 0.15}, None),
    "mystic might": (45, 0.60, {"magic": 0.15, "mdmg": 0.02}, None),
    "redemption": (49, 0.30, {}, None),
    "chivalry": (60, 0.60, {"attack": 0.15, "strength": 0.18, "defence": 0.20}, None),
    "piety": (70, 1.20, {"attack": 0.20, "strength": 0.23, "defence": 0.25}, None),
    "rigour": (74, 1.20, {"ranged": 0.20, "rstr": 0.23, "defence": 0.25}, None),
    "augury": (77, 1.20, {"magic": 0.25, "mdmg": 0.04, "defence": 0.25}, None),
})
_REGULAR = sorted(PRAYERS, key=lambda n: PRAYERS[n][0])
_CURSES = {
    "sap warrior": (50, 0.30, {}, None),
    "sap ranger": (52, 0.30, {}, None),
    "sap mage": (54, 0.30, {}, None),
    "sap defence": (57, 0.30, {}, None),
    "deflect magic": (65, 0.80, {}, "magic"),
    "deflect missiles": (68, 0.80, {}, "ranged"),
    "deflect melee": (71, 0.80, {}, "melee"),
    "leech attack": (74, 0.60, {"attack": 0.05}, None),
    "leech ranged": (76, 0.60, {"ranged": 0.05}, None),
    "leech magic": (78, 0.60, {"magic": 0.05}, None),
    "leech defence": (80, 0.60, {"defence": 0.05}, None),
    "leech strength": (82, 0.60, {"strength": 0.05}, None),
    "leech energy": (84, 0.60, {}, None),
    "leech special": (86, 0.60, {}, None),
    "soul split": (92, 0.80, {}, None),
    "turmoil": (95, 1.40, {"attack": 0.22, "strength": 0.26, "defence": 0.20}, None),
    "anguish": (95, 1.40, {"ranged": 0.22, "rstr": 0.26, "defence": 0.20}, None),
    "torment": (95, 1.40, {"magic": 0.28, "mdmg": 0.06, "defence": 0.20}, None),
}
_BOOKS = {**{n: PRAYERS[n] for n in _REGULAR}, **_CURSES}
PRAYERS.clear()
PRAYERS.update(_BOOKS)
# what each one takes from the monster: up to 10%, 1% more every hit you land
_FOE = {"sap warrior": "melee", "sap ranger": "ranged", "sap mage": "magic",
        "sap defence": "defence", "leech attack": "attack", "leech ranged": "attack",
        "leech magic": "attack", "leech defence": "defence",
        "leech strength": "max_hit", "turmoil": "defence", "anguish": "defence",
        "torment": "defence"}
_OVERHEAD = {n for n, v in PRAYERS.items() if v[3]} | {"redemption", "soul split"}
_BIG = {"turmoil", "anguish", "torment"}
_PRAYER_WORDS = {
    "redemption": "below 10% health, heals and uses all your prayer points",
    "sap warrior": "melee monsters lose up to 10% accuracy",
    "sap ranger": "ranged monsters lose up to 10% accuracy",
    "sap mage": "magic monsters lose up to 10% accuracy",
    "sap defence": "the monster loses up to 10% defence",
    "leech energy": "each hit gives 1 run energy",
    "leech special": "each hit gives 2 special energy",
    "soul split": "heals a quarter of the damage you deal",
}


def _prayer_book(p):
    return getattr(p, "prayer_book", "normal")


def _in_book(p, name):
    return (name in _CURSES) == (_prayer_book(p) == "curses")


def _prayer_words(name):
    _lvl, _drain, boost, prot = PRAYERS[name]
    words = [f"+{v * 100:.0f}% " + {"rstr": "ranged damage", "mdmg": "magic damage",
                                    "ranged": "ranged" if "rstr" in boost else
                                    "ranged and its damage"}.get(k, k)
             for k, v in boost.items()]
    if prot:
        words.append(f"halves {prot} damage" + (", and sends a tenth of it back"
                                                if name in _CURSES else ""))
    if name.startswith("leech") and boost:
        words.append("grows to +10% as you hit, and takes 10% from the monster")
    if name in _BIG:
        words.append("the monster loses up to 10% defence")
    return ", ".join(words) or _PRAYER_WORDS[name]


def _prayers_clash(a, b):
    """Two prayers that cannot run together: the newer one wins."""
    kind = lambda n: "big" if n in _BIG else n.split()[0]
    return (a in _OVERHEAD and b in _OVERHEAD) \
        or bool(set(PRAYERS[a][2]) & set(PRAYERS[b][2])) \
        or (kind(a) != kind(b) and {kind(a), kind(b)} <= {"sap", "leech", "big"})


def _swap_prayer_book(p, want):
    if _q(p, "temple_senntisten") != "complete":
        say("You only know the regular prayers. (Quest: The Temple at Senntisten, "
            "Ali the Wise in Nardah)", "byellow")
        return
    if want == _prayer_book(p):
        say(f"You are already using {'the curses' if want == 'curses' else 'regular prayers'}.",
            "grey")
        return
    if p.location != "senntisten" and not _house_perk(p, "chapel altar"):
        say("You can change prayer books at the altar of Senntisten, or at your own "
            "chapel altar.", "byellow")
        return
    p.prayer_book, p.active_prayers = want, []
    say("You turn to " + ("the ANCIENT CURSES." if want == "curses" else "the regular prayers.")
        + " ('pray' lists them)", "bmagenta", "bold")
    return True


# --- in a fight ---------------------------------------------------------------
def _foe_cut(p, m, key):
    """The share of one of the monster's stats your curses have taken."""
    on = any(_FOE.get(n) == key for n in p.active_prayers)
    return min(0.10, 0.01 * m.get("cursed", 0)) if on else 0


_hit_plain = _resolve_player_hit


def _resolve_player_hit(p, m, acc_mult=1.0, dmg_mult=1.0):  # noqa: F811 (wraps prior)
    if _prayer_book(p) != "curses" or not p.active_prayers:
        return _hit_plain(p, m, acc_mult, dmg_mult)
    p.leeched = min(5, m.get("cursed", 0)) / 100
    guard, before = m["defence"], m["cur"]
    m["defence"] = low = int(guard * (1 - _foe_cut(p, m, "defence")))
    r = _hit_plain(p, m, acc_mult, dmg_mult)
    if m["defence"] == low:             # a boss that changes form keeps its new one
        m["defence"] = guard
    dealt = min(before, before - m["cur"])
    if dealt > 0:
        m["cursed"] = m.get("cursed", 0) + 1
        if "soul split" in p.active_prayers and 0 < p.hp < p.max_hp:
            heal = min(p.max_hp - p.hp, max(1, dealt // 4))
            p.hp += heal
            print("  " + paint(f"Soul Split heals you for {heal}.", "bmagenta"))
        if "leech energy" in p.active_prayers:
            p.run_energy = min(100, getattr(p, "run_energy", 100) + 1)
        if "leech special" in p.active_prayers:
            p.spec_energy = min(100, getattr(p, "spec_energy", 100) + 2)
    return r


_struck_plain = _resolve_monster_hit


def _resolve_monster_hit(p, m):                     # noqa: F811 (wraps prior)
    if not p.active_prayers:
        return _struck_plain(p, m)
    p.leeched = min(5, m.get("cursed", 0)) / 100
    was, hp, on = (m["attack"], m["max_hit"]), p.hp, list(p.active_prayers)
    cut = max(_foe_cut(p, m, "attack"), _foe_cut(p, m, _threat(m)))
    now = (int(was[0] * (1 - cut)), int(was[1] * (1 - _foe_cut(p, m, "max_hit"))))
    m["attack"], m["max_hit"] = now
    r = _struck_plain(p, m)
    if (m["attack"], m["max_hit"]) == now:
        m["attack"], m["max_hit"] = was
    lost = hp - p.hp
    if lost >= 5 and m["cur"] > 1 and any(
            n in _CURSES and PRAYERS[n][3] == _threat(m) for n in on):
        back = min(m["cur"] - 1, lost // 5)     # a tenth, before it was halved
        m["cur"] -= back
        print("  " + paint(f"Your curse sends {back} back.", "bmagenta"))
    if "redemption" in p.active_prayers and 0 < p.hp < p.max_hp * 0.10:
        heal = p.base_lvl("prayer") // 4
        p.hp = min(p.max_hp, p.hp + heal)
        p.prayer_points, p.active_prayers = 0, []
        print("  " + paint(f"Redemption heals you for {heal}. Your prayer is spent.",
                           "bmagenta", "bold"))
    return r


# ===========================================================================
#  THE TEMPLE AT SENNTISTEN (2 QP)
# ===========================================================================
for _i, _note in {"barrows icon": "taken from the last of the six brothers. It is cold",
                  "frostenhorn": "a horn of ice that does not melt"}.items():
    add_item(_i, 1, members=True, no_ge=True)
    EFFECT_NOTES[_i] = _note
_add_mob("ice demon", {"abonus": 30, "atktype": ["magic", "crush"], "att": 95, "cb": 98,
                       "dstab": 45, "dslash": 45, "dcrush": 40, "dmagic": 5, "drange": 45,
                       "def": 80, "hp": 120, "maxhit": 13, "str": 95, "weak": "magic"},
         [("coins", 500, 2000, 1.0)], members=True, rank="elite")
ROOMS.update({
    "digsite": dict(name="The Digsite",
        desc="Ropes, trenches and careful labels, east of Varrock. DR NABANIK "
             "watches one shaft and nothing else ('talk'). It goes down to a buried "
             "temple ('temple').",
        exits={"west": "varrock_east_bank", "temple": "senntisten"},
        npc="ts_nabanik", members=True),
    "senntisten": dict(name="Temple of Senntisten",
        desc="A temple under the trenches, older than Varrock. Four seals surround "
             "an altar that casts no shadow.",
        exits={"up": "digsite"}, prayer_altar=True, members=True),
    "ghorrock": dict(name="Ghorrock Fortress",
        desc="A fortress in the northern ice. A wall of ice fills the gatehouse.",
        exits={"south": "trollheim"}, members=True),
})
ROOMS["senntisten"]["qlock"] = ("temple_senntisten", ("relics", "thawed", "complete"),
                                "Dr Nabanik steps in front of the shaft. (Quest: The "
                                "Temple at Senntisten, Ali the Wise in Nardah)")
ROOMS["varrock_east_bank"]["exits"]["digsite"] = "digsite"
ROOMS["varrock_east_bank"]["desc"] += " A path leads to an excavation ('digsite')."
ROOMS["trollheim"]["exits"]["north"] = "ghorrock"
ROOMS["trollheim"]["desc"] += " A frozen road goes north to Ghorrock."
REGIONS.update({"digsite": "Varrock", "senntisten": "Varrock", "ghorrock": "Asgarnia"})
ROOMS["nardah"]["npc"] = "temple_senntisten"
ROOMS["nardah"]["desc"] += " ALI THE WISE reads in the northern house."

ALL_QUESTS["temple_senntisten"] = "The Temple at Senntisten"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["temple_senntisten"] = 2
QUEST_STARTS["temple_senntisten"] = "Ali the Wise, Nardah"
NPC_NAMES.update({"temple_senntisten": "Ali the Wise", "ts_nabanik": "Dr Nabanik"})
QUEST_HINTS["temple_senntisten"] = {
    "nabanik": "see Dr Nabanik at the Digsite, east of Varrock",
    "relics": "bring two relics to the temple below the Digsite: an icon from the "
              "Barrows brothers (defeat all six), and the Frostenhorn from Ghorrock, "
              "north of Trollheim. Ghorrock's ice needs a very hot fire",
}
QUEST_HINTS["temple_senntisten"]["thawed"] = (
    "take the Barrows icon (defeat all six brothers) and the Frostenhorn (the ice "
    "demon at Ghorrock has it) to the temple below the Digsite, then 'ritual'")
_QUEST_NEEDS["temple_senntisten"] = ["barrows icon", "frostenhorn", "yew logs"]
_QUEST_GIVES["temple_senntisten"] = ["barrows icon", "frostenhorn"]
QUEST_SPAWNS.append(("ghorrock", "ice demon",
                     lambda p: _q(p, "temple_senntisten") == "thawed"
                     and not p.has("frostenhorn")))


def talk_ali_wise(p):
    stage = _q(p, "temple_senntisten")
    if stage == "not_started":
        short = (["prayer 50"] if p.base_lvl("prayer") < 50 else []) \
            + (["Desert Treasure"] if _q(p, "desert_treasure") != "complete" else [])
        if not getattr(p, "members", False):
            say("Ali the Wise: \"Members only. ('membership' unlocks it.)\"", "bmagenta")
        elif short:
            say("Ali the Wise: \"There is an old faith under this sand. You are not "
                "ready to hear about it. Come back with: " + ", ".join(short) + ".\"",
                "bmagenta")
        else:
            banner("Quest Start: The Temple at Senntisten", color="purple",
                   line_color="bmagenta")
            say("Ali the Wise: \"You opened the black pyramid. Something left it. A man "
                "calling himself Dr Nabanik has since bought every map of a buried "
                "temple near Varrock. Ask him what he is digging for.\"")
            p.quests["temple_senntisten"] = "nabanik"
        return
    if stage == "complete":
        say("Ali the Wise: \"You found out. Did it answer?\"")
        return
    say("Ali the Wise: \"Next: " + QUEST_HINTS["temple_senntisten"][stage] + ".\"")


def talk_nabanik(p):
    stage = _q(p, "temple_senntisten")
    if stage == "not_started":
        say("Dr Nabanik: \"The excavation is closed. Good day.\"")
    elif stage == "nabanik":
        say("Dr Nabanik: \"You know me already. You set four diamonds in my prison. I "
            "am AZZANADRA. My god is far away, and this temple can reach him, but its "
            "altar needs two relics. An icon, split between the six Barrows brothers. "
            "And the Frostenhorn, behind the ice of Ghorrock.\"")
        p.quests["temple_senntisten"] = "relics"
        say("  (Next: " + QUEST_HINTS["temple_senntisten"]["relics"] + ".)", "grey")
    elif stage == "complete":
        say("Azzanadra: \"He heard us. Use what he gave you.\"")
    else:
        say("Azzanadra: \"Still missing: " + (", ".join(
            i for i in ("barrows icon", "frostenhorn") if not p.has(i))
            or "nothing. Go down and begin the ritual ('ritual')") + ".\"")


QUEST_TALK.update({"temple_senntisten": talk_ali_wise, "ts_nabanik": talk_nabanik})

_quest_kill_plain = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _quest_kill_plain(p, target)
    if _q(p, "temple_senntisten") not in ("relics", "thawed"):
        return
    if target == "ice demon" and not p.has("frostenhorn"):
        p.add("frostenhorn")
        say("The demon breaks apart. The FROSTENHORN lies in the pieces.", "bcyan", "bold")
    if target in BROTHERS and not p.has("barrows icon") \
            and len(set(p.barrows) | {target}) == len(BROTHERS):
        p.add("barrows icon")
        say("With all six down, six splinters join in your hand: the BARROWS ICON.",
            "bmagenta", "bold")


_light_plain = cmd_light


def cmd_light(p, arg):                              # noqa: F811 (wraps prior)
    logs = arg.strip().lower() or "logs"
    if p.location != "ghorrock" or _q(p, "temple_senntisten") != "relics" \
            or "log_fm_xp" not in ITEMS.get(logs, {}):
        return _light_plain(p, arg)
    if FIRE_LEVELS.get(logs, 1) < 60:
        say(f"The ice drinks the heat of the {logs}. Only yew or magic logs burn hot "
            "enough.", "byellow")
        return
    if p.count(logs) < 5:
        say(f"You need a bigger fire: 5 {logs}. You have {p.count(logs)}.", "byellow")
        return
    if not _light_plain(p, logs):
        return
    p.take(logs, 4)
    p.gain_xp("firemaking", 4 * ITEMS[logs]["log_fm_xp"])
    p.quests["temple_senntisten"] = "thawed"
    say("The fire roars and the wall of ice comes down. Something behind it was "
        "waiting: an ICE DEMON. ('fight ice demon')", "bcyan", "bold")
    return True


HANDLERS["light"] = cmd_light

_SEALS = ("shadow", "blood", "ice", "smoke")


def cmd_ritual(p, arg):
    if p.location != "senntisten":
        say("There is no ritual to perform here.", "grey")
        return
    if _q(p, "temple_senntisten") == "complete":
        say("The seals are open. ('pray curses' and 'pray normal' change your prayer "
            "book here)", "grey")
        return
    short = [i for i in ("barrows icon", "frostenhorn") if not p.has(i)]
    if short:
        say("The altar needs two relics. Still missing: " + ", ".join(short) + ".", "byellow")
        return
    order = arg.lower().replace(",", " ").split()
    if not order:
        banner("The four seals", color="purple", line_color="bmagenta")
        say("  Touch the seals of blood, ice, shadow and smoke, each once.")
        say("  Blood follows directly after shadow.")
        say("  Ice is neither first nor last.")
        say("  Smoke is not first.")
        say("  'ritual blood ice shadow smoke' touches them in that order.", "grey")
        return
    if tuple(order) != _SEALS:
        say("The seals go dark. That is not the order.", "byellow")
        return
    for i in ("barrows icon", "frostenhorn"):
        p.take(i)
    p.quests["temple_senntisten"] = "complete"
    _complete_banner("The Temple at Senntisten")
    say("The altar opens onto somewhere without light, and something there looks back. "
        "You have learned the ANCIENT CURSES. 'pray curses' here, or at your own chapel "
        "altar, changes to them. 'pray normal' changes back.", "bmagenta", "bold")
    p.gain_xp("prayer", 10000)
    return True


HANDLERS["ritual"] = cmd_ritual

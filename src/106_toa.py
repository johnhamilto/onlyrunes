
# ===========================================================================
#  TOMBS OF AMASCUT: a raid with a difficulty the player sets
# ===========================================================================
# Bosses, thresholds, stats and invocation values follow Old School RuneScape,
# with hitpoints, damage and some defences lowered for a turn-based fight. Each boss runs a fixed cycle. Before
# a special it shows a sign (m["tell"]), and the player's next action answers it:
# the right word avoids the damage and costs the attack.
#
# p.raid  the raid in progress, or None: {inv, level, done, solved, puzzle, deaths,
#         points, kit}
# p.toa   {clears, best, inv}: raids finished, best level beaten, last invocations

# --- treasures -----------------------------------------------------------------
def _toa_items():
    fang = {"slot": "weapon", "astab": 105, "aslash": 75, "str": 103, "req": {"attack": 82}}
    add_item("osmumten's fang", 12_000_000, members=True, equip=fang)
    add_item("tumeken's shadow", 20_000_000, members=True, equip={
        "slot": "weapon", "amagic": 35, "dmagic": 20, "two_handed": True, "powered": 34, "rune_fed": True,
        "req": {"magic": 85}})
    for name, value, slot, stats in (
            ("masori mask", 6_000_000, "head", (12, 3, 4, 3, 6, 4, 2)),
            ("masori body", 14_000_000, "body", (43, 37, 35, 38, 25, 33, 4)),
            ("masori chaps", 10_000_000, "legs", (27, 26, 24, 29, 19, 22, 2))):
        keys = ("arange", "dstab", "dslash", "dcrush", "dmagic", "drange", "rstr")
        add_item(name, value, members=True, equip={
            "slot": slot, **dict(zip(keys, stats)), "req": {"ranged": 80, "defence": 30}})
    add_item("lightbearer", 3_000_000, members=True, equip={"slot": "ring"})
    add_item("elidinis' ward", 5_000_000, members=True, equip={
        "slot": "shield", "amagic": 25, "dmagic": 25, "mdmg": 3, "prayer": 4,
        "req": {"magic": 80}})
    for name, heal in (("honey locust", 20), ("ambrosia", 60)):
        add_item(name, 1, members=True, no_ge=True, heal=heal)


_toa_items()
EFFECT_NOTES.update({
    "osmumten's fang": "stabs roll for accuracy twice, and hit for 15% to 85% of your max",
    "tumeken's shadow": "triples the magic bonuses you wear, or four times inside the Tombs. "
                        "Each cast uses 2 soul runes and 5 chaos runes",
    "lightbearer": "special energy comes back twice as fast",
    "honey locust": "raid food. It turns to dust outside the Tombs",
    "ambrosia": "raid food. It also refills prayer and clears poison"})
SPECIAL_ATTACKS["osmumten's fang"] = {
    "name": "Eviscerate", "cost": 25, "hits": 1, "acc": 1.5, "dmg": 1.0,
    "desc": "+50% accuracy, and damage up to your full max hit"}
SHADOW_RUNES = {"soul rune": 2, "chaos rune": 5}
#: weight of each unique in the chest, out of 24
TOA_UNIQUES = {"osmumten's fang": 7, "lightbearer": 7, "elidinis' ward": 3, "masori mask": 2,
               "masori body": 2, "masori chaps": 2, "tumeken's shadow": 1}
_LOG_PAGES_TOA = "tombs of amascut"
PETS["the wardens"] = "tumeken's guardian"
add_item("tumeken's guardian", 1, members=True, no_ge=True)
EFFECT_NOTES["tumeken's guardian"] = "a pet from the wardens. 'pet guardian' lets it follow you"

# --- invocations -----------------------------------------------------------------
# name: (raid level, group, what it does). One per named group can be on.
INVOCATIONS = {
    "persistence": (10, "attempts", "five deaths end the raid"),
    "softcore run": (15, "attempts", "three deaths end the raid"),
    "hardcore run": (25, "attempts", "one death ends the raid"),
    "need some help": (15, "supplies", "two thirds of the supplies"),
    "need less help": (25, "supplies", "one third of the supplies"),
    "no help needed": (40, "supplies", "no supplies"),
    "pathseeker": (15, "path level", "path bosses hit 5% harder"),
    "pathfinder": (40, "path level", "path bosses hit 10% harder, with one attack fewer between specials"),
    "pathmaster": (50, "path level", "path bosses hit 15% harder, with one attack fewer between specials"),
    "quiet prayers": (20, "", "protection prayers stop 40% instead of half"),
    "deadly prayers": (20, "", "prayer drains by a fifth of the damage you take"),
    "on a diet": (15, "", "no food"),
    "dehydration": (30, "", "no brews"),
    "overly draining": (15, "", "special attacks use all your energy"),
    "lively larvae": (5, "", "Kephri's dark eggs hatch twice as many scarabs"),
    "medic": (15, "", "Kephri's swarm is half as tough again"),
    "aerial assault": (10, "", "Kephri's fireballs hit 20% harder"),
    "not just a head": (15, "", "Zebak's magic drinks blood and heals him"),
    "upset stomach": (15, "", "one more jug to clear Zebak's acid"),
    "stay vigilant": (15, "", "Akkha uses a special one attack sooner"),
    "feeling special": (20, "", "two more lights in Akkha's memory blast"),
    "shaking things up": (10, "", "Ba-Ba's slam hits a third harder"),
    "boulderdash": (10, "", "one more wave of Ba-Ba's boulders"),
    "ancient haste": (10, "", "the obelisk charges twice as fast"),
    "acceleration": (10, "", "more lightning in the Wardens' second phase"),
    "overclocked": (10, "", "the last Warden slams two turns in three"),
    "insanity": (50, "", "the last Warden slams every turn (needs overclocked)"),
}
TOA_ROOMS = ("toa_nexus", "toa_crondis", "toa_het", "toa_scabaras", "toa_apmeken",
             "toa_wardens", "toa_vault")
TOA_PATHS = {"crondis": "zebak", "het": "akkha", "scabaras": "kephri", "apmeken": "ba-ba"}
TOA_AUTO_CLEARS = 10
TOA_PACK = 28


def _toa(p):
    if not getattr(p, "toa", None):
        p.toa = {"clears": 0, "best": -1, "inv": []}
    return p.toa


def _raid(p):
    """The raid in progress. Being anywhere else ends it."""
    r = getattr(p, "raid", None)
    if r and p.location not in TOA_ROOMS:
        _end_raid(p)
        return None
    return r


def _end_raid(p):
    p.raid = None
    for i in ("honey locust", "ambrosia"):
        p.inventory.pop(i, None)


def _inv(p, name):
    r = getattr(p, "raid", None)
    return bool(r) and name in r["inv"]


def _raid_level(p):
    r = getattr(p, "raid", None)
    return r["level"] if r else 0


def _path_level(p):
    return next((n for n, i in enumerate(("pathseeker", "pathfinder", "pathmaster"), 1)
                 if _inv(p, i)), 0)


# ===========================================================================
#  THE FIGHT ENGINE
# ===========================================================================
def _toa_big(p, m, share, text):
    """Damage from a special you did not avoid: a share of your hitpoints."""
    dmg = max(1, int(p.max_hp * share * min(1.5, 1 + _raid_level(p) * 0.001)
                     * random.uniform(0.85, 1.15)))
    p.hp -= dmg
    print("  " + paint(f"{text} for {dmg}!", "bred", "bold") + "  "
          + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18))


def _toa_strike(p, m, style, mult, text, *frames):
    """An ordinary attack: rolls to hit, and protection prayers help."""
    if frames:
        _frames(*frames)
    kind = {"melee": "crush"}.get(style, style)
    roll = (m["attack"] + 9) * (m.get("abonus", 0) + 64)
    if random.random() >= _accuracy(roll, _player_def_roll(p, kind)):
        print("  " + paint(f"{text}. It misses.", "grey"))
        return 0
    dmg = random.randint(1, max(1, int(m["max_hit"] * mult)))
    if p.prayer_protects(style):
        dmg = int(dmg * (0.6 if _inv(p, "quiet prayers") else 0.5))
    p.hp -= dmg
    print("  " + paint(f"{text}: {dmg}.", "bred") + "  " + paint("HP ", "white")
          + bar_meter(max(p.hp, 0), p.max_hp, 18))
    if p.hp > 0:
        _player_recoil(p, m, dmg)
    return dmg


def _toa_tell(m, ask, choices, safe, bad, good="You avoid it."):
    """Show a sign. `choices` are (button, command); `safe` the commands that work,
    '' for anything that is not one of the choices."""
    m["tell"] = {"ask": ask, "choices": choices, "safe": safe, "bad": bad, "good": good}


def _toa_answer(p, m, tell):
    """What the player did about the sign. An auto-fight gets it right 85% of the
    time."""
    if getattr(p, "combat", None) is m:
        return m.pop("answer", "")
    wrong = [c for _l, c in tell["choices"] if c not in tell["safe"]] + (
        [] if "" in tell["safe"] else [""])
    return random.choice(list(tell["safe"]) if random.random() < 0.85 else wrong)


def _toa_resolve(p, m):
    """Settle the sign shown last turn. True if there was one."""
    tell = m.pop("tell", None)
    if not tell:
        return False
    if _toa_answer(p, m, tell) in tell["safe"]:
        say(tell["good"], "bgreen")
    else:
        tell["bad"](p, m)
    return True


def _toa_cue(m, style, text):
    """Say which style comes next, so that a prayer can be ready."""
    if m.get("hun_style") != style:
        m["hun_style"] = style
        say(text, "byellow")


def _toa_turn(p, m):
    before = p.hp
    _TOA_TURNS[m["toa"]](p, m)
    if m.get("bleed") and p.hp > 0:
        m["bleed"] -= 1
        p.hp -= 3
        print("  " + paint("You bleed for 3.", "bred"))
    lost = max(0, before - p.hp)
    if p.active_prayers:
        p.prayer_points -= p.prayer_drain()
    if lost and _inv(p, "deadly prayers"):
        p.prayer_points -= lost * 0.2
    if p.prayer_points <= 0:
        p.prayer_points = 0
        if p.active_prayers:
            p.active_prayers = []
            print("  " + paint("Your prayers flicker out (no prayer points).", "bmagenta"))
    return "died" if p.hp <= 0 else None


# --- your hits: guards, wards and thresholds -----------------------------------
_hit_before_toa = _resolve_player_hit


def _resolve_player_hit(p, m, acc_mult=1.0, dmg_mult=1.0):  # noqa: F811 (wraps prior)
    if not m.get("toa"):
        return _hit_before_toa(p, m, acc_mult, dmg_mult)
    before = m["cur"]
    r = _hit_before_toa(p, m, acc_mult, dmg_mult)
    m.pop("stunned", None)                  # nothing here can be frozen
    dealt = before - m["cur"]
    if r == "noattack" or dealt <= 0:
        m["cur"] = min(m["cur"], m["hp"])
        return r if r == "noattack" else None
    m["cur"] = before
    if m.get("guard") == p.style and not m.get("ward"):
        dealt = -(-dealt // 4)
        say(f"  {m['name'].title()} guards against {p.style}: only {dealt} gets through.", "grey")
    if m["toa"] == "kephri" and p.style == "magic" and "fire" in p.autocast:
        dealt = int(dealt * 1.4)
        say("  Fire burns through the shell.", "orange")
    if m.get("core"):
        dealt *= 2
    if m.get("stand"):
        m["stand"] -= 1
        say(f"  {m['stand']} more hits." if m["stand"] else "  The last hit.", "byellow")
        m["cur"] = 0 if not m["stand"] else m["cur"]
        return "won" if not m["stand"] else None
    if m.get("ward"):
        m["ward"] = max(0, m["ward"] - dealt)
        say(f"  {m['ward_name'].capitalize()}: " + (f"{m['ward']} left." if m["ward"]
                                                   else "gone."), "bcyan")
        if not m["ward"]:
            m["ward_ends"](p, m)
        return None
    m["cur"] -= dealt
    gates = m["gates"]
    if gates and m["cur"] <= gates[0][0] * m["hp"]:
        share, event = gates.pop(0)
        m["cur"] = max(1, int(share * m["hp"]))
        event(p, m)
        return None
    return "won" if m["cur"] <= 0 else None


def _toa_ward(m, share, name, ends):
    m.update(ward=max(8, int(m["hp"] * share)), ward_name=name, ward_ends=ends)


# --- Kephri: three rounds with a swarm between them ------------------------------
def _kephri_swarm(p, m):
    m.pop("tell", None)
    say("Kephri folds under her wings and calls her SWARM. It shields and heals her until "
        "it is gone!", "byellow", "bold")
    _frames((KEPHRI_WINGS, "orange"), (KEPHRI_WINGS, "byellow", "bold"),
            (KEPHRI_BROOD, "teal"), (KEPHRI_BROOD, "bcyan", "bold"), delay=0.2)
    _toa_ward(m, 0.18 * (1.5 if _inv(p, "medic") else 1), "the swarm", _kephri_back)


def _kephri_back(p, m):
    say("The swarm scatters and Kephri lands, exposed.", "bgreen", "bold")
    _frames((KEPHRI_BROOD, "grey", "dim"), (KEPHRI_WINGS, "orange"), (KEPHRI_ART, "byellow"))
    m["n"] = 0


def _kephri_dung(p, m):
    p.frozen = True
    _toa_big(p, m, 0.28, "The dung strike throws you across the room")


def _kephri_hatch(p, m):
    m["agile"] = 6 if _inv(p, "lively larvae") else 3
    say("The dark eggs split. Agile scarabs run at you!", "bred", "bold")


def _kephri_burst(p, m):
    _toa_big(p, m, 0.30, "The pale egg bursts")


def _kephri_turn(p, m):
    if m.get("agile"):
        m["agile"] -= 1
        bite = random.randint(2, 5)
        p.hp -= bite
        print("  " + paint(f"Agile scarabs bite for {bite}.", "bred"))
    if m.get("ward"):
        m["n"] = m.get("n", 0) + 1
        style = ("ranged", "magic", "melee")[m["n"] % 3]
        m["hun_style"] = ("ranged", "magic", "melee")[(m["n"] + 1) % 3]
        _toa_strike(p, m, style, 0.6, f"A {style} scarab strikes")
        heal = min(max(1, m["hp"] // 40), m["hp"] - m["cur"])
        m["cur"] += heal
        print("  " + paint(f"The swarm mends Kephri: +{heal}.", "bgreen"))
        return
    if _toa_resolve(p, m):
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % (4 - (_path_level(p) >= 2)):
        m["hun_style"] = "magic"
        _toa_strike(p, m, "magic", 1.2 if _inv(p, "aerial assault") else 1.0,
                    "A fireball lands on you", (FIREBALL1, "orange"),
                    (FIREBALL2, "orange", "bold"), (FIREBALL3, "bred", "bold"))
        return
    m["sp"] = m.get("sp", 0) + 1
    both = [("Sidestep", "sidestep"), ("Smash the egg", "smash"), ("Back away", "back")]
    if m["sp"] % 2:
        say("Flies begin to buzz around you. Kephri rears up and rolls something behind her.",
            "byellow", "bold")
        _frames((KEPHRI_ART, "orange"), (KEPHRI_WINGS, "orange", "bold"))
        _toa_tell(m, "Flies buzz around you", both, {"sidestep"}, _kephri_dung,
                  "The ball of dung rolls past.")
        return
    dark = random.random() < 0.5
    say("Kephri lays a ring of eggs. The one at your feet is "
        + ("DARK, and something moves in it." if dark else "PALE, and it swells."),
        "byellow", "bold")
    _frames((EGGS_ART, "grey"), (EGGS_ART, "purple" if dark else "bwhite", "bold"))
    _toa_tell(m, f"A {'dark' if dark else 'pale'} egg lies at your feet", both,
              {"smash"} if dark else {"back"}, _kephri_hatch if dark else _kephri_burst,
              "You smash it before it hatches." if dark else "It bursts behind you.")


# --- Akkha: three stances, a memory test, four shadows, a last stand ---------------
_AKKHA_CYCLE = ("melee", "ranged", "magic")
_AKKHA_WORDS = {"melee": "Akkha levels his SPEAR (melee), and guards against melee.",
                "ranged": "Akkha draws his BOW (ranged), and guards against ranged.",
                "magic": "Akkha raises his STAFF (magic), and guards against magic."}
_AKKHA_COLOR = {"melee": "bred", "ranged": "bgreen", "magic": "bblue"}


def _akkha_stance(m, style):
    m["guard"], m["autos"] = style, 0
    _frames((_akkha_art(style), "grey"), (_akkha_art(style), _AKKHA_COLOR[style], "bold"))
    _toa_cue(m, style, _AKKHA_WORDS[style])


def _akkha_shadow(p, m):
    m.pop("tell", None)
    say("Akkha steps back, and a SHADOW of him takes your blows!", "purple", "bold")
    _frames((_akkha_art(m["guard"]), "white"), (AKKHA_SHADOW, "purple"),
            (AKKHA_SHADOW, "bmagenta", "bold"), delay=0.2)
    _toa_ward(m, 0.06, "the shadow", _akkha_lit)


def _akkha_lit(p, m):
    say("The shadow tears. Akkha stands in the light again.", "bgreen", "bold")
    _frames((AKKHA_SHADOW, "purple", "dim"), (_akkha_art(m["guard"]), "bwhite"))


def _akkha_stand(p, m):
    m.pop("tell", None)
    m.update(cur=int(m["hp"] * 0.2), stand=3, guard=None)
    say("Akkha will not fall! He pours himself into light. THREE clean hits end it.",
        "gold", "bold")
    _frames((AKKHA_DEAD, "grey"), (_akkha_art("magic"), "byellow"),
            (_akkha_art("magic"), "bwhite", "bold"), delay=0.2)


def _akkha_memory(p, m):
    lights = [random.choice(SECTIONS)]
    while len(lights) < (6 if _inv(p, "feeling special") else 4):
        lights.append(random.choice([s for s in SECTIONS if s != lights[-1]]))
    ask = random.randrange(len(lights))
    nth = ("FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH")[ask]
    say("MEMORY BLAST. Akkha vanishes, and the floor lights up one section at a time. "
        "Watch.", "byellow", "bold")
    pairs = []
    for s in lights:
        pairs += [(_section_frame(s), "byellow", "bold"), (_section_frame(), "grey")]
    _frames(*pairs, delay=0.45, still="  Lights: " + ", ".join(lights))
    if not WEB:                         # no moving pictures here: spell it out
        say("  " + ", ".join(lights), "byellow")
    _toa_tell(m, f"Where did the {nth} light fall? Only that section is safe",
              [(s.capitalize(), f"stand {s}") for s in SECTIONS], {f"stand {lights[ask]}"},
              lambda p, m: _toa_big(p, m, 0.42, f"The blast takes every section but the {lights[ask]}"),
              f"The {lights[ask]} stays dark, and you are standing in it.")


def _akkha_orbs(p, m):
    say("White orbs gather at your heels. They burst when you MOVE.", "byellow", "bold")
    _frames((ORBS1, "grey"), (ORBS2, "bwhite"), (ORBS1, "bwhite", "bold"))
    _toa_tell(m, "Orbs wait for you to move", [("Step away", "step"), ("Dodge", "sidestep")],
              {""}, lambda p, m: (_frames((ORBS3, "bwhite", "bold")),
                                  _toa_big(p, m, 0.30, "The orbs burst around you")),
              "You hold your ground, and the orbs fade.")


def _akkha_turn(p, m):
    if m.get("stand"):
        m["hun_style"] = "magic"
        hit = min(25, random.randint(4, 14) + _raid_level(p) // 40)
        _frames((ORBS1, "bwhite"), (ORBS3, "bwhite", "bold"))
        if random.random() < 0.7:
            p.hp -= hit
            print("  " + paint(f"A white orb strikes for {hit}.", "bred") + "  "
                  + paint("HP ", "white") + bar_meter(max(p.hp, 0), p.max_hp, 18))
        else:
            print("  " + paint("The orbs fly wide.", "grey"))
        return
    if not m.get("shown"):
        m["shown"] = True
        _akkha_stance(m, "melee")
    if _toa_resolve(p, m):
        _akkha_stance(m, _AKKHA_CYCLE[(_AKKHA_CYCLE.index(m["guard"]) + 1) % 3])
        return
    limit = 6 - _inv(p, "stay vigilant") - (_path_level(p) >= 2)
    if m["autos"] < limit or m.get("ward"):
        m["autos"] += 1
        style = m["guard"]
        _toa_strike(p, m, style, 1.0, {
            "melee": "Akkha's spear sweeps low", "ranged": "Akkha's arrow flies",
            "magic": "Akkha's staff cracks with light"}[style])
        return
    m["sp"] = m.get("sp", 0) + 1
    (_akkha_memory if m["sp"] % 2 else _akkha_orbs)(p, m)


# --- Ba-Ba: slam, rockfall, sarcophagus, and boulders down the slope -----------------
_BABA_MOVES = [("Back away", "back"), ("Take cover", "cover"), ("Hit the baboon", "baboon")]


def _lanes_tell(p, m, lanes, thing, share, text, good):
    safe = random.randint(1, lanes)
    color = {"boulder": "brown", "wave": "bblue", "bolt": "bred"}[thing]
    _frames(*[(f, color, "bold") for f in _lane_frames(lanes, safe, thing)], delay=0.22)
    _toa_tell(m, "Which lane is open?", [(f"Lane {n}", f"lane {n}") for n in range(1, lanes + 1)],
              {f"lane {safe}"}, lambda p, m: _toa_big(p, m, share, text), good)


def _baba_slope(p, m):
    m.pop("tell", None)
    m["rolls"] = 2 + _inv(p, "boulderdash")
    say("Ba-Ba throws you to the bottom of the slope, and climbs to the top. BOULDERS!",
        "byellow", "bold")
    _frames((BABA_RAISED, "orange"), (BABA_SLAM, "bred", "bold"), delay=0.25)


def _baba_turn(p, m):
    settled = _toa_resolve(p, m)
    if p.hp <= 0:
        return
    if m.get("rolls"):
        m["rolls"] -= 1
        say("Boulders come down the slope. One lane is open.", "byellow", "bold")
        _lanes_tell(p, m, 4, "boulder", 0.34, "A boulder rolls over you", "The boulders thunder past.")
        return
    if settled:
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % (3 - (_path_level(p) >= 2)):
        m["hun_style"] = "melee"
        _toa_strike(p, m, "melee", 1.0, "Ba-Ba swings a fist",
                    (BABA_ART, "brown"), (BABA_THROW, "orange"))
        return
    kind = m["sp"] = (m.get("sp", -1) + 1) % 3
    if kind == 0:
        hard = 0.45 if _inv(p, "shaking things up") else 0.34
        _frames((BABA_ART, "brown"), (BABA_RAISED, "orange", "bold"), delay=0.25)
        say("Ba-Ba lifts both fists over her head. A cross of shadow spreads around her feet.",
            "byellow", "bold")
        _toa_tell(m, "Both fists are up", _BABA_MOVES, {"back"},
                  lambda p, m: (_frames((BABA_SLAM, "bred", "bold")),
                                _toa_big(p, m, hard, "The shockwave hits you")),
                  "The floor cracks where you stood.")
    elif kind == 1:
        _frames((BABA_ART, "brown"), (BABA_THROW, "orange", "bold"), delay=0.25)
        say("Dust falls from the roof, and Ba-Ba weighs a rock in one hand. Rubble lies all "
            "around you.", "byellow", "bold")
        _toa_tell(m, "A rock is about to fly", _BABA_MOVES, {"cover"},
                  lambda p, m: _toa_big(p, m, 0.30, "The rock hits you"),
                  "The rock breaks on the rubble in front of you.")
    else:
        _frames((SARCOPHAGUS_ART, "gold"), (SARCOPHAGUS_ART, "bred", "bold"), delay=0.25)
        say("A baboon pulls at the lid of a sarcophagus by the wall. Something glows inside.",
            "byellow", "bold")
        _toa_tell(m, "A baboon is opening a sarcophagus", _BABA_MOVES, {"baboon"},
                  lambda p, m: _toa_big(p, m, 0.32, "The sarcophagus opens and burns you"),
                  "The baboon drops the lid and runs.")


# --- Zebak: spit, jaws, tidal waves and a roar -------------------------------------------
def _zebak_special(p, m):
    m.pop("tell", None)
    m["sp"] = m.get("sp", 0) + 1
    if m["sp"] % 2:
        need = 2 + _inv(p, "upset stomach")
        m["roar"] = {"left": need + 1, "need": need, "jugs": 0, "new": True}
        say(f"Zebak spits ACID over the floor behind three standing stones, and begins to "
            f"breathe in. Roll {need} jugs to wash the acid away, then hide behind a stone "
            "before he ROARS.", "byellow", "bold")
        _frames((ZEBAK_ART, "green"), (ZEBAK_OPEN, "bgreen", "bold"), delay=0.25)
        _zebak_ask(m)
    else:
        m["waves"] = 2 + (_path_level(p) >= 2)
        say("Zebak slams the water with his tail. TIDAL WAVES!", "bblue", "bold")
        _frames((ZEBAK_ART, "bblue"), (ZEBAK_OPEN, "bcyan", "bold"), delay=0.25)


def _zebak_ask(m):
    r = m["roar"]
    left = r["need"] - r["jugs"]
    m["tell"] = {"ask": f"He roars in {r['left']}. "
                        + (f"Acid left: {left}" if left > 0 else "The ground behind the stone is clean"),
                 "choices": [("Roll a jug", "jug"), ("Hide", "hide")], "safe": {"jug", "hide"},
                 "bad": None, "good": ""}


def _zebak_roar(p, m):
    """One turn of the countdown. The last turn is the roar."""
    r, tell = m["roar"], m.pop("tell", None)
    if getattr(p, "combat", None) is m:
        did = m.pop("answer", "")
    else:
        did = "" if random.random() < 0.06 else "jug" if r["jugs"] < r["need"] else "hide"
    if did == "jug":
        r["jugs"] += 1
        say("The jug bursts on a stone, and water washes the acid away.", "bcyan")
    r["left"] -= 1
    if r["left"] > 0:
        say(f"Zebak's chest swells. He roars in {r['left']}.", "byellow")
        return _zebak_ask(m)
    m["roar"] = None
    _frames((ZEBAK_OPEN, "bgreen"), (ZEBAK_ROAR, "byellow"), (ZEBAK_ROAR, "bred", "bold"), delay=0.2)
    if did != "hide":
        _toa_big(p, m, 0.60, "The ROAR throws you against the wall")
    elif r["jugs"] < r["need"]:
        p.poison = max(getattr(p, "poison", 0), 4)
        _toa_big(p, m, 0.22 * (r["need"] - r["jugs"]), "You hide in the acid, and it burns")
    else:
        say("The roar breaks around the stone. You are safe behind it.", "bgreen", "bold")


def _zebak_turn(p, m):
    if m.get("roar"):
        # it begins during your hit: his first turn only breathes in
        return None if m["roar"].pop("new", False) else _zebak_roar(p, m)
    settled = _toa_resolve(p, m)
    if p.hp <= 0:
        return
    if m.get("waves"):
        m["waves"] -= 1
        say("A wall of water crosses the room, with one gap in it.", "bblue", "bold")
        _lanes_tell(p, m, 3, "wave", 0.28, "The wave drags you under", "You slip through the gap.")
        return
    if settled:
        return
    m["n"] = m.get("n", 0) + 1
    if m["n"] % 4 == 0:
        say("Zebak opens his jaws wide and leans in.", "byellow", "bold")
        _frames((ZEBAK_ART, "green"), (ZEBAK_OPEN, "bred", "bold"), delay=0.25)

        def bitten(p, m):
            m["bleed"] = 4
            _toa_big(p, m, 0.30, "The jaws close on you. You are bleeding")
        _toa_tell(m, "The jaws are open", [("Back away", "back"), ("Take cover", "cover")],
                  {"back"}, bitten, "The jaws snap shut on air.")
        return
    style = m.get("hun_style") if m.get("hun_style") in ("magic", "ranged") else "magic"
    rage = m["cur"] < m["hp"] * 0.25
    for n in range(1 + (rage and random.random() < 0.6)):
        dealt = _toa_strike(p, m, style, 0.75 if rage else 1.0, {
            "magic": "A clay pot bursts into red orbs", "ranged": "A rock splinters over you"}[style],
            (ZEBAK_ART, "green"), (ZEBAK_OPEN, "bred" if style == "magic" else "brown", "bold"))
        if dealt and style == "magic" and _inv(p, "not just a head"):
            m["cur"] = min(m["hp"], m["cur"] + dealt)
            print("  " + paint(f"Your blood heals him for {dealt}.", "bred"))
        if p.hp <= 0:
            return
    if random.random() < 0.4:
        other = "ranged" if style == "magic" else "magic"
        _toa_cue(m, other, "Zebak rolls a red POT between his teeth (magic)." if other == "magic"
                 else "Zebak crunches a ROCK between his teeth (ranged).")


# --- the Wardens: obelisk, first warden and core, second warden ------------------------------
_SLAMS = ("left", "right", "middle")
_SLAM_ART = {"left": WARDEN_LEFT, "right": WARDEN_RIGHT, "middle": WARDEN_BOTH}


def _wardens_wake(p, m):
    m.update(stage="first", n=0, guard="melee", hun_style="ranged")
    m["max_hit"] = int(m["max_hit"] * (1 + min(0.25, m.get("charge", 0) * 0.01)))
    say("The obelisk goes dark, and the first WARDEN stands up. The longer it charged, the "
        "harder this one hits.", "gold", "bold")
    _frames((OBELISK_ART, "grey"), (WARDEN_ART, "grey"), (WARDEN_ART, "gold", "bold"), delay=0.25)


def _wardens_core(p, m):
    m.pop("tell", None)
    m.update(core=5, guard=None, held=m["defence"], defence=-9)
    say("The Warden falls to its knees and its CORE comes loose. Every blow lands, for "
        "double damage. Break it before it goes back!", "bcyan", "bold")
    _frames((WARDEN_ART, "gold"), (WARDEN_CORE, "gold"), (WARDEN_CORE, "bcyan", "bold"), delay=0.25)
    _toa_ward(m, 0.12, "the core", _wardens_last)


def _wardens_last(p, m):
    m.update(core=0, defence=m.pop("held"), stage="last", n=0, slam=0, pos="middle", guard=None)
    m["always"] = [("Go left", "left"), ("Go middle", "middle"), ("Go right", "right")]
    say("The core breaks, and the second WARDEN wakes. Its fists come down in the same order "
        "every time. You are standing in the MIDDLE.", "gold", "bold")
    _frames((WARDEN_DEAD, "grey"), (WARDEN_ART, "purple"), (WARDEN_ART, "bmagenta", "bold"), delay=0.25)
    _warden_raises(m)


def _warden_raises(m):
    zone = _SLAMS[m["slam"] % 3]
    _frames((WARDEN_ART, "bmagenta"), (_SLAM_ART[zone], "bmagenta", "bold"), delay=0.2)


def _wardens_siphon(p, m):
    m["siphon"] = {"left": 3, "need": 2, "new": True}
    say("Three ENERGY SIPHONS rise from the floor and pull at the light in you. Smash two of "
        "them in three turns!", "byellow", "bold")
    _frames((SIPHON_ART, "purple"), (SIPHON_ART, "bmagenta", "bold"), delay=0.25)
    _siphon_ask(m)


def _siphon_ask(m):
    s = m["siphon"]
    m["tell"] = {"ask": f"Smash {s['need']} more in {s['left']} turn{'s' * (s['left'] > 1)}",
                 "choices": [("Smash a siphon", "smash")], "safe": {"smash"}, "bad": None, "good": ""}


def _wardens_rage(p, m):
    m.pop("tell", None)
    m.update(stage="storm", pos=None, cur=min(m["hp"], m["cur"] + m["hp"] // 5), always=[])
    say("The Warden will not lie down. It drinks the last of the light, and RED LIGHTNING "
        "tears up the floor!", "bred", "bold")
    _frames((WARDEN_ART, "bmagenta"), (WARDEN_BOTH, "bred"), (WARDEN_BOTH, "bred", "bold"), delay=0.2)


def _bolts(p, m):
    say("Lines of lightning crawl across the floor.", "byellow", "bold")
    _lanes_tell(p, m, 3, "bolt", 0.30, "Lightning burns you", "The lightning runs past on both sides.")


def _phantom(p, m, mult=1.0):
    style = m.get("hun_style") if m.get("hun_style") in ("ranged", "magic") else "ranged"
    _toa_strike(p, m, style, mult, "A bolt of divine light" if style == "magic"
                else "A stone fist breaks off and flies")
    if random.random() < 0.35:
        other = "ranged" if style == "magic" else "magic"
        _toa_cue(m, other, "The Warden's eyes glow (magic)." if other == "magic"
                 else "The Warden's fists loosen (ranged).")


def _wardens_turn(p, m):
    stage = m.get("stage", "obelisk")
    m["n"] = m.get("n", 0) + 1
    if stage == "obelisk":
        m["charge"] = m.get("charge", 0) + 1 + _inv(p, "ancient haste")
        m["hun_style"] = "magic"
        _toa_strike(p, m, "magic", 0.6, "The obelisk throws a spark",
                    (OBELISK_ART, "gold"), (OBELISK_ART, "bcyan", "bold"))
        return
    if m.get("core"):
        m["core"] -= 1
        if m["core"]:
            say(f"The core drifts back. {m['core']} turns left.", "byellow")
            return
        m.update(ward=0, defence=m.pop("held"), guard="melee", n=0,
                 cur=min(m["hp"], m["cur"] + int(m["hp"] * 0.05)))
        m["gates"].insert(0, (0.55, _wardens_core))
        say("The core slides home, and the Warden rises again.", "bred", "bold")
        return
    if m.get("siphon"):
        if m["siphon"].pop("new", False):
            return
        s, _t = m["siphon"], m.pop("tell", None)
        did = m.pop("answer", "") if getattr(p, "combat", None) is m else (
            "smash" if random.random() < 0.85 else "")
        s["left"] -= 1
        if did == "smash":
            s["need"] -= 1
            say("A siphon shatters.", "bcyan")
        if s["need"] <= 0:
            m["siphon"] = None
            say("The pull stops.", "bgreen", "bold")
        elif s["left"] <= 0:
            m["siphon"] = None
            m["cur"] = min(m["hp"], m["cur"] + m["hp"] // 25)
            _toa_big(p, m, 0.45, "The siphons drink your light")
        else:
            _siphon_ask(m)
        return
    settled = _toa_resolve(p, m)
    if p.hp <= 0:
        return
    if stage == "storm":
        if settled:                         # a gap between bolts to strike in
            _phantom(p, m)
        else:
            _bolts(p, m)
        return
    if stage == "first":
        if settled:
            return
        if m["n"] % 5 == 0:
            m["guard"] = _AKKHA_CYCLE[(_AKKHA_CYCLE.index(m["guard"]) + 1) % 3]
            say(f"The Warden's shield turns. It now guards against {m['guard'].upper()}.", "byellow")
        if m["n"] % (2 if _inv(p, "acceleration") else 3) == 0:
            _bolts(p, m)
        else:
            _phantom(p, m)
        return
    # the last warden: a slam on a fixed cycle, and light between slams
    if getattr(p, "combat", None) is m:
        went = m.pop("answer", "")
        if went in _SLAMS:
            m["pos"] = went
            say(f"You run to the {went}.", "bcyan")
    every = m["n"] % 3 if _inv(p, "overclocked") else m["n"] % 2
    if not (_inv(p, "insanity") or every):
        return _phantom(p, m)
    zone = _SLAMS[m["slam"] % 3]
    m["slam"] += 1
    if getattr(p, "combat", None) is not m and random.random() < 0.85:
        m["pos"] = next(z for z in _SLAMS if z != zone)
    if m["pos"] == zone:
        _toa_big(p, m, 0.40, f"The fist comes down on the {zone}, on YOU,")
    else:
        say(f"The fist comes down on the {zone}. You are in the {m['pos']}.", "bgreen")
    _warden_raises(m)


_TOA_TURNS = {"kephri": _kephri_turn, "akkha": _akkha_turn, "ba-ba": _baba_turn,
              "zebak": _zebak_turn, "the wardens": _wardens_turn}
_TOA_GATES = {
    "kephri": [(2 / 3, _kephri_swarm), (1 / 3, _kephri_swarm)],
    "akkha": [(x, _akkha_shadow) for x in (0.8, 0.6, 0.4, 0.2)] + [(0, _akkha_stand)],
    "ba-ba": [(0.66, _baba_slope), (0.33, _baba_slope)],
    "zebak": [(x, _zebak_special) for x in (0.85, 0.70, 0.55, 0.40)],
    "the wardens": [(0.82, _wardens_wake), (0.55, _wardens_core), (0.42, _wardens_siphon),
                    (0.28, _wardens_siphon), (0.14, _wardens_siphon), (0.05, _wardens_rage)],
}


def _toa_bosses():
    # hp, attack, max hit, combat level, defence, bonuses: stab slash crush magic ranged
    for name, hp, att, hit, cb, dfn, bonus, weak in (
            ("kephri", 200, 130, 17, 341, 80, (60, 160, 100, 160, 200), "stab"),
            ("akkha", 200, 135, 18, 337, 80, (90, 90, 90, 90, 90), "stab"),
            ("ba-ba", 200, 140, 19, 359, 80, (80, 140, 200, 220, 160), "stab"),
            ("zebak", 240, 140, 17, 371, 70, (130, 130, 200, 160, 90), "ranged"),
            ("the wardens", 400, 150, 18, 489, 100, (100, 100, 100, 100, 100), "stab")):
        _add_mob(name, {"abonus": 70, "atktype": ["magic"], "att": att, "cb": cb, "def": dfn,
                        "hp": hp, "maxhit": hit, "str": att, "weak": weak,
                        **dict(zip(("dstab", "dslash", "dcrush", "dmagic", "drange"), bonus))},
                 [], members=True)
        MONSTERS[name].update(boss=True, rank="boss", toa=name)
        _BOSSES.add(name)
        BOSS_TURN[name] = _toa_turn
    art = {"kephri": (KEPHRI_ART, KEPHRI_WINGS, KEPHRI_DEAD, "byellow"),
           "akkha": (_akkha_art("melee"), _akkha_art("magic"), AKKHA_DEAD, "gold"),
           "ba-ba": (BABA_ART, BABA_RAISED, BABA_DEAD, "orange"),
           "zebak": (ZEBAK_ART, ZEBAK_OPEN, ZEBAK_DEAD, "bgreen"),
           "the wardens": (OBELISK_ART, WARDEN_ART, WARDEN_DEAD, "gold")}
    for name, (calm, wild, dead, color) in art.items():
        MONSTER_ART[name] = calm
        BOSS_INTRO[name] = lambda _n, c=calm, w=wild, col=color: _fx(
            (c, "grey", "dim"), (c, "grey"), (c, col), (w, col, "bold"), (c, col, "bold"))
        BOSS_DEATH[name] = lambda _n, w=wild, d=dead, col=color: _fx(
            (w, "bred", "bold"), (w, "white"), (d, col), (d, "grey"), (d, "grey", "dim"))


_toa_bosses()
_new_monster_plain = _new_monster


def _new_monster(mname):                            # noqa: F811 (wraps prior)
    m = _new_monster_plain(mname)
    if m.get("toa"):
        m["gates"] = list(_TOA_GATES[m["toa"]])
        lvl = _TOA_NOW[0]
        f = 1 + lvl * 0.002     # gentler than Old School, which adds 2% for every 5 levels
        path = 1 + 0.05 * _TOA_NOW[1] * (mname != "the wardens")
        m["hp"] = m["cur"] = int(m["hp"] * f)
        m["attack"], m["defence"] = int(m["attack"] * f), int(m["defence"] * f)
        m["max_hit"] = int(m["max_hit"] * min(2.5, f) * path)
        m["hun_style"] = "melee" if mname == "ba-ba" else "magic"
        if mname == "akkha":
            m["guard"] = "melee"
    return m


_TOA_NOW = [0, 0]       # raid level and path level for the monster being made


def _toa_set(p):
    _TOA_NOW[:] = [_raid_level(p), _path_level(p)]


# --- the fight around it: answers, buttons, rules --------------------------------------
def _toa_accept(p, m, raw):
    """In a manual fight: is this one of the answers on offer? Remember it."""
    word = " ".join(raw.lower().split())
    offers = (m.get("tell") or {}).get("choices", []) + (m.get("always") or [])
    if not any(word == c for _l, c in offers):
        return False
    m["answer"] = word
    return True


_prompt_before_toa = _combat_prompt


def _combat_prompt(p):                              # noqa: F811 (wraps prior)
    _prompt_before_toa(p)
    m = p.combat
    if not m or not m.get("toa"):
        return
    tell = m.get("tell")
    if m.get("ward"):
        print("  " + paint(f"{m['ward_name'].capitalize()}: ", "white")
              + paint(f"{m['ward']} hitpoints", "bcyan"))
    if m.get("pos"):
        print("  " + paint(f"You are in the {m['pos']}.", "white"))
    if tell:
        print("  " + paint(f"» {tell['ask']}: ", "byellow", "bold")
              + paint(" · ".join(c for _l, c in tell["choices"]), "bwhite"))
    elif m.get("always"):
        print("  " + paint("Move: " + " · ".join(c for _l, c in m["always"]), "grey"))


def _toa_fight_buttons(m):
    return [{"label": label, "cmd": c}
            for label, c in (m.get("tell") or {}).get("choices", []) + (
                [] if m.get("siphon") else m.get("always") or [])]


_start_combat_plain = _start_combat


def _start_combat(p, mname):                        # noqa: F811 (wraps prior)
    _toa_set(p)
    return _start_combat_plain(p, mname)


_fight_auto_before_toa = fight_auto


def fight_auto(p, mname, ate=None):                 # noqa: F811 (wraps prior)
    _toa_set(p)
    return _fight_auto_before_toa(p, mname, ate)


_auto_block_plain = _boss_auto_block


def _boss_auto_block(p, boss):                      # noqa: F811 (wraps prior)
    if not MONSTERS[boss].get("toa"):
        return _auto_block_plain(p, boss)
    t = _toa(p)
    if t["clears"] < TOA_AUTO_CLEARS:
        return (f"it can't be auto-fought until you have finished the raid {TOA_AUTO_CLEARS} "
                f"times ({t['clears']}/{TOA_AUTO_CLEARS})")
    if _raid_level(p) > t["best"]:
        return f"auto-fights only work up to the raid level you have beaten ({t['best']})"
    if not _owns(p, "auto boss"):
        return "it can't be auto-fought without the AUTO BOSS unlock from Vannaka in Edgeville"
    return None


_foods_plain = _foods


def _foods(p):                                      # noqa: F811 (wraps prior)
    food = _foods_plain(p)
    if getattr(p, "raid", None):
        food = [i for i in food if not _inv(p, "dehydration" if i == "saradomin brew"
                                            else "on a diet")]
    return food


_eat_plain = cmd_eat


def cmd_eat(p, arg):                                # noqa: F811 (wraps prior)
    if _raid(p) and (_inv(p, "on a diet") or _inv(p, "dehydration")):
        want = arg.strip().lower()
        held = [i for i in _foods_plain(p) if want in i]
        if held and not [i for i in _foods(p) if want in i]:
            say("Your invocations forbid that.", "byellow")
            return
    ambrosia = p.count("ambrosia")
    r = _eat_plain(p, arg)
    if p.count("ambrosia") < ambrosia:
        p.prayer_points, p.poison = p.prayer_max(), 0
        say("The ambrosia clears your head. Prayer is full again.", "bmagenta")
    return r


for _v in [v for v, f in HANDLERS.items() if f is _eat_plain]:
    HANDLERS[_v] = cmd_eat
_drink_plain = cmd_drink


def cmd_drink(p, arg):                              # noqa: F811 (wraps prior)
    if _raid(p) and _inv(p, "dehydration") and "brew" in (arg or "").lower():
        say("Your invocations forbid that.", "byellow")
        return
    return _drink_plain(p, arg)


for _v in [v for v, f in HANDLERS.items() if f is _drink_plain]:
    HANDLERS[_v] = cmd_drink
_spec_cost_plain = _spec_cost


def _spec_cost(p, sp):                              # noqa: F811 (wraps prior)
    return 100 if _inv(p, "overly draining") else _spec_cost_plain(p, sp)


_ring_of_life_plain = _ring_of_life


def _ring_of_life(p):                               # noqa: F811 (wraps prior)
    return False if _raid(p) else _ring_of_life_plain(p)


_death_plain = _handle_death


def _handle_death(p):                               # noqa: F811 (wraps prior)
    r = _raid(p)
    if not r or getattr(p, "god", False):
        return _death_plain(p)
    p.combat = None
    _clear_status(p)
    p.stat_drain = {}
    r["deaths"] += 1
    r["points"] = int(r["points"] * 0.8)
    p.hp, p.prayer_points = p.max_hp, max(p.prayer_points, p.prayer_max() // 2)
    show_art(ART_DEATH, "bred")
    limit = next((n for i, n in (("persistence", 5), ("softcore run", 3), ("hardcore run", 1))
                  if i in r["inv"]), None)
    if limit and r["deaths"] >= limit:
        _end_raid(p)
        p.location = "toa_lobby"
        banner("THE RAID IS OVER", color="bred", line_color="red")
        say(f"{r['deaths']} deaths was your limit. The Tombs put you outside, with your things.",
            "byellow")
    else:
        p.location = "toa_nexus"
        banner("YOU HAVE DIED", color="bred", line_color="red")
        say("You wake in the nexus with your things. What you finished stays finished, and "
            "the boss is whole again. (-20% points"
            + (f", death {r['deaths']} of {limit}" if limit else "") + ")", "grey")


# ===========================================================================
#  THE CHALLENGES: one logic puzzle on each path, new every raid
# ===========================================================================
_DIRS = {"e": (0, 1), "w": (0, -1), "n": (-1, 0), "s": (1, 0)}
_BOUNCE = {"/": {"e": "n", "n": "e", "w": "s", "s": "w"},
           "\\": {"e": "s", "s": "e", "w": "n", "n": "w"}}


def _light_path(z):
    """Follow Het's beam: ([(row, col, direction)], where it leaves)."""
    row, col, d, seen = z["row"], 0, "e", []
    spots = {tuple(v[:2]): v[2] for v in z["mirrors"].values()}
    while 0 <= row < 5 and 0 <= col < 5 and len(seen) < 60:
        seen.append((row, col, d))
        if (row, col) in spots:
            d = _BOUNCE[spots[row, col]][d]
        row, col = row + _DIRS[d][0], col + _DIRS[d][1]
    return seen, [row, col]


def _new_light():
    while True:
        cells = random.sample([(r, c) for r in range(5) for c in range(5)], 6)
        z = {"row": random.randrange(5), "mirrors": {
            n: [r, c, random.choice("/\\")] for n, (r, c) in zip("abcdef", cells)}}
        path, end = _light_path(z)
        hit = {n for n, v in z["mirrors"].items() if any(tuple(v[:2]) == s[:2] for s in path)}
        if len(hit) < 4 or end == [z["row"], -1]:
            continue
        z["seal"] = end
        for n in random.sample(sorted(hit), random.choice((2, 3))):
            z["mirrors"][n][2] = "/" if z["mirrors"][n][2] == "\\" else "\\"
        if _light_path(z)[1] != z["seal"]:
            return z


def _show_light(p, z):
    path, _end = _light_path(z)
    lit = {(r, c): "-" if d in "ew" else "|" for r, c, d in path}
    marks = {tuple(v[:2]): (v[2], n) for n, v in z["mirrors"].items()}
    seal = tuple(z["seal"])
    say("  Light enters from the left and turns at each mirror. Send it to the seal (O).", "white")
    for r in range(-1, 6):
        line = ""
        for c in range(-1, 6):
            if (r, c) == seal:
                line += paint(" O  ", "gold", "bold")
            elif r in (-1, 5) or c in (-1, 5):
                line += paint(" => " if (r, c) == (z["row"], -1) else "    ", "byellow")
            elif (r, c) in marks:
                glass, n = marks[r, c]
                line += paint(f" {glass}{n.upper()} ", "bcyan" if (r, c) in lit else "white", "bold")
            else:
                line += paint(f" {lit.get((r, c), '.')}  ", "byellow" if (r, c) in lit else "grey")
        if line.strip():
            print("    " + line)
    say("  'turn a' turns mirror A.", "grey")


_WATER_SETS = ((3, 5, (1, 2, 4)), (4, 7, (1, 2, 3, 5, 6)), (5, 8, (1, 2, 3, 4, 6, 7)),
               (5, 7, (1, 2, 3, 4, 6)), (3, 8, (1, 2, 4, 5, 6, 7)))


def _new_water():
    small, big, goals = random.choice(_WATER_SETS)
    return {"size": {"small": small, "big": big}, "has": {"small": 0, "big": 0},
            "goal": random.choice(goals)}


def _show_water(p, z):
    say(f"  The palm of Crondis needs exactly {z['goal']} measures, all in one jar.", "white")
    for jar in ("small", "big"):
        full = z["has"][jar]
        print(f"    {jar:6} " + paint("[" + "~" * full + "." * (z["size"][jar] - full) + "]", "bblue")
              + f" {full}/{z['size'][jar]}")
    say("  'fill small', 'empty big', 'pour small' (into the other jar), then 'water'.", "grey")


def _new_tiles():
    z = {"lit": [True] * 9}
    for n in random.sample(range(9), random.randint(3, 5)):
        _press(z, n)
    return z if not all(z["lit"]) else _new_tiles()


def _press(z, n):
    r, c = divmod(n, 3)
    for rr, cc in ((r, c), (r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
        if 0 <= rr < 3 and 0 <= cc < 3:
            z["lit"][rr * 3 + cc] = not z["lit"][rr * 3 + cc]


def _show_tiles(p, z):
    say("  Light all nine tiles. A tile changes itself and the ones beside it.", "white")
    for r in range(3):
        print("    " + " ".join(paint(f"[{'*' if z['lit'][r * 3 + c] else ' '}{r * 3 + c + 1}]",
                                      "byellow" if z["lit"][r * 3 + c] else "grey")
                                for c in range(3)))
    say("  'press 5' steps on tile 5.", "grey")


_BABOONS = ("red", "grey", "gold")


def _baboon_says(kind, who, speaker):
    if kind == "lies":
        return f"The {who} one is lying."
    subject = "I am" if who == speaker else f"The {who} one is"
    return subject + (" cursed." if kind == "is" else " not cursed.")


def _baboon_worlds(z):
    """Which baboon can be cursed, if exactly one of them tells the truth?"""
    out = []
    for cursed in _BABOONS:
        for honest in _BABOONS:
            truth = {s: (w == cursed) if k == "is" else (w != cursed) if k == "not" else w != honest
                     for s, (k, w) in z["said"].items()}
            if all(truth[s] == (s == honest) for s in _BABOONS):
                out.append(cursed)
    return out


def _new_baboons():
    while True:
        z = {"said": {s: [k := random.choice(("is", "not", "lies")), random.choice(
            [b for b in _BABOONS if k != "lies" or b != s])] for s in _BABOONS}}
        if len(set(_baboon_worlds(z))) == 1 and len({tuple(v) for v in z["said"].values()}) == 3:
            return z


def _show_baboons(p, z):
    say("  Apmeken's sight shows you three baboons. One is cursed. Exactly ONE of the three "
        "tells the truth.", "white")
    for s, (k, w) in z["said"].items():
        print("    " + paint(f"{s:5}", {"red": "bred", "grey": "white", "gold": "gold"}[s], "bold")
              + f" \"{_baboon_says(k, w, s)}\"")
    say("  'accuse red' names the cursed one. A wrong answer hurts.", "grey")


TOA_PUZZLES = {"het": (_new_light, _show_light), "crondis": (_new_water, _show_water),
               "scabaras": (_new_tiles, _show_tiles), "apmeken": (_new_baboons, _show_baboons)}


def _toa_path(p):
    return p.location[4:] if p.location[4:] in TOA_PATHS and p.location.startswith("toa_") else None


def _puzzle(p):
    """(path, puzzle) if there is an unsolved one here."""
    r, path = _raid(p), _toa_path(p)
    if not r or not path or path in r["solved"]:
        return None, None
    if path not in r["puzzle"]:
        r["puzzle"][path] = TOA_PUZZLES[path][0]()
    return path, r["puzzle"][path]


def _puzzle_shown(p):
    path, z = _puzzle(p)
    if path:
        banner(f"The Path of {path.capitalize()}", color="gold", line_color="brown")
        TOA_PUZZLES[path][1](p, z)
        if _toa(p)["clears"] >= TOA_AUTO_CLEARS:
            say("  You know these tombs now: 'solve' does it for you.", "grey")


def _puzzle_done(p, path):
    r = p.raid
    r["solved"].append(path)
    r["puzzle"].pop(path, None)
    r["points"] += 500
    say(f"The way opens. {TOA_PATHS[path].title()} is waiting. ('fight {TOA_PATHS[path]}')",
        "bgreen", "bold")
    return True


def cmd_toa_puzzle(verb):
    def command(p, arg):
        path, z = _puzzle(p)
        want = {"turn": "het", "fill": "crondis", "empty": "crondis", "pour": "crondis",
                "water": "crondis", "press": "scabaras", "accuse": "apmeken", "solve": path}[verb]
        if not path or path != want:
            say("There is nothing here to do that to.", "grey")
            return
        word = arg.strip().lower()
        if verb == "solve":
            if _toa(p)["clears"] < TOA_AUTO_CLEARS:
                say(f"You can skip the puzzles after {TOA_AUTO_CLEARS} finished raids.", "byellow")
                return
            return _puzzle_done(p, path)
        if verb == "turn":
            if word not in z["mirrors"]:
                say("Turn which mirror? " + ", ".join(n.upper() for n in z["mirrors"]))
                return
            v = z["mirrors"][word]
            v[2] = "/" if v[2] == "\\" else "\\"
            solved = _light_path(z)[1] == z["seal"]
        elif verb == "press":
            if not word.isdigit() or not 1 <= int(word) <= 9:
                say("Press which tile, 1 to 9?")
                return
            _press(z, int(word) - 1)
            solved = all(z["lit"])
        elif verb == "accuse":
            if word not in _BABOONS:
                say("Accuse red, grey or gold.")
                return
            solved = word in _baboon_worlds(z)
            if not solved:
                p.hp = max(1, p.hp - p.max_hp // 5)
                p.raid["puzzle"][path] = _new_baboons()
                say(f"Wrong. The cursed one bites you for {p.max_hp // 5}, and three others take "
                    "their places.", "bred")
        elif verb == "water":
            solved = z["goal"] in z["has"].values()
            if not solved:
                say(f"The palm needs {z['goal']} measures in one jar.", "byellow")
                return
        else:
            if word not in z["has"]:
                say("Which jar, small or big?")
                return
            other = "big" if word == "small" else "small"
            if verb == "fill":
                z["has"][word] = z["size"][word]
            elif verb == "empty":
                z["has"][word] = 0
            else:
                n = min(z["has"][word], z["size"][other] - z["has"][other])
                z["has"][word] -= n
                z["has"][other] += n
            solved = False
        if solved:
            TOA_PUZZLES[path][1](p, z)
            return _puzzle_done(p, path)
        _puzzle_shown(p)
        return True
    return command


for _v in ("turn", "fill", "empty", "pour", "water", "press", "accuse", "solve"):
    HANDLERS[_v] = cmd_toa_puzzle(_v)

# ===========================================================================
#  THE RAID ITSELF
# ===========================================================================
def _toa_level(names):
    return sum(INVOCATIONS[n][0] for n in names)


def cmd_invoke(p, arg):
    t, want = _toa(p), arg.strip().lower().rstrip("?!")
    if getattr(p, "raid", None):
        say("The raid has begun. Its invocations are: "
            + (", ".join(p.raid["inv"]) or "none") + f". Raid level {p.raid['level']}.", "bcyan")
        return
    if want in ("none", "clear", "off"):
        t["inv"] = []
        say("No invocations. Raid level 0.", "bcyan")
        return
    if not want:
        banner("Invocations", color="gold", line_color="brown")
        group = None
        for n, (lvl, g, text) in INVOCATIONS.items():
            if g and g != group:
                say(f"  One of these ({g}):", "grey")
            group = g
            on = n in t["inv"]
            print("  " + paint("✓ " if on else "  ", "bgreen")
                  + paint(f"{n:18}", "bgreen" if on else "bwhite") + paint(f"+{lvl:<3}", "gold")
                  + paint(text, "grey"))
        say(f"  Raid level {_toa_level(t['inv'])} of {_toa_top()}. 'invoke <name>' switches one, "
            "'invoke none' clears them.", "bcyan")
        return
    name = want if want in INVOCATIONS else next((n for n in INVOCATIONS if want in n), None)
    if not name:
        say("No such invocation. 'invoke' lists them.")
        return
    lvl, group, text = INVOCATIONS[name]
    if name in t["inv"]:
        t["inv"].remove(name)
        if name == "overclocked" and "insanity" in t["inv"]:
            t["inv"].remove("insanity")
    else:
        t["inv"] = [n for n in t["inv"] if not group or INVOCATIONS[n][1] != group] + [name]
        if name == "insanity" and "overclocked" not in t["inv"]:
            t["inv"].append("overclocked")
    say(f"{name.capitalize()} {'on' if name in t['inv'] else 'off'}: {text}. Raid level "
        f"{_toa_level(t['inv'])}.", "bcyan")
    return True


def _toa_top():
    best = {}
    for n, (lvl, g, _t) in INVOCATIONS.items():
        best[g or n] = max(best.get(g or n, 0), lvl)
    return sum(best.values())


def cmd_raid(p, arg):
    want, r, t = arg.strip().lower(), _raid(p), _toa(p)
    if want in ("start", "begin", "enter"):
        if r:
            say("You are already in a raid. ('raid leave' ends it)", "byellow")
            return
        if p.location != "toa_lobby":
            say("Raids start in the lobby of the Tombs of Amascut, south of Sophanem.", "grey")
            return
        packed = sum(n for i, n in p.inventory.items()
                     if "heal" in ITEMS.get(i, {}) or ITEMS.get(i, {}).get("potion"))
        if packed > TOA_PACK:
            say(f"The Tombs let you bring {TOA_PACK} pieces of food and potion in all. You carry "
                f"{packed}. The camp bank and the lobby bank take the rest ('deposit').", "byellow")
            return
        p.raid = {"inv": list(t["inv"]), "level": _toa_level(t["inv"]), "done": [], "solved": [],
                  "puzzle": {}, "deaths": 0, "points": 0, "loot": None}
        p.location = "toa_nexus"
        say(f"The stone closes behind you. Raid level {p.raid['level']}.", "gold", "bold")
        cmd_look(p, "")
        return True
    if want in ("leave", "quit", "end"):
        if not r:
            say("You are not in a raid.", "grey")
            return
        _end_raid(p)
        p.location = "toa_lobby"
        say("You leave the Tombs. The raid is over.", "byellow")
        cmd_look(p, "")
        return True
    if not r:
        say(f"Raids finished: {t['clears']}."
            + (f" Best raid level: {t['best']}." if t["best"] >= 0 else "")
            + f" Next raid level: {_toa_level(t['inv'])}. In the lobby, 'invoke' sets the level "
            "and 'raid start' begins.", "bcyan")
        return
    say(f"Raid level {r['level']}. Deaths: {r['deaths']}. Points: {r['points']:,}.", "bcyan")
    for path, boss in TOA_PATHS.items():
        print("  " + paint("✓ " if path in r["done"] else "  ", "bgreen")
              + paint(f"{path.capitalize():9}", "bwhite") + paint(
                  "done" if path in r["done"] else f"{boss.title()} waits" if path in r["solved"]
                  else "challenge first", "grey"))
    if len(r["done"]) == 4:
        say("  The Wardens' door is open ('wardens').", "gold")


HANDLERS.update({"raid": cmd_raid, "invoke": cmd_invoke, "invocations": cmd_invoke})


def _toa_supplies(p):
    share = next((s for i, s in (("no help needed", 0), ("need less help", 1), ("need some help", 2))
                  if _inv(p, i)), 3)
    if not share:
        return
    p.add("honey locust", 2 * share)
    if share == 3 or len(p.raid["done"]) % 2 == 0:
        p.add("ambrosia")
    say(f"A helpful spirit leaves supplies: {2 * share} honey locusts"
        + (" and ambrosia" if share == 3 or len(p.raid["done"]) % 2 == 0 else "") + ".", "bgreen")


_quest_kill_before_toa = _quest_on_kill


def _quest_on_kill(p, target):                      # noqa: F811 (wraps prior)
    _quest_kill_before_toa(p, target)
    if target == "menaphite akh" and _q(p, "beneath_cursed_sands") == "akh":
        p.quests["beneath_cursed_sands"] = "door"
        say("The akh comes apart in the wind. Behind it, the pyramid's door has three dials. "
            "('dial')", "byellow", "bold")
        return
    r = getattr(p, "raid", None)
    if not r or not MONSTERS[target].get("toa"):
        return
    if target == "the wardens":
        r["points"] += 3000
        t = _toa(p)
        t["clears"] += 1
        t["best"] = max(t["best"], r["level"])
        r["loot"] = "waiting"
        p.location = "toa_vault"
        banner("TOMBS OF AMASCUT: COMPLETE", color="byellow", line_color="gold")
        say(f"The second Warden falls, and the floor opens onto the vault. Raids finished: "
            f"{t['clears']}. Open the sarcophagus with 'claim'.", "gold", "bold")
        return
    path = next(k for k, b in TOA_PATHS.items() if b == target)
    r["done"].append(path)
    r["points"] += 1000
    p.location = "toa_nexus"
    p.hp = min(p.max_hp, p.hp + p.max_hp // 3)
    say(f"The path of {path.capitalize()} is finished. You return to the nexus. "
        + (f"{4 - len(r['done'])} to go." if len(r["done"]) < 4 else
           "All four are done, and the Wardens' door is open ('wardens')."), "bgreen", "bold")
    _toa_supplies(p)


def _toa_chance(r):
    """Chance of a unique: 3% at raid level 0, 15% at 300, less for lost points."""
    return min(0.25, 0.03 + r["level"] * 0.0004) * min(1, r["points"] / 9000)


TOA_COMMON = [("soul rune", 30, 60), ("blood rune", 80, 160), ("death rune", 120, 240),
              ("raw monkfish", 25, 50), ("grimy torstol", 4, 8), ("runite ore", 6, 12),
              ("magic logs", 50, 100), ("uncut diamond", 10, 20), ("dragon bones", 15, 30),
              ("coins", 60000, 140000)]


def cmd_claim(p, arg):
    r = _raid(p)
    if not r or p.location != "toa_vault" or r["loot"] != "waiting":
        say("There is nothing here to claim.", "grey")
        return
    r["loot"] = "taken"
    unique = None
    if random.random() < _toa_chance(r):
        unique = random.choices(list(TOA_UNIQUES), weights=TOA_UNIQUES.values())[0]
    glow = "purple" if unique else "white"
    _frames((CHEST_SHUT, "brown"), (CHEST_SHUT, glow), (CHEST_SHUT, glow, "bold"),
            (CHEST_OPEN, glow), (CHEST_OPEN, "gold", "bold"), delay=0.3)
    if unique:
        p.add(unique)
        _log_loot(p, unique, 1, "the wardens")
        say(f"The light turns PURPLE. {unique.upper()}!", "bmagenta", "bold")
        return True
    size = (0.5 + min(1, r["points"] / 9000) / 2) * (1 + r["level"] / 150)
    for item, lo, hi in random.sample(TOA_COMMON, 3):
        n = max(1, int(random.randint(lo, hi) * size))
        p.add(item, n)
        _log_loot(p, item, n, "the wardens")
        print("  " + paint(f"Loot: {item} x{n:,}", "byellow"))
    return True


HANDLERS["claim"] = cmd_claim

# --- the rooms ------------------------------------------------------------------------
ROOMS.update({
    "jaltevas": dict(name="Jaltevas",
        desc="A camp of tents at the foot of a pyramid with no name on any map. The "
             "pyramid's door faces the camp ('pyramid').",
        exits={"north": "sophanem", "pyramid": "toa_lobby"}, bank=True, members=True),
    "toa_lobby": dict(name="Tombs of Amascut: Lobby",
        desc="A quiet hall. An obelisk by the wall holds the invocations ('invoke'), and a "
             "stairway goes down to the raid ('raid start'). You may bring 28 pieces of food "
             "and potion.",
        exits={"out": "jaltevas"}, bank=True, prayer_altar=True, members=True,
        qlock=("beneath_cursed_sands", ("complete",),
               "The pyramid is sealed. (Quest: Beneath Cursed Sands, Maisa in Sophanem)")),
    "toa_nexus": dict(name="Tombs of Amascut: Nexus",
        desc="Four doors around a dark pool: a crocodile ('crondis'), an eye ('het'), a scarab "
             "('scabaras') and a baboon ('apmeken'). A fifth door, sealed until the four are "
             "done, goes down ('wardens').",
        exits={**{path: f"toa_{path}" for path in TOA_PATHS}, "wardens": "toa_wardens"},
        members=True),
    "toa_crondis": dict(name="The Path of Crondis",
        desc="A dying palm stands over a dry basin. Beyond it, something large moves in the "
             "water.", exits={"back": "toa_nexus"}, members=True),
    "toa_het": dict(name="The Path of Het",
        desc="A shaft of light crosses a hall of mirrors. The far door has a seal of dark glass.",
        exits={"back": "toa_nexus"}, members=True),
    "toa_scabaras": dict(name="The Path of Scabaras",
        desc="Nine tiles in a square, in front of a shut door. The walls tick with insects.",
        exits={"back": "toa_nexus"}, members=True),
    "toa_apmeken": dict(name="The Path of Apmeken",
        desc="Incense and damp fur. Three baboons sit in a row and watch you.",
        exits={"back": "toa_nexus"}, members=True),
    "toa_wardens": dict(name="The Wardens' Chamber",
        desc="Two stone giants sit on either side of an obelisk, and light runs between them.",
        exits={"back": "toa_nexus"}, members=True),
    "toa_vault": dict(name="The Vault",
        desc="A low room of gold and dust, with one sarcophagus ('claim'). The stairs go up "
             "('up').", exits={"up": "toa_lobby"}, members=True),
})
for _rm in ("jaltevas", "toa_lobby", *TOA_ROOMS):
    REGIONS[_rm] = "AlKharid"
ROOMS["sophanem"]["exits"]["south"] = "jaltevas"
ROOMS["sophanem"]["desc"] += " MAISA waits by the south gate, on the road to Jaltevas."
ROOMS["sophanem"]["npc"] = _npcs("sophanem") + ["beneath_cursed_sands"]
for _path, _boss in TOA_PATHS.items():
    QUEST_SPAWNS.append((f"toa_{_path}", _boss, (lambda k: lambda p: bool(
        getattr(p, "raid", None)) and k in p.raid["solved"] and k not in p.raid["done"])(_path)))
QUEST_SPAWNS.append(("toa_wardens", "the wardens",
                     lambda p: bool(getattr(p, "raid", None)) and not p.raid["loot"]
                     and len(p.raid["done"]) == 4))
_go_plain = cmd_go


def cmd_go(p, arg):                                 # noqa: F811 (wraps prior)
    here = p.location
    dest = ROOMS[here]["exits"].get(DIRECTIONS.get(arg.strip().lower(), arg.strip().lower()))
    if dest == "toa_wardens" and len((_raid(p) or {"done": ()})["done"]) < 4:
        say("The Wardens' door is sealed until all four paths are done.", "byellow")
        return
    if here == "toa_vault" and dest and (p.raid or {}).get("loot") == "waiting":
        say("Open the sarcophagus first ('claim'). It will not wait for you.", "byellow")
        return
    r = _go_plain(p, arg)
    _raid(p)                                # walking out ends the raid
    return r


for _v in [v for v, f in HANDLERS.items() if f is _go_plain]:
    HANDLERS[_v] = cmd_go
_look_before_toa = cmd_look


def cmd_look(p, arg):                               # noqa: F811 (wraps prior)
    r = _look_before_toa(p, arg)
    if getattr(p, "raid", None):
        _puzzle_shown(p)
    return r


for _v in [v for v, f in HANDLERS.items() if f is _look_before_toa]:
    HANDLERS[_v] = cmd_look

# ===========================================================================
#  BENEATH CURSED SANDS (2 QP, shortened)
# ===========================================================================
ALL_QUESTS["beneath_cursed_sands"] = "Beneath Cursed Sands"
ALL_QUESTS["dragon_slayer"] = ALL_QUESTS.pop("dragon_slayer")  # keep it last
QUEST_POINTS["beneath_cursed_sands"] = 2
QUEST_STARTS["beneath_cursed_sands"] = "Maisa, Sophanem"
NPC_NAMES["beneath_cursed_sands"] = "Maisa"
QUEST_HINTS["beneath_cursed_sands"] = {
    "akh": "defeat the Menaphite akh at Jaltevas, south of Sophanem",
    "door": "open the pyramid at Jaltevas ('dial')"}
_SANDS_SKILLS = {"agility": 62, "crafting": 55, "firemaking": 55}
_add_mob("menaphite akh", {"abonus": 40, "atktype": ["magic", "slash"], "att": 120, "cb": 351,
                           "dstab": 60, "dslash": 60, "dcrush": 40, "dmagic": 60, "drange": 60,
                           "def": 90, "hp": 180, "maxhit": 17, "str": 120, "weak": "crush"},
         [("coins", 2000, 6000, 1.0)], members=True, rank="elite")
MONSTER_ART["menaphite akh"] = AKH_ART
QUEST_SPAWNS.append(("jaltevas", "menaphite akh",
                     lambda p: _q(p, "beneath_cursed_sands") == "akh"))
_DIAL = "435"


def talk_maisa(p):
    stage = _q(p, "beneath_cursed_sands")
    if stage == "not_started":
        short = [f"{s} {n}" for s, n in _SANDS_SKILLS.items() if p.base_lvl(s) < n]
        if short:
            say("Maisa: \"The south road is not for you yet. Come back with: "
                + ", ".join(short) + ".\"", "bmagenta")
            return
        banner("Quest Start: Beneath Cursed Sands", color="purple", line_color="bmagenta")
        say("Maisa: \"A pyramid came up out of the sand at Jaltevas. Our priests went in to pray "
            "and one of them came out wrong. He guards the door now. Put him to rest, and "
            "find out who the tomb belongs to.\"")
        p.quests["beneath_cursed_sands"] = "akh"
    elif stage == "complete":
        say("Maisa: \"Amascut, the Devourer. And you want to go back IN?\"")
    else:
        say("Maisa: \"Next: " + QUEST_HINTS["beneath_cursed_sands"][stage] + ".\"")


QUEST_TALK["beneath_cursed_sands"] = talk_maisa


def cmd_dial(p, arg):
    if p.location != "jaltevas" or _q(p, "beneath_cursed_sands") != "door":
        say("There are no dials here to turn.", "grey")
        return
    code = "".join(c for c in arg if c.isdigit())
    if not code:
        banner("Three dials", color="gold", line_color="brown")
        say("  Over the dials: a HAWK, an EYE and an ASP, in that order. Below them:")
        say("    hawk + hawk + eye = 11")
        say("    eye + asp = 8")
        say("    asp - hawk = 1")
        say("  'dial 123' sets the three dials.", "grey")
        return
    if code != _DIAL:
        say("The dials click back to zero.", "byellow")
        return
    p.quests["beneath_cursed_sands"] = "complete"
    _complete_banner("Beneath Cursed Sands")
    say("The door opens on stairs going down, and a name cut in the wall: AMASCUT. The Tombs "
        "are open to you. ('pyramid')", "bgreen", "bold")
    p.gain_xp("agility", 10000)
    return True


HANDLERS["dial"] = cmd_dial

# --- the log, and the buttons ------------------------------------------------------------
_log_pages_before_toa = _log_pages


def _log_pages():                                   # noqa: F811 (wraps prior)
    if not _LOG_PAGES:
        pets = _log_pages_before_toa().pop("boss pets")
        total = sum(TOA_UNIQUES.values())
        _LOG_PAGES[_LOG_PAGES_TOA] = {"section": "raids", "from": ["the wardens"], "items": {
            i: [("the wardens", 0.09 * w / total)] for i, w in TOA_UNIQUES.items()}}
        _LOG_PAGES["boss pets"] = pets
    return _LOG_PAGES


_room_actions_plain = web_room_actions


def web_room_actions(player):                       # noqa: F811 (wraps prior)
    out = json.loads(_room_actions_plain(player))
    if getattr(player, "combat", None) is not None:
        extra = _toa_fight_buttons(player.combat) if player.combat.get("toa") else []
        out[0]["actions"] = extra + out[0]["actions"]
        return json.dumps(out)
    button = lambda name, *acts: {"name": name, "kind": "service", "actions": [
        {"label": label, "cmd": c} for label, c in acts]}
    here = []
    if player.location == "toa_lobby":
        here = [button(f"raid level {_toa_level(_toa(player)['inv'])}", ("Start raid", "raid start"),
                       ("Invocations", "invoke"))]
    elif player.location == "jaltevas" and _q(player, "beneath_cursed_sands") == "door":
        here = [button("three dials", ("Look", "dial"))]
    elif _raid(player):
        path, z = _puzzle(player)
        if player.location == "toa_vault" and player.raid["loot"] == "waiting":
            here = [button("sarcophagus", ("Open", "claim"))]
        elif path == "het":
            here = [button("mirrors", *[(f"{n.upper()} {v[2]}", f"turn {n}")
                                        for n, v in z["mirrors"].items()])]
        elif path == "scabaras":
            here = [button("tiles", *[(f"{n}{'*' if z['lit'][n - 1] else ''}", f"press {n}")
                                      for n in range(1, 10)])]
        elif path == "apmeken":
            here = [button("accuse", *[(b.capitalize(), f"accuse {b}") for b in _BABOONS])]
        elif path == "crondis":
            here = [button(f"{jar} jar", ("Fill", f"fill {jar}"), ("Empty", f"empty {jar}"),
                           ("Pour over", f"pour {jar}")) for jar in ("small", "big")]
            here.append(button("the palm", ("Water it", "water")))
        if path and _toa(player)["clears"] >= TOA_AUTO_CLEARS:
            here.append(button("shortcut", ("Solve", "solve")))
        if player.location == "toa_nexus":
            here = [button("raid", ("Status", "raid"), ("Leave raid", "raid leave"))]
    return json.dumps(here + out)

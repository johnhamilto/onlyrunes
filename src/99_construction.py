# ===========================================================================
#  CONSTRUCTION TRAINING: hardwoods, and contracts for the carpenters
# ===========================================================================
# Levels and XP follow Old School RuneScape. Sawmill fees keep this game's
# scale, a quarter of the original price.

add_item("teak logs", 80, log_fm_xp=105)
add_item("mahogany logs", 150, log_fm_xp=157)
add_item("teak plank", 240)
add_item("mahogany plank", 575)
TREES["teak"] = ("teak logs", 35, 85)
TREES["mahogany"] = ("mahogany logs", 50, 125)
for _r in ("tai_bwo_wannai", "ape_atoll_beach"):
    ROOMS[_r]["trees"] = ROOMS[_r].get("trees", []) + ["teak", "mahogany"]
    ROOMS[_r]["desc"] += " Teak and mahogany trees grow here."
_SAW["teak logs"] = ("teak plank", 125)
_SAW["mahogany logs"] = ("mahogany plank", 375)

# --- contracts ----------------------------------------------------------------
# tier: (level, plank, xp per plank, fewest, most, completion xp, points)
CONTRACTS = {
    "beginner": (1, "plank", 29, 8, 12, 500, 2),
    "novice": (20, "oak plank", 60, 8, 12, 1250, 3),
    "adept": (50, "teak plank", 90, 9, 14, 2250, 4),
    "expert": (70, "mahogany plank", 140, 11, 15, 2750, 5),
}
# office town: (hub name for 'travel', contractor, the clients there)
CARPENTERS = {
    "varrock_square": ("varrock", "Marlo", ("Bob", "Jeff", "Sarah")),
    "falador_square": ("falador", "Amy", ("Larry", "Norman", "Tau")),
    "ardougne": ("ardougne", "Ellie", ("Jess", "Noella", "Ross")),
}
CARPENTER_SHOP = {
    "supply crate": (25, "planks for the best contract you can take, and 2 steel bars"),
    "carpenter's outfit": (500, "+5% Construction XP from planks, always"),
}
for _r, (_h, _who, _c) in CARPENTERS.items():
    ROOMS[_r]["desc"] += f" {_who} hires carpenters here. ('contract')"


def _carpentry(p):
    if not getattr(p, "carpentry", None):
        p.carpentry = {"job": None, "points": 0, "done": 0, "outfit": False}
    return p.carpentry


def _plank_xp(p, xp):
    return xp * 1.05 if _carpentry(p)["outfit"] else xp


def _best_contract(p):
    return [t for t, d in CONTRACTS.items() if p.lvl("construction") >= d[0]][-1]


def _job_text(job):
    return (f"{job['client']} in {ROOMS[job['town']]['name']} needs "
            f"{job['planks']} {CONTRACTS[job['tier']][1]}s"
            + (" and a steel bar" if job["bars"] else ""))


def _contract_status(p):
    c = _carpentry(p)
    banner("Carpentry contracts", color="brown", line_color="brown")
    if c["job"]:
        say(f"  {c['job']['tier'].capitalize()} job: {_job_text(c['job'])}.", "bwhite")
        say("  'contract go' travels there, 'contract fix' does the work, "
            "'contract drop' gives it up.", "grey")
    else:
        say("  No job. 'contract new' gets one from Marlo (Varrock), Amy "
            "(Falador) or Ellie (Ardougne).", "grey")
    for tier, (lvl, plank, each, _lo, _hi, bonus, pts) in CONTRACTS.items():
        ok = p.lvl("construction") >= lvl
        print("  " + paint(f"{tier:9} lvl {lvl:<3}", "bgreen" if ok else "grey")
              + f"{plank + 's':16} " + paint(f"+{bonus * XP_RATE:,} xp bonus, "
                                             f"{pts} points", "bcyan"))
    say(f"  {c['done']} finished, {c['points']} points. "
        "'contract shop' spends them.", "grey")


def _contract_new(p, want):
    c = _carpentry(p)
    if c["job"]:
        say(f"You already have a job: {_job_text(c['job'])}.", "byellow")
        return
    if p.location not in CARPENTERS:
        say("See Marlo (Varrock), Amy (Falador) or Ellie (Ardougne) for work.",
            "byellow")
        return
    tier = next((t for t in CONTRACTS if want and t.startswith(want)), None)
    if want and not tier:
        say("Contracts: " + ", ".join(CONTRACTS), "grey")
        return
    tier = tier or _best_contract(p)
    lvl, _plank, _xp, lo, hi, _bonus, _pts = CONTRACTS[tier]
    if p.lvl("construction") < lvl:
        say(f"You need construction level {lvl} for {tier} work.", "byellow")
        return
    town = random.choice([t for t in CARPENTERS if t != p.location])
    c["job"] = {"tier": tier, "town": town, "planks": random.randint(lo, hi),
                "bars": int(random.random() < 0.45),
                "client": random.choice(CARPENTERS[town][2])}
    say(f"{CARPENTERS[p.location][1]}: \"{_job_text(c['job'])}.\"", "brown")
    say("  'contract go' travels there, then 'contract fix'.", "grey")


def _contract_fix(p):
    c = _carpentry(p)
    job = c["job"]
    if not job:
        say("You have no job. 'contract new' gets one.", "byellow")
        return
    if p.location != job["town"]:
        say(f"The job is in {ROOMS[job['town']]['name']}. 'contract go' "
            "travels there.", "byellow")
        return
    if not p.find_tool("hammer"):
        say("You need a hammer.", "byellow")
        return
    _lvl, plank, each, _lo, _hi, bonus, pts = CONTRACTS[job["tier"]]
    mats = {plank: job["planks"]}
    if job["bars"]:
        mats["steel bar"] = 1
    short = [f"{q - p.count(i)} more {i}" for i, q in mats.items() if not p.has(i, q)]
    if short:
        say("You still need: " + ", ".join(short) + ".", "byellow")
        return
    for i, q in mats.items():
        p.take(i, q)
    c["job"] = None
    c["done"] += 1
    c["points"] += pts
    say(f"You put {job['client']}'s home back together. "
        f"(-{', '.join(f'{q} {i}' for i, q in mats.items())})", "bgreen")
    p.gain_xp("construction", _plank_xp(p, each * job["planks"]) + bonus)
    say(f"  {job['client']} pours you a tea: run energy restored. +{pts} "
        f"carpenter points ({c['points']}).", "brown")
    p.run_energy = 100


def _contract_shop(p, want):
    c = _carpentry(p)
    item = next((i for i in CARPENTER_SHOP if want and want in i), None)
    if not item:
        for name, (cost, what) in CARPENTER_SHOP.items():
            print(f"  {name:20} " + paint(f"{cost} points", "teal")
                  + "  " + paint(what, "grey"))
        say(f"  You have {c['points']}. 'contract buy <item>'.", "grey")
        return
    if p.location not in CARPENTERS:
        say("The carpenters sell this in Varrock, Falador and Ardougne.", "byellow")
        return
    cost = CARPENTER_SHOP[item][0]
    if item == "carpenter's outfit" and c["outfit"]:
        say("You own the carpenter's outfit.", "grey")
        return
    if c["points"] < cost:
        say(f"You need {cost} points ({c['points']} held).", "byellow")
        return
    c["points"] -= cost
    if item == "supply crate":
        plank, n = CONTRACTS[_best_contract(p)][1], random.randint(8, 12)
        p.add(plank, n)
        p.add("steel bar", 2)
        say(f"The crate holds {n} {plank}s and 2 steel bars.", "bgreen")
    else:
        c["outfit"] = True
        say("The outfit is yours: +5% Construction XP from planks.", "bgreen")


def cmd_contract(p, arg):
    if not getattr(p, "members", False):
        say("Construction is a members skill. Type 'membership' to unlock "
            "it.", "bmagenta")
        return
    parts = arg.strip().lower().split(maxsplit=1)
    act, rest = (parts + ["", ""])[:2]
    if not act:
        return _contract_status(p)
    if act in ("new", "get"):
        return _contract_new(p, rest)
    if act in ("fix", "finish", "repair"):
        return _contract_fix(p)
    if act in ("shop", "buy"):
        return _contract_shop(p, rest if act == "buy" else "")
    c = _carpentry(p)
    if act in ("go", "drop") and not c["job"]:
        say("You have no job. 'contract new' gets one.", "byellow")
    elif act == "go":
        cmd_travel(p, CARPENTERS[c["job"]["town"]][0])
    elif act == "drop":
        c["job"] = None
        say("You give up the job.", "grey")
    else:
        say("'contract', 'contract new [tier]', 'contract go', 'contract fix', "
            "'contract drop' or 'contract shop'.", "grey")


HANDLERS["contract"] = HANDLERS["contracts"] = cmd_contract

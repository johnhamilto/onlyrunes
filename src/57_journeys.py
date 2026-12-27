# ===========================================================================
#  JOURNEYS: walking takes time, and Agility is what shortens it
# ===========================================================================
# 'goto' and 'travel' move one room per beat. Running is quick but uses run
# energy; without energy you walk. Agility lowers what each room costs and
# speeds up recovery, so at 99 you never have to walk. Teleports are instant.
RUN_SECONDS = 0.25
WALK_SECONDS = 1.0
REST_PER_BEAT = 10


def _step_energy(p):
    """Run energy for one room: 8 at Agility 1, 3 at 99."""
    return (8 - 5 * (min(99, p.lvl("agility")) - 1) / 98) \
        * (0.75 if _has_upgrade(p, "practice beams") else 1) \
        * (0.75 if _cape(p, "agility") else 1) * (1 - _graceful(p))


def _energy_regen(p):
    """Run energy back per action: 1 at Agility 1, 3 at 99."""
    return (1 + 2 * (min(99, p.lvl("agility")) - 1) / 98) * (1 + _graceful(p))


def _free_travel(p):
    return _house_perk(p, "jewellery box")


def _can_run(p):
    return getattr(p, "run_energy", 100) >= _step_energy(p)


def _road_length(start, end):
    """Rooms between two places by the shortest road, locked or not."""
    dist, todo = {start: 0}, [start]
    for room in todo:
        for to in ROOMS[room]["exits"].values():
            if to in ROOMS and to not in dist:
                dist[to] = dist[room] + 1
                todo.append(to)
    return dist.get(end, 12)


def _leave_runs(p):
    """Walking away from a wave fight abandons it."""
    if p.location == "fight_caves" and getattr(p, "cave_wave", 0):
        p.cave_wave = 0
        say("You leave the Fight Caves — your run is abandoned.", "byellow")
    if ROOMS[p.location].get("inferno") and getattr(p, "inferno_wave", 0):
        p.inferno_wave = 0
        say("You leave the Inferno — your run is abandoned.", "byellow")


def _arrive(p, room):
    p.location = room
    cmd_look(p, "")
    _ambient(p)
    _maybe_ambush(p)


def _steady_run(p, job):
    """Start something that goes at its own pace: Enter does not hurry it."""
    p.auto = dict(job, steady=True)
    if WEB:
        _auto_step(p)
        return
    live = sys.stdout.isatty()
    try:
        while getattr(p, "auto", None):
            _auto_step(p)
            if getattr(p, "auto", None):
                _regen_energy(p)
                if live:
                    time.sleep(_beat(p))
    except KeyboardInterrupt:
        _steady_stop(p)


def _start_journey(p, path=None, hub=None):
    left = len(path) if path else _road_length(p.location, hub)
    end = hub
    if path:
        end = p.location
        for d in path:
            end = ROOMS[end]["exits"][d]
    if left > 1:
        runs = _can_run(p)
        say(f"You set off for {ROOMS[end]['name']}, {left} rooms away"
            + ("." if runs else ", on foot: you are out of breath."), "bgreen")
        tele = _teleport_for(end)
        if tele and path and p.lvl("magic") >= SPELLS[tele]["lvl"]:
            say(f"  ('cast {tele}' is instant)", "grey")
    _steady_run(p, {"journey": True, "path": list(path or []), "hub": hub,
                    "left": left, "crumbs": []})


def _journey_step(p):
    a = p.auto
    ran = _can_run(p)
    if ran:
        p.run_energy = max(0, getattr(p, "run_energy", 100) - _step_energy(p))
    a["left"] -= 1
    if a["hub"]:
        if a["left"] > 0:
            _journey_line(p, a, ran, "")
            return
        p.auto = None
        _leave_runs(p)
        _arrive(p, a["hub"])
        return
    d = a["path"].pop(0)
    before, coins = p.location, p.count("coins")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_go(p, d)
    if p.location == before:                # a locked or tolled door said no
        p.auto = None
        if a["crumbs"]:
            say("You walk: " + " → ".join(a["crumbs"]) + " …and stop short.", "bcyan")
        print(buf.getvalue(), end="")
        return
    a["crumbs"].append(d)
    fight = getattr(p, "combat", None) is not None
    if fight or p.count("coins") < coins:   # an ambush, or a door that took coins
        print(buf.getvalue(), end="")
    if fight:
        p.auto = None
    elif a["left"] > 0:
        _journey_line(p, a, ran, ROOMS[p.location]["name"])
    else:
        p.auto = None
        say("You walk: " + " → ".join(a["crumbs"]) + ".", "bcyan")
        cmd_look(p, "")


def _journey_line(p, a, ran, where):
    if WEB or sys.stdout.isatty():
        print("  " + paint(f"{'run' if ran else 'walk'}: {where + ', ' if where else ''}"
                           f"{a['left']} to go", "grey" if ran else "byellow")
              + paint(f"  ({int(p.run_energy)} energy)", "grey"))


def _rest_step(p):
    p.run_energy = min(100, getattr(p, "run_energy", 100) + REST_PER_BEAT * (1 + _graceful(p)))
    if p.run_energy >= 100:
        p.auto = None
        say("You are rested: run energy is back to 100.", "bgreen")


def _steady_step(p):
    (_journey_step if p.auto.get("journey") else _rest_step)(p)


def _steady_stop(p):
    a, p.auto = p.auto, None
    if a.get("journey") and a["hub"]:
        say(f"You turn back. You are still in {ROOMS[p.location]['name']}.", "byellow")
    elif a.get("journey"):
        say(f"You stop in {ROOMS[p.location]['name']}.", "byellow")
    else:
        say(f"You get up. Run energy: {int(p.run_energy)}/100.", "byellow")


def _steady_beat(p):
    if not p.auto.get("journey"):
        return REPEAT_SECONDS
    return RUN_SECONDS if _can_run(p) else WALK_SECONDS


# Old School's other city teleports, now that they save time.
SPELLS.update({
    "house teleport": {"type": "tele", "dest": "your_house", "lvl": 40, "xp": 30,
                       "runes": {"air rune": 1, "earth rune": 1, "law rune": 1}},
    "camelot teleport": {"type": "tele", "dest": "seers_village", "lvl": 45,
                         "xp": 55.5, "runes": {"air rune": 5, "law rune": 1}},
    "ardougne teleport": {"type": "tele", "dest": "ardougne", "lvl": 51, "xp": 61,
                          "runes": {"water rune": 2, "law rune": 2}},
    "watchtower teleport": {"type": "tele", "dest": "yanille", "lvl": 58, "xp": 68,
                            "runes": {"earth rune": 2, "law rune": 2}},
    "trollheim teleport": {"type": "tele", "dest": "trollheim", "lvl": 61, "xp": 68,
                           "runes": {"fire rune": 2, "law rune": 2}},
})

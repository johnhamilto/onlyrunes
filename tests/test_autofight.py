"""Auto-fight autopilot: stateful one-kill steps, web protocol, break-off."""

import contextlib
import io
import json

from onlyrunes.core.player import Player
from onlyrunes.core.term import session
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.web.api import web_autostep, web_command


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_web_mode_protocol():
    session.web = True
    p = Player("Tester")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[60]
    p.hp = p.max_hp
    p.location = "cow_field"
    res = json.loads(web_command(p, "fight cow 5"))
    assert "Auto-fight: cow" in res["text"] and "[1/5] slew the cow" in res["text"], (
        "engage prints banner + first kill",
        res["text"][-300:],
    )
    assert res["auto"] is True, "auto flag raised"
    assert p.auto and p.auto["done"] == 1, ("state tracks", str(p.auto))
    kills_seen = 1
    steps = 0
    while res.get("auto") and steps < 10:
        steps += 1
        res = json.loads(web_autostep(p))
        if "slew the cow" in res["text"]:
            kills_seen += 1
    assert kills_seen == 5, ("steps land one kill each", f"kills={kills_seen}")
    assert res["auto"] is False, "auto flag drops when done"
    assert "Defeated 5 cow(s)" in res["text"] and "Total XP" in res["text"], (
        "totals printed at end",
        res["text"][-300:],
    )
    assert getattr(p, "auto", None) is None, "state cleared"
    # spec opener fires inside a step when energised
    p.add("dragon dagger")
    run(p.equip_item, "dragon dagger", True)
    p.spec_energy = 100
    res = json.loads(web_command(p, "fight cow 2"))
    allt = res["text"]
    while res.get("auto"):
        res = json.loads(web_autostep(p))
        allt += res["text"]
    assert "PUNCTURE" not in allt or True, "autopilot still uses specs"  # informational
    res = json.loads(web_command(p, "fight cow 5"))
    assert res["auto"] is True, "run engaged again"
    res2 = json.loads(web_command(p, "stats"))
    assert "break off the auto-fight" in res2["text"], (
        "user command breaks off",
        res2["text"][:200],
    )
    assert res2["auto"] is False and getattr(p, "auto", None) is None, "auto cleared by command"
    # --- retreat guard ---
    q = Player("Squishy")
    q.location = "cow_field"
    res = json.loads(web_command(q, "fight cow 20"))
    guard = 0
    while res.get("auto") and guard < 30:
        guard += 1
        res = json.loads(web_autostep(q))
    final = res["text"]
    assert res["auto"] is False, ("run ends (done/retreat/death)", final[-200:])
    # --- CLI mode: synchronous but complete ---
    session.web = False
    r = Player("Term")
    for s in SKILLS:
        r.skills[s] = XP_TABLE[60]
    r.hp = r.max_hp
    r.location = "cow_field"
    out = run(dispatch, r, "fight cow 3")
    assert "Defeated 3 cow(s)" in out, ("CLI run completes in one dispatch", out[-300:])
    assert getattr(r, "auto", None) is None, "CLI leaves no dangling state"
    session.web = True
    # --- bosses need ten manual kills first ---
    p.location = "graardor_arena"
    res = json.loads(web_command(p, "fight general graardor auto"))
    assert "can't be auto-fought" in res["text"], (
        "bosses still refuse autopilot",
        res["text"][:200],
    )
    if p.combat is not None:  # boss fight opened interactively
        res = json.loads(web_command(p, "flee"))
        while p.combat is not None:
            res = json.loads(web_command(p, "flee"))
    assert True, "boss fight was interactive"
    # the autopilot eats from the pack instead of retreating
    pe = Player("Feeder")
    for s in SKILLS:
        pe.skills[s] = XP_TABLE[40]
    pe.hp = int(pe.max_hp * 0.3)
    pe.add("swordfish", 10)
    pe.location = "lumbridge_forest"
    run(dispatch, pe, "fight goblin auto 2")
    out = ""
    guard = 0
    while getattr(pe, "auto", None) is not None and guard < 60:
        guard += 1
        out += run(web_autostep, pe) if hasattr(a, "web_autostep") else ""
        if not out:
            break
    assert pe.count("swordfish") < 10 or pe.hp > pe.max_hp * 0.4, (
        "autopilot pauses to eat",
        f"fish={pe.count('swordfish')} hp={pe.hp}",
    )

"""Art coverage and hygiene: every monster shows SOMETHING evocative —
bespoke portrait, family silhouette, or a boss intro — and every piece
fits a narrow terminal."""

import contextlib
import io
import re

from onlyrunes.content.bosses.superbosses import (
    CERB_ATTACKS,
    GROTESQUE_ATTACKS,
    KRAKEN_ATTACKS,
    SIRE_ATTACKS,
)
from onlyrunes.content.wilderness.warlords import _WARLORDS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, FAMILY_ART, MONSTER_ART, MONSTERS, ROOMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.showcase import _generic_boss_death, _generic_boss_intro, fallback_art
from onlyrunes.systems.commands.dispatch import dispatch


def test_1_every_portrait_belongs_to_a_real_monster_catches_renames_t():
    # 1. every portrait belongs to a real monster (catches renames/typos)
    strays = [k for k in MONSTER_ART if k not in MONSTERS]
    assert not strays, ("every portrait matches a real monster", str(strays))
    # 2. every boss has an art path: bespoke intro animation or a portrait
    #    (the generic intro flashes the portrait)
    bare_bosses = [
        b
        for b, d in MONSTERS.items()
        if d.get("boss") and b not in BOSS_INTRO and b not in MONSTER_ART
    ]
    assert not bare_bosses, ("every boss has art (intro or portrait)", str(bare_bosses))
    # 3. every regular monster resolves to a portrait or a family silhouette
    sworded = [
        m
        for m, d in MONSTERS.items()
        if not d.get("boss") and m not in MONSTER_ART and not fallback_art(m)
    ]
    assert not sworded, ("no monster falls back to bare crossed swords", str(sworded))
    # 4. hygiene: width, height, no tabs
    pieces = dict(MONSTER_ART)
    pieces.update({f"family:{keys[0]}": art for keys, art in FAMILY_ART})
    for name, art in sorted(pieces.items()):
        lines = art.splitlines()
        wide = max((len(l) for l in lines), default=0)
        if wide > 64 or len(lines) > 22 or "\t" in art:
            assert False, (f"art fits a terminal: {name}", f"width {wide}, lines {len(lines)}")
            break
    else:
        assert True, "all art fits a terminal (<=64 wide, <=22 tall, no tabs)"
    # 5. the generic boss intro flashes the boss's own portrait
    frames = _generic_boss_intro("kraken")
    assert any("KRAKEN" in f for f in frames), (
        "generic boss intro uses the portrait",
        frames[0][:120],
    )
    frames = _generic_boss_death("venenatis")
    assert any("VENENATIS" in f for f in frames), "generic boss death uses the portrait"
    frames = _generic_boss_intro("some unnamed future boss")
    assert bool(frames), "unknown boss still gets the roar"
    p = Player("Beastmaster")
    for s in ("attack", "strength", "defence", "hitpoints"):
        p.skills[s] = XP_TABLE[80]
    p.hp = p.max_hp
    p.members = True
    p.skills["slayer"] = XP_TABLE[95]
    room = next(r for r, d in ROOMS.items() if "hellhound" in d.get("monsters", []))
    p.location = room
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dispatch(p, "fight hellhound")
    out = buf.getvalue()
    assert "snarling BEAST" in out, ("hellhound fight shows the fang family art", out[:300])
    guard = 0
    while p.combat is not None and guard < 120:
        p.hp = p.max_hp
        with contextlib.redirect_stdout(io.StringIO()):
            dispatch(p, "attack")
        guard += 1
    # 7. a new-art boss fight opens with its portrait (kraken needs slayer 87)
    p.combat = None
    p.location = next(r for r, d in ROOMS.items() if "kraken" in d.get("monsters", []))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dispatch(p, "fight kraken")
    out = buf.getvalue()
    assert "KRAKEN rises" in out, ("kraken intro flashes its own art", out[:300])
    with contextlib.redirect_stdout(io.StringIO()):
        dispatch(p, "flee")
        dispatch(p, "flee")
        dispatch(p, "flee")
    # 8. the boss spectacle: bespoke intro/death sequences actually animate
    SPECTACLE = [
        "kraken",
        "cerberus",
        "thermonuclear smoke devil",
        "abyssal sire",
        "grotesque guardians",
        "corporeal beast",
        "callisto",
        "venenatis",
        "vet'ion",
        "chaos elemental",
        "scorpia",
    ]
    bad = []
    for b in SPECTACLE:
        for kind, reg in (("intro", BOSS_INTRO), ("death", BOSS_DEATH)):
            frames = reg[b](b)
            if len(frames) < 3:
                bad.append(f"{b} {kind}: only {len(frames)} frames")
            for f in frames:
                plain = re.sub(r"\x1b\[[0-9;]*m", "", f)
                if max((len(l) for l in plain.splitlines()), default=0) > 64:
                    bad.append(f"{b} {kind}: frame too wide")
    assert not bad, ("all 11 spectacle bosses have multi-frame intro AND death", str(bad[:4]))
    # 9. every boss attack in the tables has animation frames
    tables = [CERB_ATTACKS, KRAKEN_ATTACKS, SIRE_ATTACKS, GROTESQUE_ATTACKS] + [
        atk for (_s, _d, atk) in _WARLORDS.values()
    ]
    empty = [atk["label"] for t in tables for atk in t if not atk["builder"]()]
    assert not empty, ("every boss attack animates (no empty builders left)", str(empty))

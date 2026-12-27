"""Every monster has a picture, and every picture fits a phone or a small terminal."""

from __future__ import annotations

import random

from helpers import do

from onlyrunes.content.bosses.superbosses import (
    CERB_ATTACKS,
    GROTESQUE_ATTACKS,
    KRAKEN_ATTACKS,
    SIRE_ATTACKS,
)
from onlyrunes.content.wilderness.warlords import _WARLORDS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSS_DEATH, BOSS_INTRO, FAMILY_ART, MONSTER_ART, MONSTERS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.showcase import _generic_boss_death, _generic_boss_intro, fallback_art


def test_every_portrait_belongs_to_a_monster():
    strays = [k for k in MONSTER_ART if k not in MONSTERS]
    assert not strays, f"every portrait matches a real monster: {strays}"


def test_every_boss_has_an_intro_or_a_portrait():
    bare_bosses = [
        b
        for b, d in MONSTERS.items()
        if d.get("boss") and b not in BOSS_INTRO and b not in MONSTER_ART
    ]
    assert not bare_bosses, f"every boss has art (intro or portrait): {bare_bosses}"


def test_no_monster_falls_back_to_crossed_swords():
    sworded = [
        m
        for m, d in MONSTERS.items()
        if not d.get("boss") and m not in MONSTER_ART and not fallback_art(m)
    ]
    assert not sworded, f"no monster falls back to bare crossed swords: {sworded}"


def test_all_art_fits_a_terminal():
    pieces = dict(MONSTER_ART) | {f"family:{keys[0]}": art for keys, art in FAMILY_ART}
    for name, art in sorted(pieces.items()):
        lines = art.splitlines()
        wide = max((len(line) for line in lines), default=0)
        assert wide <= 64 and len(lines) <= 22 and "\t" not in art, (
            f"art fits a terminal: {name}: width {wide}, lines {len(lines)}"
        )


def test_a_boss_without_its_own_intro_shows_its_portrait():
    frames = _generic_boss_intro("kraken")
    assert any("KRAKEN" in f for f in frames), (
        f"generic boss intro uses the portrait: {frames[0][:120]}"
    )
    frames = _generic_boss_death("venenatis")
    assert any("VENENATIS" in f for f in frames), "generic boss death uses the portrait"
    frames = _generic_boss_intro("some unnamed future boss")
    assert bool(frames), "unknown boss still gets the roar"


def test_a_fight_opens_with_the_art():
    random.seed(6)
    p = Player("Beastmaster")
    for s in ("attack", "strength", "defence", "hitpoints"):
        p.skills[s] = XP_TABLE[80]
    p.hp = p.max_hp
    p.members = True
    p.skills["slayer"] = XP_TABLE[95]
    room = next(r for r, d in ROOMS.items() if "hellhound" in d.get("monsters", []))
    p.location = room
    out = do(p, "fight hellhound")
    assert "snarling BEAST" in out, f"hellhound fight shows the fang family art: {out[:300]}"
    guard = 0
    while p.combat is not None and guard < 120:
        p.hp = p.max_hp
        do(p, "attack")
        guard += 1
    # kraken needs slayer 87
    p.combat = None
    p.location = next(r for r, d in ROOMS.items() if "kraken" in d.get("monsters", []))
    out = do(p, "fight kraken")
    assert "KRAKEN rises" in out, f"kraken intro flashes its own art: {out[:300]}"


def test_boss_intros_and_deaths_have_several_frames():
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
                plain = strip_ansi(f)
                if max((len(line) for line in plain.splitlines()), default=0) > 64:
                    bad.append(f"{b} {kind}: frame too wide")
    assert not bad, f"all 11 spectacle bosses have multi-frame intro AND death: {bad[:4]}"


def test_every_boss_attack_has_frames():
    tables = [CERB_ATTACKS, KRAKEN_ATTACKS, SIRE_ATTACKS, GROTESQUE_ATTACKS] + [
        atk for (_s, _d, atk) in _WARLORDS.values()
    ]
    empty = [atk["label"] for t in tables for atk in t if not atk["builder"]()]
    assert not empty, f"every boss attack animates (no empty builders left): {empty}"

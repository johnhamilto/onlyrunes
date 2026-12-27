"""Training dummies, the trophy hall and the dungeon: 'dummy', 'mount' and 'dungeon'."""

from __future__ import annotations

import contextlib
import copy
import io

from onlyrunes.core.parsing import pick_boss
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, ROOMS, Monster, command
from onlyrunes.core.term import say, strip_ansi
from onlyrunes.systems.combat.boss_access import boss_kills
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import accuracy, player_attack
from onlyrunes.systems.combat.player_turn import attack_mods
from onlyrunes.systems.house.upgrades import (
    DUNGEON_COST,
    DUNGEON_KILLS,
    MOUNT_COST,
    MOUNT_KILLS,
    need_home,
)


def _hit_odds(p: Player, m: Monster) -> tuple[float, int] | str:
    """(hit chance, max hit) for the player as they stand, using nothing up; or
    what stops them from attacking."""
    q = copy.copy(p)
    q.inventory, q.equipment, q.skills = dict(p.inventory), dict(p.equipment), dict(p.skills)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        atk = player_attack(q, m)
    if not atk:
        return " ".join(strip_ansi(out.getvalue()).split())
    kind, atype, att, top = atk
    att, top = attack_mods(q, m, kind, att, top)
    foe = (m["defence"] + 9) * (m.get("dbonus", {}).get(atype, 0) + 64)
    return accuracy(att, foe), top


@command("dummy")
def cmd_dummy(p: Player, arg: str) -> None:
    if need_home(p, "training dummies"):
        return
    want = arg.strip().lower()
    name = want if want in MONSTERS else next((m for m in MONSTERS if want and want in m), None)
    if not name:
        say("'dummy <monster>', for example 'dummy hellhound'.", "grey")
        return
    m = new_monster(p, name)
    odds = _hit_odds(p, m)
    if isinstance(odds, str):
        say(odds, "byellow")
        return
    chance, top = odds
    each = chance * top / 2
    say(f"Against the {name}, as you are now ({p.style}):", "brown")
    print(f"  Hit chance {chance:.0%}, max hit {top}, about {each:.1f} damage a turn.")
    if each > 0:
        print(
            f"  It has {m['hp']} health, so about {max(1, round(m['hp'] / each)):,} turns. "
            f"Its max hit is {m['max_hit']}."
        )


@command("mount")
def cmd_mount(p: Player, arg: str) -> None:
    if need_home(p, "trophy hall"):
        return
    mounted = p.home["mounted"]
    ready = [
        b
        for b in MONSTERS
        if MONSTERS[b].get("boss") and boss_kills(p, b) >= MOUNT_KILLS and b not in mounted
    ]
    want = arg.strip().lower()
    boss = pick_boss(want, ready)
    if not boss:
        if want:
            say(
                f"You need {MOUNT_KILLS} kills of a boss to mount it"
                + (", and that one is up already." if pick_boss(want, mounted) else "."),
                "byellow",
            )
        say("  Mounted: " + (", ".join(mounted) or "none") + ".", "brown")
        say(
            f"  Ready to mount, {MOUNT_COST:,} coins each: " + (", ".join(ready) or "none") + ".",
            "grey",
        )
        return
    if not p.has("coins", MOUNT_COST):
        say(f"Mounting a trophy costs {MOUNT_COST:,} coins.", "byellow")
        return
    p.take("coins", MOUNT_COST)
    mounted.append(boss)
    say(f"The {boss} goes up on the wall. +3% damage to it from now on.", "gold", "bold")


def keepable(p: Player) -> list[str]:
    wild = {m for r in ROOMS.values() for m in r.get("monsters", [])}
    log = p.kill_log
    return [
        m
        for m in sorted(wild)
        if not MONSTERS[m].get("boss")
        and log.get(m, 0) >= DUNGEON_KILLS
        and m not in p.home["monsters"]
    ]


@command("dungeon")
def cmd_dungeon(p: Player, arg: str) -> None:
    if need_home(p, "dungeon"):
        return
    kept, want = p.home["monsters"], arg.strip().lower()
    if want.startswith(("remove", "free")):
        gone = pick_boss(want.partition(" ")[2], kept)
        if not gone:
            say("Free which one? You keep: " + (", ".join(kept) or "none") + ".", "grey")
            return
        kept.remove(gone)
        say(f"You let the {gone} go.", "grey")
        return
    can = keepable(p)
    mon = pick_boss(want, can)
    if not mon:
        if want:
            say(
                f"You can keep monsters you have killed {DUNGEON_KILLS} times, but no bosses.",
                "byellow",
            )
        say(f"  In your dungeon ({len(kept)}/3): " + (", ".join(kept) or "none") + ".", "brown")
        say("  You could add: " + (", ".join(can) or "nothing yet") + ".", "grey")
        say("  'dungeon <monster>' adds one, 'dungeon remove <monster>' frees one.", "grey")
        return
    cost = DUNGEON_COST.get(MONSTERS[mon].get("rank", ""), 50_000)
    if len(kept) >= 3:
        say("Your dungeon is full. 'dungeon remove <monster>' makes room.", "byellow")
        return
    if not p.has("coins", cost):
        say(f"Catching a {mon} costs {cost:,} coins.", "byellow")
        return
    p.take("coins", cost)
    kept.append(mon)
    say(f"A {mon} now paces your dungeon. (-{cost:,} coins)", "bgreen")

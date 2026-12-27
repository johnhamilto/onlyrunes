"""The challenges: one logic puzzle on each path, new every raid."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from onlyrunes.content.toa.state import TOA_AUTO_CLEARS, TOA_PATHS, raid, toa
from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, paint, say

_DIRS = {"e": (0, 1), "w": (0, -1), "n": (-1, 0), "s": (1, 0)}
_BOUNCE = {
    "/": {"e": "n", "n": "e", "w": "s", "s": "w"},
    "\\": {"e": "s", "s": "e", "w": "n", "n": "w"},
}


def _light_path(z: dict[str, Any]) -> tuple[list[tuple[int, int, str]], list[int]]:
    """Follow Het's beam: ([(row, col, direction)], where it leaves)."""
    row, col, d, seen = z["row"], 0, "e", []
    spots = {tuple(v[:2]): v[2] for v in z["mirrors"].values()}
    while 0 <= row < 5 and 0 <= col < 5 and len(seen) < 60:
        seen.append((row, col, d))
        if (row, col) in spots:
            d = _BOUNCE[spots[row, col]][d]
        row, col = row + _DIRS[d][0], col + _DIRS[d][1]
    return seen, [row, col]


def _new_light() -> dict[str, Any]:
    while True:
        cells = random.sample([(r, c) for r in range(5) for c in range(5)], 6)
        z = {
            "row": random.randrange(5),
            "mirrors": {n: [r, c, random.choice("/\\")] for n, (r, c) in zip("abcdef", cells)},
        }
        path, end = _light_path(z)
        hit = {n for n, v in z["mirrors"].items() if any(tuple(v[:2]) == s[:2] for s in path)}
        if len(hit) < 4 or end == [z["row"], -1]:
            continue
        z["seal"] = end
        for n in random.sample(sorted(hit), random.choice((2, 3))):
            z["mirrors"][n][2] = "/" if z["mirrors"][n][2] == "\\" else "\\"
        if _light_path(z)[1] != z["seal"]:
            return z


def _show_light(p: Player, z: dict[str, Any]) -> None:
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
                line += paint(
                    f" {glass}{n.upper()} ", "bcyan" if (r, c) in lit else "white", "bold"
                )
            else:
                line += paint(f" {lit.get((r, c), '.')}  ", "byellow" if (r, c) in lit else "grey")
        if line.strip():
            print("    " + line)
    say("  'turn a' turns mirror A.", "grey")


_WATER_SETS = (
    (3, 5, (1, 2, 4)),
    (4, 7, (1, 2, 3, 5, 6)),
    (5, 8, (1, 2, 3, 4, 6, 7)),
    (5, 7, (1, 2, 3, 4, 6)),
    (3, 8, (1, 2, 4, 5, 6, 7)),
)


def _new_water() -> dict[str, Any]:
    small, big, goals = random.choice(_WATER_SETS)
    return {
        "size": {"small": small, "big": big},
        "has": {"small": 0, "big": 0},
        "goal": random.choice(goals),
    }


def _show_water(p: Player, z: dict[str, Any]) -> None:
    say(f"  The palm of Crondis needs exactly {z['goal']} measures, all in one jar.", "white")
    for jar in ("small", "big"):
        full = z["has"][jar]
        print(
            f"    {jar:6} "
            + paint("[" + "~" * full + "." * (z["size"][jar] - full) + "]", "bblue")
            + f" {full}/{z['size'][jar]}"
        )
    say("  'fill small', 'empty big', 'pour small' (into the other jar), then 'water'.", "grey")


def _new_tiles() -> dict[str, list[bool]]:
    z = {"lit": [True] * 9}
    for n in random.sample(range(9), random.randint(3, 5)):
        _press(z, n)
    return z if not all(z["lit"]) else _new_tiles()


def _press(z: dict[str, list[bool]], n: int) -> None:
    r, c = divmod(n, 3)
    for rr, cc in ((r, c), (r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
        if 0 <= rr < 3 and 0 <= cc < 3:
            z["lit"][rr * 3 + cc] = not z["lit"][rr * 3 + cc]


def _show_tiles(p: Player, z: dict[str, list[bool]]) -> None:
    say("  Light all nine tiles. A tile changes itself and the ones beside it.", "white")
    for r in range(3):
        print(
            "    "
            + " ".join(
                paint(
                    f"[{'*' if z['lit'][r * 3 + c] else ' '}{r * 3 + c + 1}]",
                    "byellow" if z["lit"][r * 3 + c] else "grey",
                )
                for c in range(3)
            )
        )
    say("  'press 5' steps on tile 5.", "grey")


BABOONS = ("red", "grey", "gold")


def _baboon_says(kind: str, who: str, speaker: str) -> str:
    if kind == "lies":
        return f"The {who} one is lying."
    subject = "I am" if who == speaker else f"The {who} one is"
    return subject + (" cursed." if kind == "is" else " not cursed.")


def _baboon_worlds(z: dict[str, dict[str, list[str]]]) -> list[str]:
    """Which baboon can be cursed, if exactly one of them tells the truth?"""
    out = []
    for cursed in BABOONS:
        for honest in BABOONS:
            truth = {
                s: (w == cursed) if k == "is" else (w != cursed) if k == "not" else w != honest
                for s, (k, w) in z["said"].items()
            }
            if all(truth[s] == (s == honest) for s in BABOONS):
                out.append(cursed)
    return out


def _new_baboons() -> dict[str, dict[str, list[str]]]:
    while True:
        z = {
            "said": {
                s: [
                    k := random.choice(("is", "not", "lies")),
                    random.choice([b for b in BABOONS if k != "lies" or b != s]),
                ]
                for s in BABOONS
            }
        }
        if len(set(_baboon_worlds(z))) == 1 and len({tuple(v) for v in z["said"].values()}) == 3:
            return z


def _show_baboons(p: Player, z: dict[str, dict[str, list[str]]]) -> None:
    say(
        "  Apmeken's sight shows you three baboons. One is cursed. Exactly ONE of the three "
        "tells the truth.",
        "white",
    )
    for s, (k, w) in z["said"].items():
        print(
            "    "
            + paint(f"{s:5}", {"red": "bred", "grey": "white", "gold": "gold"}[s], "bold")
            + f' "{_baboon_says(k, w, s)}"'
        )
    say("  'accuse red' names the cursed one. A wrong answer hurts.", "grey")


TOA_PUZZLES = {
    "het": (_new_light, _show_light),
    "crondis": (_new_water, _show_water),
    "scabaras": (_new_tiles, _show_tiles),
    "apmeken": (_new_baboons, _show_baboons),
}


def _toa_path(p: Player) -> str | None:
    return p.location[4:] if p.location[4:] in TOA_PATHS and p.location.startswith("toa_") else None


def puzzle(p: Player) -> tuple[str | None, dict[str, Any] | None]:
    """(path, puzzle) if there is an unsolved one here."""
    r, path = raid(p), _toa_path(p)
    if not r or not path or path in r["solved"]:
        return None, None
    if path not in r["puzzle"]:
        r["puzzle"][path] = TOA_PUZZLES[path][0]()
    return path, r["puzzle"][path]


def puzzle_shown(p: Player) -> None:
    path, z = puzzle(p)
    if path:
        banner(f"The Path of {path.capitalize()}", color="gold", line_color="brown")
        TOA_PUZZLES[path][1](p, z)
        if toa(p)["clears"] >= TOA_AUTO_CLEARS:
            say("  You know these tombs now: 'solve' does it for you.", "grey")


def _puzzle_done(p: Player, path: str) -> bool:
    r = p.raid
    r["solved"].append(path)
    r["puzzle"].pop(path, None)
    r["points"] += 500
    say(
        f"The way opens. {TOA_PATHS[path].title()} is waiting. ('fight {TOA_PATHS[path]}')",
        "bgreen",
        "bold",
    )
    return True


def cmd_toa_puzzle(verb: str) -> Callable[..., Any]:
    def command(p: Player, arg: str) -> bool | None:
        path, z = puzzle(p)
        want = {
            "turn": "het",
            "fill": "crondis",
            "empty": "crondis",
            "pour": "crondis",
            "water": "crondis",
            "press": "scabaras",
            "accuse": "apmeken",
            "solve": path,
        }[verb]
        if not path or path != want:
            say("There is nothing here to do that to.", "grey")
            return None
        word = arg.strip().lower()
        if verb == "solve":
            if toa(p)["clears"] < TOA_AUTO_CLEARS:
                say(f"You can skip the puzzles after {TOA_AUTO_CLEARS} finished raids.", "byellow")
                return None
            return _puzzle_done(p, path)
        if verb == "turn":
            if word not in z["mirrors"]:
                say("Turn which mirror? " + ", ".join(n.upper() for n in z["mirrors"]))
                return None
            v = z["mirrors"][word]
            v[2] = "/" if v[2] == "\\" else "\\"
            solved = _light_path(z)[1] == z["seal"]
        elif verb == "press":
            if not word.isdigit() or not 1 <= int(word) <= 9:
                say("Press which tile, 1 to 9?")
                return None
            _press(z, int(word) - 1)
            solved = all(z["lit"])
        elif verb == "accuse":
            if word not in BABOONS:
                say("Accuse red, grey or gold.")
                return None
            solved = word in _baboon_worlds(z)
            if not solved:
                p.hp = max(1, p.hp - p.max_hp // 5)
                p.raid["puzzle"][path] = _new_baboons()
                say(
                    f"Wrong. The cursed one bites you for {p.max_hp // 5}, and three others take "
                    "their places.",
                    "bred",
                )
        elif verb == "water":
            solved = z["goal"] in z["has"].values()
            if not solved:
                say(f"The palm needs {z['goal']} measures in one jar.", "byellow")
                return None
        else:
            if word not in z["has"]:
                say("Which jar, small or big?")
                return None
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
        puzzle_shown(p)
        return True

    return command


for _v in ("turn", "fill", "empty", "pour", "water", "press", "accuse", "solve"):
    command(_v)(cmd_toa_puzzle(_v))

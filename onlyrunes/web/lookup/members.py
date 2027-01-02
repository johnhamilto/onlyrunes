"""How to train thieving, agility, farming, construction and hunter."""

from __future__ import annotations

from onlyrunes.content.desert.pyramid_plunder import PLUNDER_TIERS
from onlyrunes.core.tables import PICKPOCKET, ROOMS
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.training import MEMBERS, Guide, Row, trains
from onlyrunes.systems.house.building import FURNITURE
from onlyrunes.systems.house.contracts import CONTRACTS
from onlyrunes.systems.skills.agility import AGILITY_COURSE
from onlyrunes.systems.skills.birdhouses import BIRD_HOUSES, FILLS_IN
from onlyrunes.systems.skills.falconry import FALCONRY
from onlyrunes.systems.skills.farming import SEEDS, crop_name, crop_xp
from onlyrunes.systems.skills.gardeners import GARDENERS
from onlyrunes.systems.skills.graceful import MARK_CHANCE
from onlyrunes.systems.skills.hunter import HUNT, ground_name
from onlyrunes.systems.skills.thieving import STALLS
from onlyrunes.web.lookup.wording import mats, where


@trains("thieving")
def _thieving() -> Guide:
    return (
        [
            MEMBERS,
            "Plunder moves up a room each time, as far as your level allows.",
            "The rogue outfit doubles what pockets give. It comes from the maze in the Rogues' Den.",
        ],
        [(v[0], "pickpocket " + n, v[1], where("pickpocket", n)) for n, v in PICKPOCKET.items()]
        + [(v[0], "steal " + n, v[1], where("stalls", n)) for n, v in STALLS.items()]
        + [(50, "crack", 70, "Rogues' Den, below Burthorpe: coins and gems")]
        + [
            (lv, f"plunder, room {i}", xp, ROOMS["plunder_pyramid"]["name"])
            for i, (lv, xp) in enumerate(PLUNDER_TIERS, 1)
        ],
    )


@trains("agility")
def _agility() -> Guide:
    rows: list[Row] = []
    for r in ROOMS.values():
        course = r.get("agility_course")
        if course:
            lv, xp, _dmg, *n = AGILITY_COURSE if course is True else course
            rows.append((lv, "agility at " + r["name"], xp, f"{n[0]} obstacles a lap" if n else ""))
    return (
        [
            MEMBERS,
            "XP is per obstacle. A fall gives half.",
            "Agility makes each room you run cost less energy, from 8 to 3, "
            "and brings energy back up to three times as fast.",
            f"One finished rooftop lap in {round(1 / MARK_CHANCE)} gives a mark of grace. "
            "Grace in Burthorpe trades them for graceful clothes.",
        ],
        rows,
    )


@trains("farming")
def _farming() -> Guide:
    return (
        [
            MEMBERS,
            "'farm <seed>' plants, waters and picks. XP is per harvest; "
            "watering a crop adds more, and makes it grow twice as fast.",
            "Trees grow slowly by themselves. The XP is for the grown tree.",
            "Gardeners plant the seeds in your bank and bank the harvest, with no XP "
            "for you: "
            + ", ".join(
                f"{ROOMS[r]['name']} (level {lv}, {fee:,} coins)"
                for r, (_n, lv, fee) in GARDENERS.items()
            )
            + ".",
            "Wyson in Falador Park trades mole claws and skins for seeds.",
        ],
        [
            (s[1], "farm " + crop_name(n), crop_xp(n, (s[4] + s[5]) / 2), where("patches", s[0]))
            for n, s in SEEDS.items()
        ],
    )


@trains("construction")
def _construction() -> Guide:
    return (
        [
            MEMBERS,
            "Build in your house, reached from Rimmington. Build a piece "
            "again as often as you like, for example build oak larder all.",
            "Planks come from the sawmill north of the Grand Exchange. Teak and "
            "mahogany grow at Tai Bwo Wannai.",
            "Contracts give more XP per plank. Get one in Varrock, Falador or "
            "Ardougne with contract new, then contract go and contract fix. "
            + " ".join(
                f"{t.capitalize()}, level {d[0]}: {d[3]} to {d[4]} {d[1]}s, "
                f"{d[5] * XP_RATE:,} bonus XP."
                for t, d in CONTRACTS.items()
            ),
        ],
        [(f[0], "build " + n, f[2], mats(f[1])) for n, f in FURNITURE.items()],
    )


@trains("hunter")
def _hunter() -> Guide:
    rows: list[tuple[int, str, float, str]] = [
        (h.level, "settrap " + n, h.xp, f"{h.trap}, {ground_name(h.ground)}, {h.spring} actions")
        for n, h in HUNT.items()
    ]
    rows += [(v[0], "falcon " + n, v[1], f"Piscatoris, gives {v[2]}") for n, v in FALCONRY.items()]
    rows += [
        (v[2], "birdhouse " + logs, v[3], f"Fossil Island, crafting {v[0]}, {FILLS_IN} actions")
        for logs, v in BIRD_HOUSES.items()
    ]
    rows.append((80, "track", 1950, "herbiboar, Mushroom Forest, herblore 31. Up to 2,461 at 99"))
    return (
        [
            MEMBERS,
            "Traps and bird houses work while you do something else: set them, then come back.",
            "Falconry is the way to train without waiting. Herbiboars give the most for each "
            "catch, and herbs.",
        ],
        rows,
    )

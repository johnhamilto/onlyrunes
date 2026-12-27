"""Construction: sawing planks, building furniture and going home."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import an, banner, paint, say, session
from onlyrunes.systems.house.upgrades import plank_xp
from onlyrunes.systems.world.look import cmd_look

# furniture -> (construction level, {materials}, xp, perk blurb)
FURNITURE = {
    "crude chair": (1, {"plank": 2}, 58, "somewhere to sit. It's a start."),
    "oak bed": (10, {"oak plank": 3}, 180, "'rest' at home restores EVERYTHING — prayers included"),
    "workbench": (20, {"oak plank": 4}, 240, "works as an anvil — 'smith' at home"),
    "kitchen range": (25, {"plank": 4, "steel bar": 1}, 140, "'cook' at home"),
    "chapel altar": (
        45,
        {"oak plank": 6, "gold bar": 1},
        360,
        "'pray altar' at home restores prayer points",
    ),
    "portal chamber": (
        65,
        {"oak plank": 8, "law rune": 20},
        480,
        "'home' teleports you here from anywhere",
    ),
    # these are for training: build them again and again
    "oak table": (22, {"oak plank": 4}, 240, "good for training"),
    "carved oak table": (31, {"oak plank": 6}, 360, "good for training"),
    "oak larder": (33, {"oak plank": 8}, 480, "good for training"),
    "mahogany table": (52, {"mahogany plank": 6}, 840, "good for training"),
    "teak bench": (66, {"teak plank": 6}, 540, "good for training"),
    "oak dungeon door": (74, {"oak plank": 10}, 600, "good for training"),
    "gnome bench": (77, {"mahogany plank": 6}, 840, "good for training"),
}
SAW = {"logs": ("plank", 25), "oak logs": ("oak plank", 60)}


@command("saw", repeats=True)
def cmd_saw(p: Player, arg: str) -> bool | None:
    if p.location != "sawmill":
        say("You need the sawmill, north of the Grand Exchange.", "grey")
        return None
    want = arg.strip().lower() or next((logs for logs in SAW if p.has(logs)), "logs")
    logs = want if want in SAW else want + " logs" if want + " logs" in SAW else None
    if not logs:
        say("The sawmill takes: " + ", ".join(SAW), "grey")
        return None
    plank, fee = SAW[logs]
    if not p.has(logs):
        say(f"You have no {logs}.", "byellow")
        return None
    if not p.has("coins", fee):
        say(f"The operator charges {fee} coins per {plank}.", "byellow")
        return None
    p.take(logs)
    p.take("coins", fee)
    p.add(plank)
    say(f"The saw screams through the {logs} — one {plank}. (-{fee} coins)")
    return True


def _list_furniture(p: Player) -> None:
    banner("Your House — Construction", color="brown", line_color="brown")
    for name, (lvl, mats, _xp, perk) in FURNITURE.items():
        built = name in p.house
        mark = (paint("✓ ", "bgreen") if built else "") + paint(
            f"lvl {lvl}: " + ", ".join(f"{q}x {m}" for m, q in mats.items()), "grey"
        )
        print(
            "  "
            + paint(f"{name:17}", "bwhite" if not built else "grey")
            + mark
            + "  "
            + paint(perk, "bcyan")
        )
    say(
        "  'build <furniture> [n|all]' — you'll need a hammer. Build a "
        "piece again to replace it: the XP is the same. Planks come from "
        "the Varrock sawmill.",
        "grey",
    )


@command("build", repeats=True)
@extensible
def cmd_build(p: Player, arg: str) -> bool | None:
    if not p.members:
        say("Construction is a members skill. Type 'membership' to unlock it.", "bmagenta")
        return None
    if p.location != "your_house":
        say("You can only build in your own house ('go house' from Rimmington).", "grey")
        return None
    want = arg.strip().lower()
    if not want:
        if not session.quiet:
            _list_furniture(p)
        return None
    name = want if want in FURNITURE else next((f for f in FURNITURE if want in f), None)
    if not name:
        say("You can't build that. ('build' lists your options.)", "grey")
        return None
    lvl, mats, xp, perk = FURNITURE[name]
    if p.lvl("construction") < lvl:
        say(f"You need construction level {lvl} for {an(name)}.", "byellow")
        return None
    if not p.find_tool("hammer"):
        say("You need a hammer.", "byellow")
        return None
    missing = [f"{q}x {m}" for m, q in mats.items() if not p.has(m, q)]
    if missing:
        say("You still need: " + ", ".join(missing) + ".", "byellow")
        return None
    for m, q in mats.items():
        p.take(m, q)
    if name in p.house:
        say(f"You take out the old {name} and build a new one.", "bgreen")
    else:
        p.house.append(name)
        if not session.quiet:
            banner(f"Built: {name}", color="brown", line_color="brown")
        say(f"You hammer the {name} together. ({perk})", "bgreen")
    p.gain_xp("construction", plank_xp(p, xp))
    return True


@command("home")
def cmd_home(p: Player, _a: str) -> None:
    if "portal chamber" not in p.house:
        say("You have no portal chamber. (Build one in your house — construction 65.)", "grey")
        return
    if p.location == "your_house":
        say("You're already home.", "grey")
        return
    say(
        "The portal hums and folds the world around you — you step out into your own house.",
        "bmagenta",
    )
    p.location = "your_house"
    cmd_look(p, "")

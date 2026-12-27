"""Help: the list of commands, the starting tips and where to report a bug."""

from __future__ import annotations

from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, paint, say


@command("help", "commands", "?")
def cmd_help(_p: Player, _a: str) -> None:
    banner("Commands")
    groups = {
        "Move": "look (l), go <dir>, n/s/e/w, up/down, "
        "goto <place|bank|ge…> (auto-walk anywhere you've explored), "
        "exits — and Enter on an empty line repeats your last command",
        "Info": "me (character card), stats [skill], inventory (i) [filter], "
        "equipment, quests, examine <item|creature>, bestiary",
        "Combat": "fight [monster], spec (special attack), "
        "train <attack|strength|defence|shared>, "
        "style <melee|ranged|magic|stab|slash|crush>, "
        "autocast <spell>, eat [food], drink [potion], "
        "autoeat on/off (eat when badly hurt, in auto-fights too)",
        "Gear": "equip <item>, unequip <slot>, "
        "gear <melee|ranged|magic> (wear your best kit + switch "
        "style), drop <item> [n|all]",
        "Skilling": "chop [tree], mine [rock], fish, cook [food], light [logs], "
        "bury [bones], smelt <bar>, smith <metal> <item>, spin, tan, "
        "craft <item>, cut <gem>, fletch <bow>, craftrune, "
        "skillcape <skill>, "
        "farm <seed> (plant, water, pick), farm (your patches), gardeners, "
        "saw <logs>, build (your house), home, "
        "settrap <creature>, check (traps) — "
        "add a count, or 'all' to go on until you stop: 'mine iron 10', 'cook all'",
        "Magic": "cast <spell> (teleports), alch <item> [n|all], autocast <combat spell>, "
        "enchant <ring>",
        "Town": "bank, deposit/withdraw <item> [n], shop, buy/sell <item> [n], "
        "ge buy <item> [n], ge sell <item> [n|all]",
        "Quests": "talk, search",
        "System": "save, tutorial, feedback, help, quit",
    }
    for g, c in groups.items():
        say(f"\n{g}:")
        say("  " + c)


GITHUB_ISSUES = "https://github.com/johnhamilto/onlyrunes/issues"


def intro_tips() -> None:
    """A concise getting-started guide for brand-new players."""
    banner("Getting Started", color="bgreen", line_color="green")
    for k, v in [
        (
            "Move",
            "type a direction (n/s/e/w) — or tap the arrow buttons. "
            "'goto <place>' walks anywhere you've been.",
        ),
        ("Look", "'look' shows what's here, who's around, and your exits."),
        ("Fight", "'fight chicken' (or tap a creature). Win XP and loot."),
        ("Repeat", "Enter on an empty line repeats your last command — great for grinding."),
        ("Progress", "'me' for your character card; 'stats', 'inventory', 'equipment' for detail."),
        ("Spend", "'bank' to store loot; 'shop' and 'ge' to buy & sell."),
        ("Help", "'help' lists every command; 'tutorial' shows this again."),
    ]:
        print("  " + paint(f"{k}: ", "byellow") + paint(v, "white"))
    print(
        "  "
        + paint("First goal: ", "bcyan")
        + paint(
            "head west to the cow field, win a few fights, then bank your "
            "loot and cook the raw beef.",
            "white",
        )
    )
    print(
        "  "
        + paint("⚑ Heads up: ", "byellow")
        + paint("your progress saves in THIS browser only. Type ", "grey")
        + paint("save export", "byellow")
        + paint(" to back it up (vital before switching devices).", "grey")
    )


@command("tutorial", "guide", "intro")
def cmd_tutorial(_p: Player, _a: str) -> None:
    intro_tips()


@command("feedback", "bug", "report")
def cmd_feedback(_p: Player, _a: str) -> None:
    banner("Feedback & Bug Reports", color="bcyan", line_color="teal")
    say("  Found a bug, got stuck, or have an idea? We'd love to hear it!", "white")
    print("  " + paint("Report it here: ", "white") + paint(GITHUB_ISSUES, "bcyan", "bold"))
    say("  Tip: include what you were doing and (if you can) your character name.", "grey")

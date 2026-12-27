"""The game in a terminal: the title screen and the prompt."""

from __future__ import annotations

import os

from onlyrunes.core.banners import LOGO
from onlyrunes.core.player import Player
from onlyrunes.core.term import paint, rule, show_art
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.help import intro_tips
from onlyrunes.systems.saves import SAVE_PATH, load_game
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.web.api import resume_summary


def run(player: Player, greet: bool = True) -> None:
    if greet:
        print(
            paint(f"\nWelcome to Gielinor, {player.name}! ", "bgreen", "bold")
            + paint("Type 'help' for commands.", "grey")
        )
        intro_tips()
        print()
        cmd_look(player, "")
    while True:
        try:
            raw = input(paint("\n> ", "bgreen", "bold"))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not dispatch(player, raw):
            break


def main() -> None:
    show_art(LOGO, "gold")
    print(paint("        Adventures in Gielinor".center(78), "bgreen"))
    print(paint("   A love letter to Old School RuneScape".center(78), "grey"))
    rule("brown")
    if os.path.exists(SAVE_PATH):
        choice = input(paint("\nA saved game exists. Load it? (y/n) ", "byellow")).strip().lower()
        player = load_game() if choice.startswith("y") else None
        if player:
            resume_summary(player)
            run(player, greet=False)
            return
    name = input(paint("\nWhat is your name, adventurer? ", "bcyan")).strip() or "Guest"
    run(Player(name))

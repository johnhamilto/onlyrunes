"""What happens when the player dies or loses a duel."""

from __future__ import annotations

from onlyrunes.core.banners import ART_DEATH
from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.term import banner, say, show_art
from onlyrunes.systems.combat.status import clear_status


# --- combat & farm actions ------------------------------------------------
@extensible
def handle_death(p: Player) -> None:
    if p.god:  # [dev] god mode refuses death
        p.hp = p.max_hp
        say("[dev] God mode shrugs off the killing blow.", "bmagenta", "bold")
        return
    clear_status(p)
    show_art(ART_DEATH, "bred")
    banner("YOU HAVE DIED", color="bred", line_color="red")
    say("You wake in Lumbridge, your wounds bound. Your items are safe.", "grey")
    if p.cave_wave:
        p.cave_wave = 0
        say("Your Fight Caves run is over.", "byellow")
    if p.inferno_wave:
        p.inferno_wave = 0
        say("Your Inferno run ends in the flames.", "byellow")
    p.hp = p.max_hp
    p.location = "lumbridge_castle"


def duel_loss(p: Player) -> bool:
    duel = p.duel
    p.duel = None
    p.combat = None
    clear_status(p)
    p.hp = max(p.hp, 1)
    stake = duel["stake"] if duel else 0
    say(
        f"The Duelmaster collects your stake of {stake:,} coins. The "
        "medics drag you out \u2014 beaten, breathing, and poorer.",
        "byellow",
    )
    p.location = "duel_arena"
    return True

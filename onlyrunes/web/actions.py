"""What you can do right now, as buttons: your moves in a fight, or what the room has."""

from __future__ import annotations

import json

import onlyrunes.web.buttons  # noqa: F401  (registers the buttons for each kind of place)
from onlyrunes.core.buttons import Button, Group, buttons_here
from onlyrunes.core.player import Player
from onlyrunes.core.tables import Monster
from onlyrunes.systems.character.consumables import foods_carried
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.skills.potions import handy_potion


def _fight(p: Player, m: Monster) -> Group:
    buttons: list[Button] = []
    if m.get("tell"):  # the answers to a boss's sign come first
        buttons += m["tell"]["choices"]
    if not m.get("siphon"):
        buttons += m.get("always") or []
    buttons.append(("Attack", "attack"))
    special = SPECIAL_ATTACKS.get(p.equipment.get("weapon") or "")
    if special:
        buttons.append((f"⚡ {special['name']} ({int(p.spec_energy)}%)", "spec"))
    foods, potion = foods_carried(p), handy_potion(p, m)
    if foods:
        buttons.append(("Eat " + foods[0].replace("saradomin ", ""), f"eat {foods[0]}"))
    if potion:
        buttons.append(("Drink " + potion.replace(" potion", ""), f"drink {potion}"))
    buttons += [("Pray", "pray"), ("Examine", f"examine {m['name']}"), ("Flee", "flee")]
    return Group(f"fighting {m['name']}", "monster", buttons)


def web_room_actions(player: Player) -> str:
    groups = [_fight(player, player.combat)] if player.combat else buttons_here(player)
    return json.dumps([group.as_dict() for group in groups])

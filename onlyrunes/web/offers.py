"""What can be done with an item whose name you tapped, wherever the text named it."""

from __future__ import annotations

import json

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, POTIONS, RAW_TO_COOKED, ROOMS, SHOPS, SPELLS
from onlyrunes.systems.character.spells import runes_short
from onlyrunes.systems.house.upgrades import room_view
from onlyrunes.systems.skills.farming import SEEDS


def _with_what_you_carry(p: Player, item: str) -> list[str]:
    facts, does = ITEMS[item], []
    if facts.get("heal"):
        does.append(f"eat {item}")
    if item in POTIONS:
        does.append(f"drink {item}")
    if facts.get("equip"):
        does.append(f"equip {item}")
    if facts.get("bury"):
        does.append(f"bury {item} all")
    if item.endswith("logs"):
        does.append(f"light {item}")
    if item in SEEDS and room_view(p).get("patches"):
        does.append(f"plant {item}")
    if item in RAW_TO_COOKED and room_view(p).get("range"):
        does.append(f"cook {item} all")
    return does


def _trades(p: Player, item: str) -> list[str]:
    room, does = room_view(p), []
    if room.get("bank") and p.bank.get(item):
        does += [f"withdraw {item}", f"withdraw {item} all"]
    if item in SHOPS.get(room.get("shop", ""), {}):
        does += [f"buy {item}", f"buy {item} 10"]
    if p.has(item):
        if room.get("ge"):
            does += [f"ge sell {item}", f"ge sell {item} all"]
        elif room.get("shop"):
            does.append(f"sell {item}")
        if room.get("bank"):
            does.append(f"deposit {item} all")
        does.append(f"drop {item}")
    return does


def _for_spell(p: Player, name: str) -> list[str]:
    """Cast it, or look for the runes that are missing."""
    spell = SPELLS[name]
    verb = {"combat": "autocast", "alch": "alch"}.get(spell["type"], "cast")
    cast = "alch " + name.split()[0] if verb == "alch" else f"{verb} {name}"
    short = runes_short(p, spell["runes"])
    ready = p.lvl("magic") >= spell["lvl"] and not short
    does = [cast] if ready and not (p.combat and verb != "autocast") else []
    return [*does, f"examine {name}", *(f"examine {rune}" for rune in short)]


def web_offers(player: Player, item: str) -> str:
    """The commands for an item, or for `spell:` and a name, as [{text, cmd}], likeliest first."""
    kind, _colon, spell = item.partition(":")
    if kind == "spell" and spell in SPELLS:
        return json.dumps([{"text": c, "cmd": c} for c in _for_spell(player, spell)])
    if item not in ITEMS:
        return "[]"
    does: list[str] = []
    if not player.combat:
        trades = _trades(player, item)
        selling = bool(SHOPS.get(ROOMS[player.location].get("shop", ""), {}).get(item))
        carried = _with_what_you_carry(player, item) if player.has(item) else []
        does = [*trades, *carried] if selling else [*carried, *trades]
        does += [f"unequip {slot}" for slot, worn in player.equipment.items() if worn == item]
    elif player.has(item):
        does = [c for c in _with_what_you_carry(player, item) if c.split()[0] in ("eat", "drink")]
    does.append(f"examine {item}")
    return json.dumps([{"text": command, "cmd": command} for command in does])

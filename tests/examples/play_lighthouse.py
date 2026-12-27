"""Plays tests/examples/lighthouse.py. A process of its own, so that no other test sees it."""

from __future__ import annotations

import importlib
import json
import random

from onlyrunes.web import api

importlib.import_module("examples.lighthouse")      # after the game: it adds to its places
random.seed(3)
api.enable_web()
old = json.loads(api.player_to_json(api.web_new_player("Ada's friend")))
del old["skills"]["sailing"]                    # a save from before the skill existed
player = api.player_from_json(json.dumps(old))
assert player.lvl("sailing") == 1
for skill in ("attack", "strength", "defence", "hitpoints"):
    player.skills[skill] = 200_000
player.hp, player.location = player.max_hp, "port_sarim"
player.inventory["shark"] = 20


def do(line: str) -> str:
    reply = json.loads(api.web_command(player, line))
    text = str(reply["text"])
    while reply["auto"]:
        reply = json.loads(api.web_autostep(player))
        text += reply["text"]
    return text


def buttons() -> list[str]:
    return [a["cmd"] for g in json.loads(api.web_room_actions(player)) for a in g["actions"]]


# the place and the skill
do("lighthouse")
assert player.location == "lighthouse"
assert "sail" in buttons()
assert json.loads(api.web_suggest(player, "sail s"))["suggest"][0][0] == "sail skiff"
do("sail skiff 5")
assert player.skills["sailing"] >= 5 * 20
assert "sailing" in do("stats").lower()

# the quest and the boss
assert "Ada" in do("talk ada")
assert "defeat the drowned keeper" in do("quests")
assert "fight the drowned keeper" in buttons()
do("fight the drowned keeper")
for _ in range(60):
    if player.combat is None:
        break
    do("attack" if player.hp > 15 else "eat shark")
assert player.quests["dark_lamp"] == "won"
assert "QUEST COMPLETE" in do("talk ada")

# the item: worn, explained, looked up, saved
do("equip storm lantern")
assert player.equipment["shield"] == "storm lantern"
assert "The Dark Lamp" in do("examine storm lantern")
assert "storm lantern" in api.web_lookup()
again = api.player_from_json(api.player_to_json(player))
assert again.skills["sailing"] == player.skills["sailing"]
assert again.quests["dark_lamp"] == "complete"
print("a place, an item, a skill, a boss and a quest, all from one module")

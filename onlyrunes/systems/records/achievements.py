"""Achievements."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, command
from onlyrunes.core.term import banner, paint
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.quests.journal import quest_stage

ACHIEVEMENTS = {
    "first_blood": ("First Blood", "Defeat your first monster."),
    "apprentice": ("Apprentice", "Reach total level 100."),
    "adventurer": ("Adventurer", "Reach total level 500."),
    "veteran": ("Veteran", "Reach total level 1000."),
    "skill_master": ("Skill Master", "Reach level 99 in any skill."),
    "quester": ("Quester", "Complete 3 quests."),
    "hero": ("Hero of Gielinor", "Complete every quest."),
    "herbalist": ("Herbalist", "Brew your first potion."),
    "dragonslayer": ("Dragonslayer", "Defeat the King Black Dragon."),
    "giant_slayer": ("Giant Slayer", "Defeat Obor, the Hill Giant boss."),
    "crandor_saved": ("Crandor's Saviour", "Complete the Dragon Slayer quest."),
    "fire_cape": ("JalYt Champion", "Conquer the Fight Caves and earn the fire cape."),
    "grave_robber": ("Grave Robber", "Put all six Barrows brothers to rest and loot the chest."),
    "whack_a_mole": ("Whack-a-Mole", "Defeat the Giant Mole beneath Falador Park."),
    "green_thumb": ("Green Thumb", "Harvest 25 crops from your patches."),
    "god_slayer": ("God Slayer", "Defeat all four generals of the God Wars Dungeon."),
    "taskmaster": ("Taskmaster", "Reach a 10-task slayer streak."),
    "hive_slayer": ("Hive Slayer", "Defeat both bodies of the Kalphite Queen."),
    "king_slayer": ("Kingsbane", "Defeat all three Dagannoth Kings."),
    "infernal": ("The Infernal", "Defeat TzKal-Zuk at the bottom of the Inferno."),
    "dreamless": ("Dreamless", "Wake Slepe: defeat the Nightmare."),
    "warlord": (
        "Lord of the Wastes",
        "Defeat Callisto, Venenatis, Vet'ion and the Corporeal Beast.",
    ),
    "apex_slayer": ("Apex Predator", "Defeat all five slayer superbosses."),
    "snake_charmer": ("Snake Charmer", "Defeat Zulrah, the serpent of Zul-Andra."),
    "dragonkin_bane": ("Dragonkin's Bane", "Complete Dragon Slayer II."),
    "vorkath": ("Vorkath", "Slay Vorkath, the undead dragon of Ungael."),
    "crystal_singer": ("Crystal Singer", "Complete Song of the Elves and open Prifddinas."),
    "monkey_business": ("Monkey Business", "Complete Monkey Madness and avenge the 10th squad."),
    "regent": ("Regent", "Be crowned regent of Miscellania."),
    "gloved": ("Gloved", "Defeat the Culinaromancer and claim the barrows gloves."),
    "dreamer": ("Dreamer", "Out-dream yourself and earn the lunar spellbook."),
    "gauntleted": ("Gauntleted", "Defeat the Crystalline Hunllef."),
    "stonebreaker": ("Stonebreaker", "Crack Zalcano with a pickaxe."),
    "deaths_end": ("Death's End", "Slay Nex, the Zarosian angel of death."),
    "final_boss": ("The Final Boss", "Defeat Verzik Vitur and claim the scythe of vitur."),
    "rich": ("Wealthy", "Hold 100,000 coins."),
}


@extensible
def earned_achievements(p: Player) -> set[str]:
    got = set()
    total = sum(p.base_lvl(s) for s in SKILLS)
    if p.kills >= 1:
        got.add("first_blood")
    if total >= 100:
        got.add("apprentice")
    if total >= 500:
        got.add("adventurer")
    if total >= 1000:
        got.add("veteran")
    if any(p.base_lvl(s) >= 99 for s in SKILLS):
        got.add("skill_master")
    done = sum(1 for k in ALL_QUESTS if quest_stage(p, k) == "complete")
    if done >= 3:
        got.add("quester")
    if done >= len(ALL_QUESTS):
        got.add("hero")
    if p.potions_made >= 1:
        got.add("herbalist")
    bosses = p.bosses
    if "king black dragon" in bosses:
        got.add("dragonslayer")
    if "obor" in bosses:
        got.add("giant_slayer")
    if quest_stage(p, "dragon_slayer") == "complete":
        got.add("crandor_saved")
    if "tztok-jad" in bosses:
        got.add("fire_cape")
    if p.barrows_loots >= 1:
        got.add("grave_robber")
    if "giant mole" in bosses:
        got.add("whack_a_mole")
    if p.crops >= 25:
        got.add("green_thumb")
    if all(
        g in bosses
        for g in ("general graardor", "kree'arra", "k'ril tsutsaroth", "commander zilyana")
    ):
        got.add("god_slayer")
    if p.task_streak >= 10:
        got.add("taskmaster")
    if "kalphite queen" in bosses:
        got.add("hive_slayer")
    if all(k in bosses for k in ("dagannoth rex", "dagannoth prime", "dagannoth supreme")):
        got.add("king_slayer")
    if "tzkal-zuk" in bosses:
        got.add("infernal")
    if "the nightmare" in bosses:
        got.add("dreamless")
    if all(w in bosses for w in ("callisto", "venenatis", "vet'ion", "corporeal beast")):
        got.add("warlord")
    if all(
        b in bosses
        for b in (
            "kraken",
            "cerberus",
            "abyssal sire",
            "grotesque guardians",
            "thermonuclear smoke devil",
        )
    ):
        got.add("apex_slayer")
    if "zulrah" in bosses:
        got.add("snake_charmer")
    if quest_stage(p, "dragon_slayer_2") == "complete":
        got.add("dragonkin_bane")
    if "vorkath" in bosses:
        got.add("vorkath")
    if quest_stage(p, "song_of_the_elves") == "complete":
        got.add("crystal_singer")
    if quest_stage(p, "monkey_madness") == "complete":
        got.add("monkey_business")
    if quest_stage(p, "throne_of_miscellania") == "complete":
        got.add("regent")
    if quest_stage(p, "recipe_for_disaster") == "complete":
        got.add("gloved")
    if "nex" in bosses:
        got.add("deaths_end")
    if "verzik vitur" in bosses:
        got.add("final_boss")
    if quest_stage(p, "lunar_diplomacy") == "complete":
        got.add("dreamer")
    if "crystalline hunllef" in bosses:
        got.add("gauntleted")
    if "zalcano" in bosses:
        got.add("stonebreaker")
    if p.coins >= 100000:
        got.add("rich")
    return got


def check_achievements(p: Player) -> None:
    """Unlock + announce any newly earned achievements."""
    have = p.achievements
    earned = earned_achievements(p)
    for key in [k for k in ACHIEVEMENTS if k in earned]:
        if key not in have:
            have.append(key)
            title, desc = ACHIEVEMENTS[key]
            print()
            banner("ACHIEVEMENT UNLOCKED", color="gold", line_color="byellow")
            print("  " + paint("★ " + title, "byellow", "bold") + paint("  —  " + desc, "grey"))


@command("achievements", "achievement", "diary")
def cmd_achievements(p: Player, _a: str) -> None:
    have = set(p.achievements)
    banner(f"Achievements  ({len(have)}/{len(ACHIEVEMENTS)})", color="gold")
    for key, (title, desc) in ACHIEVEMENTS.items():
        if key in have:
            print(
                "  "
                + paint("★ ", "byellow")
                + paint(f"{title:18}", "byellow", "bold")
                + paint(desc, "grey")
            )
        else:
            print("  " + paint("☆ ", "grey") + paint(f"{title:18}", "grey") + paint(desc, "grey"))

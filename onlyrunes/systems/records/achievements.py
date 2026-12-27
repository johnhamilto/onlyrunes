"""Achievements: what each one is called, when it is earned, and the list of them."""

from __future__ import annotations

from onlyrunes.core.hooks import extensible
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, command
from onlyrunes.core.term import banner, paint
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.records.conditions import (
    DAGANNOTH_KINGS,
    GOD_WARS_GENERALS,
    SLAYER_BOSSES,
    WILDERNESS_WARLORDS,
    Condition,
    beaten,
    finished,
    mastered_skills,
    quests_done,
)

# key: (title, what to do). content adds the ones that are earned elsewhere.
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


def _total_level(at_least: int) -> Condition:
    return lambda p: sum(p.base_lvl(s) for s in SKILLS) >= at_least


_EARNED_WHEN: dict[str, Condition] = {
    "first_blood": lambda p: p.kills >= 1,
    "apprentice": _total_level(100),
    "adventurer": _total_level(500),
    "veteran": _total_level(1000),
    "skill_master": lambda p: mastered_skills(p) >= 1,
    "quester": lambda p: quests_done(p) >= 3,
    "hero": lambda p: quests_done(p) >= len(ALL_QUESTS),
    "herbalist": lambda p: p.potions_made >= 1,
    "dragonslayer": beaten("king black dragon"),
    "giant_slayer": beaten("obor"),
    "crandor_saved": finished("dragon_slayer"),
    "fire_cape": beaten("tztok-jad"),
    "grave_robber": lambda p: p.barrows_loots >= 1,
    "whack_a_mole": beaten("giant mole"),
    "green_thumb": lambda p: p.crops >= 25,
    "god_slayer": beaten(*GOD_WARS_GENERALS),
    "taskmaster": lambda p: p.task_streak >= 10,
    "hive_slayer": beaten("kalphite queen"),
    "king_slayer": beaten(*DAGANNOTH_KINGS),
    "infernal": beaten("tzkal-zuk"),
    "dreamless": beaten("the nightmare"),
    "warlord": beaten(*WILDERNESS_WARLORDS),
    "apex_slayer": beaten(*SLAYER_BOSSES),
    "snake_charmer": beaten("zulrah"),
    "dragonkin_bane": finished("dragon_slayer_2"),
    "vorkath": beaten("vorkath"),
    "crystal_singer": finished("song_of_the_elves"),
    "monkey_business": finished("monkey_madness"),
    "regent": finished("throne_of_miscellania"),
    "gloved": finished("recipe_for_disaster"),
    "dreamer": finished("lunar_diplomacy"),
    "gauntleted": beaten("crystalline hunllef"),
    "stonebreaker": beaten("zalcano"),
    "deaths_end": beaten("nex"),
    "final_boss": beaten("verzik vitur"),
    "rich": lambda p: p.coins >= 100000,
}


@extensible
def earned_achievements(p: Player) -> set[str]:
    return {key for key, earned in _EARNED_WHEN.items() if earned(p)}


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

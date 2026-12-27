# Roadmap

Content plan for this fork, in build order. The original project finished its
"everything up to ToA" arc at commit `a896864` (29 July 2026) and left no
further written plan, so this one is ours.

| # | Update | Status |
|---|---|---|
| 1 | High-level skilling | Next |
| 2 | Tombs of Amascut | Planned |
| 3 | Collection log | Planned (tracking starts in update 1) |
| – | Zeah | Deferred |

## 1. High-level skilling

**Goal:** something new to unlock between level 70 and 99 in the skills that
stop early, and supplies that help with Nex and the raid.

| Skill | Last unlock today | Add |
|---|---|---|
| Mining | 70, adamantite | Runite ore (85) |
| Smithing | 75, adamant platebody | Rune bar (85), then rune gear (85 to 99) |
| Herblore | 66, super defence | Restore potion, super restore, Saradomin brew |
| Farming | 47, watermelon | Seeds for every herb the potions need |
| Agility | 52, Wilderness course | Rooftops: Seers' Village (60), Pollnivneach (70), Rellekka (80), Ardougne (90) |
| Runecrafting | 65, death runes | Blood runes |
| Construction | Trainable to 99 since December 2026 | Done: twenty house upgrades that need other skills |

Build in this order:

1. **Drop tracking.** Record boss drops in the save from now on. Nothing is
   shown yet. See update 3 for why this goes first.
2. **Restore potion.** Restores drained stats and takes a turn to drink. The
   auto potions unlock should use it. In a simulation of 300 Nex fights per
   level, four potions restoring 25 levels each raised wins from 4% to 55% at
   level 90, and from 25% to 90% at level 99.
3. **Runite mining and smithing.** Rune gear, `rune bar` included, already
   exists as items. The ore, the rocks and the recipes do not.
4. **Herbs, seeds and the higher potions.**
5. **Rooftop courses**, then runecrafting and construction.

**Done when:** each skill in the table has at least one new unlock at 80 or
above, and Nex is beatable at level 90 with restore potions but still hard
without them.

## 2. Tombs of Amascut

**Goal:** a replayable raid with a difficulty the player chooses.

- **Way in:** Sophanem, which already exists, through a short version of the
  Beneath Cursed Sands quest.
- **Layout:** four paths in any order (Crondis, Het, Scabaras, Apmeken). Each
  has one short challenge and one boss. The Wardens come last.
- **Difficulty:** a raid level built from invocations the player switches on.
  Old School RuneScape has 44. Start with 8 to 10 that make sense in text, such
  as fewer supplies, tougher bosses or no prayer.
- **Rewards:** one chest at the end. A higher raid level gives better odds.
- **Skills used:** the Het challenge can use mining, which ties in update 1.

Build in this order: quest and entrance, one path from start to finish, the
other three paths, the Wardens and the chest, then invocations.

Reuse the staged rooms from the Theatre of Blood
(`src/95_content_nex_tob.py`), and the style-switching boss turns from the
Hunllef and Zulrah.

**Done when:** the lowest raid level is beatable at level 85 to 90 with
Barrows-tier gear, the highest needs the best gear in the game, and leaving or
dying partway never traps the player.

## 3. Collection log

**Goal:** a reason to go back to every boss.

- `log` lists each boss with kills and the drops found, such as "3 of 5".
- `log <boss>` shows what is found, what is missing and how many of each.
- A message appears the first time a drop is found.
- A few rewards for finished pages. Cosmetic or convenience only.

About 56 boss drops today have a 10% chance or lower. Those are the starting
list, plus the raid rewards.

**Why tracking starts in update 1:** the save has kill counts but no record of
past drops, so anything found before tracking exists cannot be counted exactly.
When tracking starts, items the player is holding, wearing or has banked count
as found.

**Done when:** every boss with a rare drop has a page, and totals survive
`save export` and `save import`.

## Deferred

- **Zeah**, and with it the Chambers of Xeric. Revisit after update 3.
- **Multiplayer.** See `MULTIPLAYER.md`.
- **Clue scrolls and achievement diaries.** Not scheduled. Both would fit after
  the collection log.

## Still to decide

- **Auto-fight in the raid.** Suggested: manual only, so the raid stays a
  challenge after the Slayer unlocks.
- **Runite supply.** Suggested: a slow success rate at one or two rocks, so rune
  gear keeps its value.
- **What a finished log page pays.**

## Rules for every update

- One new numbered file in `src/`, plus tests in `tests/`.
- Follow Old School RuneScape for names and level requirements. XP here is five
  times higher for most gathering (a normal tree gives 125, not 25).
- Simulate boss win rates before release, with gear equipped through the game so
  the attack style is right.
- Tests cover edge cases, not every normal path, and stay quick. Run the files a
  change touches; run the whole suite for combat or save changes.
- Push and move on. No need to wait for or check the deploy.
- Old saves must load.
- New commands need suggestions in the command box, and new buttons must fit a
  390px-wide screen.

## Sources

Old School RuneScape Wiki, read 26 December 2026:
[Tombs of Amascut](https://oldschool.runescape.wiki/w/Tombs_of_Amascut),
[Runite ore](https://oldschool.runescape.wiki/w/Runite_ore),
[Runite bar](https://oldschool.runescape.wiki/w/Runite_bar),
[Rooftop courses](https://oldschool.runescape.wiki/w/Rooftop_Agility_Courses).
Current levels and drop counts come from this repo's code. Levels for the new
potions, seeds and runes, and the raid's reward list, still need checking when
each one is built.

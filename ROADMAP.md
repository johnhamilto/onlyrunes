# Roadmap

Content plan for this fork, in build order. The original project finished its
"everything up to ToA" arc at commit `a896864` (29 July 2026) and left no
further written plan, so this one is ours.

| # | Update | Status |
|---|---|---|
| 1 | High-level skilling | Next |
| 2 | Tombs of Amascut | Done |
| 3 | Collection log | Done |
| 4 | Theatre of Blood: six bosses on the shared raid system | Done |
| – | Zeah | Deferred |

## 1. High-level skilling

**Goal:** something new to unlock between level 70 and 99 in the skills that
stop early, and supplies that help with Nex and the raid.

| Skill | Last unlock today | Add |
|---|---|---|
| Mining | 85, runite | Done, December 2026 |
| Smithing | 99, rune platebody | Done, December 2026 |
| Herblore | 96, overload | Done: eleven higher potions, December 2026 |
| Farming | 85, torstol | Done: trees, gardeners, and seeds for every herb |
| Agility | 90, Ardougne rooftop | Done: nine rooftops, and journeys that take time |
| Prayer | 95, Turmoil, Anguish and Torment | Done: prayers to 77, and curses through The Temple at Senntisten |
| Runecrafting | 77, blood runes | Done: Blood Altar below Slepe |
| Construction | Trainable to 99 since December 2026 | Done: twenty house upgrades that need other skills |

Build in this order:

1. **Drop tracking.** Done, with the collection log (update 3).
2. **Restore potion.** Done, with the super restore and brews.
3. **Runite mining and smithing.** Done.
4. **Herbs, seeds and the higher potions.** Done.
5. **Rooftop courses.** Done, and blood runes too.

**Done when:** each skill in the table has at least one new unlock at 80 or
above, and Nex is beatable at level 90 with restore potions but still hard
without them.

## 2. Tombs of Amascut

**Done, December 2026.** 27 invocations, raid levels 0 to 410. Code in
`onlyrunes/content/toa/`.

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

Reuse the shared raid system
(`onlyrunes/systems/raids/`), and the style-switching boss turns from the
Hunllef and Zulrah.

**Done when:** the lowest raid level is beatable at level 85 to 90 with
Barrows-tier gear, the highest needs the best gear in the game, and leaving or
dying partway never traps the player.

## 3. Collection log

**Done.** `log` shows 93 items on 41 pages in four sections: bosses, raids,
minigames and monsters. `log <page>`, `log missing` and `log recent` go deeper.
The save records all loot from kills, so later pages can count it too. New rare
drops join the log by themselves (rules at the top of
`onlyrunes/systems/records/collection_log.py`). Buying an item never
counts.

For show only for now. Perks for finished pages or ranks may come later.

## Deferred

- **Zeah**, and with it the Chambers of Xeric. Revisit after update 3.
- **Multiplayer.** See `MULTIPLAYER.md`.
- **Clue scrolls and achievement diaries.** Not scheduled. Both would fit after
  the collection log.

## Also done in December 2026

- Burst and barrage spells, soul runes (Runecrafting 90)
- Monkfish, karambwan, anglerfish and dark crab; dragon and crystal harpoons
- Bonfires, skill cape perks and the cape rack, graceful clothes, boss pets
- The Grand Exchange sells only what you have had before and pays 40%. Every item
  has another first source, checked by `tests/test_ten.py`

## Still to decide

- **Auto-fight in the raid.** Suggested: manual only, so the raid stays a
  challenge after the Slayer unlocks.

## Rules for every update

- One new module in `onlyrunes/content/`, plus tests in `tests/`.
- Follow Old School RuneScape for names and level requirements. XP here is five
  times higher for most gathering (a normal tree gives 125, not 25).
- Simulate boss win rates before release, with gear equipped through the game so
  the attack style is right.
- Tests cover edge cases, not every normal path, and stay quick. Run the files a
  change touches; run the whole suite for combat or save changes.
- Push and move on. No need to wait for or check the deploy.
- Old saves must load.
- New commands need completions, and what a place offers needs a word to tap. No
  menus or bars of buttons: the text is the interface.
- Check both layouts: a phone and a computer.

## Sources

Old School RuneScape Wiki, read 26 December 2026:
[Tombs of Amascut](https://oldschool.runescape.wiki/w/Tombs_of_Amascut),
[Runite ore](https://oldschool.runescape.wiki/w/Runite_ore),
[Runite bar](https://oldschool.runescape.wiki/w/Runite_bar),
[Rooftop courses](https://oldschool.runescape.wiki/w/Rooftop_Agility_Courses).
Current levels and drop counts come from this repo's code. Levels for the new
potions, seeds and runes, and the raid's reward list, still need checking when
each one is built.

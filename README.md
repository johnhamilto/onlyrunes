# OnlyRunes

A text adventure inspired by Old School RuneScape, in the browser or a terminal.
Play it at **https://johnhamilto.github.io/onlyrunes/**.

This is an unofficial fork of [OnlyRunes/onlyrunes](https://github.com/OnlyRunes/onlyrunes)
whose page is the story itself: you tap its words, or type and complete commands. It also has
auto-fights, commands of your own, a list to look things up in, and more to do at high
levels, up to two raids, the Theatre of Blood and the Tombs of Amascut. What comes next is in [ROADMAP.md](ROADMAP.md).

## Running it

It needs Python 3.12 or later and nothing else.

```bash
python3 -m onlyrunes                              # in the terminal

scripts/build && python3 -m http.server 8000      # in the browser: http://localhost:8000
```

The page runs the same Python with [Pyodide](https://pyodide.org). `scripts/build` packs
the package into `page/onlyrunes.zip`, which is what the browser loads.

## Layout

| Path | What it holds |
|---|---|
| `onlyrunes/` | The game, in four layers: |
| `onlyrunes/core/` | What everything stands on: the `Player`, the tables of items, monsters and rooms, events, text output |
| `onlyrunes/systems/` | The rules: combat, skills, economy, house, travel, quests, records, saves |
| `onlyrunes/content/` | The world: places, items, monsters, bosses, quests, raids |
| `onlyrunes/web/` | What the page asks for: the words of a room that can be tapped, what each offers, status, completions, the lists of `lookup` |
| `page/` | The page's JavaScript modules, styles and packed game. `index.html` is at the top because GitHub Pages serves the top folder |
| `scripts/` | `scripts/build` packs the game, `scripts/check` tests everything |
| `tests/` | The tests, in the same folders as the package |
| `archive/` | The original project's Discord bot, landing pages, deploy files and notes. Nothing uses them |

Each layer only imports from the ones above it: `core`, then `systems`, then
`content`, then `web`. A test checks that, and that nothing imports in circles.

## How the parts connect

Nothing replaces another module's function. A feature attaches in one of these ways:

| To do this | Use |
|---|---|
| Add an item, monster, place, spell, recipe | A row in a table of `onlyrunes/core/tables.py`, or `add_item`, `add_mob`, `add_quest` |
| Add a command | `@command("sail", repeats=True)` on a function `(player, argument)`. It returns `True` when it did something, `False` when it tried without luck, `None` when it could not be tried |
| React to something | `@on_kill.listen()` for a monster's death, `@time_passes.listen()` for each action |
| Change a rule for one case | `@cmd_light.around` on a function that gets the rest of the rule as its first argument |
| Offer completions, words to tap in a room, item notes, training notes | `@completes`, `@room_buttons`, `@guide_rows.listen`, `@trains` |

`Event` and `Extensible` are in `onlyrunes/core/hooks.py`.

## Adding content

One new module is enough. `tests/examples/lighthouse.py` adds a place, an item, a boss, a
quest and a skill with its command, completions and a word to tap. To put something like it in the
game:

1. Copy it into a folder of `onlyrunes/content/`, and make it yours.
2. Add it to `onlyrunes/content/__init__.py`. That file loads the world in order, so a module
   that adds to a place comes after the module that makes the place.
3. Run `scripts/check`. If you meant to change something the recordings cover, run
   `python3 tests/golden/record.py` and say in the commit what changed.
4. Run `scripts/build` and commit `page/onlyrunes.zip` with your change.

A new field on `Player` needs a type and a default in `onlyrunes/core/player.py`, and a line
in `onlyrunes/systems/saves.py` if it should be saved. Old saves get the default.

## How the page works

`scripts/build` also writes the version of every script and style into `index.html`. GitHub
Pages lets browsers keep a file for ten minutes, so without it an update could load half old.

The game prints text, and `page/js/text.js` turns it into elements. `onlyrunes/core/term.py`
has what a line can carry besides colour; in a terminal each of these prints plain text:

| To show | Use |
|---|---|
| a word that can be tapped | `link(words, kind, target)`: the target is a command, `item:` and a name, or `here:` and the name of a `Group` |
| a heading, a drawing | `banner(text)`, `show_art(art)` |
| a table | `col(text, width)` for every cell but the last |
| what can be done with a spell | `link(words, "go", "spell:" + name)` |

A command in quotes, such as `'goto bank'`, can be tapped without any of these. What a place
offers is a `Group` from `@room_buttons`. `onlyrunes/web/room.py` links it to the first of its
`words` in the room's description, or names it after the description, so nothing is out of
reach. In a fight, a strip above the row shows both healths and your prayer. The row above the command line shows exits and the first command of each group, the
commands of a word that was tapped, the moves of a fight, or completions while you type. On a
journey it only offers to stop.

There are two layouts, both in `page/css/page.css`: one column, and from 900 pixels a second
column with where you are, your health, your next goal, your task, crops and pack. The three
colours for words that can be tapped (people, things, items) are used for nothing else.

## How a turn works

Every fight runs the same steps, listed at the top of `onlyrunes/systems/combat/turns.py`:
poison, your action, the enemy's action, the cost of prayers, the result, and the ring of life.
An enemy only supplies its action, a function of (player, monster) that returns nothing:

| To make | Use |
|---|---|
| an ordinary monster | nothing: it hits, breathes fire if it can, and `MONSTER_EFFECTS` adds to its hits |
| a boss that picks between attacks | `moveset([Attack(...), Attack(...)])` |
| a special every few turns | `every(4, special, otherwise)` |
| a special by chance, or only when it is possible | `sometimes(0.2, special, otherwise, when=...)` |
| several actions in one turn | `in_turn(first, second)` |
| anything else | a function of its own, using `strike`, `wound` and `hurt`; `m["turn"]` counts its turns |

`wound` is the enemy's own hit, so rings and Vengeance answer it. `hurt` is any other damage,
such as falling rocks. To add something that answers hits, listen to `struck`. Damage to the
enemy other than your own swing goes through `foe_loses`, so second forms and wards still work.

## How a raid works

`onlyrunes/systems/raids/` has what every raid shares: the lobby and its options, supplies,
doors, deaths, signs before an attack, the chest, its log page and its records. A raid is a
subclass of `Raid` with its rooms, given to `add_raid`; its bosses go in `RAID_BOSSES`.

`plan` returns the stages of a run. Each stage names the steps that are open together, and how
many of them are needed:

| Raid | Stages |
|---|---|
| Theatre of Blood: one after another | `(["maiden"], 1)`, `(["bloat"], 1)`, ... |
| Tombs of Amascut: four paths in any order | `(["het", "crondis", ...], 4)`, `(["wardens"], 1)` |
| rooms drawn at random | pick them in `plan`; a step without a boss ends with `finish_step` |
| a choice of doors | `(["left boss", "right boss"], 1)`: taking one shuts the other |

`tests/systems/test_raids.py` plays small raids of the last two kinds.

Signs are in `signs.py`: `show_sign` for one answer, `lanes_sign` for lanes, `cue_style` for a
prayer, `start_count` for something to do several times before the turns run out, and
`start_path` for a path to remember.

What lasts from turn to turn is shown under the two health bars. A feature with an effect of
its own listens to `your_conditions` or `foe_conditions` in `onlyrunes/systems/combat/conditions.py` and
adds a few words and a tone: `prayer`, `good`, `bad` or none. Show only what was already told.

## Checks

```bash
pip install --group dev && playwright install chromium    # once
scripts/check                                             # everything, a few minutes
scripts/check types                                       # one step
```

GitHub runs `scripts/check` on every push. It covers:

- **Older checks.** `tests/golden/old_checks.tsv` lists all 1,586 checks from before the
  tests moved to pytest, and the test that makes each one now.
- **Recordings.** `tests/golden/` holds 80 played games. Every reply, offer and save must
  still be the same.
- **Shape.** Layers, no import cycles, functions of at most 60 lines, modules of at most 500.
- **Types and style.** mypy (strict for `core` and `systems`) and ruff.
- **The page.** A real browser plays on a phone by touch, at sizes from 320 pixels to an open
  iPhone Duo, and on a computer from the keyboard. Every room is checked for a thing or an
  exit that no word leads to.

## Licence and trademarks

See [LICENSE](LICENSE). The reading font is Alegreya, under the licence in
`page/fonts/OFL.txt`. A fan-made parody, not affiliated with or endorsed by Jagex Ltd.
"RuneScape" is a trademark of Jagex.

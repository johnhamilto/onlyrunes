# OnlyRunes

A text adventure inspired by Old School RuneScape, in the browser or a terminal.
Play it at **https://johnhamilto.github.io/onlyrunes/**.

This is an unofficial fork of [OnlyRunes/onlyrunes](https://github.com/OnlyRunes/onlyrunes)
with a touch layout, a command box that colours and completes what you type, your own
buttons, auto-fights, a Look Up panel, and more to do at high levels, up to the Tombs of
Amascut. What comes next is in [ROADMAP.md](ROADMAP.md).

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
| `onlyrunes/content/` | The world: places, items, monsters, bosses, quests, the raid |
| `onlyrunes/web/` | What the page asks for: status, buttons, suggestions, the Look Up panel |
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
| Offer completions, buttons, item notes, training notes | `@completes`, `@room_buttons`, `@guide_rows.listen`, `@trains` |

`Event` and `Extensible` are in `onlyrunes/core/hooks.py`.

## Adding content

One new module is enough. `tests/examples/lighthouse.py` adds a place, an item, a boss, a
quest and a skill with its command, suggestions and button. To put something like it in the
game:

1. Copy it into a folder of `onlyrunes/content/`, and make it yours.
2. Add it to `onlyrunes/content/__init__.py`. That file loads the world in order, so a module
   that adds to a place comes after the module that makes the place.
3. Run `scripts/check`. If you meant to change something the recordings cover, run
   `python3 tests/golden/record.py` and say in the commit what changed.
4. Run `scripts/build` and commit `page/onlyrunes.zip` with your change.

A new field on `Player` needs a type and a default in `onlyrunes/core/player.py`, and a line
in `onlyrunes/systems/saves.py` if it should be saved. Old saves get the default.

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

## Checks

```bash
pip install --group dev && playwright install chromium    # once
scripts/check                                             # everything, a few minutes
scripts/check types                                       # one step
```

GitHub runs `scripts/check` on every push. It covers:

- **Older checks.** `tests/golden/old_checks.tsv` lists all 1,586 checks from before the
  tests moved to pytest, and the test that makes each one now.
- **Recordings.** `tests/golden/` holds 77 played games. Every reply, button and save must
  still be the same.
- **Shape.** Layers, no import cycles, functions of at most 60 lines, modules of at most 500.
- **Types and style.** mypy (strict for `core` and `systems`) and ruff.
- **The page.** A real browser, 390 pixels wide, plays a fight.

## Licence and trademarks

See [LICENSE](LICENSE). A fan-made parody, not affiliated with or endorsed by Jagex Ltd.
"RuneScape" is a trademark of Jagex.

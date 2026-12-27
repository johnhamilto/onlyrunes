"""The Theatre of Blood as a raid: its rooms, its three difficulties and its chest."""

from __future__ import annotations

from onlyrunes.content.theatre.rewards import TOB_COMMON, TOB_UNIQUES
from onlyrunes.core.player import Player
from onlyrunes.core.tables import REGIONS, ROOMS, TRAVEL_HUBS, Monster
from onlyrunes.core.term import banner, say
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.raids.runs import add_raid
from onlyrunes.systems.raids.state import Chest, Raid, Run, Stage, Step, current_raid, record
from onlyrunes.systems.world.maps import TRAVEL_NAMES

QUEST = "theatre_of_blood"
#: step -> (the boss, the room's name, what you see)
_ACTS = {
    "maiden": (
        "the maiden",
        "Act I",
        "A pit with blood up to the ankles, and it is rising. THE MAIDEN OF SUGADINTI stands in "
        "the middle of it.",
    ),
    "bloat": (
        "pestilent bloat",
        "Act II",
        "A square room around one thick pillar. PESTILENT BLOAT walks round and round it, and "
        "the air hums with flies.",
    ),
    "nylocas": (
        "nylocas vasilias",
        "Act III",
        "Four cracked pillars hold up the roof. NYLOCAS VASILIAS hangs above them by his legs.",
    ),
    "sotetseg": (
        "sotetseg",
        "Act IV",
        "A floor of loose tiles, with darkness between them. SOTETSEG waits at the far end.",
    ),
    "xarpus": (
        "xarpus",
        "Act V",
        "A sunken arena of acid and bone. XARPUS, all eyes and venom, is half asleep in it.",
    ),
    "verzik": (
        "verzik vitur",
        "Finale",
        "The grand stage, red-curtained and roaring. VERZIK VITUR looks down from her throne. "
        '"Now that was quite the show!"',
    ),
}
#: mode -> (level, share of hitpoints, damage, defence, deaths that end it, unique chance, loot)
_MODES = {
    "entry": (0, 0.5, 0.5, 0.6, None, 0.0, 0.3),
    "normal": (1, 1.0, 1.0, 1.0, 3, 0.11, 1.0),
    "hard": (2, 1.2, 1.2, 1.1, 1, 0.13, 1.15),
}


def _mode(options: list[str]) -> str:
    return options[0] if options else "normal"


class Theatre(Raid):
    """Six bosses, one after another."""

    key, name = "tob", "the Theatre of Blood"
    lobby, first, vault = "tob_lobby", "tob_maiden", "tob_vault"
    steps = {
        step: Step(f"tob_{step}", boss, 2000 if step == "verzik" else 1000)
        for step, (boss, _act, _sight) in _ACTS.items()
    }
    options = {
        "entry": (0, "mode", "weaker bosses, no limit on deaths, no rare rewards"),
        "hard": (2, "mode", "bosses a fifth stronger, one death ends it, 13% for a rare reward"),
    }
    pack, full_points = 28, 7000
    chest = Chest("verzik vitur", "theatre of blood", TOB_UNIQUES, TOB_COMMON, usual_chance=0.11)

    def plan(self, options: list[str]) -> list[Stage]:
        return [([step], 1) for step in self.steps]

    def level_of(self, options: list[str]) -> int:
        return _MODES[_mode(options)][0]

    def words(self, run: Run) -> str:
        return f"{_mode(run['inv']).capitalize()} mode"

    def refusal(self, p: Player, options: list[str]) -> str:
        if quest_stage(p, QUEST) == "not_started":
            return "Nobody plays here without the Lady's leave. (speak to her in Ver Sinhaza)"
        return ""

    def sealed(self, step: str) -> str:
        return "The curtain is down. (finish the act before it; 'raid start' in the lobby begins)"

    def on_start(self, p: Player, run: Run) -> None:
        say(f"The doors shut behind you. {self.words(run)}, six acts.", "bred", "bold")

    def on_step(self, p: Player, run: Run, step: str) -> None:
        full = _mode(run["inv"]) == "entry"
        p.hp = max(p.hp, p.max_hp if full else min(p.max_hp, p.hp + p.max_hp // 3))
        p.prayer_points = min(p.prayer_max(), p.prayer_points + p.prayer_max() / (1 if full else 4))
        left = len(self.steps) - len(run["done"])
        say(
            f"The crowd roars. You catch your breath by the curtain. {left} act"
            f"{'s' * (left != 1)} to go. ('onward')",
            "bgreen",
            "bold",
        )

    def on_win(self, p: Player, run: Run) -> None:
        banner("THEATRE OF BLOOD: COMPLETE", color="byellow")
        say(
            "Verzik falls from her own stage, and the house goes silent. Then it roars. Runs "
            f"finished: {record(p, self.key)['clears']}. Her vault is open. ('claim')",
            "gold",
            "bold",
        )

    def scale(self, p: Player, m: Monster) -> None:
        if not p.raid:
            return
        _level, hp, hit, defence, *_rest = _MODES[_mode(current_raid(p)["inv"])]
        m["hp"] = m["cur"] = int(m["hp"] * hp)
        m["max_hit"] = int(m["max_hit"] * hit)
        m["defence"] = int(m["defence"] * defence)

    def big_hit_scale(self, p: Player) -> float:
        return _MODES[_mode(current_raid(p)["inv"])][2]

    def death_limit(self, run: Run) -> int | None:
        return _MODES[_mode(run["inv"])][4]

    def unique_chance(self, run: Run) -> float:
        base = _MODES[_mode(run["inv"])][5]
        return base * min(1, float(run["points"]) / self.full_points)

    def loot_size(self, run: Run) -> float:
        return super().loot_size(run) * _MODES[_mode(run["inv"])][6]


# --- the rooms --------------------------------------------------------------------
_ORDER = [*(f"tob_{step}" for step in _ACTS), "tob_vault"]
ROOMS.update(
    {
        "ver_sinhaza": dict(
            name="Ver Sinhaza",
            desc="A drowned vampyre town on Morytania's east coast, every window lit red. The "
            "THEATRE OF BLOOD ('theatre') stands at its heart, and the vampyre LADY who keeps "
            "the door looks you over like a ticket-holder ('talk').",
            exits={"west": "port_phasmatys", "theatre": "tob_lobby"},
            npc=QUEST,
            members=True,
        ),
        "tob_lobby": dict(
            name="Theatre of Blood: Lobby",
            desc="Red carpet, and a noise like the sea through the doors: the crowd. A stairway "
            "goes down to the stage ('raid start'), and the bill lists three shows: entry, normal and hard. You may bring 28 pieces of food and potion.",
            exits={"out": "ver_sinhaza"},
            bank=True,
            prayer_altar=True,
            members=True,
        ),
        "tob_vault": dict(
            name="Verzik's Vault",
            desc="A quiet room of other people's treasure, with one great chest ('claim'). A "
            "stairway goes up ('up').",
            exits={"up": "tob_lobby"},
            members=True,
        ),
    }
)
for _n, (_step, (_boss, _act, _sight)) in enumerate(_ACTS.items()):
    ROOMS[f"tob_{_step}"] = dict(
        name=f"Theatre of Blood: {_act}",
        desc=_sight,
        exits={"onward": _ORDER[_n + 1], "leave": "tob_lobby"},
        members=True,
    )
ROOMS["tob_verzik"]["exits"].pop("onward")
ROOMS["port_phasmatys"]["exits"]["coast"] = "ver_sinhaza"
ROOMS["port_phasmatys"]["desc"] += (
    " The red lights of Ver Sinhaza burn along the coast east ('coast')."
)
for _room in ("ver_sinhaza", "tob_lobby", *_ORDER):
    REGIONS[_room] = "Morytania"
TRAVEL_HUBS["ver sinhaza"] = "ver_sinhaza"
TRAVEL_NAMES.append("Ver Sinhaza")
add_raid(Theatre())

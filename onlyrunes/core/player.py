"""The player: every piece of saved state, levels, prayer, inventory and equipment."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from onlyrunes.core.animation import animate, tint
from onlyrunes.core.banners import ART_LEVELUP
from onlyrunes.core.belongings import Carpentry, Home, Kingdom, SlayerTask
from onlyrunes.core.gear import (
    AMMO,
    EQUIP_SLOTS,
    ammo_fits,
    ammo_need,
    best_attack_type,
    equip_stats,
    launcher,
)
from onlyrunes.core.tables import ALL_QUESTS, ITEMS, PRAYERS, Monster
from onlyrunes.core.term import HEADING, XP_RATE, mark, paint, say, session
from onlyrunes.core.xp import SKILLS, XP_TABLE, level_from_xp, xp_progress


def _starting_skills() -> dict[str, int]:
    """Everything at level 1, except hitpoints at 10."""
    return {s: XP_TABLE[10] if s == "hitpoints" else 0 for s in SKILLS}


@dataclass
class Player:
    """One adventurer. Everything here is plain data; saving lists the fields to keep."""

    name: str = "Guest"
    location: str = "lumbridge_castle"
    skills: dict[str, int] = field(default_factory=_starting_skills)  # skill -> xp
    hp: int = 10
    inventory: dict[str, int] = field(default_factory=dict)
    bank: dict[str, int] = field(default_factory=dict)
    owned: set[str] = field(default_factory=set)  # every item you have ever had
    equipment: dict[str, str | None] = field(default_factory=lambda: dict.fromkeys(EQUIP_SLOTS))
    members: bool = False  # unlocks members areas and skills
    quests: dict[str, str] = field(default_factory=dict)  # quest -> stage

    # how you fight
    style: str = "melee"  # melee / ranged / magic
    train: str = "shared"  # melee xp: attack / strength / defence / shared
    attack_type: str = "slash"  # stab / slash / crush
    autocast: str = "wind strike"
    spellbook: str = "standard"  # standard / ancient / lunar
    prayer_book: str = "normal"  # normal / curses
    prayer_points: float = 1
    active_prayers: list[str] = field(default_factory=list)
    drain_mult: float = 1  # how fast prayer drains in this fight
    leeched: float = 0  # what the leech curses add
    run_energy: float = 100
    spec_energy: int = 100
    combat: dict[str, Any] | None = None  # the fight you are in
    contest: dict[str, Any] | None = None  # one fought with skills, such as the Wintertodt
    auto: dict[str, Any] | None = None  # the repeated action you are in
    poison: int = 0  # poison ticks left
    frozen: bool = False  # the next attack fails
    venge: bool = False  # the next hit is thrown back
    heat: int = 0
    stat_drain: dict[str, int] = field(default_factory=dict)  # skill -> levels lost
    stat_boost: dict[str, int] = field(default_factory=dict)  # skill -> levels gained
    potion_kills: dict[str, int] = field(default_factory=dict)  # potion -> kills it lasts
    blessed: int = 0  # kills for which prayer drains slower
    bonfire: dict[str, int] | None = None
    auto_drank: dict[str, int] | None = None
    autoeat: bool = True
    unlocks: list[str] = field(default_factory=list)  # slayer unlocks bought
    auto_off: list[str] = field(default_factory=list)  # and those switched off
    kit_base: dict[str, Any] | None = None  # what to wear again after a fight
    god: bool = False  # beta only

    # minigames and raids
    cave_wave: int = 0  # Fight Caves (0 = not in them)
    inferno_wave: int = 0
    barrows: list[str] = field(default_factory=list)  # brothers slain this run
    barrows_loots: int = 0
    gwd_kc: dict[str, int] = field(default_factory=dict)
    duel: dict[str, Any] | None = None
    plunder_tier: int = 0
    raid: dict[str, Any] | None = None  # the raid in progress (systems/raids/state.py)
    #: for each raid: runs finished, best level beaten, last options
    raids: dict[str, dict[str, Any]] = field(default_factory=dict)

    # skilling and the house
    actions: int = 0  # lifetime clock: crops grow on it
    fire: dict[str, Any] | None = None
    lap: tuple[str, int] = ("", 1)  # agility course and the next obstacle
    farm: dict[str, dict[str, Any]] = field(default_factory=dict)
    gardeners: dict[str, dict[str, Any]] = field(default_factory=dict)
    garden_haul: dict[str, int] = field(default_factory=dict)
    crops: int = 0
    house: list[str] = field(default_factory=list)
    carpentry: Carpentry = field(default_factory=Carpentry)
    home: Home = field(default_factory=Home)
    traps: dict[str, dict[str, Any]] = field(default_factory=dict)
    birdhouses: list[dict[str, Any]] = field(default_factory=list)  # logs, and when it went up
    trail: dict[str, Any] | None = None  # the clues you are following (not saved)
    blast: tuple[str, str, int] = ("", "", 0)  # a chinchompa's damage to the next in line
    kingdom: Kingdom | None = None
    potions_made: int = 0

    # slayer, records and the collection log
    task_streak: int = 0
    slayer_task: SlayerTask | None = None
    slayer_points: int = 0
    achievements: list[str] = field(default_factory=list)
    kills: int = 0
    kill_log: dict[str, int] = field(default_factory=dict)
    bosses: list[str] = field(default_factory=list)
    loot_log: dict[str, int] = field(default_factory=dict)
    log_first: dict[str, list[Any]] = field(default_factory=dict)
    log_last: dict[str, Any] = field(default_factory=dict)
    log_news: list[Any] = field(default_factory=list)
    pet: str | None = None

    # the page
    automap: str = "compass"  # off / compass / full
    tips_seen: list[str] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)  # places found ('goto' walks these)
    macros: list[list[Any]] = field(default_factory=list)
    last_cmd: str = ""  # empty Enter repeats this (not saved)

    def __post_init__(self) -> None:
        self.seen.add(self.location)
        # starter kit — now includes basic armour so new adventurers aren't
        # one-shot fodder (combat felt punishing with just a sword + 10 HP).
        for it, q in [
            ("bronze sword", 1),
            ("bronze full helm", 1),
            ("bronze platebody", 1),
            ("bronze platelegs", 1),
            ("bronze kiteshield", 1),
            ("leather gloves", 1),
            ("leather boots", 1),
            ("bronze pickaxe", 1),
            ("bronze axe", 1),
            ("small fishing net", 1),
            ("tinderbox", 1),
            ("hammer", 1),
            ("shears", 1),
            ("bread", 3),
            ("coins", 25),
        ]:
            self.add(it, q)
        for it in (
            "bronze sword",
            "bronze full helm",
            "bronze platebody",
            "bronze platelegs",
            "bronze kiteshield",
            "leather gloves",
            "leather boots",
        ):
            self.equip_item(it, silent=True)

    # --- skills ---------------------------------------------------------
    def lvl(self, skill: str) -> int:
        base = level_from_xp(self.skills[skill])
        base -= self.stat_drain.get(skill, 0)
        base += self.stat_boost.get(skill, 0)
        return max(1, base)

    def drain_stats(self, levels: int, *skills: str) -> None:
        """Lower levels for the rest of the fight, never below 1."""
        for skill in skills:
            lost = self.stat_drain.get(skill, 0) + levels
            self.stat_drain[skill] = min(lost, self.base_lvl(skill) - 1)

    def base_lvl(self, skill: str) -> int:
        """Unboosted/undrained level (for requirements that ignore potions)."""
        return level_from_xp(self.skills[skill])

    @property
    def max_hp(self) -> int:
        fire = self.bonfire
        return self.lvl("hitpoints") + (fire["hp"] if fire else 0)

    def combat_level(self) -> int:
        base = 0.25 * (self.lvl("defence") + self.lvl("hitpoints") + self.lvl("prayer") // 2)
        melee = 0.325 * (self.lvl("attack") + self.lvl("strength"))
        rng = 0.325 * (self.lvl("ranged") * 3 // 2)
        mag = 0.325 * (self.lvl("magic") * 3 // 2)
        return int(base + max(melee, rng, mag))

    # --- prayer ---------------------------------------------------------
    def prayer_max(self) -> int:
        return self.lvl("prayer")

    def prayer_mult(self, kind: str) -> float:
        """Effective-level multiplier for attack/strength/defence from prayers."""
        boost = 0.0  # the best one counts: they do not add up
        for name in self.active_prayers:
            b = PRAYERS.get(name, (0, 0, {}, None))[2].get(kind, 0.0)
            if b and name.startswith("leech"):
                b += self.leeched
            boost = max(boost, b)
        return 1.0 + boost

    def prayer_protects(self, style: str) -> bool:
        return any(PRAYERS.get(name, (0, 0, {}, None))[3] == style for name in self.active_prayers)

    def prayer_drain(self) -> float:
        base = sum(PRAYERS.get(n, (0, 0, {}, None))[1] for n in self.active_prayers)
        # prayer bonus from gear (e.g. holy symbol) slows the drain
        return (
            base
            * self.drain_mult
            * (0.75 if self.blessed > 0 else 1)
            * (0.9 if cape_perk(self, "prayer") else 1)
            / (1 + self.equip_bonus("prayer") / 30)
        )

    def gain_xp(self, skill: str, amount: float) -> None:
        amount = int(amount * XP_RATE * (1.05 if has_upgrade(self, "hall of mastery") else 1))
        before = self.lvl(skill)
        self.skills[skill] += amount
        if session.xp_tally is not None:
            session.xp_tally[skill] = session.xp_tally.get(skill, 0) + amount
        elif not session.quiet:  # batches summarise xp at the end
            print(paint(f"  +{amount} {skill} xp", "bcyan"))
        after = self.lvl(skill)
        if after > before:
            print(
                "\n" + mark(HEADING) + paint(f"Your {skill} is now level {after}.", "gold", "bold")
            )
            _, _, _, to_next = xp_progress(self.skills[skill])
            if after >= 99:
                art = [tint(ART_LEVELUP, color) for color in ("byellow", "bwhite", "gold")]
                animate(art, delay=0.11, center=True)
                say(f"You have mastered {skill}.", "gold", "bold")
            else:
                say(f"{to_next:,} xp to level {after + 1}.", "grey")
            if skill == "hitpoints":
                self.hp = self.max_hp

    # --- inventory ------------------------------------------------------
    def add(self, item: str, qty: int = 1) -> None:
        self.owned.add(item)  # the Grand Exchange sells you only these
        self.inventory[item] = self.inventory.get(item, 0) + qty

    def take(self, item: str, qty: int = 1) -> bool:
        if self.inventory.get(item, 0) < qty:
            return False
        self.inventory[item] -= qty
        if self.inventory[item] <= 0:
            del self.inventory[item]
        return True

    def has(self, item: str, qty: int = 1) -> bool:
        return self.inventory.get(item, 0) >= qty

    def count(self, item: str) -> int:
        return self.inventory.get(item, 0)

    @property
    def coins(self) -> int:
        return self.inventory.get("coins", 0)

    def find_tool(self, kind: str) -> str | None:
        """Return an equipped/inventory tool name of the given kind, or None."""
        # check inventory and equipped weapon
        for item in list(self.inventory):
            if ITEMS.get(item, {}).get("tool") == kind:
                return item
        w = self.equipment["weapon"]
        if w and ITEMS.get(w, {}).get("tool") == kind:
            return w
        return None

    # --- equipment ------------------------------------------------------
    def equip_bonus(self, field: str) -> int:
        total = 0
        for slot, item in self.equipment.items():
            if item and (slot != "ammo" or ammo_fits(self.equipment.get("weapon"), item)):
                total += equip_stats(item).get(field, 0)
                if item == "fused ring":
                    total += sum(equip_stats(i).get(field, 0) for i in self.home.fused)
        return total

    def equip_item(self, item: str, silent: bool = False) -> bool:
        if not self._may_equip(item, silent):
            return False
        slot = equip_stats(item)["slot"]
        self._free_hands(item, silent)
        worn = self.equipment[slot]
        if worn:
            self.add(worn)
        self.take(item)
        self.equipment[slot] = item
        if slot == "weapon":  # default to the weapon's best melee type
            self.attack_type = best_attack_type(item)
        if not silent:
            say(f"You equip the {item}.")
            weapon = self.equipment.get("weapon")
            if slot == "ammo" and weapon and launcher(weapon) and not ammo_fits(weapon, item):
                say(f"  Your {weapon} can't fire them. {ammo_need(weapon)}", "byellow")
        return True

    def _may_equip(self, item: str, silent: bool) -> bool:
        """Carried, wearable, and its requirements met. Says why not."""
        eq = equip_stats(item)
        if not eq:
            if not silent:
                say(f"You can't equip {item}.")
            return False
        if ITEMS[item].get("members") and not self.members:
            say(f"{item} is members-only. Type 'membership' to unlock it.")
            return False
        for skill, req in eq.get("req", {}).items():
            if self.lvl(skill) < req:
                say(f"You need {skill} level {req} to wield {item}.")
                return False
        quest = eq.get("quest")
        if quest and self.quests.get(quest) != "complete":
            say(
                f"Only those who complete '{ALL_QUESTS.get(quest, quest)}' may wear the {item}.",
                "byellow",
            )
            return False
        if not self.has(item):
            say(f"You don't have {item}.")
            return False
        return True

    def _free_hands(self, item: str, silent: bool) -> None:
        """A two-handed weapon puts the shield away, and a shield puts that weapon away."""
        eq = equip_stats(item)
        shield, weapon = self.equipment.get("shield"), self.equipment.get("weapon")
        if eq["slot"] == "weapon" and eq.get("two_handed") and shield:
            self.add(shield)
            self.equipment["shield"] = None
            if not silent:
                say(f"You sling the {shield} on your back — the {item} needs both hands.", "grey")
        if eq["slot"] == "shield" and weapon and equip_stats(weapon).get("two_handed"):
            self.add(weapon)
            self.equipment["weapon"] = None
            if not silent:
                say(f"You put away the {weapon} to raise a shield.", "grey")

    def unequip(self, slot: str) -> None:
        item = self.equipment.get(slot)
        if item:
            self.add(item)
            say(f"You unequip the {item}.")
            self.equipment[slot] = None
        else:
            say(f"Nothing equipped in {slot}.")


def house_perk(p: Player, furniture: str) -> bool:
    """True when standing in your house with that furniture built."""
    return p.location == "your_house" and furniture in p.house


def has_upgrade(p: Player, name: str) -> bool:
    return name in p.house


def on_task(p: Player, monster: str) -> bool:
    """Is this what the player's slayer task asks for, with some still to kill?"""
    task = p.slayer_task
    return task is not None and task.monster == monster and task.remaining > 0


def trophy(p: Player, m: Monster) -> bool:
    """Does this boss hang in the player's trophy hall?"""
    return bool(m.get("boss")) and has_upgrade(p, "trophy hall") and m["name"] in p.home.mounted


def wears_ring(p: Player, name: str) -> bool:
    """Is this ring being worn, alone or as half of a fused ring?"""
    worn = p.equipment.get("ring")
    return worn == name or (worn == "fused ring" and name in p.home.fused)


def spend_ring(p: Player, name: str) -> None:
    """A one-use ring breaks. The other half of a fused ring stays on."""
    worn, p.equipment["ring"] = p.equipment.get("ring"), None
    if worn == "fused ring":
        rest = [r for r in p.home.fused if r != name]
        p.home.fused = []
        p.equipment["ring"] = rest[0] if rest else None


def racked(p: Player) -> list[str]:
    return p.home.capes or []


def cape_perk(p: Player, skill: str) -> bool:
    """Is this skill cape's perk working?"""
    return p.equipment.get("cape") == f"{skill} cape" or skill in racked(p)


def best_ammo(p: Player, weapon: str) -> str | None:
    """The strongest ammo carried (or worn) that this weapon can fire."""
    have = [
        a
        for a in AMMO
        if ammo_fits(weapon, a)
        and (p.has(a) or p.equipment.get("ammo") == a)
        and p.lvl("ranged") >= ITEMS[a]["equip"].get("req", {}).get("ranged", 1)
    ]
    return max(have, key=lambda a: ITEMS[a]["equip"]["rstr"], default=None)

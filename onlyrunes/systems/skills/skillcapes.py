"""The Wise Old Man, who sells a cape for each skill at level 99."""

from __future__ import annotations

from onlyrunes.core.parsing import resolve_skill
from onlyrunes.core.player import Player
from onlyrunes.core.tables import command
from onlyrunes.core.term import banner, say
from onlyrunes.core.xp import SKILLS

# --- Skill capes (99 mastery; the Wise Old Man sells them in Draynor) --------
SKILLCAPE_PRICE = 99000


def talk_wise_old_man(p: Player) -> None:
    mastered = [s for s in SKILLS if p.base_lvl(s) >= 99]
    if not mastered:
        say(
            "Wise Old Man: \"Master any skill — level 99 — and I'll sell you "
            "its cape of accomplishment. Off you go; greatness takes "
            'grinding."'
        )
        return
    say(
        'Wise Old Man: "Ah, a true master! I can sell you: '
        + ", ".join(f"{s} cape" for s in mastered)
        + f" — {SKILLCAPE_PRICE:,} coins each. Type 'skillcape <skill>'. Each has a "
        "perk while you wear it, or from anywhere once it hangs on a cape rack in your "
        'house."',
        "gold",
    )


@command("skillcape")
def cmd_skillcape(p: Player, arg: str) -> bool | None:
    if p.location != "draynor_village":
        say("The Wise Old Man sells skill capes in Draynor Village.", "grey")
        return None
    skill = resolve_skill(arg)
    if not skill:
        talk_wise_old_man(p)
        return None
    if p.base_lvl(skill) < 99:
        say(
            f"Wise Old Man: \"Come back when your {skill} is level 99 — it's "
            f'{p.base_lvl(skill)} now."',
            "byellow",
        )
        return None
    if not p.has("coins", SKILLCAPE_PRICE):
        say(
            f'Wise Old Man: "The cape costs {SKILLCAPE_PRICE:,} coins — '
            'mastery must be celebrated properly."',
            "byellow",
        )
        return None
    p.take("coins", SKILLCAPE_PRICE)
    p.add(f"{skill} cape")
    banner("CAPE OF ACCOMPLISHMENT", color="gold", line_color="gold")
    say(
        f"The Wise Old Man drapes the {skill} cape over your shoulders. "
        "Wear it with pride, master.",
        "gold",
        "bold",
    )
    return None

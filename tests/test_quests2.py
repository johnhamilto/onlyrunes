"""End-to-end: The Knight's Sword, Prince Ali Rescue, journal hints."""

import contextlib
import io

from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, QUEST_POINTS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.quests.journal import cmd_quests, quest_stage
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.gathering import cmd_mine
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_quests2():
    p = Player("Tester")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[40]
    p.hp = p.max_hp
    # --- THE KNIGHT'S SWORD ---
    p.location = "falador_square"
    out = run(cmd_go, p, "castle")
    assert p.location == "white_knights_castle", ("castle reachable", out)
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "started", ("squire starts quest", out)
    # thurgo wants pie
    p.location = "mudskipper_point"
    out = run(cmd_talk, p, "")
    assert "REDBERRY PIE" in out, ("thurgo asks for pie", out)
    assert quest_stage(p, "knights_sword") == "started", "still started"
    p.add("redberry pie")
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "forge", ("pie -> stage forge", out)
    assert not p.has("redberry pie"), "pie consumed"
    # mine blurite in the icy cavern
    out = run(cmd_go, p, "cave")
    assert p.location == "icy_cavern", ("icy cavern reachable", out)
    for _ in range(20):  # mining can miss; keep swinging
        out = run(cmd_mine, p, "blurite")
        if p.has("blurite ore"):
            break
    assert p.has("blurite ore"), ("blurite mined", out)
    # forge the sword
    p.location = "mudskipper_point"
    out = run(cmd_talk, p, "")
    assert "iron bars" in out, ("thurgo lists missing bars", out)
    p.add("iron bar", 2)
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "sword", ("sword forged, stage sword", out)
    assert p.has("knight's sword"), "has knight's sword"
    assert not p.has("iron bar") and not p.has("blurite ore"), "materials consumed"
    # hand it in — while EQUIPPED, to test the unequip path
    run(p.equip_item, "knight's sword", True)
    assert p.equipment.get("weapon") == "knight's sword", "sword equips"
    smith_before = p.skills["smithing"]
    p.location = "white_knights_castle"
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "complete", ("knight's sword complete", out)
    assert p.skills["smithing"] - smith_before >= 12725, "12725 smithing xp"
    assert p.equipment.get("weapon") is None and not p.has("knight's sword"), "sword handed over"
    # --- PRINCE ALI RESCUE ---
    p.location = "al_kharid_palace"
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "prince_ali") == "started", ("osman starts quest", out)
    out = run(cmd_talk, p, "")
    assert "balls of wool" in out, ("osman lists needs", out)
    p.add("ball of wool", 3)
    p.add("clay", 2)
    p.add("bronze bar")
    p.add("ball of wool", 3)
    p.add("clay", 2)
    p.add("bronze bar")
    p.add("ball of wool", 3)
    p.add("clay", 2)
    p.add("bronze bar")
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "prince_ali") == "rescue", ("stage rescue", out)
    assert p.has("blonde wig") and p.has("bronze key"), "got wig + key"
    assert not p.has("ball of wool") and not p.has("clay") and not p.has("bronze bar"), (
        "materials consumed"
    )
    # jail: search before/at the right place
    p.location = "draynor_village"
    out = run(cmd_go, p, "jail")
    assert p.location == "draynor_jail", ("jail reachable", out)
    out = run(cmd_search, p, "")
    assert quest_stage(p, "prince_ali") == "freed", ("prince freed", out)
    assert not p.has("blonde wig") and not p.has("bronze key"), "wig + key consumed"
    coins_before = p.count("coins")
    p.location = "al_kharid_palace"
    out = run(cmd_talk, p, "")
    assert quest_stage(p, "prince_ali") == "complete", ("prince ali complete", out)
    assert p.count("coins") - coins_before == 700, "700 coins"
    # toll gate now free
    p.location = "al_kharid_gate"
    c = p.count("coins")
    out = run(cmd_go, p, "east")
    assert p.location == "al_kharid_square" and p.count("coins") == c, (
        "toll gate free after quest",
        out,
    )
    assert "wave you through" in out, ("free-passage message", out)
    # toll still charged for a fresh player
    q = Player("Fresh")
    q.location = "al_kharid_gate"
    q.add("coins", 50)
    out = run(cmd_go, q, "east")
    assert q.count("coins") == 65, ("toll still charged pre-quest", out)  # 25+50-10
    # --- JOURNAL HINTS ---
    q.quests["dragon_slayer"] = "maps"
    q.quests["knights_sword"] = "forge"
    out = run(cmd_quests, q, "")
    assert "Melzar's Maze" in out, ("hint for dragon slayer stage", out)
    assert "blurite" in out, ("hint for knight's sword stage", out)
    assert "Prince Ali Rescue" in out, "new quests in journal"
    assert out.rindex("Dragon Slayer") > out.rindex("Prince Ali Rescue"), (
        "dragon slayer listed last"
    )
    # --- QP ECONOMY ---
    total = sum(QUEST_POINTS[k] for k in ALL_QUESTS if k != "dragon_slayer")
    assert total >= 27, ("pre-DS quest points >= 27 (12-QP gate stays reachable)", str(total))
    # serialize round-trip with new stages
    p.quests["knights_sword"] = "forge"
    p2 = deserialize(serialize(p))
    assert p2.quests["knights_sword"] == "forge", "round-trip keeps stage"

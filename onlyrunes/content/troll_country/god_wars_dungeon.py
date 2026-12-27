"""The rooms of the God Wars Dungeon, whose doors open after ten kills of a god's followers."""

from __future__ import annotations

from onlyrunes.core.tables import REGIONS, ROOMS

# --- the rooms ------------------------------------------------------------------
ROOMS.update(
    {
        "gwd_entrance": dict(
            name="God Wars Dungeon",
            desc="A frozen chasm where four god armies wage an endless war. "
            "Sealed doors bear each god's sigil — slay their followers for "
            "the kill count to enter (10 per door).",
            exits={
                "up": "deep_wilderness",
                "bandos": "bandos_stronghold",
                "armadyl": "armadyl_eyrie",
                "zamorak": "zamorak_fortress",
                "saradomin": "saradomin_encampment",
            },
            gwd=True,
            members=True,
        ),
        "bandos_stronghold": dict(
            name="Bandos' Stronghold",
            desc="Ogre-forged iron and the stink of war. Spiritual warriors "
            "drill for a battle that never ends.",
            exits={"out": "gwd_entrance", "door": "graardor_arena"},
            monsters=["spiritual warrior"],
            gwd=True,
            members=True,
        ),
        "graardor_arena": dict(
            name="Graardor's Arena",
            desc="A shattered throne room. GENERAL GRAARDOR bellows a challenge "
            "that cracks the ice.",
            exits={"out": "bandos_stronghold"},
            monsters=["general graardor"],
            kc_lock=("bandos", 10),
            gwd=True,
            members=True,
        ),
        "armadyl_eyrie": dict(
            name="Armadyl's Eyrie",
            desc="A wind-scoured spire open to the black sky. Aviansie wheel "
            "overhead on vast wings.",
            exits={"out": "gwd_entrance", "door": "kree_arena"},
            monsters=["aviansie"],
            gwd=True,
            members=True,
        ),
        "kree_arena": dict(
            name="Kree'arra's Roost",
            desc="The eyrie's summit. KREE'ARRA hangs in the howling air — "
            "blades will barely reach him up there.",
            exits={"out": "armadyl_eyrie"},
            monsters=["kree'arra"],
            kc_lock=("armadyl", 10),
            gwd=True,
            members=True,
        ),
        "zamorak_fortress": dict(
            name="Zamorak's Fortress",
            desc="Black iron and open flame. Bloodvelds drag their tongues across the ice.",
            exits={"out": "gwd_entrance", "door": "kril_arena"},
            monsters=["bloodveld"],
            gwd=True,
            members=True,
        ),
        "kril_arena": dict(
            name="K'ril's Sanctum",
            desc="A cathedral of fire. K'RIL TSUTSAROTH unfurls to his full "
            "height — prayers mean little to his scythe.",
            exits={"out": "zamorak_fortress"},
            monsters=["k'ril tsutsaroth"],
            kc_lock=("zamorak", 10),
            gwd=True,
            members=True,
        ),
        "saradomin_encampment": dict(
            name="Saradomin's Encampment",
            desc="White banners over cold ground. Knights of Saradomin hold "
            "their line with weary discipline.",
            exits={"out": "gwd_entrance", "door": "zilyana_arena"},
            monsters=["knight of saradomin"],
            gwd=True,
            members=True,
        ),
        "zilyana_arena": dict(
            name="Zilyana's Ground",
            desc="A ring of shattered ice. COMMANDER ZILYANA paces faster than the eye can follow.",
            exits={"out": "saradomin_encampment"},
            monsters=["commander zilyana"],
            kc_lock=("saradomin", 10),
            gwd=True,
            members=True,
        ),
    }
)
ROOMS["deep_wilderness"]["exits"]["chasm"] = "gwd_entrance"
ROOMS["deep_wilderness"]["desc"] += (
    " A frozen chasm yawns in the north — the God Wars rage below ('chasm')."
)
for _rm in (
    "gwd_entrance",
    "bandos_stronghold",
    "graardor_arena",
    "armadyl_eyrie",
    "kree_arena",
    "zamorak_fortress",
    "kril_arena",
    "saradomin_encampment",
    "zilyana_arena",
):
    REGIONS[_rm] = "Wilderness"

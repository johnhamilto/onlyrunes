"""Which boss gives which pet."""

from __future__ import annotations

from onlyrunes.core.tables import EFFECT_NOTES, ITEMS, MONSTERS, PETS, add_item

PETS.update(
    {
        "king black dragon": "prince black dragon",
        "obor": "little obor",
        "giant mole": "baby mole",
        "general graardor": "general graardor jr",
        "kree'arra": "kree'arra jr",
        "k'ril tsutsaroth": "k'ril tsutsaroth jr",
        "commander zilyana": "zilyana jr",
        "kalphite queen": "kalphite princess",
        "dagannoth rex": "dagannoth rex jr",
        "dagannoth prime": "dagannoth prime jr",
        "dagannoth supreme": "dagannoth supreme jr",
        "the nightmare": "little nightmare",
        "callisto": "callisto cub",
        "venenatis": "venenatis spiderling",
        "vet'ion": "vet'ion jr",
        "scorpia": "scorpia's offspring",
        "chaos elemental": "chaos elemental jr",
        "corporeal beast": "pet dark core",
        "kraken": "pet kraken",
        "cerberus": "hellpuppy",
        "thermonuclear smoke devil": "pet smoke devil",
        "abyssal sire": "abyssal orphan",
        "grotesque guardians": "noon",
        "zulrah": "pet snakeling",
        "vorkath": "vorki",
        "crystalline hunllef": "youngllef",
        "zalcano": "smolcano",
        "verzik vitur": "lil' zik",
        "tztok-jad": "tzrek-jad",
        "tzkal-zuk": "jal-nib-rek",
        "nex": "nexling",
    }
)
for _boss, _pet in PETS.items():
    if _pet not in ITEMS:
        add_item(_pet, 1, members=True, no_ge=True)
    ITEMS[_pet]["no_ge"] = True
    EFFECT_NOTES[_pet] = f"a pet from {_boss}. 'pet {_pet}' lets it follow you"
MONSTERS["nex"]["drops"] = [d for d in MONSTERS["nex"]["drops"] if d[0] != "nexling"]

"""Animations of attacks that several bosses share, built from art/attacks.py."""

from __future__ import annotations

from onlyrunes.content.art.attacks import (
    FX_BILLOW1,
    FX_BILLOW2,
    FX_BOLT1,
    FX_BOLT2,
    FX_CHARGE1,
    FX_CHARGE2,
    FX_JAWS1,
    FX_JAWS2,
    FX_PILLAR1,
    FX_PILLAR2,
    FX_ROAR1,
    FX_ROAR2,
    FX_SMASH1,
    FX_SMASH2,
    FX_SOULS,
    FX_TAIL1,
    FX_TAIL2,
    FX_TENTACLE1,
    FX_TENTACLE2,
    FX_WEB,
)
from onlyrunes.content.bosses.common import frames

fx_pillar = frames((FX_PILLAR1, "bblue"), (FX_PILLAR2, "bcyan", "bold"))
fx_tentacle = frames((FX_TENTACLE1, "teal"), (FX_TENTACLE2, "teal", "bold"))
fx_jaws = frames((FX_JAWS1, "bred"), (FX_JAWS2, "bred", "bold"))
fx_hellfire = frames((FX_BILLOW1, "orange"), (FX_BILLOW2, "bred", "bold"))
fx_souls = frames((FX_SOULS, "grey"), (FX_SOULS, "bcyan", "bold"))
fx_smoke = frames((FX_BILLOW1, "grey"), (FX_BILLOW2, "grey", "bold"))
fx_lash = frames((FX_TENTACLE1, "purple"), (FX_TENTACLE2, "bmagenta", "bold"))
fx_miasma = frames((FX_BILLOW1, "green"), (FX_BILLOW2, "bgreen", "bold"))
fx_darkness = frames((FX_BILLOW1, "purple"), (FX_BILLOW2, "bmagenta", "bold"))
fx_smash = frames((FX_SMASH1, "grey"), (FX_SMASH2, "byellow", "bold"))
fx_slag = frames((FX_SMASH1, "orange"), (FX_SMASH2, "bred", "bold"))
fx_bolt = frames((FX_BOLT1, "bmagenta"), (FX_BOLT2, "bmagenta", "bold"))
fx_bolt_blue = frames((FX_BOLT1, "bblue"), (FX_BOLT2, "bcyan", "bold"))
fx_web = frames((FX_WEB, "grey"), (FX_WEB, "bwhite", "bold"))
fx_charge = frames((FX_CHARGE1, "brown"), (FX_CHARGE2, "bred", "bold"))
fx_roar = frames((FX_ROAR1, "orange"), (FX_ROAR2, "bred", "bold"))
fx_tail = frames((FX_TAIL1, "green"), (FX_TAIL2, "bgreen", "bold"))

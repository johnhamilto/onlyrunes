"""The command box: colors for what is typed, a completion, and suggestions."""

from __future__ import annotations

import pytest
from helpers import play_out, player

from onlyrunes.core.tables import ROOMS
from onlyrunes.web.chain import suggest_chain
from onlyrunes.web.suggest import suggest

pytestmark = pytest.mark.usefixtures("in_browser")


def _read(function, p, text):
    """The unguarded suggestion functions, so that errors show."""
    r = function(p, text)
    assert "".join(s[0] for s in r["spans"]) == text, f"spans rejoin {text!r}"
    return r


def _kinds(r):
    return [kind for text, kind in r["spans"] if text.strip()]


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("ge sell mithril bar all", ["verb", "key", "ok", "num"]),
        ("ge sell all mithril bar", ["verb", "key", "num", "ok"]),
        ("ge sell mith", ["verb", "key", "part"]),
        ("ge sell mithril bar 99", ["verb", "key", "ok", "warn"]),
        ("ge sell gold bar", ["verb", "key", "bad"]),
        ("  Inv  BAR ", ["verb", "ok"]),
        ("xyzzy", ["bad"]),
        ("smith mithril dagger", ["warn", "ok"]),
        ("sme", ["part"]),
    ],
)
def test_colors(text, want):
    r = _read(suggest, player("grand_exchange", mithril_bar=40, bronze_bar=5), text)
    assert _kinds(r) == want, f"colors {text!r}: {r['spans']}"


def test_completion_and_preview():
    p = player("grand_exchange", mithril_bar=40)
    assert _read(suggest, p, "ge sell mith")["ghost"] == "ril bar", "completion"
    assert "5,280" in _read(suggest, p, "ge sell mithril bar all")["hint"], "preview"


def test_every_suggestion_is_valid_where_it_is_offered():
    p = player(mithril_bar=40, bronze_bar=5)
    for room in ROOMS:
        p.location = room
        for verb in ("go", "chop", "mine", "fish", "talk", "fight", "smelt", "goto"):
            for full, _label, _ok in suggest(p, verb + " ")["suggest"]:
                assert "bad" not in _kinds(suggest(p, full)), f"suggestion {full!r} in {room}"


def test_several_commands_in_one_line():
    p = player("grand_exchange")

    def chain(line):
        r = _read(suggest_chain, p, line)
        return r["suggest"], _kinds(r)

    suggested, _colors = chain("travel brimhaven; talk dur")
    assert [s[0] for s in suggested] == ["travel brimhaven; talk duradel"], (
        f"second command is read at the destination: {suggested}"
    )
    assert "bad" not in chain("travel brimhaven; talk duradel")[1], "no bad colors"
    assert "bad" in chain("look; xyzzy")[1], "unknown command still shows"
    for unfinished in ("goto bank;;", ";", "north; chop "):
        chain(unfinished)
    assert p.location == "grand_exchange", "typing moves nobody"


def test_an_exit_of_two_words():
    p = player("ancient_prison")
    p.gwd_kc = {"ancient": 40}
    assert _kinds(suggest_chain(p, "frozen door")) == ["verb"], "two-word exit is colored"
    t, bad = play_out(p, "frozen door")
    assert p.location == "nex_lair" and not bad, f"two-word exit opens: {t}"

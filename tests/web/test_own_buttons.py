"""Buttons the player makes: names and commands are cleaned, and saved."""

from __future__ import annotations

import json

import pytest
from helpers import player

from onlyrunes.web.api import player_from_json, player_to_json
from onlyrunes.web.suggest import web_macros

pytestmark = pytest.mark.usefixtures("in_browser")


def test_buttons_are_cleaned_and_saved():
    p = player("grand_exchange")
    web_macros(
        p,
        json.dumps(
            [
                ["Duradel", ["travel brimhaven", "talk duradel"]],
                ["", [" look "]],
                ["empty", []],
                "junk",
                7,
            ]
        ),
    )
    want = [["Duradel", ["travel brimhaven", "talk duradel"]], ["look", ["look"]]]
    assert json.loads(web_macros(p)) == want, f"buttons are cleaned: {web_macros(p)}"
    assert json.loads(web_macros(player_from_json(player_to_json(p)))) == want, "buttons are saved"


def test_the_keep_going_setting_is_saved():
    q = player("cow_field")
    web_macros(q, json.dumps([["Go", ["look"], True], ["Stop", ["look"], False]]))
    assert json.loads(web_macros(player_from_json(player_to_json(q)))) == [
        ["Go", ["look"], True],
        ["Stop", ["look"]],
    ], "keep-going setting is saved"


def test_older_saves_load():
    old = json.loads(player_to_json(player()))
    del old["macros"]
    assert web_macros(player_from_json(json.dumps(old))) == "[]", "older saves load"

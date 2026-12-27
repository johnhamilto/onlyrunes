"""The page on a phone 390px wide: start a game, fight, use the panels, come back later."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from typing import Any

import pytest

from web.site import answer_cdn, served

playwright = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.browser

WIDTH, HEIGHT = 390, 844


class Phone:
    """What a player does with the page."""

    def __init__(self, page: Any, url: str) -> None:
        self.page, self.url = page, url
        self.errors: list[str] = []
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on("console", lambda m: m.type == "error" and "net::" not in m.text
                and self.errors.append(m.text))

    def open(self) -> None:
        self.page.goto(self.url)
        self.page.wait_for_function(
            "['name', 'load'].includes(window.__onlyrunes?.state.mode)", timeout=90_000)

    def type(self, text: str) -> None:
        self.page.fill("#cmdInput", text)
        self.page.tap("#sendBtn")
        self.settle()

    def tap(self, selector: str) -> None:
        self.page.tap(selector)
        self.settle()

    def settle(self) -> None:
        self.page.wait_for_function("!window.__onlyrunes.state.animating", timeout=30_000)
        self.page.wait_for_timeout(60)

    @property
    def save(self) -> dict[str, Any]:
        saved: dict[str, Any] = json.loads(self.page.evaluate("localStorage.onlyrunes_save_v1"))
        return saved

    def fits(self) -> None:
        """Nothing scrolls sideways, and the box and the terminal are on screen."""
        assert self.page.evaluate("document.documentElement.scrollWidth") <= WIDTH
        for part in ("#terminal", "#cmdInput", "#sendBtn"):
            box = self.page.locator(part).bounding_box()
            assert box and box["x"] >= 0 and box["x"] + box["width"] <= WIDTH, part
            assert box["y"] + box["height"] <= HEIGHT, part


@pytest.fixture(scope="module")
def phone() -> Iterator[Phone]:
    with served() as url, playwright.sync_playwright() as api:
        chrome = "/usr/bin/google-chrome"
        browser = api.chromium.launch(args=["--no-sandbox"],
                                      executable_path=chrome if os.path.exists(chrome) else None)
        context = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT},
                                      has_touch=True, is_mobile=True)
        context.route(lambda address: not address.startswith(url), answer_cdn)
        yield Phone(context.new_page(), url)
        browser.close()


def test_a_new_player_wins_a_fight(phone: Phone) -> None:
    phone.open()
    phone.type("Jack")
    assert phone.save["name"] == "Jack"
    phone.fits()
    phone.tap("#navbar [data-dir=west]")
    phone.type("fight cow")
    assert phone.page.evaluate("window.__onlyrunes.state.inCombat")
    phone.fits()
    for _ in range(40):
        if not phone.page.evaluate("window.__onlyrunes.state.inCombat"):
            break
        phone.tap("#actions .act[data-cmd=attack]")
    assert phone.save["kill_log"] == {"cow": 1}
    phone.fits()
    assert not phone.errors


def test_suggestions_colour_and_complete(phone: Phone) -> None:
    phone.page.fill("#cmdInput", "exam")
    assert phone.page.locator("#assist .row2 button").count() > 0
    phone.tap("#assist .row2 button >> nth=0")
    assert phone.page.input_value("#cmdInput").startswith("examine")
    phone.type("examine nothing at all")
    assert phone.page.input_value("#cmdInput") == "examine nothing at all", "a failed line stays"
    phone.tap("#clearBtn")


def test_panels_open_and_close(phone: Phone) -> None:
    phone.tap("#menuBtn")
    phone.tap("#quickbar [data-ui=lookup]")
    phone.page.fill("#lookup input", "rune scimitar")
    phone.tap("#lookup .row >> nth=0")
    assert "Get it" in phone.page.inner_text("#lookup .list")
    phone.tap("#lookup [data-tab=Monsters]")
    assert phone.page.locator("#lookup .list .row").count() > 50
    phone.tap("#lookup [data-tab=Skills]")
    assert "Your slayer level" in phone.page.inner_text("#lookup .list")
    phone.tap("#lookup .close")
    assert not phone.errors


def test_an_own_button_runs_its_commands(phone: Phone) -> None:
    phone.page.fill("#cmdInput", "look; inventory")
    phone.tap("#saveBtn")
    phone.page.fill("#macroName", "Both")
    phone.page.get_by_role("button", name="Save", exact=True).tap()
    phone.tap("#macrobar [data-macro='0']")
    phone.page.wait_for_function("window.__onlyrunes.state.chain === null", timeout=15_000)
    assert phone.save["macros"] == [["Both", ["look", "inventory"]]]
    assert not phone.errors


def test_the_game_is_there_after_a_reload(phone: Phone) -> None:
    before = phone.save
    phone.open()
    phone.tap("[data-answer=y]")
    after = phone.save
    assert (after["name"], after["skills"]) == (before["name"], before["skills"])
    code = phone.page.evaluate("window.__onlyrunes.saveCode()")
    phone.page.evaluate("code => window.__onlyrunes.loadFromCode(code)", code)
    assert phone.save["kill_log"] == before["kill_log"]
    assert not phone.errors

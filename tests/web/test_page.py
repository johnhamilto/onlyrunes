"""The page in a browser: a phone and a computer, each with its own layout."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from typing import Any

import pytest

from web.site import answer_cdn, served

playwright = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.browser

PHONE, COMPUTER = (390, 844), (1440, 900)
#: small phones, the iPhone Duo closed, open and beside another window, and a tablet
SIZES = [(320, 568), (382, 580), (385, 571), (466, 678), (669, 867), (951, 585), (820, 1180)]
ROW = "#row button"


class Screen:
    """What a player does with the page."""

    def __init__(self, page: Any, url: str) -> None:
        self.page, self.url = page, url
        self.errors: list[str] = []
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on(
            "console",
            lambda m: m.type == "error" and "net::" not in m.text and self.errors.append(m.text),
        )

    def open(self) -> None:
        self.page.goto(self.url)
        self.page.wait_for_function(
            "['name', 'load'].includes(window.__onlyrunes?.state.mode)", timeout=90_000
        )

    def type(self, text: str) -> None:
        self.page.fill("#cmdInput", text)
        self.page.press("#cmdInput", "Enter")
        self.settle()

    def tap(self, selector: str) -> None:
        self.page.tap(selector)
        self.settle()

    def settle(self) -> None:
        self.page.wait_for_function("!window.__onlyrunes.state.animating", timeout=30_000)
        self.page.wait_for_timeout(60)

    def ask(self, script: str) -> Any:
        return self.page.evaluate(script)

    @property
    def row(self) -> list[str]:
        words: list[str] = self.page.locator(ROW).all_inner_texts()
        return words

    @property
    def story(self) -> str:
        return str(self.page.inner_text("#log"))

    @property
    def save(self) -> dict[str, Any]:
        saved: dict[str, Any] = json.loads(self.ask("localStorage.onlyrunes_save_v1"))
        return saved

    def fits(self) -> None:
        """Nothing scrolls sideways, every part is on screen, and none covers another."""
        width, height = self.ask("[innerWidth, innerHeight]")
        assert self.ask("document.documentElement.scrollWidth") <= width
        assert (
            self.ask("(log => log.scrollWidth - log.clientWidth)(document.querySelector('#log'))")
            <= 0
        )
        above = 0.0
        for part in ("#log", "#row", "#command"):
            box = self.page.locator(part).bounding_box()
            assert box and box["x"] >= 0 and box["x"] + box["width"] <= width, (width, part)
            assert box["y"] >= above - 1, (width, part)
            above = box["y"] + box["height"]
        assert above <= height, width


@pytest.fixture(scope="module")
def browser() -> Iterator[Any]:
    with playwright.sync_playwright() as api:
        chrome = "/usr/bin/google-chrome"
        opened = api.chromium.launch(
            args=["--no-sandbox"], executable_path=chrome if os.path.exists(chrome) else None
        )
        yield opened
        opened.close()


def _screen(browser: Any, size: tuple[int, int], touch: bool) -> Iterator[Screen]:
    with served() as url:
        context = browser.new_context(
            viewport={"width": size[0], "height": size[1]}, has_touch=touch, is_mobile=touch
        )
        context.route(lambda address: not address.startswith(url), answer_cdn)
        yield Screen(context.new_page(), url)
        context.close()


@pytest.fixture(scope="module")
def phone(browser: Any) -> Iterator[Screen]:
    yield from _screen(browser, PHONE, True)


@pytest.fixture(scope="module")
def computer(browser: Any) -> Iterator[Screen]:
    yield from _screen(browser, COMPUTER, False)


def test_a_new_player_wins_a_fight_by_tapping_words(phone: Screen) -> None:
    phone.open()
    phone.type("Jack")
    assert phone.save["name"] == "Jack"
    phone.fits()
    phone.tap("#log .link[data-to='way:west']")
    assert phone.save["location"] == "cow_field"
    assert "old" in phone.page.get_attribute("#log [data-to='way:west'] >> nth=0", "class")
    phone.tap("#log .link:not(.old)[data-to='here:cow']")
    assert phone.row[0] == "fight cow" and len(phone.row) > 1, "several commands: choose one"
    phone.tap(ROW)
    assert phone.ask("window.__onlyrunes.state.inCombat")
    phone.fits()
    for _ in range(60):
        if not phone.ask("window.__onlyrunes.state.inCombat"):
            break
        phone.tap(f"{ROW} >> text=attack")
    assert phone.save["kill_log"] == {"cow": 1}
    phone.tap("#log .link:not(.old)[data-to='item:bones'] >> nth=-1")
    assert phone.row[0].startswith("bury bones") and "examine bones" in phone.row
    assert not phone.errors


def test_every_script_and_style_is_asked_for_by_version(phone: Screen) -> None:
    """Or, after an update, a browser could use the new page with files it kept from before."""
    asked: list[str] = phone.ask(
        "performance.getEntriesByType('resource').map((r) => r.name)"
        ".filter((n) => /page\\/(js|css)\\//.test(n))"
    )
    plain = [name for name in asked if not re.search(r"\?v=[0-9a-f]{8}$", name)]
    assert len(asked) >= 20 and not plain, plain


def test_both_healths_show_during_a_fight(phone: Screen) -> None:
    page = phone.page
    assert not page.locator("#fight").is_visible(), "only in a fight"
    phone.type("fight cow")
    assert page.inner_text("#fight .foe").split()[:2] == ["Cow", "8/8"], page.inner_text(
        "#fight .foe"
    )
    you = phone.ask("window.__onlyrunes.state.player.hp")
    assert page.inner_text("#fight .you b").split("/")[0] == str(you)
    prayer = phone.ask("Math.floor(window.__onlyrunes.state.player.prayer_points)")
    assert page.inner_text("#fight .you small") == str(prayer), "prayer, whole points"
    boxes = [page.locator(f"#fight .you .{x}").bounding_box() for x in ("health", "prayer")]
    assert boxes[0] and boxes[1] and boxes[0]["x"] == boxes[1]["x"], "under your health"
    assert boxes[1]["y"] > boxes[0]["y"] and boxes[1]["height"] < boxes[0]["height"]
    assert page.inner_text("#fight .foe em") == "weak to stab", "and what affects it"
    strip, row = (page.locator(s).bounding_box() for s in ("#fight", "#row"))
    assert strip and row and abs(strip["y"] + strip["height"] - row["y"]) < 2, "beside the commands"
    phone.fits()
    for _ in range(30):
        if phone.ask("window.__onlyrunes.state.inCombat"):
            phone.type("flee")
    assert not page.locator("#fight").is_visible(), "gone with the fight"


def test_holding_a_word_repeats_it_and_every_finger_counts(phone: Screen) -> None:
    phone.type("fight cow")
    phone.ask("""() => {
        const words = [...document.querySelectorAll('#row button')];
        const at = (type, b, id) => b.dispatchEvent(new PointerEvent(type,
            { bubbles: true, pointerId: id, clientX: 20, clientY: 20 }));
        window.said = () => document.querySelectorAll('#log .said').length;
        window.before = window.said();
        const [eat, attack] = ['eat', 'attack'].map((w) => words.find((b) => b.textContent.startsWith(w)));
        at('pointerdown', attack, 1); at('pointerdown', eat, 2);
        at('pointerup', eat, 2); at('pointerup', attack, 1);
    }""")
    assert phone.ask("window.said() - window.before") == 2, "two fingers, two commands"
    phone.type("look")
    assert not phone.errors


def test_the_row_completes_what_is_typed(phone: Screen) -> None:
    for _ in range(30):
        if phone.ask("window.__onlyrunes.state.inCombat"):
            phone.type("flee")
    phone.page.fill("#cmdInput", "exam")
    assert phone.row == ["examine"]
    phone.tap(ROW)
    assert phone.page.input_value("#cmdInput") == "examine "
    phone.page.fill("#cmdInput", "loo")
    phone.tap(f"{ROW} >> text=look >> nth=0")
    assert phone.page.input_value("#cmdInput") == "", "nothing can follow 'look', so it ran"
    phone.type("examine nothing at all")
    assert phone.page.input_value("#cmdInput") == "examine nothing at all", "a failed line stays"
    phone.tap("#clearBtn")
    assert phone.page.input_value("#cmdInput") == ""


@pytest.mark.parametrize("size", SIZES)
def test_it_fits_every_size(phone: Screen, size: tuple[int, int]) -> None:
    phone.page.set_viewport_size({"width": size[0], "height": size[1]})
    for command in ("stats", "inventory", "spells", "map", "look"):
        phone.type(command)
        phone.fits()
    phone.page.set_viewport_size({"width": PHONE[0], "height": PHONE[1]})


def test_a_long_answer_starts_at_its_first_line(phone: Screen) -> None:
    phone.type("help")
    top = phone.ask("""(() => { const said = [...document.querySelectorAll('#log .said')].pop();
        return said.getBoundingClientRect().top - document.querySelector('#log').getBoundingClientRect().top })()""")
    assert 0 <= top < 60
    phone.type("look")
    assert (
        phone.ask(
            "(l => l.scrollHeight - l.scrollTop - l.clientHeight)(document.querySelector('#log'))"
        )
        < 30
    )


def test_a_line_marks_where_the_newest_answer_starts(phone: Screen) -> None:
    looks = """(() => { const all = [...document.querySelector('#log').children];
        const at = all.findIndex((e) => e.matches('.now'));
        const see = (e) => +getComputedStyle(e).opacity;
        return { marks: document.querySelectorAll('#log .now').length, said: all[at].textContent,
            older: Math.max(...all.slice(0, at).map(see)), newer: Math.min(...all.slice(at).map(see)),
            line: getComputedStyle(all[at], '::before').borderTopWidth } })()"""
    phone.type("look")
    phone.type("examine bones")
    seen = phone.ask(looks)
    assert seen["marks"] == 1 and seen["said"] == "examine bones", seen
    assert seen["older"] < 0.8 and seen["newer"] == 1 and seen["line"] != "0px", seen
    phone.page.press("#cmdInput", "Enter")
    again = phone.ask(looks)
    assert again["marks"] == 1 and again["said"] == "", f"Enter alone starts a new answer: {again}"


GAP = "(l => l.scrollHeight - l.scrollTop - l.clientHeight)(document.querySelector('#log'))"


def test_the_story_follows_until_you_scroll_up_yourself(phone: Screen) -> None:
    page = phone.page
    for _ in range(3):
        phone.type("look")
    # what is below the story comes and goes, and text arrives in the same moment
    phone.ask("""async () => {
        const log = document.querySelector('#log'), strip = document.querySelector('#row');
        const frame = () => new Promise((r) => requestAnimationFrame(r));
        for (const height of [300, 46, 260, 60]) {
            strip.style.height = height + 'px'; await frame();
            strip.style.height = '46px'; log.scrollTop; strip.style.height = height + 'px';
            await frame(); await frame();
        }
        strip.style.height = ''; await frame(); await frame();
        log.scrollTop -= 60; await frame(); await frame();   // as a browser may do by itself
    }""")
    page.wait_for_timeout(100)
    phone.ask("import('./page/js/log.js').then((m) => m.write('\\nSomething happens.'))")
    page.wait_for_timeout(100)
    assert phone.ask(GAP) < 24, "nothing but your own scrolling stops it"
    phone.ask("""() => { const log = document.querySelector('#log');
        log.dispatchEvent(new WheelEvent('wheel', { deltaY: -200 })); log.scrollTop -= 200; }""")
    page.wait_for_timeout(100)
    phone.ask("import('./page/js/log.js').then((m) => m.write('\\nMore happens.'))")
    page.wait_for_timeout(100)
    assert phone.ask(GAP) > 100, "scrolling up to read holds it there"
    phone.type("look")
    assert phone.ask(GAP) < 24, "and the next command brings it back"


def test_the_row_only_says_stop_on_a_journey(phone: Screen) -> None:
    phone.ask("""() => { window.rows = new Set();
        new MutationObserver(() => window.__onlyrunes.state.autoRunning
            && window.rows.add(document.querySelector('#row').innerText.trim()))
            .observe(document.querySelector('#row'), { childList: true }) }""")
    phone.type("travel varrock")
    phone.page.wait_for_function("!window.__onlyrunes.state.autoRunning", timeout=30_000)
    phone.settle()
    said = phone.page.inner_text("#log")[-500:]
    assert phone.ask("[...window.rows]") == ["stop"], said
    assert len(phone.row) > 3, "what you can do is back on arrival"
    phone.type("goto lumbridge cow field")
    phone.page.wait_for_function("!window.__onlyrunes.state.autoRunning", timeout=30_000)
    phone.settle()


def test_look_up_opens_and_closes(phone: Screen) -> None:
    phone.type("lookup rune scimitar")
    phone.tap("#lookup .row >> nth=0")
    assert "Get it" in phone.page.inner_text("#lookup .list")
    phone.tap("#lookup [data-tab=Monsters]")
    assert phone.page.locator("#lookup .list .row").count() > 50
    phone.tap("#lookup [data-tab=Skills]")
    assert "Your slayer level" in phone.page.inner_text("#lookup .list")
    phone.tap("#lookup .close")
    assert not phone.errors


def test_an_own_button_runs_its_commands(phone: Screen) -> None:
    phone.type("button look; inventory")
    phone.page.fill("#macroName", "Both")
    phone.page.get_by_role("button", name="Save", exact=True).tap()
    assert phone.row[0] == "Both"
    phone.tap(ROW)
    phone.page.wait_for_function("window.__onlyrunes.state.chain === null", timeout=15_000)
    assert phone.save["macros"] == [["Both", ["look", "inventory"]]]
    assert not phone.errors


def test_the_game_is_there_after_a_reload(phone: Screen) -> None:
    before = phone.save
    phone.open()
    phone.tap(f"{ROW} >> text=load it")
    after = phone.save
    assert (after["name"], after["skills"]) == (before["name"], before["skills"])
    code = phone.ask("window.__onlyrunes.saveCode()")
    phone.page.evaluate("code => window.__onlyrunes.loadFromCode(code)", code)
    assert phone.save["kill_log"] == before["kill_log"]
    assert not phone.errors


def test_a_computer_is_played_from_the_keyboard(computer: Screen) -> None:
    keys = computer.page.keyboard
    computer.open()
    computer.type("Jack")
    computer.fits()
    keys.type("wes")
    keys.press("Enter")
    computer.settle()
    assert "Not" not in computer.row[0]
    computer.page.fill("#cmdInput", "")
    keys.press("Tab")
    assert computer.page.input_value("#cmdInput") == computer.row[0], "Tab picks from the row"
    keys.press("Escape")
    assert computer.page.input_value("#cmdInput") == ""
    keys.press("Shift+Tab")
    assert computer.ask("document.activeElement.closest('#row') !== null"), "or go there"
    keys.type("lo")
    assert computer.page.input_value("#cmdInput") == "lo", "typing goes to the command line"
    keys.press("Tab")
    assert computer.page.input_value("#cmdInput") == "look"
    keys.press("Enter")
    computer.settle()
    keys.press("ArrowUp")
    assert computer.page.input_value("#cmdInput") == "look"
    assert not computer.errors


def test_tab_goes_through_the_completions(computer: Screen) -> None:
    keys, box = computer.page.keyboard, lambda: computer.page.input_value("#cmdInput")
    computer.page.fill("#cmdInput", "")
    keys.type("goto ")
    offered = [word for word in computer.row if word != "go"]
    keys.press("Tab")
    assert box() == f"goto {offered[0]}", "the first, without a space after it"
    keys.press("Tab")
    assert box() == f"goto {offered[1]}"
    assert computer.page.inner_text("#row .picked") == offered[1]
    keys.press("Shift+Tab")
    assert box() == f"goto {offered[0]}"
    for _ in offered:
        keys.press("Tab")
    assert box() == f"goto {offered[0]}", "after the last comes the first"
    keys.press("Shift+Tab")
    assert box() == "goto ", "and before the first, what you had typed"
    keys.press("Escape")
    keys.type("exam")
    keys.press("Tab")
    keys.press("Space")
    keys.press("Tab")
    assert box().startswith("examine ") and len(box()) > 8, "a space moves on to the next word"
    computer.page.fill("#cmdInput", "")
    assert not computer.errors


def test_a_computer_shows_notes_beside_the_story(computer: Screen) -> None:
    notes, story = (computer.page.locator(s).bounding_box() for s in ("#notes", "main"))
    assert notes and story and notes["x"] >= story["x"] + story["width"] + 20
    assert "Lumbridge Castle" in computer.page.inner_text("#notes")
    computer.page.click("#notes .link[data-to='item:bread']")
    assert computer.row[0] == "eat bread"
    assert not computer.page.locator("#status").is_visible(), "the notes already say it"
    assert not computer.errors

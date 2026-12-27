"""Loads the game once, and starts every test from the same state."""

from __future__ import annotations

import random
from importlib import import_module

import pytest

from onlyrunes.core.term import session

for package in ("onlyrunes.content", "onlyrunes.web.api"):
    import_module(package)  # fills the tables; nothing to name here


@pytest.fixture(autouse=True)
def fresh_session():
    """Every test starts in the terminal game, from the same random numbers."""
    random.seed(1)
    session.web, session.beta, session.quiet, session.color = False, False, False, False


@pytest.fixture
def in_browser(fresh_session):
    """For tests of what the page shows: runs are paced by it, not played out at once."""
    session.web = True

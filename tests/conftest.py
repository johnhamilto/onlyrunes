import random

import pytest

import onlyrunes.content  # noqa: F401  (loads the game)
import onlyrunes.web.api  # noqa: F401
from onlyrunes.core.term import session


@pytest.fixture(autouse=True)
def fresh_session():
    """Every test starts from the same random numbers, as the browser would see it."""
    random.seed(1)
    session.web, session.beta, session.quiet, session.color = False, False, False, False


@pytest.fixture
def in_browser(fresh_session):
    """For tests of what the page shows: runs are paced by it, not played out at once."""
    session.web = True

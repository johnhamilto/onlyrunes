"""Event and Extensible: how a feature adds to a rule that another module owns."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Concatenate


class Event[**P]:
    """Something that happens. Listeners with a lower order are told first."""

    def __init__(self) -> None:
        self._listeners: list[tuple[int, Callable[P, object]]] = []

    def listen(self, order: int = 0) -> Callable[[Callable[P, object]], Callable[P, object]]:
        def add(fn: Callable[P, object]) -> Callable[P, object]:
            self._listeners.append((order, fn))
            self._listeners.sort(key=lambda pair: pair[0])
            return fn

        return add

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> None:
        for _order, fn in self._listeners:
            fn(*args, **kwargs)


class Extensible[**P, R]:
    """A rule that other modules may change without replacing it.

    A layer takes the rest of the rule as its first argument, and decides whether
    and when to call it. The layer added last is asked first."""

    def __init__(self, fn: Callable[P, R]) -> None:
        self.base = self._run = fn
        self.__name__, self.__doc__ = fn.__name__, fn.__doc__

    def around(
        self, layer: Callable[Concatenate[Callable[P, R], P], R]
    ) -> Callable[Concatenate[Callable[P, R], P], R]:
        self._run = partial(layer, self._run)
        return layer

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R:
        return self._run(*args, **kwargs)


extensible = Extensible

"""Lists in a sentence."""

from __future__ import annotations


def listed(words: list[str], last: str = " and ") -> str:
    """'a, b and c'"""
    return last.join([", ".join(words[:-1]), words[-1]]) if len(words) > 1 else "".join(words)

"""The game in a terminal: start, play a little, leave."""

from __future__ import annotations

from onlyrunes import cli
from onlyrunes.core.term import session, strip_ansi


def test_a_game_in_the_terminal(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(session, "web", False)
    monkeypatch.setattr(cli, "SAVE_PATH", str(tmp_path / "none.json"))
    typed = iter(["Jack", "stats", "map", "pray", "equipment", "west", "fight cow", "flee", "quit"])
    monkeypatch.setattr("builtins.input", lambda _ask="": next(typed))
    cli.main()
    out = strip_ansi(capsys.readouterr().out)
    assert "Welcome to Gielinor, Jack!" in out
    assert "attack      " in out, "columns are padded"
    assert "Exits: " in out and "World Map" in out
    assert not any("\ue000" <= c <= "\ue005" or c == "\t" for c in out), "no marks for the page"

"""Runs the self-test of tools/redraw.py under pytest, for the mutation check (AGENTS.md)."""
import redraw


def test_self():
    assert redraw.main(["--self-test"]) == 0


def test_drawing_matches_the_table():
    assert redraw.main(["--check"]) == 0

"""Runs the self-test of tools/measure.py under pytest, for the mutation check (AGENTS.md)."""
import measure


def test_self():
    assert measure.main(["--self-test"]) == 0

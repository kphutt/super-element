"""Runs the self-test of tools/validate.py under pytest, for the mutation check (AGENTS.md)."""
import validate


def test_self():
    assert validate.main(["--self-test"]) == 0

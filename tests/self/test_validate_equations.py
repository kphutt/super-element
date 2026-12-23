"""Runs the self-test of tools/validate_equations.py under pytest, for the mutation check (AGENTS.md)."""
import validate_equations


def test_self():
    assert validate_equations.main(["--self-test"]) == 0

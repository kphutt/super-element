"""Runs the self-test of tools/validate_tables.py under pytest, for the mutation check (AGENTS.md)."""
import validate_tables


def test_self():
    assert validate_tables.main(["--self-test"]) == 0

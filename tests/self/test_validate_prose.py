"""Runs the self-test of tools/validate_prose.py under pytest, for the mutation check (AGENTS.md)."""
import validate_prose


def test_self():
    assert validate_prose.main(["--self-test"]) == 0


def test_fixtures():
    assert validate_prose.main(["fixtures"]) == 0

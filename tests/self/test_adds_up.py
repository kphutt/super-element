"""Runs the self-test of tools/adds_up.py under pytest, for the mutation check (AGENTS.md)."""
import adds_up


def test_self():
    assert adds_up.main(["--self-test"]) == 0


def test_page_matches_the_tables():
    assert adds_up.main(["--check"]) == 0

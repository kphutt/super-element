"""Runs the self-test of tools/validate_listing.py under pytest, for the mutation check (AGENTS.md)."""
import validate_listing


def test_self():
    assert validate_listing.main(["--self-test"]) == 0

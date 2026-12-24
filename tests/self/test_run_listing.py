"""Runs the self-test of tools/run_listing.py under pytest, for the mutation check (AGENTS.md)."""
import run_listing


def test_self():
    assert run_listing.main(["--self-test"]) == 0

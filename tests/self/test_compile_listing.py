"""Runs the self-test of tools/compile_listing.py under pytest, for the mutation check (AGENTS.md)."""
import compile_listing


def test_self():
    assert compile_listing.main(["--self-test"]) == 0

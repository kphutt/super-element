"""Runs the self-test of tools/review_sheet.py under pytest, for the mutation check (AGENTS.md)."""
import review_sheet


def test_self():
    assert review_sheet.main(["--self-test"]) == 0

"""Runs the self-test of tools/validate.py under pytest, for the mutation check (AGENTS.md)."""
import validate


def test_self():
    assert validate.main(["--self-test"]) == 0


def test_verified_fixtures():
    # The diagram fixture is left out: it needs the scan.
    for kind in validate.FIXTURES:
        if kind != "diagrams":
            assert validate.main(["fixtures", "--only", kind]) == 0, kind

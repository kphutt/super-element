"""Runs the self-test of tools/validate_tables.py under pytest, for the mutation check (AGENTS.md)."""
import validate_tables


def test_self():
    assert validate_tables.main(["--self-test"]) == 0


def test_fixtures(monkeypatch):
    real, judges = validate_tables.check_table, []

    def watched(text, number, reading, ledger, judge=None):
        if ledger["settled"]:  # the runs with no ledger have no entry to hold
            judges.append(judge)
        return real(text, number, reading, ledger, judge)
    monkeypatch.setattr(validate_tables, "check_table", watched)
    assert validate_tables.cmd_fixtures(None) == 0
    # Without the judge's readings, the rule that the judge reads a crop first is left out.
    assert judges and all(judge and judge["readings"] for judge in judges)

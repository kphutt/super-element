"""Runs the self-test of tools/validate_prose.py under pytest, for the mutation check (AGENTS.md)."""
import validate_prose


def test_self():
    assert validate_prose.main(["--self-test"]) == 0


def test_fixtures(monkeypatch):
    real, judges = validate_prose.check_text, []

    def watched(*args, **kwargs):
        if args[3]["settled"]:  # one run compares with no ledger, so no entry to hold
            judges.append(kwargs.get("judge"))
        return real(*args, **kwargs)
    monkeypatch.setattr(validate_prose, "check_text", watched)
    assert validate_prose.cmd_fixtures(None) == 0
    # Without the judge's readings, the rule that the judge reads a crop first is left out.
    assert judges and all(judge and judge["readings"] for judge in judges)

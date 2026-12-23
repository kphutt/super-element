"""Runs the self-test of tools/validate.py under pytest, for the mutation check (AGENTS.md)."""
import inspect

import validate


def test_self():
    assert validate.main(["--self-test"]) == 0


def test_fixtures(monkeypatch):
    """Each fixture passes as verified, each plant is reported, and each check is handed the
    judge's readings: without them the rule that the judge reads a crop first is left out."""
    judges = []

    def watched(real):
        def call(*args, **kwargs):
            judges.append(inspect.signature(real).bind(*args, **kwargs).arguments["judge"])
            return real(*args, **kwargs)
        return call
    for name in ("prose_fails", "equation_fails", "table_fails"):
        monkeypatch.setattr(validate, name, watched(getattr(validate, name)))
    for kind, build in validate.FIXTURES.items():
        if kind == "diagrams":  # it needs the scan
            continue
        judges.clear()
        run, base, plants = build()
        assert run(base) == [], kind
        assert judges and all(judge and judge["readings"] for judge in judges), kind
        for plant, _, must_flag, planted in plants:
            assert run(planted) or not must_flag, (kind, plant)

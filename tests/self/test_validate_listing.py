"""Runs the self-test of tools/validate_listing.py under pytest, for the mutation check (AGENTS.md)."""
import validate_listing

try:  # a mutant that asks for far too much memory fails here, before the machine stops the run
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
except ImportError:  # Windows
    pass


def test_self():
    assert validate_listing.main(["--self-test"]) == 0

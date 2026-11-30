#!/usr/bin/env python3
"""Apply this repository's GitHub settings through `gh api`, then read each one back.

    python scripts/apply_repo_settings.py [OWNER/REPO] [--dry-run] [--skip-public-only]
    python scripts/apply_repo_settings.py --self-test

Standard library only; needs an authenticated `gh` with admin rights on the repo. Idempotent:
every call sets a value, so a second run changes nothing. With --dry-run it prints the API
calls and makes none (no reads either).

Settings applied:
  * squash merge only (merge commits and rebase off); squash message from PR title and body;
    branches deleted on merge; wiki and projects off
  * secret scanning, push protection and Dependabot alerts on
  * private vulnerability reporting on (SECURITY.md points reporters at it). GitHub offers it only
    on a public repo, so the script reads the repo's visibility first. A private repo without
    --skip-public-only exits non-zero before anything is applied; with the flag, the step is
    skipped.
  * the Actions default workflow token is read-only and cannot approve PRs
  * branch protection on main: the `verify` check required (and the branch up to date), every
    conversation resolved, linear history, no force pushes, no deletions

If a step fails part way, the script stops applying, still reads back what it can, then exits
non-zero.

Left out on purpose: a required approving review. GitHub never lets an author approve their
own PR, so with one maintainer a review requirement would block every merge. Add
`required_approving_review_count` to PROTECTION when a second maintainer exists.
"""

import argparse
import json
import subprocess
import sys

DEFAULT_REPO = "kphutt/super-element"

REPO_SETTINGS = {
    "allow_squash_merge": True,
    "allow_merge_commit": False,
    "allow_rebase_merge": False,
    "squash_merge_commit_title": "PR_TITLE",
    "squash_merge_commit_message": "PR_BODY",
    "delete_branch_on_merge": True,
    "has_wiki": False,
    "has_projects": False,
}

SECURITY = {
    "secret_scanning": {"status": "enabled"},
    "secret_scanning_push_protection": {"status": "enabled"},
}

WORKFLOW_PERMS = {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": False}

PROTECTION = {
    "required_status_checks": {"strict": True, "contexts": ["verify"]},
    "enforce_admins": False,  # keeps the owner able to recover from a broken gate
    "required_pull_request_reviews": None,  # see the module docstring
    "restrictions": None,
    "required_linear_history": True,
    "allow_force_pushes": False,
    "allow_deletions": False,
    "required_conversation_resolution": True,
}


class ApplyError(Exception):
    pass


def _run(cmd, input_text):
    """Run a command. Returns (returncode, stdout, stderr). The self-test replaces this."""
    res = subprocess.run(cmd, input=input_text, capture_output=True, text=True, check=False)
    return res.returncode, res.stdout, res.stderr


def gh(method, path, body=None, dry=False, expect_json=True):
    cmd = ["gh", "api", "-X", method, path, "-H", "Accept: application/vnd.github+json"]
    if body is not None:
        cmd += ["--input", "-"]
    label = f"{method} {path}" + (f" {json.dumps(body, sort_keys=True)}" if body is not None else "")
    if dry:
        print(f"[dry-run] {label}")
        return None
    rc, out, err = _run(cmd, json.dumps(body) if body is not None else None)
    if rc != 0:
        raise ApplyError(f"FAILED {label}\n{err.strip() or out.strip()}")
    return json.loads(out) if expect_json and out.strip() else None


def check(name, ok, failures):
    print(f"  {'ok  ' if ok else 'FAIL'} {name}")
    if not ok:
        failures.append(name)


def read_back(r, do_pvr, failures):
    """Read back every setting. A read that fails counts as a failed check, never an exit."""

    def get(path):
        try:
            return gh("GET", path) or {}
        except ApplyError as e:
            check(f"read {path}", False, failures)
            print(f"       {e}")
            return {}

    print("Reading back:")
    repo = get(r)
    for key, want in REPO_SETTINGS.items():
        check(f"{key} = {want}", repo.get(key) == want, failures)
    sa = repo.get("security_and_analysis") or {}
    for key, want in SECURITY.items():
        check(f"{key} = enabled", (sa.get(key) or {}).get("status") == want["status"], failures)
    rc, _, _ = _run(["gh", "api", "-X", "GET", f"{r}/vulnerability-alerts"], None)
    check("dependabot alerts enabled (HTTP 204)", rc == 0, failures)
    perms = get(f"{r}/actions/permissions/workflow")
    for key, want in WORKFLOW_PERMS.items():
        check(f"{key} = {want}", perms.get(key) == want, failures)
    if do_pvr:
        pvr = get(f"{r}/private-vulnerability-reporting")
        check("private vulnerability reporting enabled", pvr.get("enabled") is True, failures)
    prot = get(f"{r}/branches/main/protection")

    def flag(key):
        return (prot.get(key) or {}).get("enabled")

    checks = prot.get("required_status_checks") or {}
    contexts = checks.get("contexts") or [c.get("context") for c in checks.get("checks", [])]
    check("main requires check `verify`", "verify" in contexts, failures)
    check("main requires up-to-date branch", checks.get("strict") is True, failures)
    check("main requires conversation resolution", flag("required_conversation_resolution"), failures)
    check("main requires linear history", flag("required_linear_history"), failures)
    check("main forbids force pushes", flag("allow_force_pushes") is False, failures)
    check("main forbids deletions", flag("allow_deletions") is False, failures)


def apply(argv):
    """Returns the process exit code."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("repo", nargs="?", default=DEFAULT_REPO, help="OWNER/REPO")
    ap.add_argument(
        "--skip-public-only",
        action="store_true",
        help="skip private vulnerability reporting (GitHub offers it only on public repos)",
    )
    ap.add_argument("--dry-run", action="store_true", help="print the API calls, make none")
    args = ap.parse_args(argv)
    r, dry = f"repos/{args.repo}", args.dry_run
    do_pvr = not args.skip_public_only
    pvr = f"{r}/private-vulnerability-reporting"

    # Visibility first, so a private repo fails before anything is changed.
    if dry:
        print(f"[dry-run] GET {r}  (visibility check: a private repo needs --skip-public-only)")
    else:
        try:
            private = (gh("GET", r) or {}).get("private")
        except ApplyError as e:
            print(f"{e}\nNothing was applied.", file=sys.stderr)
            return 1
        if private is not False and do_pvr:
            why = "is private" if private else "visibility could not be read"
            print(
                f"{args.repo} {why}. Private vulnerability reporting needs a public repo. "
                "Make it public, or pass --skip-public-only. Nothing was applied.",
                file=sys.stderr,
            )
            return 1

    error = None
    try:
        gh("PATCH", r, {**REPO_SETTINGS, "security_and_analysis": SECURITY}, dry)
        gh("PUT", f"{r}/vulnerability-alerts", None, dry, expect_json=False)
        gh("PUT", f"{r}/actions/permissions/workflow", WORKFLOW_PERMS, dry, expect_json=False)
        gh("PUT", f"{r}/branches/main/protection", PROTECTION, dry)
        if do_pvr:
            gh("PUT", pvr, None, dry, expect_json=False)
            if dry:
                print(f"[dry-run] GET {pvr}  (expect enabled: true)")
        else:
            print("skipped private vulnerability reporting (--skip-public-only)")
    except ApplyError as e:
        error = e
        print(f"{e}\nStopped applying; reading back what was applied so far.", file=sys.stderr)
    if dry:
        return 0

    failures = []
    # A PVR read-back only makes sense if its PUT ran; a mid-way stop may have skipped it.
    read_back(r, do_pvr and error is None, failures)
    if error is not None:
        print(f"Exiting non-zero: a step failed ({len(failures)} read-back check(s) failed).", file=sys.stderr)
        return 1
    if failures:
        print(f"{len(failures)} setting(s) did not read back as applied", file=sys.stderr)
        return 1
    print("All settings read back as applied.")
    return 0


def self_test():
    """Run apply() against a fake `gh`: no network, no real changes."""
    real_run, calls = _run, []

    def make_fake(private, fail_on=None):
        def fake(cmd, input_text):
            method, path = cmd[3], cmd[4]
            calls.append((method, path))
            parts = path.split("/", 3)
            tail = parts[3] if len(parts) > 3 else ""
            if fail_on and (method, tail) == fail_on:
                return 1, "", "HTTP 500"
            if method == "GET" and tail == "":
                return 0, json.dumps({**REPO_SETTINGS, "private": private, "security_and_analysis": SECURITY}), ""
            if method == "GET" and path.endswith("/actions/permissions/workflow"):
                return 0, json.dumps(WORKFLOW_PERMS), ""
            if method == "GET" and path.endswith("/private-vulnerability-reporting"):
                return 0, json.dumps({"enabled": True}), ""
            if method == "GET" and path.endswith("/branches/main/protection"):
                prot = {
                    "required_status_checks": {"strict": True, "contexts": ["verify"]},
                    "required_conversation_resolution": {"enabled": True},
                    "required_linear_history": {"enabled": True},
                    "allow_force_pushes": {"enabled": False},
                    "allow_deletions": {"enabled": False},
                }
                return 0, json.dumps(prot), ""
            if method == "PUT" and path.endswith("/private-vulnerability-reporting") and private:
                return 1, "", "HTTP 422"
            return 0, "", ""

        return fake

    def scenario(name, private, argv, fail_on, want_rc, want_writes, want_readback):
        global _run
        calls.clear()
        _run = make_fake(private, fail_on)
        try:
            import contextlib
            import io

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = apply(argv)
        finally:
            _run = real_run
        writes = [c for c in calls if c[0] in ("PATCH", "PUT")]
        readback = any(c[0] == "GET" and c[1].endswith("/branches/main/protection") for c in calls) or any(
            c[1].endswith("/vulnerability-alerts") for c in calls if c[0] == "GET"
        )
        ok = rc == want_rc and len(writes) == want_writes and readback == want_readback
        print(f"{'ok  ' if ok else 'FAIL'} {name}: exit {rc}, {len(writes)} write(s), read-back {readback}")
        return ok

    results = [
        scenario("private, no flag: nothing applied", True, [], None, 1, 0, False),
        scenario("private, --skip-public-only: all but PVR, read back", True, ["--skip-public-only"], None, 0, 4, True),
        scenario("public: all five, read back", False, [], None, 0, 5, True),
        scenario("public, branch protection fails: read-back still runs", False, [], ("PUT", "branches/main/protection"), 1, 4, True),
    ]
    if not all(results):
        sys.exit("self-test failed")
    print("self-test passed")


def main():
    if "--self-test" in sys.argv[1:]:
        self_test()
        return
    sys.exit(apply(sys.argv[1:]))


if __name__ == "__main__":
    main()

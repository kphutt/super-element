"""Compile the FORTRAN listing of Appendix D with a modern compiler, on the text of the master.

    python tools/compile_listing.py               compile it, and compare with the recorded result
    python tools/compile_listing.py --out DIR     the same, and keep the changed program in DIR
    python tools/compile_listing.py --self-test   the guards, with no compiler

The program is taken from the code blocks of thesis/12-appendix-d.md. Each printed line starts with
its card name and number, nine characters that are not part of the statement. Every routine is
compiled twice on its own: as printed, and with the changes listed here. There are two kinds:

- `split_chain`: the 1978 compiler took `A=B=1`, which no FORTRAN standard allows. Each becomes
  one assignment a line, the last one first.
- `FIXES`: a slip in the listing that stops a compiler, one entry a card, with its reason.

The result must equal tests/listing/compile.json: the cards the compiler refuses as printed, the
chained cards, no error left with the changes, and the routines the program calls but does not
hold. Nothing here changes the thesis file. docs/fortran-listing.md explains the result.
"""
import argparse
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "thesis" / "12-appendix-d.md"
RECORD = ROOT / "tests" / "listing" / "compile.json"
COMPILER = "gfortran-13"
FLAGS = ["-std=legacy", "-ffixed-form", "-c"]
CARD = 9  # the characters of the card name and number

# {card: (statement printed, statement compiled)}. The reasons are in docs/fortran-listing.md.
FIXES = {
    "PANE 71": ("      READ(5,1002) M,NNOD,(IF(I),I=1,NNOD),IGEN",
                "      READ(5,1002) M,NNOD,(IE(I),I=1,NNOD),IGEN"),
    "PANE 81": ("   31 IE1(I)=IF(I)", "   31 IE1(I)=IE(I)"),
    "PANE 317": (" 1012 FORMAT(// 14H STRESSPOINTS:,//,5H   NSP,",
                 " 1012 FORMAT(// 14H STRESSPOINTS:,//,6H   NSP,"),
    "PANE 324": ("     2        5H    M,6H  NNOD,24H   (IE(I),I=1,NNOD),IGEN,//",
                 "     2        5H    M,6H  NNOD,24H   (IE(I),I=1,NNOD),IGEN,//)"),
    "STEL 40": ("  952 FORMAT( 12H END STARTEL)",
                "  952 FORMAT( 12H END STARTEL)\n  900 FORMAT(12I5)"),
    "END4 14": ("   46 LM(ND2+I)=(2*M-NEL+1)*ND+I", "   48 LM(ND2+I)=(2*M-NEL+1)*ND+I"),
}


class Stop(Exception):
    """The listing or the compiler is not what this tool expects."""


def cards(text):
    """[(card, statement)] of every printed line of the listing, in order."""
    out = []
    for block in re.findall(r"^```fortran \d+[LR]\n(.*?)^```$", text, re.S | re.M):
        for line in block.split("\n"):
            if line.strip():
                m = re.fullmatch(r"([A-Z0-9]{4}) *(\d+)", line[:CARD].rstrip())
                if not m:
                    raise Stop(f"no card name and number: {line!r}")
                out.append((f"{m[1]} {m[2]}", line[CARD:]))
    if not out:
        raise Stop("the listing holds no card")
    return out


def routines(deck):
    """{name: [(card, statement)]}, each from its first card to its END."""
    out, unit = {}, []
    for card, line in deck:
        if line.split() and line.split()[0] == "OVERLAY":
            continue  # an instruction to the 1978 loader, not a statement
        unit.append((card, line))
        if line.strip() == "END":
            m = re.match(r" +(?:PROGRAM|SUBROUTINE) +(\w+)", unit[0][1])
            if not m or m[1] in out:
                raise Stop(f"{unit[0][0]} does not start a new routine")
            out[m[1]], unit = unit, []
    if unit:
        raise Stop(f"no END after {unit[0][0]}")
    return out


def split_chain(line):
    """`A=B=1` as [`B=1`, `A=B`], with the label and IF it had; None for any other line."""
    if line[:1] in "C*" or line[5:6].strip():
        return None
    label, body, depth, cuts = line[:6], line[6:], 0, []
    m = re.match(r" *IF\((?:[^()]|\([^()]*\))*\) *(?=\w+(?:\([^()]*\))?=)", body)
    start = m.end() if m else 0
    for i in range(start, len(body)):
        depth += {"(": 1, ")": -1}.get(body[i], 0)
        if body[i] == "=" and depth == 0:
            cuts.append(i)
    if len(cuts) < 2:
        return None
    parts = [p.strip() for p in re.split("=", body[start:], maxsplit=len(cuts))]
    lead = body[:start] if m else ""
    out = [f"{a}={b}" for a, b in zip(parts, parts[1:])][::-1]
    return [(label if i == 0 else " " * 6) + lead + s for i, s in enumerate(out)]


def change(unit):
    """(the routine with every change made, the chained cards it held)."""
    out, chained = [], []
    for card, line in unit:
        if card in FIXES:
            old, new = FIXES[card]
            if line.rstrip() != old:
                raise Stop(f"{card} prints {line!r}, not {old!r}")
            out += [(card, x) for x in new.split("\n")]
        elif (parts := split_chain(line)):
            chained.append(card)
            out += [(card, x) for x in parts]
        else:
            out.append((card, line))
    return out, chained


def errors(name, unit, stderr):
    """The cards the compiler's errors name, sorted as printed."""
    found = set()
    for m in re.finditer(rf"^{name}\.f:(\d+):\d+:\n(.*?)(?=^{name}\.f:|\Z)", stderr, re.S | re.M):
        if re.search(r"^(Fatal )?Error:", m[2], re.M):
            found.add(int(m[1]))
    return list(dict.fromkeys(unit[n - 1][0] for n in sorted(found)))


def compile_unit(compiler, folder, name, unit):
    """The cards refused in one routine; its object file is left in the folder."""
    (folder / f"{name}.f").write_text("".join(x + "\n" for _, x in unit), encoding="ascii")
    r = subprocess.run([compiler, *FLAGS, f"{name}.f"], cwd=folder, capture_output=True, text=True)
    found = errors(name, unit, r.stderr)
    if (r.returncode != 0) != bool(found):
        raise Stop(f"{name}: exit {r.returncode}, but {len(found)} cards with an error\n{r.stderr}")
    return found


def outside(symbols, held):
    """The routines called but not held, from the output of `nm -u`."""
    names = re.findall(r"^ +U ([a-z]\w*)_$", symbols, re.M)  # the compiler's own have no such name
    names = {n.upper() for n in names}
    return sorted(names - set(held))


def run(compiler, folder):
    deck = routines(cards(MASTER.read_text(encoding="utf-8")))
    got = {"routines": len(deck), "refused as printed": {}, "chained": [],
           "refused with the changes": {}, "called from outside": []}
    printed, changed = folder / "printed", folder / "changed"
    printed.mkdir(parents=True, exist_ok=True)
    changed.mkdir(exist_ok=True)
    for name, unit in deck.items():
        if (bad := compile_unit(compiler, printed, name, unit)):
            got["refused as printed"][name] = bad
        new, chained = change(unit)
        got["chained"] += chained
        if (bad := compile_unit(compiler, changed, name, new)):
            got["refused with the changes"][name] = bad
    objects = [f"{n}.o" for n in deck if n not in got["refused with the changes"]]
    nm = subprocess.run(["nm", "-u", *objects], cwd=changed, capture_output=True, text=True, check=True)
    got["called from outside"] = outside(nm.stdout, deck)
    return got


def compare(got, want):
    return [f"{k}: got {json.dumps(got.get(k))}, recorded {json.dumps(want.get(k))}"
            for k in sorted(got.keys() | want.keys()) if got.get(k) != want.get(k)]


def self_test():
    failed = []

    def check(name, got, want):
        if got != want:
            failed.append(f"{name}: got {got!r}, want {want!r}")

    def stops(name, call, words):
        try:
            call()
        except Stop as e:
            check(name, str(e), words)
        else:
            failed.append(f"{name}: did not stop")

    # Two half pages, with the card name and number in the first nine characters.
    text = ("prose A=B=1\n\n```fortran 1L\nOVL8   1        OVERLAY (SSAP,10,0)\n\n"
            "ABCD   1       SUBROUTINE ONE(A)\nABCD   2 C  A=B=1\n```\n\n"
            "```text 258\nnot a card\n```\n\n"
            "```fortran 1R\nABCD   3       END\nWXYZ   1       PROGRAM TWO\nWXYZ  12       END\n```\n")
    deck = cards(text)
    check("cards", deck, [("OVL8 1", "       OVERLAY (SSAP,10,0)"), ("ABCD 1", "      SUBROUTINE ONE(A)"),
                          ("ABCD 2", "C  A=B=1"), ("ABCD 3", "      END"),
                          ("WXYZ 1", "      PROGRAM TWO"), ("WXYZ 12", "      END")])
    units = routines(deck)
    check("routines", {n: [c for c, _ in u] for n, u in units.items()},
          {"ONE": ["ABCD 1", "ABCD 2", "ABCD 3"], "TWO": ["WXYZ 1", "WXYZ 12"]})
    stops("no card", lambda: cards("prose"), "the listing holds no card")
    stops("bad card", lambda: cards("```fortran 1L\nAB   1       END\n```\n"), "no card name and number: 'AB   1       END'")
    stops("no END", lambda: routines(deck[:-1]), "no END after WXYZ 1")
    stops("no END, two cards", lambda: routines(deck[:3]), "no END after ABCD 1")
    stops("no name", lambda: routines([("X 1", "      A=1"), ("X 2", "      END")]), "X 1 does not start a new routine")
    stops("twice", lambda: routines(deck + deck), "ABCD 1 does not start a new routine")

    for line, want in [
            ("      L1=L2=4", ["      L2=4", "      L1=L2"]),
            ("   10 A=B=C=0", ["   10 C=0", "      B=C", "      A=B"]),
            ("      IF(N.EQ.0) A=B=2*M", ["      IF(N.EQ.0) B=2*M", "      IF(N.EQ.0) A=B"]),
            ("      IF(I.GT.(M/2)) A(I)=B(I)=1", ["      IF(I.GT.(M/2)) B(I)=1", "      IF(I.GT.(M/2)) A(I)=B(I)"]),
            ("      LM1(I)=LM2(N-ND+I)=N2 +I", ["      LM2(N-ND+I)=N2 +I", "      LM1(I)=LM2(N-ND+I)"]),
            ("      A=B", None), ("C     A=B=1", None), ("*     A=B=1", None), ("     1A=B=1", None),
            ("      DO 10 I=1,N", None), ("      IF(I)=J", None),
            ("      WRITE(6,1) (A(I),I=1,2),(B(J),J=1,2)", None),
            ("  900 FORMAT(5H A=B=)", None)]:
        check(f"split_chain {line!r}", split_chain(line), want)

    printed = [("PANE 80", "      A=B=1"), ("PANE 81", FIXES["PANE 81"][0] + "  "),
               ("STEL 40", FIXES["STEL 40"][0]), ("PANE 82", "      GO TO 70")]
    check("change", change(printed),
          ([("PANE 80", "      B=1"), ("PANE 80", "      A=B"), ("PANE 81", "   31 IE1(I)=IE(I)"),
            ("STEL 40", "  952 FORMAT( 12H END STARTEL)"), ("STEL 40", "  900 FORMAT(12I5)"),
            ("PANE 82", "      GO TO 70")], ["PANE 80"]))
    stops("a changed card", lambda: change([("PANE 81", "   31 IE1(I)=IE(I)")]),
          "PANE 81 prints '   31 IE1(I)=IE(I)', not '   31 IE1(I)=IF(I)'")
    # A label or blanks, then the statement, within the 72 columns of a card.
    bad = [c for c, (_, new) in FIXES.items() for x in new.split("\n")
           if not re.fullmatch(r"[ \d]{5}[ \d](?! {0,3}XX).{1,66}(?<!XX)", x)]
    check("the shape of FIXES", bad, [])

    # What the compiler prints, shortened: a warning, two errors on one line, one on another.
    unit = [("A 1", ""), ("A 2", ""), ("A 3", ""), ("A 3", ""), ("A 4", "")]
    said = ("ONE.f:5:9:\n\n    5 |  X\n      |  1\nError: P descriptor\n"
            "ONE.f:1:7:\n\n    1 |  X\n      |  1\nWarning: not an Error: only a warning\n"
            "ONE.f:3:7:\n\n    3 |  X\n      |  1\nError: Unclassifiable\n"
            "ONE.f:4:9:\n\n    4 |  X\n      |  1\nFatal Error: stop\n")
    check("errors", errors("ONE", unit, said), ["A 3", "A 4"])
    check("no errors", errors("ONE", unit, ""), [])

    check("outside", outside("\nONE.o:\n                 U _gfortran_st_write\n                 U sqrtf\n"
                             "                 U two_\n                 U overlay_\n\nTWO.o:\n"
                             "                 U overlay_\n                 U abs_\n", ["ONE", "TWO"]),
          ["ABS", "OVERLAY"])
    check("compare, equal", compare({"a": 1}, {"a": 1}), [])
    check("compare", compare({"a": [1], "b": 2}, {"a": [], "b": 2, "c": 3}),
          ["a: got [1], recorded []", "c: got null, recorded 3"])

    # A stand-in for the compiler and nm, so the whole run is tested with neither installed.
    asked = []

    def fake(refused, say=True):
        def call(command, cwd=None, **options):
            asked.append((command, cwd and Path(cwd).name, options))
            if command[0] == "nm":
                return subprocess.CompletedProcess(command, 0, "                 U overlay_\n", "")
            if command[1:] == ["--version"]:
                return subprocess.CompletedProcess(command, 0, "GNU Fortran 13\nCopyright\n", "")
            name = command[-1]
            bad = (Path(cwd).name, name) in refused
            words = f"{name}:2:1:\n\nError: no\n" if bad and say else ""
            return subprocess.CompletedProcess(command, int(bad), "", words)
        return call

    def shell(*args):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            code = main(list(args))
        return code, said.getvalue().split("\n")

    keep = subprocess.run, MASTER, RECORD
    try:
        with tempfile.TemporaryDirectory() as tmp:
            globals().update(MASTER=Path(tmp) / "listing.md", RECORD=Path(tmp) / "record.json")
            MASTER.write_text(text.replace("ABCD   2 C  A=B=1", "ABCD   2       A=B=1"), encoding="utf-8")
            want = {"routines": 2, "refused as printed": {"ONE": ["ABCD 2"]}, "chained": ["ABCD 2"],
                    "refused with the changes": {}, "called from outside": ["OVERLAY"]}
            quiet = {"capture_output": True, "text": True}
            flags = ["-std=legacy", "-ffixed-form", "-c"]
            subprocess.run = fake({("printed", "ONE.f")})
            out = Path(tmp) / "new" / "out"
            check("run", run("f", out), want)
            check("the commands", asked,
                  [(["f", *flags, f"{n}.f"], d, quiet) for n in ("ONE", "TWO") for d in ("printed", "changed")]
                  + [(["nm", "-u", "ONE.o", "TWO.o"], "changed", {**quiet, "check": True})])
            check("the file compiled", (out / "changed" / "ONE.f").read_text(encoding="ascii"),
                  "      SUBROUTINE ONE(A)\n      B=1\n      A=B\n      END\n")

            asked.clear()
            RECORD.write_text(json.dumps(want), encoding="utf-8")
            code, said = shell()
            check("main, as recorded", (code, said[0], said[-2]),
                  (0, "GNU Fortran 13", "the result is the recorded one"))
            check("main prints the result", json.loads("\n".join(said[1:-2])), want)
            check("main asks the version", asked[0], (["gfortran-13", "--version"], None, {**quiet, "check": True}))
            check("main uses the compiler", asked[1][0][0], "gfortran-13")
            RECORD.write_text(json.dumps({**want, "routines": 3, "chained": []}), encoding="utf-8")
            code, said = shell("--compiler", "f", "--out", str(Path(tmp) / "kept"))
            check("main, not as recorded", (code, said[-3:]),
                  (1, ['chained: got ["ABCD 2"], recorded []', "routines: got 2, recorded 3", ""]))
            check("main keeps the program", (Path(tmp) / "kept" / "changed" / "TWO.f").exists(), True)
            check("main uses another compiler", asked[-2][0][0], "f")

            subprocess.run = fake({("printed", "ONE.f"), ("changed", "TWO.f")})
            check("still refused", run("f", out)["refused with the changes"], {"TWO": ["WXYZ 12"]})
            check("no object file for it", asked[-1][0], ["nm", "-u", "ONE.o"])
            subprocess.run = fake({("printed", "ONE.f")}, say=False)
            check("a failure with no card named", shell(),
                  (1, ["GNU Fortran 13", "FAIL ONE: exit 1, but 0 cards with an error", "", ""]))
    finally:
        subprocess.run = keep[0]
        globals().update(MASTER=keep[1], RECORD=keep[2])

    # The changes still fit the master, and the record is the one a clean compile gives.
    chained, fixed = [], []
    for unit in routines(cards(MASTER.read_text(encoding="utf-8"))).values():
        chained += change(unit)[1]
        fixed += [c for c, _ in unit if c in FIXES]
    record = json.loads(RECORD.read_text(encoding="utf-8"))
    check("chained cards of the master", chained, record["chained"])
    check("cards of FIXES in the master", sorted(fixed), sorted(FIXES))
    check("record", record["refused with the changes"], {})

    print("\n".join(failed) if failed else "self-test: clean")
    return 1 if failed else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--out", type=Path)
    p.add_argument("--compiler", default=COMPILER)
    a = p.parse_args(argv)
    if a.self_test:
        return self_test()
    version = subprocess.run([a.compiler, "--version"], capture_output=True, text=True, check=True)
    print(version.stdout.split("\n")[0])
    try:
        with tempfile.TemporaryDirectory() as tmp:
            got = run(a.compiler, a.out or Path(tmp))
    except Stop as e:
        print(f"FAIL {e}")
        return 1
    print(json.dumps(got, indent=1))
    bad = compare(got, json.loads(RECORD.read_text(encoding="utf-8")))
    print("\n".join(bad) if bad else "the result is the recorded one")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

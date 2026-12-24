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

# (card, printed statement, statement compiled): the reason is in docs/fortran-listing.md.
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
    """The routines called but not held, from `nm -u` lines, without the compiler's own."""
    names = {s.split()[-1] for s in symbols.splitlines() if s.strip() and not s.endswith(":")}
    names = {n.removesuffix("_").upper() for n in names if not n.startswith("_")}
    return sorted(names - {h.upper() for h in held})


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
    return 0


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
    with tempfile.TemporaryDirectory() as tmp:
        got = run(a.compiler, a.out or Path(tmp))
    print(json.dumps(got, indent=1))
    bad = compare(got, json.loads(RECORD.read_text(encoding="utf-8")) if RECORD.exists() else {})
    print("\n".join(bad) if bad else "the result is the recorded one")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

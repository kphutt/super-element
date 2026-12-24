"""Run the FORTRAN listing of Appendix D on input example 1, the cantilever plate of TABLE 4.1.

    python tools/run_listing.py               run it, and compare with the recorded result
    python tools/run_listing.py --out DIR     the same, and keep the programs and printouts in DIR
    python tools/run_listing.py --self-test   the guards, with no compiler

The plan and its pass marks are in docs/design/run-the-listing/plan.md. The listing comes from
tools/compile_listing.py, with its changes and the three in `FIXES` here. tools/run_listing.f holds
the parts that are ours. First our element matrices are tested alone, against reference [6]. Then
the program runs three times:

- `as printed`: the run the pass marks are for;
- `without the skip`: STAR 17 no longer skips a row whose stiffness term is exactly zero;
- `other memory`: as printed, but local memory starts filled with junk instead of zeros.

The result must equal tests/listing/run.json. docs/fortran-listing.md explains it.
"""
import argparse
import contextlib
import io
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import compile_listing as listing

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "thesis" / "11-appendix-c.md"
OURS = ROOT / "tools" / "run_listing.f"
RECORD = ROOT / "tests" / "listing" / "run.json"
# Every number takes one 64-bit word, whole or not, as the program's overlaid arrays expect, and
# local memory keeps its value between calls and starts at zero.
FLAGS = ["-std=legacy", "-w", "-ffixed-line-length-none", "-fdefault-real-8", "-fdefault-integer-8",
         "-fno-automatic"]
JUNK = ["-finit-integer=-7777", "-finit-real=nan"]
PRINTED = [838, 3614, 5350, 11930]  # TABLE 4.1, consistent mass, cps
WITHIN = 0.001

# {card: (statement printed, statement run)}, beside those in compile_listing.py.
FIXES = {
    "LVL3 69": ("      IC=0", "      IQ=0"),
    "PANE 243": ("      CALL STORE12(NTAP,N,200,LM,A(LN))",
                 "      LV=200\n      CALL STORE12(NTAP,N,LV,LM,A(LN))"),
    "PANE 249": ("      CALL STORE12(NTAP,N,200,LM,A(KN))",
                 "      LV=200\n      CALL STORE12(NTAP,N,LV,LM,A(KN))"),
}
NO_SKIP = {"STAR 17": ("      IF(S(LOA).EQ.0.0) GO TO 20", "      CONTINUE")}
STUBS = ["ESTIF", "ELMA"]             # ours take their place
UNUSED = ["ELT9", "ELMT9"]            # the parts that talk to SAP4


class Stop(Exception):
    """The listing, the cards or the run is not what this tool expects."""


def example(text):
    """The cards of input example 1. The printout starts each with one blank that is not on the card."""
    m = re.search(r"^```text 258\n +INPUT EXAMPLE 1 .*\n((?:.*\n)+?) +INPUT EXAMPLE 2 ", text, re.M)
    if not m:
        raise Stop("no input example 1 on page 258")
    lines = m[1].splitlines()
    if any(not x.startswith(" ") for x in lines):
        raise Stop("a card of example 1 does not start with a blank")
    return [x[1:] for x in lines]


def deck(cards):
    """The cards PANEL and our main program read, with the consistent mass (IMAS 1) asked for."""
    if cards[5].split() != ["9", "1", "1", "2", "3"]:
        raise Stop(f"not the element control card: {cards[5]!r}")
    return "\n".join([cards[5][:15] + "    1" + cards[5][20:], *cards[6:12]]) + "\n"


def held(cards):
    """The numbers of the held freedoms, three a node, from the node cards of example 1."""
    fixed, last = {}, None
    for card in cards[1:5]:
        node, codes, step = int(card[:5]), [int(x) for x in card.split()[1:7]], int(card[65:70] or 0)
        first = node if not step else last + step
        for n in range(first, node + 1, step or 1):
            fixed[n] = codes[2:5]  # the deflection and the two slopes
        last = node
    return [3 * (n - 1) + i for n in sorted(fixed) for i in range(3) if fixed[n][i]]


def watch(card, line):
    """The line, with a call before a DO that reports a loop with nothing to do."""
    m = re.match(r"([ \d]{5} ) *DO *\d+ *\w+ *=(.*)$", line)
    if not m:
        return [line]
    parts, depth = [""], 0
    for ch in m[2]:
        depth += {"(": 1, ")": -1}.get(ch, 0)
        if ch == "," and depth == 0:
            parts.append("")
        else:
            parts[-1] += ch
    return [f"{m[1]}CALL TRIPS('{card}',{parts[0].strip()},{parts[1].strip()})", " " * 6 + line[6:]]


def program(units, fixes):
    """The text of the 1978 routines to run, every change made."""
    out, left = [], set(fixes)
    for name, unit in units.items():
        if name in STUBS + UNUSED:
            continue
        for card, line in listing.change(unit)[0]:
            if card in fixes:
                old, new = fixes[card]
                if line.rstrip() != old:
                    raise Stop(f"{card} prints {line!r}, not {old!r}")
                left.discard(card)
                out += new.split("\n")
            else:
                out += watch(card, line.rstrip())
    if left:
        raise Stop(f"no card {', '.join(sorted(left))}")
    return "".join(x + "\n" for x in out)


def symmetric(upper, n):
    """A full matrix from its upper triangle, given by rows."""
    if len(upper) != n * (n + 1) // 2:
        raise Stop(f"{len(upper)} numbers, not the upper triangle of {n} by {n}")
    it = iter(upper)
    a = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i, n):
            a[i][j] = a[j][i] = next(it)
    return a


def matrices(folder, n):
    """(stiffness, mass) as our main program wrote them."""
    x = [float(v) for v in (folder / "matrices.txt").read_text(encoding="ascii").split()]
    return symmetric(x[:len(x) // 2], n), symmetric(x[len(x) // 2:], n)


def reference(a, b, t, e, p, ro):
    """(stiffness, mass) of one element from the coefficients printed in reference [6]: Table 5.1
    and Eq. (11.72). Written out for the lower left node; the other three are its mirror images.
    Our copy shows Tables 5.2 and 5.3 only in part. What they add was worked out from the same
    deflection function, (5.263), and agrees with the parts that can be read."""
    u, v = (b / a) ** 2, (a / b) ** 2
    c, f, g = (14 - 4 * p) / 5, (1 + 4 * p) / 5, (1 - p) / 5
    # The rows of W, DW/DY and -DW/DX at that node, against the node itself, the one across the
    # width, the one diagonally opposite and the one across the height.
    k = [[[4 * (u + v) + c, (2 * v + f) * b, -(2 * u + f) * a],
          [(2 * v + f) * b, (4 * v + 4 * g) / 3 * b * b, -p * a * b],
          [-(2 * u + f) * a, -p * a * b, (4 * u + 4 * g) / 3 * a * a]],
         [[2 * (v - 2 * u) - c, (v - f) * b, -(2 * u + g) * a],
          [(v - f) * b, (2 * v - 4 * g) / 3 * b * b, 0],
          [(2 * u + g) * a, 0, (2 * u - g) / 3 * a * a]],
         [[-2 * (u + v) + c, (v - g) * b, -(u - g) * a],
          [-(v - g) * b, (v + g) / 3 * b * b, 0],
          [(u - g) * a, 0, (u + g) / 3 * a * a]],
         [[2 * (u - 2 * v) - c, (2 * v + g) * b, -(u - f) * a],
          [-(2 * v + g) * b, (2 * v - g) / 3 * b * b, 0],
          [-(u - f) * a, 0, (2 * u - 4 * g) / 3 * a * a]]]
    m = [[[24178, 3227 * b, -3227 * a], [3227 * b, 560 * b * b, -441 * a * b],
          [-3227 * a, -441 * a * b, 560 * a * a]],
         [[8582, 1393 * b, 1918 * a], [1393 * b, 280 * b * b, 294 * a * b],
          [-1918 * a, -294 * a * b, -420 * a * a]],
         [[2758, -812 * b, 812 * a], [812 * b, -210 * b * b, 196 * a * b],
          [-812 * a, 196 * a * b, -210 * a * a]],
         [[8582, -1918 * b, -1393 * a], [1918 * b, -420 * b * b, -294 * a * b],
          [-1393 * a, 294 * a * b, 280 * a * a]]]
    corner = [(1, 1), (-1, 1), (-1, -1), (1, -1)]  # which way each node's width and height run
    out = []
    for block, scale in ((k, e * t ** 3 / 12 / (1 - p * p) / (a * b)), (m, ro * t * a * b / 176400)):
        full = [[0.0] * 12 for _ in range(12)]
        for i, (x, y) in enumerate(corner):
            for j, (x2, y2) in enumerate(corner):
                kind = {(1, 1): 0, (-1, 1): 1, (-1, -1): 2, (1, -1): 3}[x * x2, y * y2]
                for r in range(3):
                    for s in range(3):
                        full[3 * i + r][3 * j + s] = scale * block[kind][r][s] * (1, y, x)[r] * (1, y, x)[s]
        out.append(full)
    return out


def element_faults(k, m, a, b, t, e, p, ro):
    """What is wrong with one element's two matrices; empty when nothing is."""
    bad = []
    for name, got, want in zip(("stiffness", "mass"), (k, m), reference(a, b, t, e, p, ro)):
        for i in range(12):
            for j in range(12):
                size = math.sqrt(want[i][i] * want[j][j])
                if not abs(got[i][j] - want[i][j]) <= 1e-12 * size:
                    bad.append(f"{name} ({i + 1},{j + 1}) is {got[i][j]:.10g}, reference [6] has {want[i][j]:.10g}")
    # The plate lifted, tilted along its height, tilted along its width.
    xy = [(0, 0), (a, 0), (a, b), (0, b)]
    moves = {"lifted": [v for _ in xy for v in (1, 0, 0)], "tilted in y": [v for _, y in xy for v in (y, 1, 0)],
             "tilted in x": [v for x, _ in xy for v in (x, 0, -1)]}
    for name, d in moves.items():
        for i in range(12):
            size = sum(abs(k[i][j] * d[j]) for j in range(12))
            if not abs(sum(k[i][j] * d[j] for j in range(12))) <= 1e-12 * size:
                bad.append(f"force {i + 1} when {name}")
    d = moves["lifted"]
    total = sum(d[i] * m[i][j] * d[j] for i in range(12) for j in range(12))
    if not math.isclose(total, ro * t * a * b, rel_tol=1e-12):
        bad.append(f"mass {total:.10g}, not {ro * t * a * b:.10g}")
    return bad


def frequencies(k, m, fixed):
    """Every frequency in cps, lowest first, with the listed freedoms held."""
    free = [i for i in range(len(k)) if i not in fixed]
    n = len(free)
    # Cholesky: k = L L', then c = inv(L) m inv(L'), whose eigenvalues are 1 / (2 pi f)^2.
    low = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            x = k[free[i]][free[j]] - sum(low[i][q] * low[j][q] for q in range(j))
            if i == j and not x > 0:
                raise Stop("the stiffness matrix is not positive")
            low[i][j] = math.sqrt(x) if i == j else x / low[j][j]

    def solve(columns):
        out = []
        for col in columns:
            y = []
            for i in range(n):
                y.append((col[i] - sum(low[i][q] * y[q] for q in range(i))) / low[i][i])
            out.append(y)
        return out
    half = solve([[m[r][c] for r in free] for c in free])
    c = solve([list(row) for row in zip(*half)])
    # Jacobi: turn pairs of rows until nothing is left off the diagonal.
    for _ in range(100):
        off = sum(c[i][j] ** 2 for i in range(n) for j in range(i))
        if off <= 1e-30 * sum(c[i][i] ** 2 for i in range(n)):
            break
        for p in range(n):
            for q in range(p + 1, n):
                if c[p][q] == 0:
                    continue
                th = (c[q][q] - c[p][p]) / (2 * c[p][q])
                tan = math.copysign(1, th) / (abs(th) + math.hypot(th, 1))
                cos = 1 / math.hypot(tan, 1)
                sin = tan * cos
                for r in range(n):
                    c[r][p], c[r][q] = cos * c[r][p] - sin * c[r][q], sin * c[r][p] + cos * c[r][q]
                for r in range(n):
                    c[p][r], c[q][r] = cos * c[p][r] - sin * c[q][r], sin * c[p][r] + cos * c[q][r]
    else:
        raise Stop("the eigenvalues did not settle")
    return sorted(1 / (2 * math.pi * math.sqrt(c[i][i])) for i in range(n) if c[i][i] > 0)


def judge(found):
    """The first four frequencies, and whether each is within the pass mark of TABLE 4.1."""
    four = found[:4]
    return {"cps": [round(f, 2) for f in four],
            "within 0.1%": [abs(f - w) <= WITHIN * w for f, w in zip(four, PRINTED)]}


def build(compiler, folder, text, flags=()):
    """Compile the 1978 routines with ours; the program is left in the folder."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "listing.f").write_text(text, encoding="ascii")
    r = subprocess.run([compiler, *FLAGS, *flags, "-o", "panel", "listing.f", str(OURS)],
                       cwd=folder, capture_output=True, text=True)
    if r.returncode:
        raise Stop(f"{folder.name}: the compiler stopped\n{r.stderr}")


def execute(folder, cards):
    """(the loops with nothing to do) of one run of the program in the folder."""
    r = subprocess.run([str(folder / "panel")], cwd=folder, input=cards, capture_output=True, text=True)
    (folder / "printout.txt").write_text(r.stdout, encoding="utf-8")
    if r.returncode:
        raise Stop(f"{folder.name}: the program stopped with {r.returncode}\n{r.stdout[-2000:]}\n{r.stderr}")
    return sorted(set(re.findall(r"EMPTY LOOP (\w{4} \d+)", r.stderr)))


# Width, height, thickness, E, Poisson's ratio, density: the example's element, and one that is not
# square and shares no number with it.
ELEMENTS = [(0.25, 0.25, 0.1, 30000.0, 0.3, 7.33028e-7), (0.7, 1.9, 0.2, 5.0, 0.17, 3.0)]


def run(compiler, folder):
    units = listing.routines(listing.cards(listing.MASTER.read_text(encoding="utf-8")))
    cards = example(CARDS.read_text(encoding="utf-8"))
    runs = {"as printed": (FIXES, []), "without the skip": ({**FIXES, **NO_SKIP}, []),
            "other memory": (FIXES, JUNK)}
    got = {}
    for name, (fixes, flags) in runs.items():
        here = folder / name.replace(" ", "-")
        build(compiler, here, program(units, fixes), flags)
        if not got:
            for size in ELEMENTS:
                execute(here, "    0\n" + " ".join(map(repr, size)) + "\n")
                if (bad := element_faults(*matrices(here, 12), *size)):
                    raise Stop("our element matrices are wrong:\n" + "\n".join(bad))
        empty = execute(here, deck(cards))
        k, m = matrices(here, 48)
        got[name] = {**judge(frequencies(k, m, held(cards))), "loops with nothing to do": empty}
    return got


def self_test():
    failed = []

    def check(name, got, want):
        if got != want:
            failed.append(f"{name}: got {got!r}, want {want!r}")

    def stops(name, call, words):
        try:
            call()
        except (Stop, listing.Stop) as e:
            check(name, str(e).split("\n")[0], words)
        else:
            failed.append(f"{name}: did not stop")

    def close(name, got, want, off=1e-9):
        if len(got) != len(want) or any(not math.isclose(g, w, rel_tol=off) for g, w in zip(got, want)):
            failed.append(f"{name}: got {got!r}, want {want!r}")

    # The real cards of example 1.
    page = CARDS.read_text(encoding="utf-8")
    cards = example(page)
    check("the deck", deck(cards).split("\n"),
          ["    9    1    1    1    3", "    1  30000.00       .30       .10 .000000733028",
           "    1   16" + "".join(f"{i:5}" for i in range(1, 17)),
           "    1    5    2    2    1.0000    2.0000     .2500", "  110  110", "    2", "    1    0    1", ""])
    check("held", held(cards), list(range(15)))
    stops("no example", lambda: example(page.replace("EXAMPLE 1", "EXAMPLE 9")), "no input example 1 on page 258")
    stops("another control card", lambda: deck(cards[1:]), f"not the element control card: {cards[6]!r}")

    for line, want in [
            ("      DO 10 I=1,N", ["      CALL TRIPS('X 1',1,N)", "      DO 10 I=1,N"]),
            ("   20 DO 5 J=I,LM(1,2),2", ["   20 CALL TRIPS('X 1',I,LM(1,2))", "      DO 5 J=I,LM(1,2),2"]),
            ("      DO20 I=(A(1,2)),M-1", ["      CALL TRIPS('X 1',(A(1,2)),M-1)", "      DO20 I=(A(1,2)),M-1"]),
            ("      DOT=1", ["      DOT=1"]), ("C     DO 10 I=1,N", ["C     DO 10 I=1,N"])]:
        check(f"watch {line!r}", watch("X 1", line), want)

    units = {"ESTIF": [("A 1", "x")], "ELMA": [("A 1", "x")], "ELT9": [("A 1", "x")], "ELMT9": [("A 1", "x")],
             "LVL3": [("LVL3 69", "      IC=0 "), ("LVL3 70", "      DO 15 I=1,N")]}
    one = {"LVL3 69": FIXES["LVL3 69"]}
    check("program", program(units, one),
          "      IQ=0\n      CALL TRIPS('LVL3 70',1,N)\n      DO 15 I=1,N\n")
    stops("a changed card", lambda: program({"LVL3": [("LVL3 69", "      IQ=0")]}, one),
          "LVL3 69 prints '      IQ=0', not '      IC=0'")
    stops("a missing card", lambda: program(units, {**one, **NO_SKIP}), "no card STAR 17")
    real = listing.routines(listing.cards(listing.MASTER.read_text(encoding="utf-8")))
    text = program(real, {**FIXES, **NO_SKIP})
    check("the listing's DO cards", text.count("CALL TRIPS("), len(re.findall(r"^[ \d]{5} +DO *\d", text, re.M)))
    check("LV is free in PANEL", [c for c, x in real["PANEL"] if re.search(r"\bLV\b", x)], [])

    check("symmetric", symmetric([1, 2, 3, 4, 5, 6], 3), [[1, 2, 3], [2, 4, 5], [3, 5, 6]])
    stops("too few numbers", lambda: symmetric([1, 2], 2), "2 numbers, not the upper triangle of 2 by 2")

    # The coefficients of reference [6] obey the other two tests, and each fault is seen.
    for size in ELEMENTS:
        k, m = reference(*size)
        check(f"reference {size}", element_faults(k, m, *size), [])
        check(f"reference {size}, symmetric", [1 for x in (k, m) for i in range(12) for j in range(12)
              if abs(x[i][j] - x[j][i]) > 1e-14 * math.sqrt(x[i][i] * x[j][j])], [])
    size = ELEMENTS[1]
    k, m = reference(*size)
    k[4][4] *= 1 + 1e-9
    check("a wrong stiffness", [x.split(" is ")[0] for x in element_faults(k, m, *size)],
          ["stiffness (5,5)", "force 5 when tilted in y"])
    k, m = reference(*size)
    m[0][3] *= 1 + 1e-6
    check("a wrong mass", [x.split(" ")[:2] for x in element_faults(k, m, *size)],
          [["mass", "(1,4)"], ["mass", "0.7980000388,"]])
    check("not a number", len(element_faults([[math.nan] * 12] * 12, m, *size)) > 144, True)

    # Two springs in a row, by hand: k = [[2,-1],[-1,1]], unit masses; a third freedom is held.
    k = [[2, 9, -1], [9, 9, 9], [-1, 9, 1]]
    m = [[1, 9, 0], [9, 9, 9], [0, 9, 1]]
    want = [math.sqrt((3 - math.sqrt(5)) / 2) / (2 * math.pi), math.sqrt((3 + math.sqrt(5)) / 2) / (2 * math.pi)]
    close("frequencies", frequencies(k, m, [1]), want)
    # Masses that are joined: k = 1, m = [[2,1],[1,2]] gives 1/3 and 1.
    close("a full mass", frequencies([[1, 0], [0, 1]], [[2, 1], [1, 2]], []),
          [math.sqrt(1 / 3) / (2 * math.pi), 1 / (2 * math.pi)])
    close("a freedom with no mass", frequencies([[1, 0], [0, 4]], [[0, 0], [0, 1]], []), [1 / math.pi])
    stops("a loose plate", lambda: frequencies([[1, -1], [-1, 1]], [[1, 0], [0, 1]], []),
          "the stiffness matrix is not positive")
    check("judge", judge([837.2, 3617.7, 5350.004, 11918.0, 1.0]),
          {"cps": [837.2, 3617.7, 5350.0, 11918.0], "within 0.1%": [True, False, True, False]})

    # A stand-in for the compiler and the program: springs whose frequencies are TABLE 4.1's.
    asked = []

    def upper(a):
        return "".join(f"{a[i][j]!r}\n" for i in range(len(a)) for j in range(i, len(a)))

    def fake(broken=None):
        def call(command, cwd=None, **options):
            asked.append((command, Path(cwd).name if cwd else None, options))
            if command[1:] == ["--version"]:
                return subprocess.CompletedProcess(command, 0, "GNU Fortran 13\nCopyright\n", "")
            if command[0] == "f":
                return subprocess.CompletedProcess(command, int(broken == "build"), "", "Error: no\n")
            if options["input"].startswith("    0\n"):
                k, m = reference(*map(float, options["input"].split()[1:]))
                if broken == "element":
                    m = k
            else:
                f = [1.0] * 15 + PRINTED + [2e4] * 29
                k = [[(2 * math.pi * f[i]) ** 2 * (i == j) for j in range(48)] for i in range(48)]
                m = [[float(i == j) for j in range(48)] for i in range(48)]
            (Path(cwd) / "matrices.txt").write_text(upper(k) + upper(m), encoding="ascii")
            return subprocess.CompletedProcess(command, 3 * (broken == "run"), "PRINTOUT",
                                               " EMPTY LOOP STAR 32\n EMPTY LOOP LVL3 9\n EMPTY LOOP STAR 32\n")
        return call

    def shell(*args):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            code = main(list(args))
        return code, said.getvalue().split("\n")

    keep = subprocess.run, RECORD
    folders = ["as-printed", "without-the-skip", "other-memory"]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new" / "out"
            globals().update(RECORD=Path(tmp) / "run.json")
            each = {"cps": [float(x) for x in PRINTED], "within 0.1%": [True] * 4,
                    "loops with nothing to do": ["LVL3 9", "STAR 32"]}
            want = {"as printed": each, "without the skip": each, "other memory": each}
            subprocess.run = fake()
            check("run", run("f", out), want)
            quiet = {"capture_output": True, "text": True}
            check("the builds", [c for c in asked if c[0][0] == "f"],
                  [(["f", *FLAGS, *extra, "-o", "panel", "listing.f", str(OURS)], name, quiet)
                   for name, extra in zip(folders, ([], [], JUNK))])
            check("the runs", [(c[1], c[2]["input"].split()[:4]) for c in asked if c[0][0] != "f"],
                  [("as-printed", ["0", "0.25", "0.25", "0.1"]), ("as-printed", ["0", "0.7", "1.9", "0.2"])]
                  + [(n, ["9", "1", "1", "1"]) for n in folders])
            check("the skip", [NO_SKIP["STAR 17"][0] in (out / n / "listing.f").read_text(encoding="ascii")
                               for n in folders], [True, False, True])
            check("the printout", (out / "as-printed" / "printout.txt").read_text(encoding="utf-8"), "PRINTOUT")

            RECORD.write_text(json.dumps(want), encoding="utf-8")
            code, said = shell("--compiler", "f")
            check("main, as recorded", (code, said[0], said[-2]), (0, "GNU Fortran 13", "the result is the recorded one"))
            check("main prints the result", json.loads("\n".join(said[1:-2])), want)
            RECORD.write_text("{}", encoding="utf-8")
            code, said = shell("--compiler", "f", "--out", str(Path(tmp) / "kept"))
            check("main, not as recorded", (code, said[-2] != "the result is the recorded one"), (1, True))
            check("main keeps the program", (Path(tmp) / "kept" / "other-memory" / "listing.f").exists(), True)
            for broken, words in (("build", "FAIL as-printed: the compiler stopped"),
                                  ("run", "FAIL as-printed: the program stopped with 3"),
                                  ("element", "FAIL our element matrices are wrong:")):
                subprocess.run = fake(broken)
                code, said = shell("--compiler", "f")
                check(f"main, {broken}", (code, said[1]), (1, words))
    finally:
        subprocess.run = keep[0]
        globals().update(RECORD=keep[1])

    print("\n".join(failed) if failed else "self-test: clean")
    return 1 if failed else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--out", type=Path)
    p.add_argument("--compiler", default=listing.COMPILER)
    a = p.parse_args(argv)
    if a.self_test:
        return self_test()
    version = subprocess.run([a.compiler, "--version"], capture_output=True, text=True, check=True)
    print(version.stdout.split("\n")[0])
    try:
        with tempfile.TemporaryDirectory() as tmp:
            got = run(a.compiler, (a.out or Path(tmp)).resolve())
    except (Stop, listing.Stop) as e:
        print(f"FAIL {e}")
        return 1
    print(json.dumps(got, indent=1))
    if got != json.loads(RECORD.read_text(encoding="utf-8")):
        print(f"FAIL the result is not the one in {RECORD.name}")
        return 1
    print("the result is the recorded one")
    return 0


if __name__ == "__main__":
    sys.exit(main())

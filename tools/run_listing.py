"""Run the FORTRAN listing of Appendix D on two plates, those of TABLE 4.1 and TABLE 4.5.

    python tools/run_listing.py               run it, and compare with the recorded result
    python tools/run_listing.py --out DIR     the same, and keep the programs and printouts in DIR
    python tools/run_listing.py --self-test   the guards, with no compiler

The plate of TABLE 4.1 is input example 1, held along one edge. The one of TABLE 4.5 is square and
free, and its cards are ours. The plans and their pass marks are plan.md and plan-free-plate.md in
docs/design/run-the-listing/. The listing comes from
tools/compile_listing.py, with its changes and the three in `FIXES` here. tools/run_listing.f holds
the parts that are ours. First our element matrices are tested alone, against reference [6]. Then
the program runs both plates three times:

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

import numpy as np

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
# The consistent mass column of each table, cps.
PRINTED = {"TABLE 4.1": [838, 3614, 5350, 11930], "TABLE 4.5": [3302, 4807, 6642, 8585]}
WITHIN = 0.001
CLOSE = 1e-12  # how near our element matrices must be to reference [6]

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


# The cards of the free plate after the first three, by the instructions on pp. 253 and 254: Card 1
# (material 1, 5 nodes across, 1 element, no level four, 2 in. by 2 in., first width .5), Card 2
# (type 102 of Fig. 4.1(b)) and the printing card of example 1. One element needs no Card 3.
FREE = ["    1    5    1    0    2.0000    2.0000     .5000", "  102", "    1    0    1"]


def decks(cards):
    """{table: the cards PANEL and our main program read}, with the consistent mass (IMAS 1) asked for."""
    if cards[5].split() != ["9", "1", "1", "2", "3"]:
        raise Stop(f"not the element control card: {cards[5]!r}")
    both = [cards[5][:15] + "    1" + cards[5][20:], *cards[6:8]]  # control, material and nodes
    # The last card is for our main program: columns 6 to 20 of Card 1.
    return {table: "\n".join([*both, *own, own[0][5:20]]) + "\n"
            for table, own in (("TABLE 4.1", cards[8:12]), ("TABLE 4.5", FREE))}


def held(cards):
    """The numbers of the held freedoms, three a node, from the node cards of example 1."""
    fixed = {}
    for card in cards[1:5]:
        node, *codes = map(int, card.split())
        step = sum(codes[12:])  # the last number, when there is one: fill in the nodes since the last card
        for n in range(max(fixed) + step, node + 1, step) if step else [node]:
            fixed[n] = codes
    # Of a node's six codes, the third to the fifth are for the deflection and the two slopes.
    return [3 * (n - 1) + i for n in sorted(fixed) for i in range(3) if fixed[n][2 + i]]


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
    if 2 * len(upper) != n * (n + 1):
        raise Stop(f"{len(upper)} numbers, not the upper triangle of {n} by {n}")
    a = np.empty((n, n))
    a[np.triu_indices(n)] = upper
    a.T[np.triu_indices(n)] = upper
    return a


def matrices(folder, n):
    """(stiffness, mass) as our main program wrote them."""
    file = folder / "matrices.txt"
    if not file.exists():
        raise Stop(f"{folder.name}: the program wrote no matrices")
    x = [float(v) for v in file.read_text(encoding="ascii").split()]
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
        full = np.zeros((12, 12))
        for i, (x, y) in enumerate(corner):
            for j, other in enumerate(corner):
                kind = {(True, True): 0, (False, True): 1, (False, False): 2, (True, False): 3}[
                    x == other[0], y == other[1]]
                full[3 * i:3 * i + 3, 3 * j:3 * j + 3] = scale * np.array(block[kind]) * np.outer((1, y, x), (1, y, x))
        out.append(full)
    return out


def off(got, want, size):
    """Where two results differ by more than rounding; a result that is not a number differs."""
    return np.logical_not(abs(got - want) <= CLOSE * size)


def element_faults(k, m, a, b, t, e, p, ro):
    """What is wrong with one element's two matrices; empty when nothing is."""
    bad = []
    for name, got, want in zip(("stiffness", "mass"), (k, m), reference(a, b, t, e, p, ro)):
        size = np.sqrt(np.outer(want.diagonal(), want.diagonal()))
        bad += [f"{name} ({i + 1},{j + 1}) is {got[i, j]:.10g}, reference [6] has {want[i, j]:.10g}"
                for i, j in np.argwhere(off(got, want, size))]
    # The plate lifted, tilted along its height, tilted along its width.
    xy = [(0, 0), (a, 0), (a, b), (0, b)]
    for name, move in (("lifted", [(1, 0, 0) for _ in xy]), ("tilted in y", [(y, 1, 0) for _, y in xy]),
                       ("tilted in x", [(x, 0, -1) for x, _ in xy])):
        terms = k * np.ravel(move)
        bad += [f"force {i + 1} when {name}"
                for i in np.flatnonzero(off(terms.sum(axis=1), 0, abs(terms).sum(axis=1)))]
    total, whole = m[::3, ::3].sum(), ro * t * a * b
    if off(total, whole, whole):
        bad.append(f"mass {total:.10g}, not {whole:.10g}")
    return bad


def frequencies(k, m, fixed, near=0):
    """The first four frequencies in cps, lowest first, with the listed freedoms held. When none are,
    the plate can move as a rigid body in three ways, at 0 cps, which are found and left out. The
    eigenvalues are then shifted, as in Section 4.2.2, by a frequency near the lowest one wanted."""
    k, m = (np.delete(np.delete(np.array(x, float), fixed, 0), fixed, 1) for x in (k, m))
    shift = (2 * math.pi * near) ** 2
    try:
        half = np.linalg.inv(np.linalg.cholesky(k + shift * m))
    except np.linalg.LinAlgError:
        raise Stop("the stiffness matrix is not positive") from None
    # The eigenvalues of this matrix are 1 / ((2 pi f)^2 + shift).
    squares = (1 / np.linalg.eigvalsh(half @ m @ half.T)[::-1] - shift) / (2 * math.pi) ** 2
    if near:
        if squares[0] <= -1:
            raise Stop(f"a frequency whose square is {squares[0]:.3g}")
        if (rigid := int((squares < 1).sum())) != 3:
            raise Stop(f"{rigid} frequencies below 1 cps, not 3")
        squares = squares[3:]
    return [math.sqrt(x) for x in squares[:4]]


def judge(four, printed):
    """The four frequencies, and whether each is within the pass mark of the printed one."""
    return {"cps": [round(f, 2) for f in four],
            "within 0.1%": [abs(f - w) <= WITHIN * w for f, w in zip(four, printed)]}


def build(compiler, folder, text, flags=()):
    """Compile the 1978 routines with ours; the program is left in the folder."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "listing.f").write_text(text, encoding="ascii")
    r = subprocess.run([compiler, *FLAGS, *flags, "-o", "panel", "listing.f", str(OURS)],
                       cwd=folder, capture_output=True, text=True)
    if r.returncode:
        raise Stop(f"{folder.name}: the compiler stopped\n{r.stderr}")


def execute(folder, cards, name):
    """(the loops with nothing to do) of one run of the program in the folder. What it prints goes in
    a file of this name."""
    (folder / "matrices.txt").unlink(missing_ok=True)  # never read an earlier run's
    r = subprocess.run([str(folder / "panel")], cwd=folder, input=cards, capture_output=True, text=True)
    (folder / f"{name}.txt").write_text(r.stdout, encoding="utf-8")
    if r.returncode:
        raise Stop(f"{folder.name}, {name}: the program stopped with {r.returncode}\n{r.stdout[-2000:]}\n{r.stderr}")
    return sorted(set(re.findall(r"EMPTY LOOP (\w{4} \d+)", r.stderr)))


# Width, height, thickness, E, Poisson's ratio, density: the example's element, and one that is not
# square and shares no number with it.
ELEMENTS = [(0.25, 0.25, 0.1, 30000.0, 0.3, 7.33028e-7), (0.7, 1.9, 0.2, 5.0, 0.17, 3.0)]


def run(compiler, folder):
    units = listing.routines(listing.cards(listing.MASTER.read_text(encoding="utf-8")))
    cards = example(CARDS.read_text(encoding="utf-8"))
    asked = decks(cards)
    # {table: (held freedoms, shift)}: the free plate has none held, and needs the shift.
    plates = {"TABLE 4.1": (held(cards), 0), "TABLE 4.5": ([], PRINTED["TABLE 4.5"][0])}
    runs = {"as printed": (FIXES, []), "without the skip": ({**FIXES, **NO_SKIP}, []),
            "other memory": (FIXES, JUNK)}
    got = {}
    for name, (fixes, flags) in runs.items():
        here = folder / name.replace(" ", "-")
        build(compiler, here, program(units, fixes), flags)
        if not got:
            for size in ELEMENTS:
                execute(here, "    0\n" + " ".join(map(repr, size)) + "\n", "element")
                if (bad := element_faults(*matrices(here, 12), *size)):
                    raise Stop("our element matrices are wrong:\n" + "\n".join(bad))
        got[name] = {}
        for table, (fixed, near) in plates.items():
            empty = execute(here, asked[table], table)
            four = frequencies(*matrices(here, 48), fixed, near)
            got[name][table] = {**judge(four, PRINTED[table]), "loops with nothing to do": empty}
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
    check("the tables", [*decks(cards)], ["TABLE 4.1", "TABLE 4.5"])
    check("the first deck", decks(cards)["TABLE 4.1"].split("\n"),
          ["    9    1    1    1    3", "    1  30000.00       .30       .10 .000000733028",
           "    1   16" + "".join(f"{i:5}" for i in range(1, 17)),
           "    1    5    2    2    1.0000    2.0000     .2500", "  110  110", "    2", "    1    0    1",
           "    5    2    2", ""])
    check("the free deck", decks(cards)["TABLE 4.5"].split("\n"),
          ["    9    1    1    1    3", "    1  30000.00       .30       .10 .000000733028",
           "    1   16" + "".join(f"{i:5}" for i in range(1, 17)),
           "    1    5    1    0    2.0000    2.0000     .5000", "  102", "    1    0    1", "    5    1    0", ""])
    check("held", held(cards), list(range(15)))
    # A step of 3 after node 2 fills in node 5, and a step of 1 after node 8 fills in node 9. The first
    # card is the control card, and the one after the four node cards is not read.
    check("held, by hand", held(["    9    1    1    1    1    1    1", "    2    0    0    1    0    0    1",
                                 "    8    0    0    0    1    0    0    0    0    0    0    0    7    3",
                                 "   10    1    1    0    0    1    1    0    0    0    0    0    7    1",
                                 "   12    1    1    1    1    1    1", "   13    1    1    1    1    1    1"]),
          [3, 13, 22, 26, 29, 33, 34, 35])
    stops("a card with no blank", lambda: example(page.replace("\n     9    1", "\n9    1", 1)),
          "a card of example 1 does not start with a blank")
    stops("no example", lambda: example(page.replace("EXAMPLE 1", "EXAMPLE 9")), "no input example 1 on page 258")
    stops("another control card", lambda: decks(cards[1:]), f"not the element control card: {cards[6]!r}")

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
    stops("two missing cards", lambda: program({}, {**one, **NO_SKIP}), "no card LVL3 69, STAR 17")
    real = listing.routines(listing.cards(listing.MASTER.read_text(encoding="utf-8")))
    text = program(real, {**FIXES, **NO_SKIP})
    check("the listing's DO cards", text.count("CALL TRIPS("), len(re.findall(r"^[ \d]{5} +DO *\d", text, re.M)))
    check("the changed cards", [x in text for x in (
        "\n      IQ=0\n", "\n      LV=200\n      CALL STORE12(NTAP,N,LV,LM,A(LN))\n",
        "\n      LV=200\n      CALL STORE12(NTAP,N,LV,LM,A(KN))\n", "\n      CONTINUE\n")], [True] * 4)
    check("LV is free in PANEL", [c for c, x in real["PANEL"] if re.search(r"\bLV\b", x)], [])

    check("symmetric", symmetric([1, 2, 3, 4, 5, 6], 3).tolist(), [[1, 2, 3], [2, 4, 5], [3, 5, 6]])
    stops("too few numbers", lambda: symmetric([1, 2], 2), "2 numbers, not the upper triangle of 2 by 2")

    # The rows of the first node, from a separate numerical version of this element: its deflection
    # function, integrated by Gauss points.
    size = ELEMENTS[1]
    for name, got, want in zip(("stiffness", "mass"), reference(*size), (
            [
             [0.0843327659154, 0.0029787925526, -0.0272266644221, -0.0822309083672, -0.000982027881871, -0.0269195429989,
              -0.0318532971849, -0.000148412590424, -0.0130099289443, 0.0297514396367, 0.00214517726115, -0.0127028075212],
             [0.0029787925526, 0.00374829222853, -0.000583530704013, -0.000982027881871, -0.00121905697894, 0,
              0.000148412590424, 0.000937073057132, 0, -0.00214517726115, 0.000327544567663, 0],
             [-0.0272266644221, -0.000583530704013, 0.0127024044166, 0.0269195429989, 0, 0.0061412756826,
              0.0130099289443, 0, 0.00317560110416, -0.0127028075212, 0, 0.00593134915688]],
            [
             [0.109376666667, 0.0277368333333, -0.0102188333333, 0.0388233333333, 0.0119731666667, 0.00607366666667,
              0.0124766666667, -0.00697933333333, 0.00257133333333, 0.0388233333333, -0.0164856666667, -0.00441116666667],
             [0.0277368333333, 0.00914533333334, -0.00265335, 0.0119731666667, 0.00457266666667, 0.0017689,
              0.00697933333333, -0.0034295, 0.00117926666667, 0.0164856666667, -0.006859, -0.0017689],
             [-0.0102188333333, -0.00265335, 0.00124133333333, -0.00607366666667, -0.0017689, -0.000931,
              -0.00257133333333, 0.00117926666667, -0.0004655, -0.00441116666667, 0.0017689, 0.000620666666667]])):
        for i in range(3):
            check(f"{name} row {i + 1}", [j for j in range(12) if abs(got[i, j] - want[i][j]) > 1e-10 * got[0, 0]], [])

    # Those coefficients obey the other two tests, and each fault is seen.
    check("off", [bool(off(*x)) for x in ((0, 1, 1.1e12), (1, 0, 0.9e12), (0, 0, 0), (math.nan, 0, 1))],
          [False, True, False, True])
    for each in ELEMENTS:
        k, m = reference(*each)
        check(f"reference {each}", element_faults(k, m, *each), [])
        check(f"reference {each}, symmetric", [bool(off(x, x.T, x[0, 0]).any()) for x in (k, m)], [False, False])

    def fault(which, i, j, by):
        """The faults found when one term is wrong by this share of its two diagonal terms' mean."""
        pair = reference(*size)
        pair[which][i, j] += by * math.sqrt(pair[which][i, i] * pair[which][j, j])
        return [x.split(" is ")[0].strip() for x in element_faults(*pair, *size)]

    check("a wrong stiffness", fault(0, 4, 4, 1e-9), ["stiffness (5,5)", "force 5 when tilted in y"])
    check("the last stiffness", fault(0, 11, 11, 1e-9), ["stiffness (12,12)", "force 12 when tilted in x"])
    check("a lifted plate", fault(0, 9, 0, 1e-9)[:2], ["stiffness (10,1)", "force 10 when lifted"])
    # Two terms of unlike size: just past rounding is a fault, just inside it is not.
    check("a small fault", [fault(1, i, j, by) for i, j in ((0, 4), (4, 0)) for by in (2e-12, 5e-13)],
          [["mass (1,5)"], [], ["mass (5,1)"], []])
    check("a wrong mass", fault(1, 0, 3, 1e-6), ["mass (1,4)", "mass 0.7980001094, not 0.798"])
    nothing = np.full((12, 12), math.nan)
    check("not a number", len(element_faults(nothing, nothing, *size)), 2 * 144 + 3 * 12 + 1)

    # Two springs in a row, by hand: k = [[2,-1],[-1,1]], unit masses; a third freedom is held.
    k = [[2, 9, -1], [9, 9, 9], [-1, 9, 1]]
    m = [[1, 9, 0], [9, 9, 9], [0, 9, 1]]
    want = [math.sqrt((3 - math.sqrt(5)) / 2) / (2 * math.pi), math.sqrt((3 + math.sqrt(5)) / 2) / (2 * math.pi)]
    close("frequencies", frequencies(k, m, [1]), want)
    # Masses that are joined: k = 1, m = [[2,1],[1,2]] gives 1/3 and 1.
    close("a full mass", frequencies([[1, 0], [0, 1]], [[2, 1], [1, 2]], []),
          [math.sqrt(1 / 3) / (2 * math.pi), 1 / (2 * math.pi)])
    stops("a loose plate", lambda: frequencies([[1, -1], [-1, 1]], [[1, 0], [0, 1]], []),
          "the stiffness matrix is not positive")
    # Free springs: three at 0 cps, and the shift moves none of the others.
    loose = np.diag([0, 0, 0, 49, 9, 16, 25, 36]) * (2 * math.pi) ** 2
    for near in (3, 300):
        close(f"a free plate, near {near}", frequencies(loose, np.eye(8), [], near), [3, 4, 5, 6])
    close("a free plate with other masses", frequencies(loose, np.diag([1, 2, 3, 4, 1, 1, 1, 1]), [], 3),
          [3, 3.5, 4, 5])
    # 0.9 cps is still rigid, 1.1 cps is not, and a negative square is not a frequency.
    slow = [np.diag([0, 0, x, 4, 9, 16, 25]) * (2 * math.pi) ** 2 for x in (0.81, 1.21, -0.81, -1.21)]
    close("a slow rigid body", frequencies(slow[0], np.eye(7), [], 2), [2, 3, 4, 5])
    close("a square just below 0", frequencies(slow[2], np.eye(7), [], 2), [2, 3, 4, 5])
    stops("two rigid bodies", lambda: frequencies(slow[1], np.eye(7), [], 2),
          "2 frequencies below 1 cps, not 3")
    stops("four rigid bodies", lambda: frequencies(np.diag([0, 0, 0, 0, 40, 400]), np.eye(6), [], 2),
          "4 frequencies below 1 cps, not 3")
    stops("a square below 0", lambda: frequencies(slow[3], np.eye(7), [], 2),
          "a frequency whose square is -1.21")
    first = PRINTED["TABLE 4.1"]
    check("judge", judge([837.24, 3617.7, 5350.004, 11918.0], first),
          {"cps": [837.24, 3617.7, 5350.0, 11918.0], "within 0.1%": [True, False, True, False]})

    close("only four", frequencies(np.eye(6), np.diag([1, 4, 9, 16, 25, 36]), []),
          [1 / (2 * math.pi * x) for x in (6, 5, 4, 3)])
    # The pass marks are for the consistent mass column of the thesis's own tables.
    chapter = (ROOT / "thesis" / "04-applications.md").read_text(encoding="utf-8")
    for name, after in (("TABLE 4.1", "TABLE 4.2"), ("TABLE 4.5", "TABLE 4.6")):
        table = chapter.split(f"\n{name}  ")[1].split(f"\n{after}  ")[0]
        check(name, [int(x) for x in re.findall(r"^\| \d \| \d+ \| (\d+) \|", table, re.M)], PRINTED[name])
    check("the pass mark is inside", judge([838 * 1.00099, 3614 * 0.99901, 838, 838], first)["within 0.1%"],
          [True, True, False, False])
    check("the pass mark itself passes", judge([1001.0, 999.0, 1001.01, 998.99], [1000] * 4)["within 0.1%"],
          [True, True, False, False])
    check("our files", [OURS.is_file(), RECORD.is_file()], [True, True])
    check("the flags", " ".join(FLAGS + JUNK),
          "-std=legacy -w -ffixed-line-length-none -fdefault-real-8 -fdefault-integer-8 -fno-automatic "
          "-finit-integer=-7777 -finit-real=nan")

    # A stand-in for the compiler and the program: springs whose frequencies are the tables' own.
    asked = []

    def upper(a):
        return "".join(f"{float(a[i][j])!r}\n" for i in range(len(a)) for j in range(i, len(a)))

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
                free = "\n  102\n" in options["input"]
                f = [0.0] * 3 + PRINTED["TABLE 4.5"] + [2e4] * 41 if free else [1.0] * 15 + first + [2e4] * 29
                k = [[(2 * math.pi * f[i]) ** 2 * (i == j) for j in range(48)] for i in range(48)]
                m = [[float(i == j) for j in range(48)] for i in range(48)]
            if broken != "silent":
                (Path(cwd) / "matrices.txt").write_text(upper(k) + upper(m), encoding="ascii")
            return subprocess.CompletedProcess(command, 3 * (broken == "run"), "PRINTOUT" + "." * 1999,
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
            each = {table: {"cps": [float(x) for x in four], "within 0.1%": [True] * 4,
                            "loops with nothing to do": ["LVL3 9", "STAR 32"]} for table, four in PRINTED.items()}
            want = {"as printed": each, "without the skip": each, "other memory": each}
            subprocess.run = fake()
            check("run", run("f", out), want)
            quiet = {"capture_output": True, "text": True}
            check("the builds", [c for c in asked if c[0][0] == "f"],
                  [(["f", *FLAGS, *extra, "-o", "panel", "listing.f", str(OURS)], name, quiet)
                   for name, extra in zip(folders, ([], [], JUNK))])
            check("the runs", [(c[1], c[2]["input"].split()[:7], c[0][0].endswith("panel")) for c in asked if c[0][0] != "f"],
                  [("as-printed", ["0", "0.25", "0.25", "0.1", "30000.0", "0.3", "7.33028e-07"], True),
                   ("as-printed", ["0", "0.7", "1.9", "0.2", "5.0", "0.17", "3.0"], True)]
                  + [(n, ["9", "1", "1", "1", "3", "1", "30000.00"], True) for n in folders for _ in PRINTED])
            check("the plates", [c[2]["input"].split("\n")[4] for c in asked if c[0][0] != "f" and c[2]["input"][4] != "0"],
                  ["  110  110", "  102"] * 3)
            check("how each runs", [{**c[2], "input": ""} for c in asked if c[0][0] != "f"], [{**quiet, "input": ""}] * 8)
            check("the skip", [NO_SKIP["STAR 17"][0] in (out / n / "listing.f").read_text(encoding="ascii")
                               for n in folders], [True, False, True])
            check("the printouts", [(x.name, x.read_text(encoding="utf-8")) for x in sorted((out / "as-printed").glob("*.txt"), key=str)
                                    if x.name != "matrices.txt"],
                  [(f"{x}.txt", "PRINTOUT" + "." * 1999) for x in ("TABLE 4.1", "TABLE 4.5", "element")])

            RECORD.write_text(json.dumps(want), encoding="utf-8")
            code, said = shell("--compiler", "f")
            check("main, as recorded", (code, said[0], said[-2]), (0, "GNU Fortran 13", "the result is the recorded one"))
            check("main prints the result", json.loads("\n".join(said[1:-2])), want)
            RECORD.write_text("{}", encoding="utf-8")
            asked.clear()
            for time in ("first", "second"):  # the second time, the folders are there already
                code, said = shell("--compiler", "f", "--out", str(Path(tmp) / "kept"))
                check(f"main, not as recorded, {time}", (code, said[-2]), (1, "FAIL the result is not the one in run.json"))
            check("the version", asked[0], (["f", "--version"], None, {**quiet, "check": True}))
            subprocess.run = fake("silent")  # those folders hold the matrices of the run before
            check("main, an earlier run's matrices", shell("--compiler", "f", "--out", str(Path(tmp) / "kept"))[1][1],
                  "FAIL as-printed: the program wrote no matrices")
            check("main keeps the program", (Path(tmp) / "kept" / "other-memory" / "listing.f").exists(), True)
            for broken, words in (("build", "FAIL as-printed: the compiler stopped"),
                                  ("run", "FAIL as-printed, element: the program stopped with 3"),
                                  ("element", "FAIL our element matrices are wrong:")):
                subprocess.run = fake(broken)
                code, said = shell("--compiler", "f")
                check(f"main, {broken}", (code, said[1]), (1, words))
                if broken == "run":
                    check("the end of the printout", said[2:4], ["T" + "." * 1999, " EMPTY LOOP STAR 32"])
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

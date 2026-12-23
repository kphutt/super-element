"""
adds_up.py - checks whether each printed difference can come from the two numbers beside it.

    python tools/adds_up.py              # writes examples/does-it-add-up.html
    python tools/adds_up.py --check      # fails if that page no longer matches the tables
    python tools/adds_up.py --live       # fails if the page shows on our published sites
    python tools/adds_up.py --self-test

Tables 4.1, 4.5 and 4.9 print two values and the difference between them in per cent, 32 rows in
all. A printed number stands for every number that rounds to it. A row can add up when some pair
of such numbers gives a difference that prints as the page's does. The sums use exact fractions.

A row that can't add up, as printed, may be a typo, or its difference may come from other, more
exact numbers than the page prints. It doesn't show that the research is wrong.

The page is not published: --live looks for it on the pages in SITES and in the files the
explainers site is built from.
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import struct
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from fractions import Fraction
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate_tables", ROOT / "tools" / "validate_tables.py")
vt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vt)

CHAPTER = ROOT / "thesis" / "04-applications.md"
TEMPLATE = ROOT / "tools" / "adds_up.template.html"
OUT = ROOT / "examples" / "does-it-add-up.html"
SLOT = "/*DATA*/"

# cols: where the two values and the difference stand. x, y, high: each row's place on the crop,
# in its pixels. signed: Eq. (4.1), a share of the first value; else Eq. (4.4), of the second.
TABLES = {
    "4.1": {"cols": (1, 2, 3), "signed": True, "x": (350, 1200), "high": 62, "size": (1830, 1230),
            "y": [785, 883, 979, 1077], "what": "Cantilever plate", "unit": "cycles per second",
            "names": ["Earlier study", "This thesis"]},
    "4.5": {"cols": (1, 2, 3), "signed": True, "x": (362, 1372), "high": 62, "size": (1810, 1310),
            "y": [858, 955, 1051, 1147], "what": "Free plate", "unit": "cycles per second",
            "names": ["Earlier study", "This thesis"]},
    "4.9": {"cols": (2, 3, 4), "signed": False, "x": (440, 1725), "high": 44, "size": (1770, 1960),
            "y": [round(592 + 48.1 * i) for i in range(12)] + [1291 + 48 * i for i in range(12)],
            "what": "Wall with openings", "unit": "seconds", "names": ["Full model", "Panel model"]},
}
# The page's words rest on these. Each of the five was read again on the scan.
ROWS = 32
CANNOT = [("4.1", "5350", "5350", "-2.3"), ("4.1", "11930", "11930", "-1.2"),
          ("4.5", "5900", "6642", "-9.1"), ("4.9", "0.1895", "0.1902", "0.50"),
          ("4.9", "0.0186", "0.0185", "1.50")]
IF_CUT = ("4.9", "0.0734", "0.0734", "0.14")     # fails too if values were cut off, not rounded
OPENING = ("4.9", "0.0430", "0.0430", "0.17")    # the row the page starts with

NAMES = ("does-it-add-up", "does it add up")
SITES = ("https://explainers.kphutt.com/", "https://explainers.kphutt.com/super-element/",
         "https://explainers.kphutt.com/sitemap.xml", "https://kphutt.com/",
         "https://kphutt.com/sitemap.xml")
SITE_FILES = "https://codeload.github.com/kphutt/explainers/tar.gz/refs/heads/main"
REPO = "https://api.github.com/repos/kphutt/super-element"


class AddsUpError(Exception):
    """A table, or a result, is not the one the page describes."""


def span(text, mode="round", unit=None):
    """The lowest and highest number a printed one can stand for, ends included."""
    value = Fraction(text)
    unit = unit or Fraction(1, 10 ** len(text.partition(".")[2]))
    low, high = value - unit / 2, value + unit / 2
    if mode != "round":         # cut off: the real number is further from zero, by under one unit
        cut = (value, value + unit) if value >= 0 else (value - unit, value)
        low, high = cut if mode == "cut" else (min(low, cut[0]), max(high, cut[1]))
    return low, high


def reach(signed, first, second):
    """The lowest and highest difference, in per cent, two spans allow."""
    ends = [(a - b) / (a if signed else b) * 100 for a in first for b in second]
    low, high = min(ends), max(ends)
    if signed:
        return low, high
    return (Fraction(0) if low <= 0 <= high else min(abs(low), abs(high))), max(abs(low), abs(high))


def can(row, mode="round", tens=False):
    """Whether the row can add up. tens: a whole number ending in 0 was rounded to the ten."""
    def unit(text):
        return 10 if tens and "." not in text and text.endswith("0") else None
    table, first, second, printed = row
    low, high = reach(TABLES[table]["signed"], span(first, mode, unit(first)),
                      span(second, mode, unit(second)))
    least, most = span(printed, mode)
    return low <= most and least <= high


def read_rows(text):
    """[(table, heading, first, second, difference)] as the chapter prints them."""
    out = []
    for name, table in TABLES.items():
        found = vt.find_table(text, name)
        if found is None:
            raise AddsUpError(f"no TABLE {name} in the chapter")
        if len(found["rows"]) != len(table["y"]):
            raise AddsUpError(f"TABLE {name} has {len(found['rows'])} rows, not {len(table['y'])}")
        heading = ""
        for cells in found["rows"]:
            values = [cells[i] if i < len(cells) else "" for i in table["cols"]]
            if not all(vt.NUMBER.fullmatch(v) for v in values):
                raise AddsUpError(f"TABLE {name}: {values} are not three numbers")
            if not table["signed"]:
                heading = cells[0] or heading
            out.append((name, heading, *values))
    return out


def verdicts(rows):
    """Each row with its verdict. Stops if the results are not the ones the page describes."""
    keys = [(r[0], *r[2:]) for r in rows]
    if len(keys) != ROWS or OPENING not in keys:
        raise AddsUpError(f"{len(keys)} rows, not {ROWS}, or the opening row is gone")
    for mode, tens, want in (("round", False, CANNOT), ("round", True, CANNOT),
                             ("cut", False, [*CANNOT, IF_CUT]), ("any", False, CANNOT)):
        got = [k for k in keys if not can(k, mode, tens)]
        if sorted(got) != sorted(want):
            raise AddsUpError(f"{mode}, tens {tens}: these can't add up, {got}, not {want}")
    return [(*r, can(k)) for r, k in zip(rows, keys, strict=True)]


def build(text, template):
    if template.count(SLOT) != 1:
        raise AddsUpError(f"the template needs {SLOT} once")
    place = {name: iter(t["y"]) for name, t in TABLES.items()}
    rows = [{"t": t, "group": group, "e": e, "a": a, "d": d, "ok": ok, "y": next(place[t])}
            for t, group, e, a, d, ok in verdicts(read_rows(text))]
    meta = {name: {**{k: t[k] for k in ("signed", "x", "high", "size", "what", "unit", "names")},
                   "img": f"../figures/table-{name.replace('.', '-')}.png"}
            for name, t in TABLES.items()}
    lines = ",\n".join(json.dumps(r) for r in rows)
    return template.replace(SLOT, f"const ROWS=[\n{lines}],\nMETA={json.dumps(meta)};")


def png_size(data):
    return struct.unpack(">II", data[16:24])


def page():
    for name, table in TABLES.items():
        crop = ROOT / "figures" / f"table-{name.replace('.', '-')}.png"
        if png_size(crop.read_bytes()) != table["size"]:
            raise AddsUpError(f"{crop.name} changed size, so its rows may have moved")
    return build(CHAPTER.read_text(encoding="utf-8"), TEMPLATE.read_text(encoding="utf-8"))


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "adds-up-check"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url == REPO:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=60) as reply:
        return reply.read()


def named(data):
    text = data.decode("utf-8", "replace").lower()
    return any(name in text for name in NAMES)


def published(get=fetch):
    """Where the page shows, of the places --live looks. A site that can't be read raises."""
    out = [url for url in SITES if named(get(url))]
    if json.loads(get(REPO))["has_pages"] is not False:
        out.append("this repository has a GitHub Pages site")
    seen = 0
    with tarfile.open(fileobj=io.BytesIO(get(SITE_FILES)), mode="r:gz") as files:
        for item in files:
            path = item.name.partition("/")[2]
            if item.isfile() and path.startswith("pages/"):
                seen += 1
                if named(path.encode()) or named(files.extractfile(item).read()):
                    out.append(f"explainers: {path}")
    if not seen:
        raise AddsUpError("the site's files have no pages/ folder, so nothing was checked")
    return out


def self_test():
    def must(ok, what):
        if not ok:
            raise SystemExit(f"self-test FAILED: {what}")

    def stops(what, words, call, *args):
        try:
            call(*args)
        except AddsUpError as e:
            must(words in str(e), f"{what}: {e}")
        else:
            must(False, f"{what}: did not stop")

    F = Fraction
    must(span("0.17") == (F("0.165"), F("0.175")), "span, rounded")
    must(span("-2.3", "cut") == (F("-2.4"), F("-2.3")), "span, cut below zero")
    must(span("2.3", "cut") == (F("2.3"), F("2.4")), "span, cut above zero")
    must(span("0", "cut") == (0, 1) and span("-0.5", "cut") == (F("-0.6"), F("-0.5")), "span, cut near zero")
    must(span("2.3", "any") == (F("2.25"), F("2.4")), "span, either way above zero")
    must(span("-2.3", "any") == (F("-2.4"), F("-2.25")), "span, either way below zero")
    must(span("5350", unit=10) == (5345, 5355), "span, to the ten")
    must(reach(True, (100, 100), (90, 110)) == (-10, 10), "reach, with a sign")
    must(reach(False, (90, 90), (100, 120)) == (10, 25), "reach, no sign")
    must(reach(False, (120, 130), (100, 100)) == (20, 30), "reach, no sign, first larger")
    must(reach(False, (90, 120), (100, 100)) == (0, 20), "reach, no sign, across zero")
    # 100 (99.5 to 100.5) and 90 (89.5 to 90.5): 9.045 to 10.945 per cent.
    for printed, want in (("8.9", False), ("9.0", True), ("10.9", True), ("11.0", False), ("-10", False)):
        must(can(("4.1", "100", "90", printed)) is want, f"100 to 90, printed {printed}")
    # Ends that only touch count. The first pair reaches from 0 to 20.5, the second from 20.5 up.
    for first, printed, want in (("3.012", "21", True), ("3.012", "22", False),
                                 ("4.218", "20", True), ("4.218", "19", False)):
        must(can(("4.9", first, "3", printed)) is want, f"{first} and 3, printed {printed}")
    must(can(("4.1", "100", "110", "-1"), tens=True) and not can(("4.1", "100", "110", "-1"))
         and not can(("4.1", "100.0", "110.0", "-1"), tens=True)
         and not can(("4.1", "101", "111", "-1"), tens=True), "to the ten")

    # To the ten, 100 and 110 meet at 105 and no further.
    must(can(("4.1", "100", "110", "0.0"), tens=True) and not can(("4.1", "100", "110", "0.1"), tens=True),
         "to the ten, its width")

    text = CHAPTER.read_text(encoding="utf-8")
    rows = read_rows(text)
    result = verdicts(rows)
    must([r[0] for r in rows] == ["4.1"] * 4 + ["4.5"] * 4 + ["4.9"] * 24, "the tables' rows")
    must(sum(r[-1] for r in result) == 27, "27 can")
    must({r[1] for r in rows if r[0] == "4.9"} == {"Homogeneous Wall", "Including Floor Masses"}
         and {r[1] for r in rows if r[0] != "4.9"} == {""}, "the headings")
    line = next(l for l in text.splitlines() if l.count("5350") == 2)
    stops("a wrong digit", "can't add up", verdicts, read_rows(text.replace(line, line.replace("5350", "5473", 1))))
    stops("a repaired row", "can't add up", verdicts, read_rows(text.replace(line, line.replace("-2.3", "0.0"))))
    stops("a missing row", "TABLE 4.1 has 3 rows", read_rows, text.replace(line + "\n", ""))
    stops("a word", "not three numbers", read_rows, text.replace(line, line.replace("-2.3", "none")))
    stops("a short row", "not three numbers", read_rows, text.replace(line, "| 3 | 5350 | 5350 |"))
    stops("no table", "no TABLE 4.5", read_rows, text.replace("TABLE 4.5", "TABLE 9.5"))
    stops("too few rows", "31 rows", verdicts, rows[:-1])
    stops("no opening row", "opening row", verdicts,
          [("4.9", "", "1", "1", "0") if (r[0], *r[2:]) == OPENING else r for r in rows])
    with mock.patch.dict(globals(), can=mock.Mock(side_effect=can)):
        verdicts(rows)
        asked = {c.args[1:] for c in can.call_args_list}
    must(asked == {("round", False), ("round", True), ("cut", False), ("any", False), ()}, f"modes {asked}")
    stops("no slot", "once", build, text, "")
    stops("two slots", "once", build, text, SLOT * 2)
    made = build(text, f"<{SLOT}>")
    must(made.startswith("<const ROWS=[\n{") and made.endswith("};>") and made.count('"ok": false') == 5
         and '"e": "5350", "a": "5350", "d": "-2.3", "ok": false, "y": 979' in made
         and '"img": "../figures/table-4-9.png"' in made, "the page's data")

    def tar(files):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w:gz") as out:
            for name, body in files.items():
                item = tarfile.TarInfo(f"explainers-main/{name}")
                item.size = len(body)
                out.addfile(item, io.BytesIO(body))
        return data.getvalue()

    clean = {**dict.fromkeys(SITES, b"<h1>Other pages</h1>"), REPO: b'{"has_pages": false}',
             SITE_FILES: tar({"pages/index.html": b"Other", "notes.md": b"does-it-add-up"})}
    must(published(clean.get) == [], "a clean site")
    for url in SITES:
        must(published({**clean, url: b'<a href="/Does-It-Add-Up/">'}.get) == [url], f"a link on {url}")
    must(published({**clean, SITES[0]: b"<title>Does it add up?</title>"}.get) == [SITES[0]], "the title")
    must(published({**clean, SITES[0]: b"\xff does-it-add-up"}.get) == [SITES[0]], "a page that is not all UTF-8")
    must(len(published({**clean, REPO: b'{"has_pages": true}'}.get)) == 1, "a Pages site")
    for files in ({"pages/x/does-it-add-up.html": b""}, {"pages/x/index.html": b"Does it add up?"}):
        must(published({**clean, SITE_FILES: tar(files)}.get) == [f"explainers: {next(iter(files))}"],
             f"site file {files}")
    stops("no pages folder", "nothing was checked", published,
          {**clean, SITE_FILES: tar({"site/index.html": b""})}.get)

    asked = []

    def reply(request, timeout):
        asked.append((request.full_url, request.get_header("User-agent"), request.get_header("Authorization")))
        return io.BytesIO(b"body")

    with mock.patch("urllib.request.urlopen", reply), mock.patch.dict(os.environ, GITHUB_TOKEN="t0"):
        must(fetch(REPO) == b"body" and fetch(SITES[0]) == b"body", "what fetch returns")
    must(asked == [(REPO, "adds-up-check", "Bearer t0"), (SITES[0], "adds-up-check", None)],
         "the token goes to GitHub alone")

    def run(*args, **changes):
        with mock.patch.dict(globals(), changes), contextlib.redirect_stdout(io.StringIO()) as said:
            return main(list(args)), said.getvalue().split()[0]

    with tempfile.TemporaryDirectory() as folder:
        here = Path(folder)
        out = here / "page.html"
        must(run("--check", OUT=out) == (1, "FAIL"), "--check, no page")
        with mock.patch.dict(TABLES["4.9"], size=(1, 1)):
            stops("a crop that changed size", "changed size", page)
        with mock.patch.dict(globals(), OUT=out, page=lambda: "\u2019\n", ROOT=here):
            must(run() == (0, "wrote") and out.read_bytes() == b"\xe2\x80\x99\n", "writing the page")
            must(run("--check") == (0, "clean"), "--check, the same page")
        must(run("--check", OUT=out, page=lambda: "new") == (1, "FAIL"), "--check, an old page")
    must(run("--live", published=lambda: []) == (0, "not"), "--live, clean")
    must(run("--live", published=lambda: ["https://x"]) == (1, "FAIL"), "--live, published")
    must(run("--live", published=mock.Mock(side_effect=urllib.error.URLError("down"))) == (1, "FAIL"),
         "--live, a site that is down")
    print("self-test passed")
    return 0


def finish(found):
    for where in found:
        print(f"FAIL published: {where}")
    print("published, and it must not be" if found else "not published")
    return 1 if found else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Checks the printed differences and builds the page.")
    group = parser.add_mutually_exclusive_group()
    for flag in ("--check", "--live", "--self-test"):
        group.add_argument(flag, action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        if args.live:
            return finish(published())
        made = page()
    except (AddsUpError, urllib.error.URLError) as e:
        print(f"FAIL {e}")
        return 1
    if args.check:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == made
        print("clean" if same else f"FAIL {OUT.name} does not match; run python tools/adds_up.py")
        return 0 if same else 1
    OUT.write_text(made, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

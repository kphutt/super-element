"""Download the thesis scan to source/Peter-Thesis.pdf and verify it.

The scan is ProQuest's digitization, served by Concordia University's Spectrum repository
(record https://spectrum.library.concordia.ca/id/eprint/3069/). The scan is not kept in the
repository; fetch it with this script. Run this once per clone, before any other tool in tools/:

    python tools/fetch_scan.py

Standard library only. Safe to re-run: if the file is present and matches the pinned SHA-256,
it does nothing. If a file is present but does not match, it is renamed to `Peter-Thesis.pdf.bad`
and a fresh copy is downloaded. Exits non-zero, with no `Peter-Thesis.pdf` left in place, if the
download fails or does not match.
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

URL = "https://spectrum.library.concordia.ca/id/eprint/3069/1/NK43218.pdf"
SHA256 = "b033be3ff39e4b543fae1ce8889a2d0ce9921f7036b354fd990e492bc8bc293e"
DEST = Path(__file__).resolve().parent.parent / "source" / "Peter-Thesis.pdf"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if DEST.exists():
        if sha256_of(DEST) == SHA256:
            print(f"{DEST} is present and matches the pinned SHA-256; nothing to do.")
            return 0
        bad = DEST.with_name(DEST.name + ".bad")
        DEST.replace(bad)
        print(f"{DEST} does not match the pinned SHA-256; moved it to {bad}. Downloading a fresh copy.")

    DEST.parent.mkdir(parents=True, exist_ok=True)
    tmp = DEST.with_name(DEST.name + ".part")
    # The server refuses Python's default User-Agent, so send a plain one.
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (fetch_scan.py)"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response, tmp.open("wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
    except OSError as err:
        tmp.unlink(missing_ok=True)
        print(f"error: could not download {URL}: {err}", file=sys.stderr)
        return 1

    actual = sha256_of(tmp)
    if actual != SHA256:
        tmp.unlink(missing_ok=True)
        print(
            f"error: the downloaded file does not match the pinned SHA-256.\n"
            f"  expected {SHA256}\n  got      {actual}\n"
            f"The repository may have replaced the file. {DEST} was not written.",
            file=sys.stderr,
        )
        return 1

    tmp.replace(DEST)
    print(f"Downloaded and verified {DEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

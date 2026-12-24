"""Exploration."""
import re, subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
t = (root / "thesis/12-appendix-d.md").read_text(encoding="utf-8")
lines = [x for _, b in re.findall(r"```fortran (\d+[LR])\n(.*?)```", t, re.S) for x in b.split("\n") if x.strip()]
units, cur = [], []
for x in lines:
    cur.append(x)
    if x[9:].strip() == "END":
        units.append(cur); cur = []
print(len(units), "units; left over", cur)
out = Path("build"); out.mkdir(exist_ok=True)
flags = ["-std=legacy", "-ffixed-form", "-c"]
extra = sys.argv[1:]
ok = 0
for u in units:
    if u[0].startswith("OVL8"): u = u[1:]
    name = re.sub(r"\W.*", "", re.sub(r"^\s*(PROGRAM|SUBROUTINE)\s+", "", u[0][9:]))
    f = out / f"{name}.f"
    f.write_text("\n".join(x[9:] for x in u) + "\n")
    r = subprocess.run(["gfortran", *flags, *extra, f.name], cwd=out, capture_output=True, text=True)
    ok += r.returncode == 0
    print("=====", name, r.returncode)
    # name the card
    for m in re.finditer(r"\S+\.f:(\d+):(\d+):.*?(?=^\S+\.f:|\Z)", r.stderr, re.S | re.M):
        n = int(m[1]); print(u[n-1]); print("   ", " | ".join(s.strip() for s in m[0].split("\n") if re.match(r"\s*(Error|Warning|Fatal)", s)))
print("OK", ok, "of", len(units))

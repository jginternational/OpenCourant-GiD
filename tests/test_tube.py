#!/usr/bin/env python3
"""Regression test of the whole chain. Usage: python3 tests/test_tube.py [FOLDER]   (with the OC variable set)

With FOLDER, the calculation files are kept there; otherwise they go to a temporary folder.

On Windows it uses opencourant.gid/tools/run_case.py; on Linux, tools/run_case.sh.
"""
import contextlib, re, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from references import TUBE_REF, tube_values
from vtk2gid import read_vtk

if len(sys.argv) > 1:
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(Path(sys.argv[1]).resolve()))
else:
    folder = tempfile.TemporaryDirectory()
with folder as d:
    subprocess.run([sys.executable, root / "reference/make_tube.py"], cwd=d, check=True)
    runner = [sys.executable, root / "opencourant.gid/tools/run_case.py"] if sys.platform == "win32" else [root / "tools/run_case.sh"]
    subprocess.run(runner + ["TUBE"], cwd=d, check=True, stdout=subprocess.DEVNULL)
    listing = Path(d, "TUBE_0000.out").read_text(encoding="utf-8", errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", listing, re.M)[1]) for k in ("ERROR", "WARNING")]
    steps = len(list(Path(d).glob("TUBEA[0-9][0-9][0-9].vtk")))
    last = read_vtk(f"{d}/TUBEA011.vtk")
    got = tube_values(last)
    assert Path(d, "TUBE.post.res").stat().st_size > 0

bad = counts != [0, 0] or steps != 11
print(f"{'BAD' if bad else 'ok '} Starter: {counts[0]} errors, {counts[1]} warnings; {steps} steps (reference 11)")
for name, ref in TUBE_REF.items():
    ok = abs(got[name] - ref) <= 0.02 * ref
    bad |= not ok
    print(f"{'ok ' if ok else 'BAD'} {name}: {got[name]:.4g} (reference {ref})")
sys.exit(1 if bad else 0)

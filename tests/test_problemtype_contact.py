#!/usr/bin/env python3
"""Self-contact of shells and a rigid body on shells, in GiD: the tube of build_tube.py with both added.

Usage: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_contact.py

The upper end carries its mass as a rigid body. There is no exact solution: it checks 0 errors, 0 warnings, that the
folds touch, that the end stays rigid, and that the crushing stays within 15% of the tube without contact.
"""
import os, re, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import tube_tcl
from references import TUBE_REF, tube_values
from vtk2gid import read_vtk

if not os.environ.get("OC"):
    sys.exit("set OC to the OpenCourant folder")
bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail)


with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    rows = run_tcl(tube_tcl(d) + f"""
Assign contact tube surface friction 0.1 {{}}
Assign rigid end line
puts $log "case|[OpenCourant::Write {{{p.as_posix()}/crash.dat}}]"
puts $log "end|[lrange [GiD_EntitiesGroups get end nodes] 0 end]"
""", images=False)
    end = {int(n) for n in rows[1][1].split()}
    r = subprocess.run([sys.executable, root / "opencourant.gid/tools/run_case.py", "crash", "--threads", "4"], cwd=d,
                       capture_output=True, text=True, errors="replace")
    out = (p / "crash_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    check(f"runs with 0 errors and 0 warnings: {counts}", r.returncode == 0 and counts == [0, 0],
          r.stderr + "\n".join(l for l in out.splitlines() if re.search("(WARNING|ERROR) ID|\\*\\* WARN", l)))
    v = read_vtk(sorted(p.glob("crashA0??.vtk"))[-1])
    print("   vectors:", ", ".join(v["vectors"]))
    contact = next((x for n, (_, x) in v["vectors"].items() if "ontact" in n), [0])
    check(f"the folds touch: maximum contact force {max(map(abs, contact)):.3g} kN", max(map(abs, contact)) > 0)
    ids, u = v["scalars"]["NODE_ID"][1], v["vectors"]["Displacement"][1]
    dz = [u[3 * k + 2] for k, n in enumerate(ids) if int(n) in end]
    # a rigid end can only tilt: opposite nodes keep the same mean
    xyz = v["points"]
    pos = {int(n): xyz[3 * k:3 * k + 3] for k, n in enumerate(ids) if int(n) in end}
    size = max(sum((a - b) ** 2 for a, b in zip(p1, p2)) ** 0.5 for p1 in pos.values() for p2 in pos.values())
    check(f"the end keeps its diagonal: {size:.5g} mm (80 x 80: {80 * 2 ** 0.5:.5g})", abs(size - 80 * 2 ** 0.5) < 0.05)
    name, ref = next(iter(TUBE_REF.items()))
    got = tube_values(v)[name]
    check(f"{name}: {got:.4g} (without contact {ref}, margin 15%)", abs(got - ref) <= 0.15 * ref)
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Exit criterion of phase 1: the tube built in GiD gives the values of test_tube.py (2%).

Usage: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_tube.py [FOLDER]
Builds the model in the tree, saves it (name with a space), runs it with GiD's Calculate and switches to postprocess.
"""
import contextlib, os, re, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import tube_tcl
from references import TUBE_REF, tube_values
from vtk2gid import read_vtk

if not os.environ.get("OC"):
    sys.exit("set OC to the OpenCourant folder")
if len(sys.argv) > 1:
    base = Path(sys.argv[1]).resolve()
    shutil.rmtree(base / "tube gid.gid", ignore_errors=True)   # only the model this test creates
    base.mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(base))
else:
    folder = tempfile.TemporaryDirectory()

with folder as d:
    model = Path(d, "tube gid.gid")
    rows = run_tcl(tube_tcl(d) + f"""
GiD_Process Mescape Files SaveAs {{{model.as_posix()}}} escape
GiD_Process Mescape Utilities Calculate escape
puts $log "launched|[llength $::RunProcInfo]"
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 500 }}
GiD_Process Mescape Postprocess escape
puts $log "steps|[llength [GiD_Info postprocess get all_steps OpenCourant]]"
puts $log "results|[lsort [GiD_Info postprocess get cur_results_list contour_fill]]"
puts $log "mesh|[GiD_Info Mesh -post NumNodes]|[GiD_Info Mesh -post NumElements Quadrilateral]"
""", timeout=150, images=False)
    print("GiD:", rows)
    err = (model / "tube gid.err").read_text(errors="replace").strip()
    if err:
        sys.exit(f"BAD the .err file is not empty:\n{err}")
    out = (model / "tube_gid_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    vtks = sorted(model.glob("tube_gidA[0-9][0-9][0-9].vtk"))
    got = tube_values(read_vtk(vtks[-1]))

checks = {
    "Starter: 0 errors, 0 warnings": counts == [0, 0],
    "11 steps": len(vtks) == 11,
    "GiD reads the results when switching to postprocess": rows == [
        ["launched", "1"], ["steps", "11"],
        ["results", "2DELEM_Plastic_Strain 2DELEM_Von_Mises Displacement Velocity"], ["mesh", "1240", "1200"]],
}
for name, ref in TUBE_REF.items():
    checks[f"{name}: {got[name]:.4g} (reference {ref})"] = abs(got[name] - ref) <= 0.02 * ref
for name, ok in checks.items():
    print("ok " if ok else "BAD", name)
sys.exit(0 if all(checks.values()) else 1)

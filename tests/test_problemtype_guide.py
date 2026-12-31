#!/usr/bin/env python3
"""Runs the example in docs/guide.md: the tube drawn and meshed in GiD.

Usage: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_guide.py [FOLDER]

The mesh is not the one of make_tube.py (different element order), so the result may differ by up to 15% from the
references (docs/phase0_windows.md).
"""
import contextlib, os, re, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import HELPERS
from references import TUBE_REF, tube_values
from vtk2gid import read_vtk

if not os.environ.get("OC"):
    sys.exit("set OC to the OpenCourant folder")
if len(sys.argv) > 1:
    base = Path(sys.argv[1]).resolve()
    shutil.rmtree(base / "guide.gid", ignore_errors=True)   # only the model this test creates
    base.mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(base))
else:
    folder = tempfile.TemporaryDirectory()

with folder as d:
    model = Path(d, "guide.gid")
    rows = run_tcl(HELPERS + f"""
foreach {{x y}} {{0 0 80 0 80 80 0 80}} {{ GiD_Geometry create point append Layer0 $x $y 1 }}
foreach {{p q}} {{1 2 2 3 3 4 4 1}} {{ GiD_Geometry create line append stline Layer0 $p $q }}
GiD_Process Mescape Utilities Copy Lines DoExtrude Surfaces MaintainLayers Translation FNoJoin 0,0,0 FNoJoin 0,0,240 1:4 escape Mescape
puts $log "geometry|[GiD_Info Geometry NumSurfaces]|[GiD_Info Geometry NumLines]"
set vertical [list]; set horizontal [list]; set top [list]
foreach l [GiD_Geometry list line] {{
  lassign [lrange [GiD_Geometry get line $l] 2 3] p q
  set za [lindex [GiD_Geometry get point $p] 3]; set zb [lindex [GiD_Geometry get point $q] 3]
  if {{ $za != $zb }} {{ lappend vertical $l }} else {{ lappend horizontal $l; if {{ $za > 200 }} {{ lappend top $l }} }}
}}
GiD_Groups create tube; GiD_Groups create end
GiD_EntitiesGroups assign tube surfaces [GiD_Geometry list surface]
GiD_EntitiesGroups assign end lines $top
Assign parts tube surface
Assign velocity tube surface vz -10 m/s
Assign mass end line value 100 kg
Assign wall tube surface distance 2 mm
GiD_Process Mescape Meshing ElemType Quadrilateral [GiD_Geometry list surface] escape
GiD_Process Mescape Meshing Structured Surfaces {{*}}[GiD_Geometry list surface] escape 10 {{*}}$horizontal escape 30 {{*}}$vertical escape escape
GiD_Process Mescape Files SaveAs {{{model.as_posix()}}} escape
GiD_Process Mescape Meshing Generate 8 MeshingParametersFrom=Preferences Mescape
puts $log "mesh|[GiD_Info Mesh NumNodes]|[GiD_Info Mesh NumElements Quadrilateral]|[GiD_Info Mesh NumElements]"
GiD_Process Mescape Files Save
GiD_Process Mescape Utilities Calculate escape
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 500 }}
GiD_Process Mescape Postprocess escape
puts $log "steps|[llength [GiD_Info postprocess get all_steps OpenCourant]]"
""", timeout=100, images=False)
    print("GiD:", rows)
    out = (model / "guide_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    err = (model / "guide.err").read_text(errors="replace").strip()
    got = tube_values(read_vtk(sorted(model.glob("guideA[0-9][0-9][0-9].vtk"))[-1]))

checks = {"4 surfaces, 1240 nodes, 1200 quadrilaterals, 11 steps":
              rows == [["geometry", "4", "12"], ["mesh", "1240", "1200", "1200"], ["steps", "11"]],
          "Starter: 0 errors, 0 warnings": counts == [0, 0] and not err}
for name, ref in TUBE_REF.items():
    checks[f"{name}: {got[name]:.4g} (reference {ref}, margin 15%)"] = abs(got[name] - ref) <= 0.15 * ref
for name, ok in checks.items():
    print("ok " if ok else "BAD", name)
sys.exit(0 if all(checks.values()) else 1)

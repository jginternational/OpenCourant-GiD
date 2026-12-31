#!/usr/bin/env python3
"""Opens CASE.post.res in GiD and compares what GiD reads with the solver's VTK files, step by step.

Usage: GID=<GiD folder> python tests/test_gid_post.py FOLDER [CASE]   (CASE = TUBE by default)
First run: python tests/test_tube.py FOLDER. Leaves one image per step and field in FOLDER/img.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from vtk2gid import read_vtk

folder, case = Path(sys.argv[1]).resolve(), (sys.argv[2:] or ["TUBE"])[0]
steps = [read_vtk(p) for p in sorted(folder.glob(f"{case}A[0-9][0-9][0-9].vtk"))]
img = folder / "img"
img.mkdir(exist_ok=True)
fields = ["2DELEM_Von_Mises", "2DELEM_Plastic_Strain", "Displacement"]
rows = run_tcl(f"""
GiD_Process Mescape Postprocess escape escape escape escape
GiD_Process Mescape Files Read {{{(folder / case).as_posix()}.post.res}} escape
puts $log "mesh|[GiD_Info Mesh -post NumNodes]|[GiD_Info Mesh -post NumElements Quadrilateral]|[GiD_Info mesh -post HasRepeatedElementId]"
GiD_Process Mescape 'Rotate Angle 270 0 'Rotate ScrAxes y -45 'Rotate ScrAxes x 45 escape
set k 0
foreach step [GiD_Info postprocess get all_steps OpenCourant] {{
  GiD_Process Mescape Results AnalysisSel OpenCourant $step escape escape
  GiD_Process Mescape Results Geometry Deformation Displacement 1 escape
  foreach field {{{' '.join(fields)}}} {{
    set comp [expr {{$field eq "Displacement" ? "|Displacement|" : $field}}]
    GiD_Process Mescape Results ContourFill $field $comp escape
    GiD_Process 'Zoom Frame escape
    GiD_Process 'Hardcopy PNG [format {{{img.as_posix()}/%s_%02d.png}} $field $k] escape
    puts $log "field|$k|$step|$field|[GiD_Info postprocess get cur_result]|[GiD_Info postprocess get main_geom_cur_step]|[GiD_Info postprocess get main_geom_cur_deform]|[join [GiD_Info postprocess get cur_contour_limits] |]"
  }}
  incr k
}}
""")

bad = 0


def check(name, ok):
    global bad
    bad += not ok
    if not ok:
        print("BAD", name)


def close(a, b):
    return abs(a - b) <= 1e-5 * max(1e-3, abs(b))


first = steps[0]["scalars"]
nodes = [p for p, n in enumerate(first["NODE_ID"][1]) if n > 0]
cells = [c for c, e in enumerate(first["ELEMENT_ID"][1]) if e > 0]
print("mesh in GiD (nodes, quadrilaterals, repeated ids):", rows[0][1:])
check("number of nodes and elements", [int(v) for v in rows[0][1:3]] == [len(nodes), len(cells)])
check("number of steps x fields", len(rows) - 1 == len(steps) * len(fields))
for _, k, t, field, shown, dstep, deform, lo, hi in rows[1:]:
    step = steps[int(k)]
    if field == "Displacement":
        u = step["vectors"][field][1]
        values = [sum(u[3*p+i] ** 2 for i in range(3)) ** 0.5 for p in nodes]
    else:
        values = [step["scalars"][field][1][c] for c in cells]
    tag = f"step {k} (t={t}) {field}: GiD {lo}..{hi}, VTK {min(values):.6g}..{max(values):.6g}"
    check(tag, close(float(t), step["time"]) and shown == field and dstep == t and deform == "Displacement"
          and close(float(lo), min(values)) and close(float(hi), max(values)))
    if field == fields[0]:
        print(tag)
# GiD's deformed shape is the initial mesh + Displacement: it must match the coordinates of the step
err = max(abs(steps[0]["points"][3*p+i] + s["vectors"]["Displacement"][1][3*p+i] - s["points"][3*p+i])
          for s in steps for p in nodes for i in range(3))
print(f"max |x0 + u - x| = {err:.2g} mm")
check("deformed shape", err < 1e-2)
print("BAD" if bad else "ok ", f"{len(rows) - 1} field checks; images in {img}")
sys.exit(1 if bad else 0)

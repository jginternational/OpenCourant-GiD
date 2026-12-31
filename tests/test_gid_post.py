#!/usr/bin/env python3
"""Abre CASO.post.res en GiD y compara lo que GiD lee con los VTK del solver, paso a paso.

Uso: GID=<carpeta de GiD> python tests/test_gid_post.py CARPETA [CASO]   (CASO = TUBE por defecto)
Antes: python tests/test_tubo.py CARPETA. Deja una imagen por paso y campo en CARPETA/img.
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
puts $log "malla|[GiD_Info Mesh -post NumNodes]|[GiD_Info Mesh -post NumElements Quadrilateral]|[GiD_Info mesh -post HasRepeatedElementId]"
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
    puts $log "campo|$k|$step|$field|[GiD_Info postprocess get cur_result]|[GiD_Info postprocess get main_geom_cur_step]|[GiD_Info postprocess get main_geom_cur_deform]|[join [GiD_Info postprocess get cur_contour_limits] |]"
  }}
  incr k
}}
""")

bad = 0


def check(name, ok):
    global bad
    bad += not ok
    if not ok:
        print("MAL", name)


def close(a, b):
    return abs(a - b) <= 1e-5 * max(1e-3, abs(b))


first = steps[0]["scalars"]
nodes = [p for p, n in enumerate(first["NODE_ID"][1]) if n > 0]
cells = [c for c, e in enumerate(first["ELEMENT_ID"][1]) if e > 0]
print("malla en GiD (nodos, cuadrilateros, ids repetidos):", rows[0][1:])
check("numero de nodos y elementos", [int(v) for v in rows[0][1:3]] == [len(nodes), len(cells)])
check("numero de pasos x campos", len(rows) - 1 == len(steps) * len(fields))
for _, k, t, field, shown, dstep, deform, lo, hi in rows[1:]:
    step = steps[int(k)]
    if field == "Displacement":
        u = step["vectors"][field][1]
        values = [sum(u[3*p+i] ** 2 for i in range(3)) ** 0.5 for p in nodes]
    else:
        values = [step["scalars"][field][1][c] for c in cells]
    tag = f"paso {k} (t={t}) {field}: GiD {lo}..{hi}, VTK {min(values):.6g}..{max(values):.6g}"
    check(tag, close(float(t), step["time"]) and shown == field and dstep == t and deform == "Displacement"
          and close(float(lo), min(values)) and close(float(hi), max(values)))
    if field == fields[0]:
        print(tag)
# la deformada de GiD es malla inicial + Displacement: debe coincidir con las coordenadas del paso
err = max(abs(steps[0]["points"][3*p+i] + s["vectors"]["Displacement"][1][3*p+i] - s["points"][3*p+i])
          for s in steps for p in nodes for i in range(3))
print(f"max |x0 + u - x| = {err:.2g} mm")
check("deformada", err < 1e-2)
print("MAL" if bad else "ok ", f"{len(rows) - 1} comprobaciones de campo; imagenes en {img}")
sys.exit(1 if bad else 0)

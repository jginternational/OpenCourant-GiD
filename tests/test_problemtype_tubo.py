#!/usr/bin/env python3
"""Criterio de salida de la fase 1: el tubo montado en GiD da los valores de test_tubo.py (2 %).

Uso: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_tubo.py [CARPETA]
Monta el modelo en el arbol, lo guarda (nombre con espacio), calcula con Calcular de GiD y pasa a postproceso.
"""
import contextlib, os, re, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from monta_tubo import tcl_tubo
from referencias import TUBO, valores_tubo
from vtk2gid import read_vtk

if not os.environ.get("OC"):
    sys.exit("define OC con la carpeta de OpenCourant")
if len(sys.argv) > 1:
    base = Path(sys.argv[1]).resolve()
    shutil.rmtree(base / "tubo gid.gid", ignore_errors=True)   # solo el modelo que crea este test
    base.mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(base))
else:
    folder = tempfile.TemporaryDirectory()

with folder as d:
    model = Path(d, "tubo gid.gid")
    rows = run_tcl(tcl_tubo(d) + f"""
GiD_Process Mescape Files SaveAs {{{model.as_posix()}}} escape
GiD_Process Mescape Utilities Calculate escape
puts $log "lanzados|[llength $::RunProcInfo]"
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 500 }}
GiD_Process Mescape Postprocess escape
puts $log "pasos|[llength [GiD_Info postprocess get all_steps OpenCourant]]"
puts $log "resultados|[lsort [GiD_Info postprocess get cur_results_list contour_fill]]"
puts $log "malla|[GiD_Info Mesh -post NumNodes]|[GiD_Info Mesh -post NumElements Quadrilateral]"
""", timeout=150, imagenes=False)
    print("GiD:", rows)
    err = (model / "tubo gid.err").read_text(errors="replace").strip()
    if err:
        sys.exit(f"MAL el .err no esta vacio:\n{err}")
    out = (model / "tubo_gid_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    vtks = sorted(model.glob("tubo_gidA[0-9][0-9][0-9].vtk"))
    got = valores_tubo(read_vtk(vtks[-1]))

checks = {
    "Starter: 0 errores, 0 avisos": counts == [0, 0],
    "11 pasos": len(vtks) == 11,
    "GiD lee los resultados al pasar a postproceso": rows == [
        ["lanzados", "1"], ["pasos", "11"],
        ["resultados", "2DELEM_Plastic_Strain 2DELEM_Von_Mises Displacement Velocity"], ["malla", "1240", "1200"]],
}
for name, ref in TUBO.items():
    checks[f"{name}: {got[name]:.4g} (referencia {ref})"] = abs(got[name] - ref) <= 0.02 * ref
for name, ok in checks.items():
    print("ok " if ok else "MAL", name)
sys.exit(0 if all(checks.values()) else 1)

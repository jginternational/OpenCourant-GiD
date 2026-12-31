#!/usr/bin/env python3
"""Ejecuta el ejemplo de docs/guia.md: el tubo dibujado y mallado en GiD. Uso: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_guia.py [CARPETA]

La malla no es la de genera_tubo.py (otro orden de elementos), asi que el resultado puede separarse hasta un 15 %
de las referencias (docs/fase0_windows.md).
"""
import contextlib, os, re, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from monta_tubo import AYUDAS
from referencias import TUBO, valores_tubo
from vtk2gid import read_vtk

if not os.environ.get("OC"):
    sys.exit("define OC con la carpeta de OpenCourant")
if len(sys.argv) > 1:
    base = Path(sys.argv[1]).resolve()
    shutil.rmtree(base / "guia.gid", ignore_errors=True)   # solo el modelo que crea este test
    base.mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(base))
else:
    folder = tempfile.TemporaryDirectory()

with folder as d:
    model = Path(d, "guia.gid")
    rows = run_tcl(AYUDAS + f"""
foreach {{x y}} {{0 0 80 0 80 80 0 80}} {{ GiD_Geometry create point append Layer0 $x $y 1 }}
foreach {{p q}} {{1 2 2 3 3 4 4 1}} {{ GiD_Geometry create line append stline Layer0 $p $q }}
GiD_Process Mescape Utilities Copy Lines DoExtrude Surfaces MaintainLayers Translation FNoJoin 0,0,0 FNoJoin 0,0,240 1:4 escape Mescape
puts $log "geometria|[GiD_Info Geometry NumSurfaces]|[GiD_Info Geometry NumLines]"
set verticales [list]; set horizontales [list]; set arriba [list]
foreach l [GiD_Geometry list line] {{
  lassign [lrange [GiD_Geometry get line $l] 2 3] p q
  set za [lindex [GiD_Geometry get point $p] 3]; set zb [lindex [GiD_Geometry get point $q] 3]
  if {{ $za != $zb }} {{ lappend verticales $l }} else {{ lappend horizontales $l; if {{ $za > 200 }} {{ lappend arriba $l }} }}
}}
GiD_Groups create tubo; GiD_Groups create extremo
GiD_EntitiesGroups assign tubo surfaces [GiD_Geometry list surface]
GiD_EntitiesGroups assign extremo lines $arriba
Asigna parts tubo surface
Asigna velocidad tubo surface vz -10 m/s
Asigna masa extremo line valor 100 kg
Asigna pared tubo surface distancia 2 mm
GiD_Process Mescape Meshing ElemType Quadrilateral [GiD_Geometry list surface] escape
GiD_Process Mescape Meshing Structured Surfaces {{*}}[GiD_Geometry list surface] escape 10 {{*}}$horizontales escape 30 {{*}}$verticales escape escape
GiD_Process Mescape Files SaveAs {{{model.as_posix()}}} escape
GiD_Process Mescape Meshing Generate 8 MeshingParametersFrom=Preferences Mescape
puts $log "malla|[GiD_Info Mesh NumNodes]|[GiD_Info Mesh NumElements Quadrilateral]|[GiD_Info Mesh NumElements]"
GiD_Process Mescape Files Save
GiD_Process Mescape Utilities Calculate escape
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 500 }}
GiD_Process Mescape Postprocess escape
puts $log "pasos|[llength [GiD_Info postprocess get all_steps OpenCourant]]"
""", timeout=100, imagenes=False)
    print("GiD:", rows)
    out = (model / "guia_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    err = (model / "guia.err").read_text(errors="replace").strip()
    got = valores_tubo(read_vtk(sorted(model.glob("guiaA[0-9][0-9][0-9].vtk"))[-1]))

checks = {"4 superficies, 1240 nodos, 1200 cuadrilateros, 11 pasos":
              rows == [["geometria", "4", "12"], ["malla", "1240", "1200", "1200"], ["pasos", "11"]],
          "Starter: 0 errores, 0 avisos": counts == [0, 0] and not err}
for name, ref in TUBO.items():
    checks[f"{name}: {got[name]:.4g} (referencia {ref}, margen 15 %)"] = abs(got[name] - ref) <= 0.15 * ref
for name, ok in checks.items():
    print("ok " if ok else "MAL", name)
sys.exit(0 if all(checks.values()) else 1)

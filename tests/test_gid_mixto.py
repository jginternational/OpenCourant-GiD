#!/usr/bin/env python3
"""vtk2gid.py con barras, laminas y solidos mezclados (VTK sintetico, no sale del solver), leido en GiD.

Uso: GID=<carpeta de GiD> python tests/test_gid_mixto.py
"""
import sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
import vtk2gid
from gid_offscreen import run_tcl

PTS = [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1),(2,0,0),(2,1,0),(0,0,2),(3,0,0)]
CELLS = [(12, range(8)), (10, (4,5,7,10)), (9, (1,8,9,2)), (5, (1,8,5)), (3, (8,11))]


def write_vtk(path, t):
    out = ["# vtk DataFile Version 3.0", "mixto", "ASCII", "DATASET UNSTRUCTURED_GRID", "FIELD FieldData 1",
           "TIME 1 1 double", t, f"POINTS {len(PTS)} float"] + ["%g %g %g" % p for p in PTS]
    out += [f"CELLS {len(CELLS)} {sum(len(c) + 1 for _, c in CELLS)}"] + [" ".join(map(str, [len(c), *c])) for _, c in CELLS]
    out += [f"CELL_TYPES {len(CELLS)}"] + [k for k, _ in CELLS]
    out += [f"POINT_DATA {len(PTS)}", "SCALARS NODE_ID int 1", "LOOKUP_TABLE default"] + list(range(1, len(PTS) + 1))
    out += ["VECTORS Displacement float"] + [f"0 0 {t * 0.1}"] * len(PTS) + [f"CELL_DATA {len(CELLS)}"]
    for name, v in {"ELEMENT_ID": [1,2,3,4,5], "PART_ID": [1,2,3,4,5], "1DELEM_F": [0,0,0,0,5+t],
                    "2DELEM_VM": [0,0,3+t,4+t,0], "3DELEM_VM": [1+t,2+t,0,0,0]}.items():
        out += [f"SCALARS {name} float 1", "LOOKUP_TABLE default"] + v
    path.write_text("\n".join(map(str, out)) + "\n")


with tempfile.TemporaryDirectory() as d:
    paths = [Path(d, f"M{t}.vtk") for t in (0, 1)]
    for t, p in enumerate(paths):
        write_vtk(p, t)
    vtk2gid.main(str(Path(d, "M")), paths)
    rows = run_tcl(f"""
GiD_Process Mescape Postprocess escape escape escape escape
GiD_Process Mescape Files Read {{{Path(d, 'M').as_posix()}.post.res}} escape
foreach type {{Line Triangle Quadrilateral Tetrahedra Hexahedra}} {{ puts $log "$type|[GiD_Info Mesh -post NumElements $type]" }}
GiD_Process Mescape Results AnalysisSel OpenCourant [lindex [GiD_Info postprocess get all_steps OpenCourant] end] escape escape
puts $log "resultados|[GiD_Info postprocess get cur_results_list contour_fill]"
foreach field {{1DELEM_F 2DELEM_VM 3DELEM_VM}} {{
  GiD_Process Mescape Results ContourFill $field $field escape
  puts $log "[GiD_Info postprocess get cur_result]|[GiD_Info postprocess get cur_contour_limits]"
}}""")

expected = [[t, "1"] for t in ("Line", "Triangle", "Quadrilateral", "Tetrahedra", "Hexahedra")]
expected += [["resultados", "1DELEM_F 2DELEM_VM 3DELEM_VM Displacement"],
             ["1DELEM_F", "6 6"], ["2DELEM_VM", "4 5"], ["3DELEM_VM", "2 3"]]
for got, want in zip(rows, expected):
    print("ok " if got == want else "MAL", got, "" if got == want else f"(esperado {want})")
sys.exit(0 if rows == expected else 1)

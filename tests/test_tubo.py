#!/usr/bin/env python3
"""Regresion de la cadena completa. Uso: OC=/ruta/a/OpenCourant python3 tests/test_tubo.py"""
import subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from vtk2gid import read_vtk

with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, root / "referencia/genera_tubo.py"], cwd=d, check=True)
    subprocess.run([root / "tools/run_case.sh", "TUBE"], cwd=d, check=True, stdout=subprocess.DEVNULL)
    last = read_vtk(f"{d}/TUBEA011.vtk")
    nid = last["scalars"]["NODE_ID"][1]
    disp = last["vectors"]["Displacement"][1]
    got = {
        "max |dz| (mm)": max(abs(disp[3*p+2]) for p in range(len(nid)) if nid[p] > 0),
        "max def. plastica": max(last["scalars"]["2DELEM_Plastic_Strain"][1]),
        "max von Mises (GPa)": max(last["scalars"]["2DELEM_Von_Mises"][1]),
    }
    assert Path(d, "TUBE.post.res").stat().st_size > 0

expected = {"max |dz| (mm)": 70.33, "max def. plastica": 0.873, "max von Mises (GPa)": 0.475}
bad = False
for name, ref in expected.items():
    ok = abs(got[name] - ref) <= 0.02 * ref
    bad |= not ok
    print(f"{'ok ' if ok else 'MAL'} {name}: {got[name]:.4g} (referencia {ref})")
sys.exit(1 if bad else 0)

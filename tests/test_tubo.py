#!/usr/bin/env python3
"""Regresion de la cadena completa. Uso: python3 tests/test_tubo.py [CARPETA]   (con la variable OC definida)

Con CARPETA, los ficheros del calculo se conservan ahi; si no, van a una carpeta temporal.

En Windows usa tools/run_case.py; en Linux, tools/run_case.sh.
"""
import contextlib, re, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from vtk2gid import read_vtk

if len(sys.argv) > 1:
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(Path(sys.argv[1]).resolve()))
else:
    folder = tempfile.TemporaryDirectory()
with folder as d:
    subprocess.run([sys.executable, root / "referencia/genera_tubo.py"], cwd=d, check=True)
    runner = [sys.executable, root / "tools/run_case.py"] if sys.platform == "win32" else [root / "tools/run_case.sh"]
    subprocess.run(runner + ["TUBE"], cwd=d, check=True, stdout=subprocess.DEVNULL)
    listing = Path(d, "TUBE_0000.out").read_text(encoding="utf-8", errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", listing, re.M)[1]) for k in ("ERROR", "WARNING")]
    steps = len(list(Path(d).glob("TUBEA[0-9][0-9][0-9].vtk")))
    last = read_vtk(f"{d}/TUBEA011.vtk")
    nid = last["scalars"]["NODE_ID"][1]
    disp = last["vectors"]["Displacement"][1]
    got = {
        "max |dz| (mm)": max(abs(disp[3*p+2]) for p in range(len(nid)) if nid[p] > 0),
        "max def. plastica": max(last["scalars"]["2DELEM_Plastic_Strain"][1]),
        "max von Mises (GPa)": max(last["scalars"]["2DELEM_Von_Mises"][1]),
    }
    assert Path(d, "TUBE.post.res").stat().st_size > 0

# Referencias por plataforma: el tubo perfecto pandea segun el redondeo y cada compilacion da su valor.
# linux: latest-20261005. win32: identico con latest-20261005 y latest-20261011. Ver docs/fase0_windows.md
expected = {
    "linux": {"max |dz| (mm)": 70.33, "max def. plastica": 0.873, "max von Mises (GPa)": 0.475},
    "win32": {"max |dz| (mm)": 72.44, "max def. plastica": 0.8941, "max von Mises (GPa)": 0.506},
}[sys.platform]
bad = counts != [0, 0] or steps != 11
print(f"{'MAL' if bad else 'ok '} Starter: {counts[0]} errores, {counts[1]} avisos; {steps} pasos (referencia 11)")
for name, ref in expected.items():
    ok = abs(got[name] - ref) <= 0.02 * ref
    bad |= not ok
    print(f"{'ok ' if ok else 'MAL'} {name}: {got[name]:.4g} (referencia {ref})")
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Regresion de la cadena completa. Uso: python3 tests/test_tubo.py [CARPETA]   (con la variable OC definida)

Con CARPETA, los ficheros del calculo se conservan ahi; si no, van a una carpeta temporal.

En Windows usa opencourant.gid/tools/run_case.py; en Linux, tools/run_case.sh.
"""
import contextlib, re, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from referencias import TUBO, valores_tubo
from vtk2gid import read_vtk

if len(sys.argv) > 1:
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(Path(sys.argv[1]).resolve()))
else:
    folder = tempfile.TemporaryDirectory()
with folder as d:
    subprocess.run([sys.executable, root / "referencia/genera_tubo.py"], cwd=d, check=True)
    runner = [sys.executable, root / "opencourant.gid/tools/run_case.py"] if sys.platform == "win32" else [root / "tools/run_case.sh"]
    subprocess.run(runner + ["TUBE"], cwd=d, check=True, stdout=subprocess.DEVNULL)
    listing = Path(d, "TUBE_0000.out").read_text(encoding="utf-8", errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", listing, re.M)[1]) for k in ("ERROR", "WARNING")]
    steps = len(list(Path(d).glob("TUBEA[0-9][0-9][0-9].vtk")))
    last = read_vtk(f"{d}/TUBEA011.vtk")
    got = valores_tubo(last)
    assert Path(d, "TUBE.post.res").stat().st_size > 0

bad = counts != [0, 0] or steps != 11
print(f"{'MAL' if bad else 'ok '} Starter: {counts[0]} errores, {counts[1]} avisos; {steps} pasos (referencia 11)")
for name, ref in TUBO.items():
    ok = abs(got[name] - ref) <= 0.02 * ref
    bad |= not ok
    print(f"{'ok ' if ok else 'MAL'} {name}: {got[name]:.4g} (referencia {ref})")
sys.exit(1 if bad else 0)

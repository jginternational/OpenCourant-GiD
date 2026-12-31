#!/usr/bin/env python3
"""Lanzador sin GiD: run_case.py y, en Linux, opencourant.unix.bat con los argumentos que pasa GiD.

Uso: OC=<OpenCourant> python3 tests/test_lanzador.py
Rutas y modelo con espacios y acentos. Compara con las referencias de test_tubo.py y con tools/run_case.sh.
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from referencias import TUBO, valores_tubo
from vtk2gid import read_vtk

oc = os.environ.get("OC") or sys.exit("define OC con la carpeta de OpenCourant")
bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "MAL", name, "" if ok else detail)


with tempfile.TemporaryDirectory() as d:
    pt = Path(d, "tipos de problema/opencourant.gid")
    shutil.copytree(root / "opencourant.gid", pt)
    model = Path(d, "mi modelo ñ.gid")
    model.mkdir()
    subprocess.run([sys.executable, root / "referencia/genera_tubo.py"], cwd=model, check=True, stdout=subprocess.DEVNULL)
    env = {k: v for k, v in os.environ.items() if k not in ("OC", "OMP_NUM_THREADS")}   # como GiD: todo va en argumentos
    name = "mi modelo ñ"

    def launch(carpeta):
        if sys.platform == "win32":
            cmd = [sys.executable, "-E", pt / "tools/run_case.py", "TUBE", "--salida", name, "--oc", carpeta, "--hilos", "4"]
            r = subprocess.run(cmd, cwd=model, env=env, capture_output=True)
            (model / f"{name}.err").write_bytes(r.stderr)
            return r.returncode
        bat = pt / "opencourant.unix.bat"
        check("el .unix.bat es ejecutable", os.access(bat, os.X_OK))
        return subprocess.run([bat, name, model, pt, "/ruta/gid", sys.executable, carpeta, "4", "TUBE"], env=env).returncode

    code = launch(oc)
    err = (model / f"{name}.err").read_text(errors="replace")
    check("termina sin errores", code == 0 and not err.strip(), f"codigo {code}: {err}")
    check("escribe los resultados con el nombre del modelo", all((model / f"{name}.post.{e}").exists() for e in ("msh", "res")))
    vtks = sorted(model.glob("TUBEA[0-9][0-9][0-9].vtk"))
    check("11 pasos", len(vtks) == 11, len(vtks))
    got = valores_tubo(read_vtk(vtks[-1]))
    for k, ref in TUBO.items():
        check(f"{k}: {got[k]:.4g} (referencia {ref})", abs(got[k] - ref) <= 0.02 * ref)

    if sys.platform != "win32":
        res = (model / f"{name}.post.res").read_bytes()
        subprocess.run([root / "tools/run_case.sh", "TUBE"], cwd=model, env={**env, "OC": oc}, check=True, stdout=subprocess.DEVNULL)
        check("run_case.py y run_case.sh dan el mismo .post.res", res == (model / "TUBE.post.res").read_bytes())

    code = launch(str(Path(d, "no existe")))
    err = (model / f"{name}.err").read_text(errors="replace")
    check("carpeta de OpenCourant mala: mensaje y codigo de error", code != 0 and "revisa OC" in err, f"codigo {code}: {err}")
sys.exit(1 if bad else 0)

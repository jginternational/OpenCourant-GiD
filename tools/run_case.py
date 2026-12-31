#!/usr/bin/env python3
"""Starter -> Engine -> anim_to_vtk -> post de GiD, sin bash (equivalente a run_case.sh).

Uso: run_case.py CASO   (en la carpeta con CASO_0000.rad y CASO_0001.rad)
Variables: OC = carpeta de OpenCourant (obligatoria); OMP_NUM_THREADS = hilos (4 por defecto).
"""
import gzip
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import vtk2gid

# plataforma -> (sufijo de los ejecutables, subcarpeta de extlib)
PLATFORMS = {"win32": ("win64.exe", "win64"), "linux": ("linux64_gf", "linux64")}


def solver_env(oc, lib):
    env = dict(os.environ)
    env["RAD_CFG_PATH"] = str(oc / "hm_cfg_files")
    env["RAD_H3D_PATH"] = str(oc / "extlib/h3d/lib" / lib)
    env.setdefault("OMP_NUM_THREADS", "4")
    if sys.platform == "win32":
        env["KMP_STACKSIZE"] = "400m"
        env["KMP_AFFINITY"] = "disabled"
        var, dirs = "PATH", ["extlib/hm_reader/win64", "extlib/intelOneAPI_runtime/win64"]
    else:
        env["OMP_STACKSIZE"] = "400m"
        var, dirs = "LD_LIBRARY_PATH", ["extlib/hm_reader/linux64"]
    env[var] = os.pathsep.join([str(oc / d) for d in dirs] + [env.get(var, "")])
    return env


def read_text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace") if Path(path).exists() else ""


def run_case(case, cwd=".", oc=None):
    cwd = Path(cwd).resolve()
    oc = Path(oc or os.environ.get("OC") or sys.exit("define OC con la carpeta de OpenCourant")).resolve()
    suffix, lib = PLATFORMS[sys.platform]
    env = solver_env(oc, lib)

    def program(name):
        path = oc / "exec" / f"{name}_{suffix}"
        if not path.is_file():
            sys.exit(f"no existe {path}: revisa OC")
        return str(path)

    # restos de un calculo anterior: se mezclarian con los pasos nuevos
    for old in cwd.iterdir():
        if re.fullmatch(re.escape(case) + r"A\d{3}(\.gz|\.vtk)?", old.name):
            old.unlink()

    code = subprocess.run([program("starter"), "-i", f"{case}_0000.rad", "-np", "1"], cwd=cwd, env=env).returncode
    listing = read_text(cwd / f"{case}_0000.out")
    if code or not re.search(r"^ +0 ERROR\(S\)", listing, re.M):
        sys.exit(f"Starter con errores (codigo {code}), revisar {case}_0000.out")
    if not re.search(r"^ +0 WARNING\(S\)", listing, re.M):
        print(f"AVISO: el Starter da avisos, revisar {case}_0000.out", file=sys.stderr)

    code = subprocess.run([program("engine"), "-i", f"{case}_0001.rad"], cwd=cwd, env=env).returncode
    if code or "NORMAL TERMINATION" not in read_text(cwd / f"{case}_0001.out"):
        sys.exit(f"Engine no termino bien (codigo {code}), revisar {case}_0001.out")

    for z in cwd.glob(f"{case}A[0-9][0-9][0-9].gz"):
        z.with_suffix("").write_bytes(gzip.decompress(z.read_bytes()))
        z.unlink()
    anims = sorted(cwd.glob(f"{case}A[0-9][0-9][0-9]"))
    if not anims:
        sys.exit("el Engine no ha escrito ficheros de animacion")
    to_vtk = program("anim_to_vtk")

    def convert(anim):
        vtk = anim.with_name(anim.name + ".vtk")
        with open(vtk, "wb") as f:
            subprocess.run([to_vtk, anim.name], cwd=cwd, env=env, stdout=f, check=True)
        return str(vtk)

    with ThreadPoolExecutor(4) as pool:
        steps = list(pool.map(convert, anims))
    vtk2gid.main(str(cwd / case), steps)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    run_case(sys.argv[1])

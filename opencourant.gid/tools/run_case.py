#!/usr/bin/env python3
"""Starter -> Engine -> anim_to_vtk -> post de GiD, sin bash.

Uso: run_case.py CASO [--salida MODELO] [--oc CARPETA] [--hilos N]
Se ejecuta en la carpeta con CASO_0000.rad y CASO_0001.rad, y deja MODELO.post.msh y MODELO.post.res.
Sin --oc usa la variable OC; sin --hilos, OMP_NUM_THREADS o 4. Los errores salen por stderr (GiD los
muestra) y los avisos del Starter quedan en MODELO.warn.
"""
import argparse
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


def solver_env(oc, lib, hilos=None):
    env = dict(os.environ)
    env["RAD_CFG_PATH"] = str(oc / "hm_cfg_files")
    env["RAD_H3D_PATH"] = str(oc / "extlib/h3d/lib" / lib)
    if hilos:
        env["OMP_NUM_THREADS"] = str(hilos)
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


def run_case(case, salida=None, oc=None, hilos=None):
    cwd = Path.cwd()
    salida = salida or case
    oc = Path(oc or os.environ.get("OC") or sys.exit("define OC con la carpeta de OpenCourant")).resolve()
    suffix, lib = PLATFORMS[sys.platform]
    env = solver_env(oc, lib, hilos)

    def program(name):
        path = oc / "exec" / f"{name}_{suffix}"
        if not path.is_file():
            sys.exit(f"no existe {path}: revisa OC")
        return str(path)

    # restos de un calculo anterior: se mezclarian con los pasos nuevos
    for old in cwd.iterdir():
        if re.fullmatch(re.escape(case) + r"A\d{3}(\.gz|\.vtk)?", old.name):
            old.unlink()
    for name in (f"{salida}.post.msh", f"{salida}.post.res", f"{salida}.warn", f"{case}_0000.out", f"{case}_0001.out"):
        (cwd / name).unlink(missing_ok=True)

    # stderr del solver a stdout: GiD toma por error cualquier cosa que llegue a stderr
    def solve(name, *args):
        sys.stdout.flush()
        return subprocess.run([program(name), *args], cwd=cwd, env=env, stderr=subprocess.STDOUT).returncode

    code = solve("starter", "-i", f"{case}_0000.rad", "-np", "1")
    listing = read_text(cwd / f"{case}_0000.out")
    if code or not re.search(r"^ +0 ERROR\(S\)", listing, re.M):
        sys.exit(f"Starter con errores (codigo {code}), revisar {case}_0000.out")
    if not re.search(r"^ +0 WARNING\(S\)", listing, re.M):
        msg = f"El Starter da avisos: revisar {case}_0000.out"
        print("AVISO:", msg)
        (cwd / f"{salida}.warn").write_text(msg + "\n", encoding="utf-8")

    code = solve("engine", "-i", f"{case}_0001.rad")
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
    vtk2gid.main(str(cwd / salida), steps)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("caso")
    parser.add_argument("--salida")
    parser.add_argument("--oc")
    parser.add_argument("--hilos", type=int)
    a = parser.parse_args()
    run_case(a.caso, a.salida, a.oc, a.hilos)

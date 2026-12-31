#!/usr/bin/env python3
"""Starter -> Engine -> anim_to_vtk -> GiD post files, without bash.

Usage: run_case.py CASE [--output MODEL] [--oc FOLDER] [--threads N]
Runs in the folder with CASE_0000.rad and CASE_0001.rad, and leaves MODEL.post.msh, MODEL.post.res and MODEL.grf (curves).
Without --oc it uses OPENCOURANT_FOLDER (set by the problemtype) or OC; without --threads, OMP_NUM_THREADS or 4.
Errors go to stderr (GiD shows them) and warnings are left in MODEL.warn.
"""
import argparse
import gzip
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import th2grf
import vtk2gid

# platform -> (executable suffix, extlib subfolder)
PLATFORMS = {"win32": ("win64.exe", "win64"), "linux": ("linux64_gf", "linux64")}

# error of the energy balance, in %, from which the user is warned
ENERGY_LIMIT = 10


def solver_env(oc, lib, threads=None):
    env = dict(os.environ)
    env["RAD_CFG_PATH"] = str(oc / "hm_cfg_files")
    env["RAD_H3D_PATH"] = str(oc / "extlib/h3d/lib" / lib)
    if threads:
        env["OMP_NUM_THREADS"] = str(threads)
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


def run_case(case, output=None, oc=None, threads=None):
    cwd = Path.cwd()
    output = output or case
    oc = Path(oc or os.environ.get("OPENCOURANT_FOLDER") or os.environ.get("OC") or sys.exit("set OC to the OpenCourant folder")).resolve()
    suffix, lib = PLATFORMS[sys.platform]
    env = solver_env(oc, lib, threads)

    def program(name):
        path = oc / "exec" / f"{name}_{suffix}"
        if not path.is_file():
            sys.exit(f"{path} does not exist: check OC")
        return str(path)

    # leftovers from a previous run: they would mix with the new steps
    for old in cwd.iterdir():
        if re.fullmatch(re.escape(case) + r"A\d{3}(\.gz|\.vtk)?", old.name):
            old.unlink()
    for name in (f"{output}.post.msh", f"{output}.post.res", f"{output}.grf", f"{output}.warn", f"{case}T01.csv", f"{case}_0000.out", f"{case}_0001.out"):
        (cwd / name).unlink(missing_ok=True)

    # GiD shows this file when the run ends
    def warn(msg):
        print("WARNING:", msg)
        with open(cwd / f"{output}.warn", "a", encoding="utf-8") as f:
            f.write(msg + "\n")

    # solver stderr to stdout: GiD treats anything on stderr as an error
    def solve(name, *args):
        sys.stdout.flush()
        return subprocess.run([program(name), *args], cwd=cwd, env=env, stderr=subprocess.STDOUT).returncode

    code = solve("starter", "-i", f"{case}_0000.rad", "-np", "1")
    listing = read_text(cwd / f"{case}_0000.out")
    if code or not re.search(r"^ +0 ERROR\(S\)", listing, re.M):
        sys.exit(f"The Starter reported errors (code {code}): see {case}_0000.out")
    if not re.search(r"^ +0 WARNING\(S\)", listing, re.M):
        warn(f"The Starter gave warnings: see {case}_0000.out")

    code = solve("engine", "-i", f"{case}_0001.rad")
    if code or "NORMAL TERMINATION" not in read_text(cwd / f"{case}_0001.out"):
        sys.exit(f"The Engine did not finish properly (code {code}): see {case}_0001.out")

    for z in cwd.glob(f"{case}A[0-9][0-9][0-9].gz"):
        z.with_suffix("").write_bytes(gzip.decompress(z.read_bytes()))
        z.unlink()
    anims = sorted(cwd.glob(f"{case}A[0-9][0-9][0-9]"))
    if not anims:
        sys.exit("the Engine wrote no animation files")
    to_vtk = program("anim_to_vtk")

    def convert(anim):
        vtk = anim.with_name(anim.name + ".vtk")
        with open(vtk, "wb") as f:
            subprocess.run([to_vtk, anim.name], cwd=cwd, env=env, stdout=f, check=True)
        return str(vtk)

    with ThreadPoolExecutor(4) as pool:
        steps = list(pool.map(convert, anims))
    vtk2gid.main(str(cwd / output), steps)

    # the results are already there: a problem with the curves must not lose them
    try:
        subprocess.run([program("th_to_csv"), f"{case}T01"], cwd=cwd, env=env, stdout=subprocess.DEVNULL, check=True)
        error = th2grf.main(case, output)
        if abs(error) > ENERGY_LIMIT:
            warn(f"The energy balance is off by {error:.0f}%: check the mesh, the contacts and the time step before using the results")
    except (Exception, SystemExit) as e:
        warn(f"The curves over time could not be read: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("case")
    parser.add_argument("--output")
    parser.add_argument("--oc")
    parser.add_argument("--threads", type=int)
    a = parser.parse_args()
    run_case(a.case, a.output, a.oc, a.threads)

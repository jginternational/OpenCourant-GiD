#!/usr/bin/env python3
"""Launcher without GiD: run_case.py and, on Linux, opencourant.unix.bat with the arguments GiD passes.

Usage: OC=<OpenCourant> python3 tests/test_launcher.py
Paths and model with spaces and accents. Compares with the references of test_tube.py and with tools/run_case.sh.
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from references import TUBE_REF, tube_values
from vtk2gid import read_vtk

oc = os.environ.get("OC") or sys.exit("set OC to the OpenCourant folder")
bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail)


with tempfile.TemporaryDirectory() as d:
    pt = Path(d, "problem types ñ/opencourant.gid")
    shutil.copytree(root / "opencourant.gid", pt)
    model = Path(d, "my model ñ.gid")
    model.mkdir()
    subprocess.run([sys.executable, root / "reference/make_tube.py"], cwd=model, check=True, stdout=subprocess.DEVNULL)
    env = {k: v for k, v in os.environ.items() if k not in ("OC", "OMP_NUM_THREADS")}   # like GiD: everything is passed as arguments
    name = "my model ñ"

    def launch(folder):
        if sys.platform == "win32":
            cmd = [sys.executable, "-E", pt / "tools/run_case.py", "TUBE", "--output", name, "--oc", folder, "--threads", "4"]
            r = subprocess.run(cmd, cwd=model, env=env, capture_output=True)
            (model / f"{name}.err").write_bytes(r.stderr)
            return r.returncode
        bat = pt / "opencourant.unix.bat"
        check("the .unix.bat is executable", os.access(bat, os.X_OK))
        return subprocess.run([bat, name, model, pt, "/path/gid"], env={
            **env, "OPENCOURANT_PYTHON": sys.executable, "OPENCOURANT_FOLDER": folder, "OPENCOURANT_THREADS": "4", "OPENCOURANT_CASE": "TUBE"}).returncode

    code = launch(oc)
    err = (model / f"{name}.err").read_text(errors="replace")
    check("finishes without errors", code == 0 and not err.strip(), f"code {code}: {err}")
    check("writes the results with the model name", all((model / f"{name}.post.{e}").exists() for e in ("msh", "res")))
    vtks = sorted(model.glob("TUBEA[0-9][0-9][0-9].vtk"))
    check("11 steps", len(vtks) == 11, len(vtks))
    got = tube_values(read_vtk(vtks[-1]))
    for k, ref in TUBE_REF.items():
        check(f"{k}: {got[k]:.4g} (reference {ref})", abs(got[k] - ref) <= 0.02 * ref)

    if sys.platform != "win32":
        res = (model / f"{name}.post.res").read_bytes()
        subprocess.run([root / "tools/run_case.sh", "TUBE"], cwd=model, env={**env, "OC": oc}, check=True, stdout=subprocess.DEVNULL)
        check("run_case.py and run_case.sh give the same .post.res", res == (model / "TUBE.post.res").read_bytes())

    code = launch(str(Path(d, "missing")))
    err = (model / f"{name}.err").read_text(errors="replace")
    check("bad OpenCourant folder: message and error code", code != 0 and "check OC" in err, f"code {code}: {err}")
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Builds each example of the OpenCourant menu in GiD, runs it and checks its results.

Usage: GID=<GiD> OC=<OpenCourant> python tests/test_examples.py [Tube] [Bar] [Ball] [--keep FOLDER]

  Tube   the example of docs/guide.md. Its mesh is not the one of make_tube.py (different element order), so the result may
         differ by up to 15% from the references (docs/phase0_windows.md)
  Bar    exact solution: uniaxial stress with Johnson-Cook hardening
  Ball   no exact solution: the plate stops the ball, which stays rigid, rebounds with less energy and does not go through
"""
import argparse, contextlib, math, os, re, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import HELPERS
from references import TUBE_REF, tube_values
from vtk2gid import read_vtk

bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail, flush=True)


def near(name, value, exact, tol):
    check(f"{name}: {value:.5g} (exact {exact:.5g})", abs(value - exact) <= tol * abs(exact))


def tube(frames, info):
    check("tube: 1240 nodes, 1200 quadrilaterals, 11 steps", info["mesh"] == ["1240", "1200"] and info["steps"] == ["11"], info)
    got = tube_values(frames[-1])
    for name, ref in TUBE_REF.items():
        check(f"tube: {name}: {got[name]:.4g} (reference {ref}, margin 15%)", abs(got[name] - ref) <= 0.15 * ref)


def bar(frames, info):
    v = frames[-1]
    t, u = v["time"], v["vectors"]["Displacement"][1]
    pulled = 2 * (t - 0.1)   # the velocity rises from 0 to 2 mm/ms in 0.2 ms
    near("bar: end displacement (mm)", max(u[2::3]), pulled, 0.01)
    strain = math.log(1 + pulled / 40)
    low, high = 0, strain
    for _ in range(60):      # plastic strain p: E (strain - p) = a + b p^n
        p = (low + high) / 2
        low, high = (p, high) if 210 * (strain - p) > 0.25 + 0.35 * p ** 0.5 else (low, p)
    real = [c for c, i in enumerate(v["scalars"]["ELEMENT_ID"][1]) if i > 0]
    for name, field, exact in (("von Mises (GPa)", "3DELEM_Von_Mises", 0.25 + 0.35 * p ** 0.5),
                               ("plastic strain", "3DELEM_Plastic_Strain", p)):
        x = [v["scalars"][field][1][c] for c in real]
        near(f"bar: minimum {name}", min(x), exact, 0.02)
        near(f"bar: maximum {name}", max(x), exact, 0.02)


def ball(frames, info):
    first = frames[0]["points"]
    part = frames[0]["scalars"]["PART_ID"][1]
    plate, body = ({n for c, p in enumerate(part) if p == k and frames[0]["scalars"]["ELEMENT_ID"][1][c] > 0
                    for n in frames[0]["cells"][c]} for k in (1, 2))
    centre = min(plate, key=lambda n: math.hypot(first[3 * n], first[3 * n + 1]))
    bottom = min(body, key=lambda n: first[3 * n + 2])
    z = lambda v, n: v["points"][3 * n + 2]
    speed = [sum(v["vectors"]["Velocity"][1][3 * n + 2] for n in body) / len(body) for v in frames]
    check(f"ball: it arrives at {speed[0]:.4g} mm/ms", abs(speed[0] + 20) < 0.01)
    check(f"ball: it rebounds at {speed[-1]:.4g} mm/ms", 0 < speed[-1] < 20)
    gap = min(z(v, bottom) - z(v, centre) for v in frames)
    check(f"ball: it stops at the surface of the plate: {gap:.4g} mm from its mid-surface (half thickness 1)", abs(gap - 1) < 0.05)
    sag = -min(z(v, centre) for v in frames)
    check(f"ball: the plate sinks {sag:.3g} mm", 1 < sag < 20)
    size = [max(z(v, n) for n in body) - min(z(v, n) for n in body) for v in frames]
    check(f"ball: it stays rigid: height between {min(size):.4f} and {max(size):.4f} mm", max(size) - min(size) < 0.05)
    edge = [n for n in plate if max(abs(first[3 * n]), abs(first[3 * n + 1])) > 99.9]
    moved = max(abs(x) for n in edge for x in frames[-1]["vectors"]["Displacement"][1][3 * n:3 * n + 3])
    check(f"ball: the edges do not move: {moved:.2g} mm", len(edge) == 160 and moved < 1e-6)


CHECKS = {"Tube": tube, "Bar": bar, "Ball": ball}


def run(name, d):
    model = Path(d, f"{name} example.gid")
    shutil.rmtree(model, ignore_errors=True)   # only the model this test creates
    case = f"{name}_example"
    rows = run_tcl(HELPERS + f"""
# something in the model, to check that the example starts from a new one
GiD_Geometry create point append Layer0 5 5 5
OpenCourant::Examples::Open {name}
puts $log "problemtype|[GiD_Info Project ProblemType]"
puts $log "names|[join [dict values $::OpenCourant::Examples::models]]"
puts $log "mesh|[GiD_Info Mesh NumNodes]|[GiD_Info Mesh NumElements]"
GiD_Process Mescape Files SaveAs {{{model.as_posix()}}} escape
GiD_Process Mescape Utilities Calculate escape
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 300 }}
GiD_Process Mescape Postprocess escape
puts $log "steps|[llength [GiD_Info postprocess get all_steps OpenCourant]]"
""", timeout=100, images=False)
    info = {r[0]: r[1:] for r in rows}
    check(f"{name}: it is in the menu", name in info["names"][0].split(), info["names"])
    out = (model / f"{case}_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    err = (model / f"{name} example.err").read_text(errors="replace").strip()
    check(f"{name}: {info['mesh'][0]} nodes, {info['mesh'][1]} elements, 0 errors, 0 warnings", counts == [0, 0] and not err,
          f"{counts} {err}\n" + "\n".join(l for l in out.splitlines() if "WARNING ID" in l or "ERROR ID" in l))
    CHECKS[name]([read_vtk(p) for p in sorted(model.glob(f"{case}A[0-9][0-9][0-9].vtk"))], info)


parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("examples", nargs="*", help="by default, all of them")
parser.add_argument("--keep", metavar="FOLDER", help="keep the models there")
a = parser.parse_args()
if not os.environ.get("OC"):
    sys.exit("set OC to the OpenCourant folder")
if a.keep:
    Path(a.keep).mkdir(parents=True, exist_ok=True)
with contextlib.nullcontext(str(Path(a.keep).resolve())) if a.keep else tempfile.TemporaryDirectory() as d:
    for name in a.examples or CHECKS:
        run(name, d)
sys.exit(1 if bad else 0)

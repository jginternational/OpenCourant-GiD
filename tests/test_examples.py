#!/usr/bin/env python3
"""Builds each example of the OpenCourant menu in GiD, runs it and checks its results.

Usage: GID=<GiD> OC=<OpenCourant> python tests/test_examples.py [NAMES] [--keep FOLDER]

  Tube   the example of docs/guide.md. Its mesh is not the one of make_tube.py (different element order), so the result may
         differ by up to 15% from the references (docs/phase0_windows.md)
  Bar    exact solution: uniaxial stress with Johnson-Cook hardening
  Ball   no exact solution: the plate stops the ball, which stays rigid, rebounds with less energy and does not go through
  Frame  exact solution: sway of a portal frame with fixed feet
  Springs  exact solution: damped oscillation of a mass on springs
  Pulse  no exact solution: the plate keeps a dent, on the side the pressure pushes to
  Break  no exact solution: the ball goes through, and elements of the plate disappear
In all of them, the energy balance and the curves over time are checked too
"""
import argparse, contextlib, math, os, re, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import HELPERS
from references import TUBE_REF, tube_values
from th2grf import energy_balance, graph_sets, read_histories
from vtk2gid import broken, read_vtk

bad = 0
LIMIT = {"Break": 3}   # largest energy error, in % (1 in the others)


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail, flush=True)


def near(name, value, exact, tol):
    check(f"{name}: {value:.5g} (exact {exact:.5g})", abs(value - exact) <= tol * abs(exact))


def curve(sets, group, name):
    return next((t, v) for g, t, v in sets[group][2] if g == name)


def force(sets, group, name, at):
    """value of a curve at a time, by linear interpolation"""
    t, v = curve(sets, group, name)
    at = min(at, t[-1])
    k = next(k for k in range(1, len(t)) if t[k] >= at)
    return v[k - 1] + (v[k] - v[k - 1]) * (at - t[k - 1]) / (t[k] - t[k - 1])


def area(sets, group, name):
    t, v = curve(sets, group, name)
    return sum((v[k] + v[k - 1]) / 2 * (t[k] - t[k - 1]) for k in range(1, len(t)))


def tube(frames, info, sets):
    check("tube: 1240 nodes, 1200 quadrilaterals, 11 steps", info["mesh"] == ["1240", "1200"] and info["steps"] == ["11"], info)
    got = tube_values(frames[-1])
    for name, ref in TUBE_REF.items():
        check(f"tube: {name}: {got[name]:.4g} (reference {ref}, margin 15%)", abs(got[name] - ref) <= 0.15 * ref)
    # the wall takes the momentum the tube loses: 10 m/s of 100 kg, and of the tube itself
    m = info["mass"]
    lost = m * 10 + info["momentum"][-1]
    near("tube: impulse of the wall (kN ms)", abs(area(sets, "Wall forces", "tube Z")), abs(lost), 0.02)


def bar(frames, info, sets):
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
    # true stress by the area of now, which shrinks with the plastic strain (and a little with the elastic one)
    s = 0.25 + 0.35 * p ** 0.5
    near("bar: reaction force (kN)", force(sets, "Reaction forces", "end Z", t), s * 100 * math.exp(-p - 0.6 * s / 210), 0.02)


def ball(frames, info, sets):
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
    t, v = curve(sets, "Velocities", "ball Z")
    near("ball: final velocity in the curve (mm/ms)", v[-1], speed[-1], 0.02)
    mass = 7.8e-6 * info["volume"]
    near("ball: impulse of the contact (kN ms)", abs(area(sets, "Contact forces", "ball_surface Z")), mass * (v[-1] - v[0]), 0.02)


def frame(frames, info, sets):
    inertia = math.pi * (60**4 - 54**4) / 64
    k = 1000 / 1500   # inertia of the beam over that of the column, by height over span
    sway = 5 * 1000**3 / (12 * 210 * inertia) * (3 * k + 2) / (6 * k + 1)
    t, u = curve(sets, "Displacements", "corner X")
    rest = [x for x, y in zip(u, t) if y > 205]
    near("frame: mean sway after loading (mm)", sum(rest) / len(rest), sway, 0.02)
    check(f"frame: it hardly vibrates: {min(rest):.4g} to {max(rest):.4g} mm", max(rest) - min(rest) < 0.1 * sway)
    t, r = curve(sets, "Reaction forces", "feet X")
    rest = [x for x, y in zip(r, t) if y > 205]
    near("frame: reaction of the feet (kN)", sum(rest) / len(rest), -5, 0.02)


def springs(frames, info, sets):
    mass, k, c = 7.8 + 4 * 0.0005, 4 * 0.005, 4 * 0.01   # half of the mass of each spring moves
    w, z = math.sqrt(k / mass), c / (2 * math.sqrt(k * mass))
    wd = w * math.sqrt(1 - z * z)
    exact = lambda t: -7.8 * 9.81e-3 / k * (1 - math.exp(-z * w * t) * (math.cos(wd * t) + z * w / wd * math.sin(wd * t)))
    t, u = curve(sets, "Displacements", "block Z")
    off = max(abs(x - exact(y)) for x, y in zip(u, t))
    check(f"springs: the block falls {-min(u):.4g} mm and follows the exact curve within {off:.2g} mm", off < 0.05 and -min(u) > 6)
    near("springs: final force of each spring (kN)", sets["Spring forces"][2][0][2][-1], -exact(t[-1]) * 0.005, 0.05)


def pulse(frames, info, sets):
    p = [s for c, s in enumerate(frames[-1]["scalars"]["2DELEM_Plastic_Strain"][1]) if frames[-1]["scalars"]["ELEMENT_ID"][1][c] > 0]
    dent = min(frames[-1]["points"][2::3])
    check(f"pulse: the plate keeps a dent of {-dent:.3g} mm downwards", -30 < dent < -5)
    check(f"pulse: plastic strain up to {max(p):.3g}", 0.01 < max(p) < 0.3)
    # 2 MPa falling to 0 in 0.5 ms. The nodes of the edges take the pressure of a strip of half an element by themselves
    given = -0.5 * 2e-3 * 390 * 390 * 0.5
    near("pulse: impulse of the edges and momentum left (kN ms)", area(sets, "Reaction forces", "edges Z") - info["momentum"][-1], -given, 0.03)


def through(frames, info, sets):
    gone = len(broken(frames[0], frames[-1]))
    check(f"break: {gone} elements of the plate are gone", 5 < gone < 300)
    lines = info["values"]
    check(f"break: the broken elements have no value in GiD: {lines}", lines[0] - lines[1] == gone)
    t, v = curve(sets, "Velocities", "ball Z")
    check(f"break: the ball goes through and slows from 100 to {-v[-1]:.4g} m/s", 50 < -v[-1] < 99.5)
    mass = 7.8e-6 * info["volume"]
    # the solver adds up force * time step, and here the step falls to a tenth in the impact: 1.9 % too much.
    # With half the time step it is 1.0 %
    near("break: impulse of the contact (kN ms)", abs(area(sets, "Contact forces", "ball_surface Z")), mass * (v[-1] - v[0]), 0.03)


CHECKS = {"Tube": tube, "Bar": bar, "Ball": ball, "Frame": frame, "Springs": springs, "Pulse": pulse, "Break": through}


def run(name, d):
    model = Path(d, f"{name} example.gid")
    shutil.rmtree(model, ignore_errors=True)   # only the model this test creates
    case = f"{name}_example"
    return name, model, case, run_tcl(HELPERS + f"""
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
set n 0
foreach s [GiD_GraphSet list] {{ incr n [llength [GiD_Graph list $s]] }}
puts $log "curves|$n|[GiD_GraphSet current]"
""", timeout=100, images=False)


def results(name, model, case, rows):
    info = {r[0]: r[1:] for r in rows}
    check(f"{name}: it is in the menu", name in info["names"][0].split(), info["names"])
    out = (model / f"{case}_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    err = (model / f"{name} example.err").read_text(errors="replace").strip()
    check(f"{name}: {info['mesh'][0]} nodes, {info['mesh'][1]} elements, 0 errors, 0 warnings", counts == [0, 0] and not err,
          f"{counts} {err}\n" + "\n".join(l for l in out.splitlines() if "WARNING ID" in l or "ERROR ID" in l))
    times, general, cards = read_histories(case, model)
    sets = graph_sets(times, general, cards)
    error = max(energy_balance(general)[1], key=abs)
    check(f"{name}: energy balance within {error:.2g}%", abs(error) < LIMIT.get(name, 1))
    count = sum(len(s[2]) for s in sets.values())
    check(f"{name}: GiD opens its {count} curves", info["curves"] == [str(count), "Energies"], info["curves"])
    frames = [read_vtk(p) for p in sorted(model.glob(f"{case}A[0-9][0-9][0-9].vtk"))]
    info.update(mass=general["MASS"][0], momentum=general["Z-MOMENTUM"], volume=solid_volume(frames[0]))
    # values of the plastic strain of the shells in the first and last steps
    blocks = re.findall(r'Result "2DELEM_Plastic_Strain".*?Values\n(.*?)End Values', (model / f"{name} example.post.res").read_text(), re.S)
    info["values"] = [b.count("\n") for b in (blocks[0], blocks[-1])] if blocks else []
    CHECKS[name](frames, info, sets)


def solid_volume(v):
    """volume of the tetrahedra"""
    total = 0
    for cell, kind in zip(v["cells"], v["types"]):
        if kind == 10:
            a, b, c, d = ([v["points"][3 * n + k] for k in range(3)] for n in cell)
            p, q, r = ([x - y for x, y in zip(e, a)] for e in (b, c, d))
            total += abs(p[0] * (q[1] * r[2] - q[2] * r[1]) - p[1] * (q[0] * r[2] - q[2] * r[0]) + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("examples", nargs="*", help="by default, all of them")
    parser.add_argument("--keep", metavar="FOLDER", help="keep the models there")
    a = parser.parse_args()
    if not os.environ.get("OC"):
        sys.exit("set OC to the OpenCourant folder")
    if a.keep:
        Path(a.keep).mkdir(parents=True, exist_ok=True)
    with contextlib.nullcontext(str(Path(a.keep).resolve())) if a.keep else tempfile.TemporaryDirectory() as d:
        # two at a time: each one uses four threads
        with ThreadPoolExecutor(2) as pool:
            for done in pool.map(lambda name: run(name, d), a.examples or CHECKS):
                results(*done)
    sys.exit(1 if bad else 0)

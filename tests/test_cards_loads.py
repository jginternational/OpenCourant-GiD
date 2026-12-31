#!/usr/bin/env python3
"""Small cases with a known solution for the phase 4 cards: gravity, pressure, strain rate, failure, beams, springs and curves.
Usage: OC=... python tests/test_cards_loads.py [FOLDER]

In kg, mm, ms (GPa, kN). Every case must run with 0 errors and 0 warnings.
  GRAV            /GRAV                         free fall
  PRESS, PSHELL   /PLOAD on a solid and on a shell   stress = pressure, reaction = pressure * area; acceleration
  RATE            /MAT/PLAS_JOHNS, strain rate  stress = (a + b p^n) (1 + c ln(rate / reference))
  FAILSO, FAILSH, FAILBM  /FAIL/JOHNSON         the solid, shell or beam is deleted
  BEAMY, BEAMZ    /PROP/BEAM /BEAM              F L^3 / (3 E I), in both directions of the section
  SPRING          /PROP/SPRING /SPRING          mass on a spring
The curves come from /TH/NODE and /TH/SPRING, through th2grf.py
"""
import math, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from test_cards_solid import A, E, L, NZ, RHO, RUNNER, bar, bcs, f, funct, group, i, read_vtk
from th2grf import graph_sets, read_histories

a, b, n = 0.25, 0.35, 0.5
G = 9.81e-3


def deck(name, nodes, elems, props, extra, mat=None):
    """elems: list of (card, part, lines). props: list of property cards, one per part"""
    out = ["#RADIOSS STARTER", "/BEGIN", name, i(2026, 0), f("kg", "mm", "ms"), f("kg", "mm", "ms")]
    out += mat or ["/MAT/ELAST/1", "steel", f(RHO), f(E, 0.3)]
    for k, (prop, m) in enumerate(props, 1):
        out += prop + [f"/PART/{k}", f"part {k}", i(k, m, 0)]
    out += ["/NODE"] + [i(q) + f(*x) for q, *x in nodes]
    for card, part, rows in elems:
        out += [f"/{card}/{part}"] + rows
    return out + extra + ["/END"]


def solid(k=1):
    return [f"/PROP/SOLID/{k}", "solid", i(24, 0, 0, 0, 0, 0, 0, 0) + f(0), f(0, 0, 0, 0, 0), f(0, 0, 0, 0, 0), i(0, 0, 0)]


def shell(t, k=1):
    return [f"/PROP/SHELL/{k}", "shell", i(24, 0, 0, 0), f(0, 0, 0, 0, 0), i(5) + " " * 10 + f(t, 0) + " " * 10 + i(0, 1)]


def johnson(c=0.0, fail=0.0):
    m = ["/MAT/PLAS_JOHNS/1", "steel", f(RHO), f(E, 0.3) + i(0, 0) + f(0), f(a, b, n, 0, 0),
         # with strain rate, without the filter (Fsmooth, F_cut) there is a warning
         f(c, 1e-3) + i(1, 1) + f(10, 0) if c else f(0, 0, 0, 0, 0), f(0, 0, 0, 0, 0)]
    if fail:
        m += ["/FAIL/JOHNSON/1", f(fail, 0, 0, 0, 0), f(0) + i(1, 1) + f(0, 0) + " " * 10 + i(0), i(0)]
    return m


def th(card, k, title, variables, ids):
    return [f"/TH/{card}/{k}", f"{k} {title}", "".join(f"{v:<10}" for v in variables)] + ids


def cube(first=1, s=10.0):
    return [(first + 4 * k + q, x, y, k * s) for k in (0, 1) for q, (x, y) in enumerate(((0, 0), (s, 0), (s, s), (0, s)))]


def cases():
    nodes, elems, lay = bar(1, 1, 0.0)
    bricks = [("BRICK", 1, [i(*e) for e in elems])]
    side = lambda k: [r[0] for r in nodes if r[k] == 0]
    sym = group(1, "x0", side(1)) + group(2, "y0", side(2)) + group(3, "z0", lay[0]) + group(4, "end", lay[-1]) + \
        bcs(1, "100", 1) + bcs(2, "010", 2) + bcs(3, "001", 3)

    yield "GRAV", deck("GRAV", nodes, bricks, [(solid(), 1)],
                       group(1, "all", [r[0] for r in nodes]) + funct(1, (0, 1), (1, 1)) +
                       ["/GRAV/1", "gravity", i(1, "Z", 0, 0, 1) + " " * 10 + f(1, -G)] +
                       th("NODE", 1, "node", ["DX", "DY", "DZ", "VX", "VY", "VZ"], [i(1, 0) + "corner"])), 5.0

    yield "PRESS", deck("PRESS", nodes, bricks, [(solid(), 1)],
                        sym + funct(1, (0, 0), (1, 1), (2, 1)) + ["/SURF/SEG/1", "face", i(1, *lay[-1])] +
                        ["/PLOAD/1", "pressure", i(1, 1, 0, 0, 0, 0) + f(1, 0.05)] +
                        th("NODE", 1, "reaction", ["REACX", "REACY", "REACZ"], [i(q, 0) + f"n{q}" for q in lay[0]])), 1.0

    plate = [(1, 0, 0, 0), (2, 10, 0, 0), (3, 10, 10, 0), (4, 0, 10, 0)]
    yield "PSHELL", deck("PSHELL", plate, [("SHELL", 1, [i(1, 1, 2, 3, 4)])], [(shell(2.0), 1)],
                         funct(1, (0, 1), (1, 1)) + ["/SURF/SEG/1", "face", i(1, 1, 2, 3, 4)] +
                         ["/PLOAD/1", "pressure", i(1, 1, 0, 0, 0, 0) + f(1, 1e-4)], johnson()), 1.0

    c8 = cube()
    faces = lambda k, v: [r[0] for r in c8 if r[k] == v]
    pull = group(1, "x0", faces(1, 0)) + group(2, "y0", faces(2, 0)) + group(3, "z0", faces(3, 0)) + group(4, "top", faces(3, 10.0)) + \
        bcs(1, "100", 1) + bcs(2, "010", 2) + bcs(3, "001", 3) + funct(1, (0, 1), (1, 1)) + \
        ["/IMPVEL/1", "pull", i(1, "Z", 0, 0, 4, 0, 0), f(1, 1.0, 0, 0)]
    one = [("BRICK", 1, [i(1, *range(1, 9))])]
    yield "RATE", deck("RATE", c8, one, [(solid(), 1)], pull, johnson(c=0.05)), 1.0
    yield "FAILSO", deck("FAILSO", c8, one, [(solid(), 1)], pull, johnson(fail=0.05)), 1.0
    sheet = group(1, "x0", [1, 4]) + group(2, "y0", [1, 2]) + group(4, "end", [2, 3]) + bcs(1, "100", 1) + bcs(2, "010", 2) + \
        group(5, "all", [1, 2, 3, 4]) + [f"/BCS/3", "plane", "   001 111" + i(0, 5)] + funct(1, (0, 1), (1, 1)) + \
        ["/IMPVEL/1", "pull", i(1, "X", 0, 0, 4, 0, 0), f(1, 1.0, 0, 0)]
    yield "FAILSH", deck("FAILSH", plate, [("SHELL", 1, [i(1, 1, 2, 3, 4)])], [(shell(2.0), 1)], sheet, johnson(fail=0.05)), 1.0

    pulled = group(1, "root", [1]) + group(4, "end", [2]) + ["/BCS/1", "fixed", "   111 111" + i(0, 1)] + funct(1, (0, 1), (1, 1)) + \
        ["/IMPVEL/1", "pull", i(1, "X", 0, 0, 4, 0, 0), f(1, 1.0, 0, 0)]
    yield "FAILBM", deck("FAILBM", [(1, 0, 0, 0), (2, 10, 0, 0)], [("BEAM", 1, [i(1, 1, 2, 0) + f(0, 0, 1)])],
                         [(["/PROP/BEAM/1", "beam", " " * 10 + i(0), f(0, 0), f(200, 20 * 10**3 / 12, 10 * 20**3 / 12, 4577.0),
                            "   000 000" + i(0)], 1)], pulled, johnson(fail=0.05)), 1.0

    # cantilever of 200 mm along X, section of 10 (Y) x 20 (Z) mm, with the vector of the element along Z.
    # That vector is the local y axis: a load along it bends the section about z, so Izz = b h^3 / 12
    m = 10
    line = [(k + 1, 20.0 * k, 0, 0) for k in range(m + 1)]
    for name, d in (("BEAMY", "Y"), ("BEAMZ", "Z")):
        yield name, deck(name, line, [("BEAM", 1, [i(k, k, k + 1, 0) + f(0, 0, 1) for k in range(1, m + 1)])],
                         [(["/PROP/BEAM/1", "beam", " " * 10 + i(0), f(0, 0), f(200, 20 * 10**3 / 12, 10 * 20**3 / 12, 4577.0),
                            "   000 000" + i(0)], 1)],
                         group(1, "root", [1]) + group(2, "tip", [m + 1]) + ["/BCS/1", "fixed", "   111 111" + i(0, 1)] +
                         funct(1, (0, 0), (24, 1), (50, 1)) + ["/CLOAD/1", "force", i(1, d, 0, 0, 2, 0) + f(1, 1.0)] +
                         th("NODE", 1, "tip", ["DX", "DY", "DZ"], [i(m + 1, 0) + "tip"]) +
                         th("NODE", 2, "root", ["REACX", "REACY", "REACZ"], [i(1, 0) + "root"])), 30.0

    yield "SPRING", deck("SPRING", [(1, 0, 0, 0), (2, 0, 0, 50.0)], [("SPRING", 1, [i(1, 1, 2)])],
                         [(["/PROP/SPRING/1", "spring", f(1e-3) + " " * 30 + i(0, 0, 0), f(1.0, 0, 0, 0, 0),
                            i(0, 0, 0, 0, 0) + " " * 10 + f(0, 0), f(0, 0, 0, 0)], 0)],
                         group(1, "root", [1]) + group(2, "tip", [2]) + ["/BCS/1", "fixed", "   111 111" + i(0, 1)] +
                         ["/ADMAS/0/1", "mass", f(1.0) + i(2)] + funct(1, (0, 1), (1, 1)) +
                         ["/CLOAD/1", "force", i(1, "Z", 0, 0, 2, 0) + f(1, 1.0)] +
                         th("NODE", 1, "tip", ["DX", "DY", "DZ"], [i(2, 0) + "tip"]) +
                         th("SPRING", 2, "spring", ["FX", "LX"], [i(1) + " " * 10 + "spring"])), 10.0


def run(case, folder):
    name, lines, end = case
    d = Path(folder, name); d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}_0000.rad").write_text("\n".join(lines) + "\n")
    (d / f"{name}_0001.rad").write_text("\n".join(
        [f"/RUN/{name}/1", str(end * 1.001), "/VERS/2026", "/ANIM/DT", f"0.0 {end / 10}", "/ANIM/VECT/DISP", "/ANIM/VECT/VEL",
         "/ANIM/ELEM/VONM", "/ANIM/ELEM/EPSP", "/ANIM/ELEM/OFF", "/TFILE/4", str(end / 100), "/PRINT/-1000"]) + "\n")
    p = subprocess.run([sys.executable, RUNNER, name, "--threads", "1"], cwd=d, capture_output=True, text=True, errors="replace")
    listing = d / f"{name}_0000.out"
    out = listing.read_text(errors="replace") if listing.exists() else ""
    counts = [int(m[1]) if (m := re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)) else -1 for k in ("ERROR", "WARNING")]
    if p.returncode or counts != [0, 0]:
        k = [q for q, l in enumerate(out.splitlines()) if re.search(r"(ERROR|WARNING) ID", l)]
        text = "\n".join("\n".join(out.splitlines()[q:q + 6]) for q in k[:4]) + f"\n{p.stdout[-600:]}\n{p.stderr[-500:]}"
        return name, end, counts, None, None, text
    return name, end, counts, read_vtk(sorted(d.glob(f"{name}A0??.vtk"))[-1]), graph_sets(*read_histories(name, d)), ""


def checks(name, v, sets, end):
    """(what, value, exact, tolerance)"""
    curve = lambda group, graph: next((t, y) for g, t, y in sets[group][2] if g == graph)
    late = lambda group, graph, start: [y for x, y in zip(*curve(group, graph)) if x > start]
    mean = lambda y: sum(y) / len(y)
    t = v["time"]
    own = [c for c, e in enumerate(v["scalars"]["ELEMENT_ID"][1]) if e > 0]
    stress = max(max(v["scalars"][k][1][c] for c in own) for k in v["scalars"] if k.endswith("Von_Mises"))
    if name == "GRAV":
        x, u = curve("Displacements", "node Z")
        yield "fall (mm)", u[-1], -G * x[-1]**2 / 2, 0.002
        x, u = curve("Velocities", "node Z")
        yield "velocity (mm/ms)", u[-1], -G * x[-1], 0.002
    elif name == "PRESS":
        # a ramp during the whole run (mean: half), and pulling: the solver pushes along the normal
        yield "mean reaction (kN)", mean(late("Reaction forces", "reaction Z", 0)), -0.05 * A * A / 2, 0.02
    elif name == "PSHELL":
        yield "displacement along the normal (mm)", v["vectors"]["Displacement"][1][2], 1e-4 * t * t / 2 / (RHO * 2), 0.01
    elif name == "RATE":
        p = max(v["scalars"]["3DELEM_Plastic_Strain"][1])
        rate = 1 / (10 + t)   # true strain rate: 1 mm/ms over the length of now
        yield "von Mises (GPa)", stress, (a + b * p**n) * (1 + 0.05 * math.log(rate / 1e-3)), 0.01
    elif name in ("FAILSO", "FAILSH", "FAILBM"):
        yield "elements left", sum(v["scalars"]["EROSION_STATUS"][1][c] for c in own), 0, 0
        yield "stress (GPa)", stress, 0, 0
    elif name in ("BEAMY", "BEAMZ"):
        d = name[-1]
        inertia = 20 * 10**3 / 12 if d == "Y" else 10 * 20**3 / 12
        yield "deflection (mm)", mean(late("Displacements", f"tip {d}", 24)), 200**3 / (3 * E * inertia), 0.01
        yield "reaction (kN)", mean(late("Reaction forces", f"root {d}", 24)), -1, 0.01
    elif name == "SPRING":
        w = math.sqrt(1 / (1 + 0.0005))   # half of the mass of the spring moves
        x, u = curve("Displacements", "tip Z")
        yield "largest difference with 1 - cos(w t) (mm)", max(abs(y - 1 + math.cos(w * q)) for q, y in zip(x, u)), 0, 0.02
        x, u = curve("Spring forces", "spring")
        yield "largest difference in the force (kN)", max(abs(y - 1 + math.cos(w * q)) for q, y in zip(x, u)), 0, 0.02
        yield "last elongation (mm)", curve("Spring elongations", "spring")[1][-1], 1 - math.cos(w * x[-1]), 0.02


if __name__ == "__main__":
    bad = False
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(5) as pool:
        for name, end, counts, v, sets, text in pool.map(lambda c: run(c, sys.argv[1] if len(sys.argv) > 1 else tmp), cases()):
            print(f"{'BAD' if v is None else 'ok '} {name}: {counts[0]} errors, {counts[1]} warnings")
            if v is None:
                bad = True; print(text); continue
            for what, value, exact, tol in checks(name, v, sets, end):
                ok = abs(value - exact) <= tol * (abs(exact) or 1)
                bad |= not ok
                print(f"{'ok ' if ok else 'BAD'}   {what}: {value:.5g} (exact {exact:.5g})")
    sys.exit(bad)

#!/usr/bin/env python3
"""Small cases with a known solution for the solid, constraint, load, contact and rigid body cards.
Usage: OC=... python tests/test_cards_solid.py [FOLDER]

Bars of 10 x 10 x 40 mm along Z, in kg, mm, ms (GPa, kN). Every case must run with 0 errors and 0 warnings.
  brick, full, tetra  (Isolid 24 and 17)
                /MAT/ELAST /PROP/SOLID /BRICK /TETRA4 /BCS /FUNCT /IMPVEL   stress = E * strain
  force         /CLOAD                                                      stress = force / area
  rigid         /RBODY, half of the bar, pushed through its main node      u = F t^2 / (2 M)
  contact       /INTER/TYPE7 with /SURF/SEG, two equal bars                 the bars swap their velocities
"""
import re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parents[1]
RUNNER = root / "opencourant.gid/tools/run_case.py"
sys.path.insert(0, str(RUNNER.parent))
from vtk2gid import read_vtk

i = lambda *v: "".join(f"{x:>10}" for x in v)
f = lambda *v: "".join(f"{x:>20}" for x in v)
A, L, NZ = 10.0, 40.0, 8
RHO, E = 7.8e-6, 210.0
# six tetrahedra around the diagonal 0-6 of a hexahedron, all with positive volume
SPLIT = (0, 1, 2, 6), (0, 2, 3, 6), (0, 3, 7, 6), (0, 7, 4, 6), (0, 4, 5, 6), (0, 5, 1, 6)


def bar(first_node, first_elem, z0, tetra=False):
    """nodes, elements and node numbers of each layer"""
    nodes, elems = [], []
    for k in range(NZ + 1):
        for n, (x, y) in enumerate(((0, 0), (A, 0), (A, A), (0, A))):
            nodes.append((first_node + 4 * k + n, x, y, z0 + k * L / NZ))
    layers = [[first_node + 4 * k + n for n in range(4)] for k in range(NZ + 1)]
    for k in range(NZ):
        c = layers[k] + layers[k + 1]
        for conn in ([[c[p] for p in t] for t in SPLIT] if tetra else [c]):
            elems.append((first_elem + len(elems), *conn))
    return nodes, elems, layers


def group(g, title, nodes):
    return [f"/GRNOD/NODE/{g}", title] + [i(*nodes[k:k + 10]) for k in range(0, len(nodes), 10)]


def bcs(k, code, g):
    return [f"/BCS/{k}", "fixed", f"   {code} 000" + i(0, g)]


def funct(k, *points):
    return [f"/FUNCT/{k}", "curve"] + [f(*p) for p in points]


def deck(name, nodes, parts, extra, nu=0.3, isolid=24):
    out = ["#RADIOSS STARTER", "/BEGIN", name, i(2026, 0), f("kg", "mm", "ms"), f("kg", "mm", "ms"),
           "/MAT/ELAST/1", "steel", f(RHO), f(E, nu),
           "/PROP/SOLID/1", "solid", i(isolid, 0, 0, 0, 0, 0, 0, 0) + f(0), f(0, 0, 0, 0, 0), f(0, 0, 0, 0, 0), i(0, 0, 0)]
    for k, _ in enumerate(parts, 1):
        out += [f"/PART/{k}", f"bar {k}", i(1, 1, 0)]
    out += ["/NODE"] + [i(n) + f(*x) for n, *x in nodes]
    for k, elems in enumerate(parts, 1):
        out += [f"/{'TETRA4' if len(elems[0]) == 5 else 'BRICK'}/{k}"] + [i(*e) for e in elems]
    return out + extra + ["/END"]


def tension(name, tetra, load, **k):
    nodes, elems, lay = bar(1, 1, 0.0, tetra)
    side = lambda n: [r[0] for r in nodes if r[n] == 0]
    extra = group(1, "x0", side(1)) + group(2, "y0", side(2)) + group(3, "z0", lay[0]) + group(4, "end", lay[-1]) + \
        bcs(1, "100", 1) + bcs(2, "010", 2) + bcs(3, "001", 3) + load
    return deck(name, nodes, [elems], extra, **k)


def cases():
    # triangular velocity pulse: 0.04 mm in 1 ms, slow compared with the 0.03 ms period of the bar
    pull = funct(1, (0, 0), (0.5, 1), (1, 0), (2, 0)) + \
        ["/IMPVEL/1", "pull", i(1, "Z", 0, 0, 4, 0, 0), f(1, 0.08, 0, 0)]
    push = funct(1, (0, 0), (1, 1), (2, 1)) + ["/CLOAD/1", "force", i(1, "Z", 0, 0, 4, 0) + f(1, 5.0)]
    yield "BRICK", tension("BRICK", False, pull), 1.0
    yield "FULL", tension("FULL", False, pull, isolid=17), 1.0
    yield "TETRA", tension("TETRA", True, pull), 1.0
    yield "FORCE", tension("FORCE", False, push), 1.0

    nodes, elems, lay = bar(1, 1, 0.0)
    # only half of the bar is rigid: with no deformable element nothing limits the time step and the Engine ends in one cycle
    main = len(nodes) + 1
    slaves = sum(lay[:NZ // 2 + 1], [])
    yield "RIGID", deck("RIGID", nodes + [(main, A / 2, A / 2, L / 4)], [elems],
                        group(1, "body", slaves) + group(2, "main", [main]) +
                        ["/RBODY/1", "body", i(main, 0, 0, 0) + f(0) + i(1, 0, 0, 0), f(0, 0, 0), f(0, 0, 0), i(0, 0, 0)] +
                        funct(1, (0, 1), (1, 1)) + ["/CLOAD/1", "force", i(1, "Z", 0, 0, 2, 0) + f(1, 0.1)]), 1.0

    n1, e1, l1 = bar(1, 1, 0.0)
    n2, e2, l2 = bar(1001, 1001, L + 0.2)
    yield "HIT", deck("HIT", n1 + n2, [e1, e2],
                      group(1, "bar 1", [n[0] for n in n1]) + group(2, "end of bar 1", l1[-1]) +
                      ["/INIVEL/TRA/1", "velocity", f(0, 0, 5.0) + i(1, 0), f(0) + i(0)] +
                      ["/SURF/SEG/1", "face of bar 2", i(1, *reversed(l2[0]))] +
                      ["/INTER/TYPE7/1", "contact", i(2, 1, 0, 0, 0) + " " * 10 + i(0, 0, 0, 0), f(0, 0, 0) + " " * 20 + i(0, 0),
                       f(0, 0, 0, 0) + i(0, 0), f(0, 0, 0.1, 0, 0), " " * 7 + "000" + " " * 20 + i(0) + f(0, 0, 0),
                       i(0, 0) + f(0) + i(0, 0, 0) + f(0) + i(0)], nu=0.0), 0.2


def run(case, folder):
    name, lines, end = case
    d = Path(folder, name); d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}_0000.rad").write_text("\n".join(lines) + "\n")
    (d / f"{name}_0001.rad").write_text("\n".join(
        [f"/RUN/{name}/1", str(end), "/VERS/2026", "/ANIM/DT", f"0.0 {end / 4}", "/ANIM/VECT/DISP", "/ANIM/VECT/VEL",
         "/ANIM/VECT/CONT", "/ANIM/ELEM/VONM", "/TFILE/4", "0.01", "/PRINT/-1000"]) + "\n")
    p = subprocess.run([sys.executable, RUNNER, name, "--threads", "1"], cwd=d, capture_output=True, text=True, errors="replace")
    listing = d / f"{name}_0000.out"
    out = listing.read_text(errors="replace") if listing.exists() else ""
    counts = [int(m[1]) if (m := re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)) else -1 for k in ("ERROR", "WARNING")]
    if p.returncode or counts != [0, 0]:
        k = [n for n, l in enumerate(out.splitlines()) if re.search(r"(ERROR|WARNING) ID", l)]
        text = "\n".join("\n".join(out.splitlines()[n:n + 6]) for n in k[:4])
        return name, end, counts, None, f"{text}\n{p.stdout[-700:]}\n{p.stderr[-500:]}"
    return name, end, counts, read_vtk(sorted(d.glob(f"{name}A0??.vtk"))[-1]), ""


def checks(name, v, end):
    """(what, value, exact, relative tolerance)"""
    # the frame that falls exactly on the end time may be missing
    yield "last frame, over the end time", v["time"] / end, 1.0, 0.26
    ids = [int(x) for x in v["scalars"]["NODE_ID"][1]]
    u, vel = v["vectors"]["Displacement"][1], v["vectors"]["Velocity"][1]
    z = {n: (u[3 * k + 2], vel[3 * k + 2]) for k, n in enumerate(ids)}
    if name in ("BRICK", "FULL", "TETRA", "FORCE"):
        vm = [s for s, e in zip(v["scalars"]["3DELEM_Von_Mises"][1], v["scalars"]["ELEMENT_ID"][1]) if e > 0]
        stress, tol = (E * 0.04 / L, 0.01) if name != "FORCE" else (4 * 5.0 / A**2, 0.02)
        yield "min von Mises (GPa)", min(vm), stress, tol
        yield "max von Mises (GPa)", max(vm), stress, tol
        yield "end displacement (mm)", z[4 * NZ + 1][0], stress / E * L, tol
    elif name == "RIGID":
        t = v["time"]
        for n in (1, 4 * NZ + 3):
            yield f"displacement of node {n} (mm)", z[n][0], 0.1 * t * t / 2 / (RHO * A * A * L), 0.005
    else:
        mean = lambda first: sum(z[first + 4 * k + n][1] * (0.5 if k in (0, NZ) else 1)
                                 for k in range(NZ + 1) for n in range(4)) / (4 * NZ)
        yield "velocity of bar 1, over 5 mm/ms", mean(1) / 5, 0.0, 0.05
        yield "velocity of bar 2, over 5 mm/ms", mean(1001) / 5, 1.0, 0.05


if __name__ == "__main__":
    bad = False
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(5) as pool:
        for name, end, counts, v, text in pool.map(lambda c: run(c, sys.argv[1] if len(sys.argv) > 1 else tmp), cases()):
            print(f"{'BAD' if v is None else 'ok '} {name}: {counts[0]} errors, {counts[1]} warnings")
            if v is None:
                bad = True; print(text); continue
            for what, value, exact, tol in checks(name, v, end):
                ok = abs(value - exact) <= tol * (abs(exact) or 1)
                bad |= not ok
                print(f"{'ok ' if ok else 'BAD'}   {what}: {value:.5g} (exact {exact:.5g})")
    sys.exit(bad)

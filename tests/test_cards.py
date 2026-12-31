#!/usr/bin/env python3
"""Small cases for the cards the tube does not use: /SH3N and /ADMAS/1. Usage: OC=... python tests/test_cards.py

Vertical 80 x 80 mm plate, half quadrilaterals and half triangles, against the rigid wall. It is run with the mass
per node (/ADMAS/0) and with the same total mass (/ADMAS/1): both must agree, with 0 errors and 0 warnings.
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
N, H, TOTAL = 8, 10.0, 0.9


def deck(admas):
    nid = lambda a, b: b * (N + 1) + a + 1
    nodes = [(nid(a, b), a * H, 0.02 * b * (N - b), 1.0 + b * H) for b in range(N + 1) for a in range(N + 1)]
    quads, trias, e = [], [], 0
    for b in range(N):
        for a in range(N):
            c = nid(a, b), nid(a + 1, b), nid(a + 1, b + 1), nid(a, b + 1)
            if a < N // 2:
                e += 1; quads.append((e, *c))
            else:
                trias += [(e + 1, c[0], c[1], c[2]), (e + 2, c[0], c[2], c[3])]; e += 2
    top = [nid(a, N) for a in range(N + 1)]
    ids = [n[0] for n in nodes]
    grp = lambda g, t, m: [f"/GRNOD/NODE/{g}", t] + [i(*m[k:k + 10]) for k in range(0, len(m), 10)]
    mass = TOTAL if admas == 1 else TOTAL / len(top)
    return ["#RADIOSS STARTER", "/BEGIN", "PLATE", i(2026, 0), f("kg", "mm", "ms"), f("kg", "mm", "ms"),
            "/MAT/PLAS_JOHNS/1", "steel", f("7.8e-6", 0), f(210.0, 0.3, 0), f(0.25, 0.35, 0.5, 0, 0), f(0, 0, 0, 0, 0), f(0, 0, 0, 0),
            "/PROP/SHELL/1", "sheet", i(24, 0, 0, 0), f(0, 0, 0, 0, 0), i(5) + " " * 10 + f(1.5, 0) + " " * 10 + i(0, 1),
            "/PART/1", "plate", i(1, 1, 0), "/NODE"] + [i(n) + f(*x) for n, *x in nodes] + \
           ["/SHELL/1"] + [i(*s) for s in quads] + ["/SH3N/1"] + [i(*s) for s in trias] + \
           grp(1, "all", ids) + grp(2, "edge", top) + \
           ["/INIVEL/TRA/1", "velocity", f(0, 0, -5.0) + i(1, 0), f(0) + i(0),
            f"/ADMAS/{admas}/1", "mass", f(mass) + i(2),
            "/RWALL/PLANE/1", "floor", i(0, 0, 1, 0), f(2.0, 0, 0, 0) + i(0), f(0, 0, 0), f(0, 0, 1),
            "/TH/RWALL/1", "wall", f"{'DEF':<10}", i(1), "/END"], len(quads), len(trias)


ENGINE = ["/RUN/PLATE/1", "1.0", "/VERS/2026", "/ANIM/DT", "0.0 0.5", "/ANIM/VECT/DISP", "/ANIM/ELEM/VONM",
          "/ANIM/ELEM/EPSP", "/TFILE/4", "0.1", "/PRINT/-1000"]


def run(admas, d):
    d = Path(d, str(admas)); d.mkdir()
    lines, nq, nt = deck(admas)
    (d / "PLATE_0000.rad").write_text("\n".join(lines) + "\n")
    (d / "PLATE_0001.rad").write_text("\n".join(ENGINE) + "\n")
    p = subprocess.run([sys.executable, RUNNER, "PLATE"], cwd=d, capture_output=True, text=True, errors="replace")
    if p.returncode:
        sys.exit(f"/ADMAS/{admas}: {p.stderr}\n{p.stdout[-1500:]}")
    out = (d / "PLATE_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    last = read_vtk(sorted(d.glob("PLATEA0??.vtk"))[-1])
    kinds = [t for t, e in zip(last["types"], last["scalars"]["ELEMENT_ID"][1]) if e > 0]
    vals = [max(map(abs, last["vectors"]["Displacement"][1])), max(last["scalars"]["2DELEM_Von_Mises"][1])]
    return counts, (kinds.count(9), kinds.count(5)) == (nq, nt), vals, out


with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(2) as pool:
    res = list(pool.map(lambda k: run(k, d), (0, 1)))
bad = False
for k, (counts, mesh, vals, out) in zip((0, 1), res):
    ok = counts == [0, 0] and mesh and vals[1] > 0
    bad |= not ok
    print(f"{'ok ' if ok else 'BAD'} /SH3N with /ADMAS/{k}: {counts[0]} errors, {counts[1]} warnings, mesh {'ok' if mesh else 'BAD'}, "
          f"max |u| {vals[0]:.5g} mm, von Mises {vals[1]:.4g} GPa")
    if counts != [0, 0]:
        print("\n".join(l for l in out.splitlines() if "WARNING" in l or "ERROR" in l))
same = all(abs(a - b) <= 1e-4 * abs(a) for a, b in zip(res[0][2], res[1][2]))
print("ok " if same else "BAD", "total mass = mass per node x number of nodes")
sys.exit(1 if bad or not same else 0)

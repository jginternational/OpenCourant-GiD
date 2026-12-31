#!/usr/bin/env python3
"""Converts the time histories of a run (CASET01.csv, from th_to_csv) into MODEL.grf, which GiD opens with the results.

Usage: th2grf.py CASE [MODEL]   (in the folder of the run)

GiD reads MODEL.grf by itself when it opens the results of a model. Graphs that share axes go in the same graph set.
The energies always exist. The rest comes from the /TH cards of CASE_0000.rad whose title starts with a number ("3 floor").
The solver accumulates forces over time (it writes impulses): here they are turned back into forces.
"""
import csv
import re
import sys
from pathlib import Path

ENERGIES = (("Internal", "INTERNAL ENERGY"), ("Kinetic", "KINETIC ENERGY"), ("Contact", "CONTACT ENERGY"),
            ("Hourglass", "HOURGLASS ENERGY"), ("External work", "EXTERNAL WORK"))
AXES = "XYZ"


def read_cards(starter):
    """/TH cards of the problemtype: number -> (type, name, variables, number of entities)"""
    lines = Path(starter).read_text(encoding="utf-8", errors="replace").splitlines()
    cards = {}
    for k, line in enumerate(lines):
        kind = re.match(r"/TH/(\w+)/", line)
        title = kind and re.match(r"(\d+) (.*)", lines[k + 1])
        if not title:
            continue
        rows = []
        for row in lines[k + 3:]:
            if row.startswith("/"):
                break
            rows.append(row)
        # nodes and springs: one per line. The rest: up to ten per line
        count = len(rows) if kind[1] in ("NODE", "SPRING") else sum(len(r.split()) for r in rows)
        cards[int(title[1])] = (kind[1], title[2].strip(), lines[k + 2].split(), count)
    return cards


def read_histories(case, folder="."):
    """times, global variables {name: values} and cards {number: (type, name, {variable: [values of each entity]})}"""
    with open(Path(folder, f"{case}T01.csv"), encoding="utf-8", errors="replace", newline="") as f:
        rows = list(csv.reader(f))
    head = [h.strip() for h in rows[0]]
    # the last line may be half written, and a restart may repeat a time
    data = [[float(x) for x in r if x.strip()] for r in rows[1:]]
    width = max(map(len, data))
    data = [r for r in data if len(r) == width]
    data = [r for k, r in enumerate(data) if k == 0 or r[0] > data[k - 1][0]]
    columns = list(map(list, zip(*data)))
    general = {h: columns[k] for k, h in enumerate(head[:24]) if h}
    own = {}
    for k, h in enumerate(head):
        m = re.match(r"(\d+) .*\bvar\s+\d+$", h)
        if m and k < width:
            own.setdefault(int(m[1]), []).append(columns[k])
    cards = {}
    for number, (kind, name, variables, count) in read_cards(Path(folder, f"{case}_0000.rad")).items():
        found = own.get(number, [])
        if len(found) != count * len(variables):
            raise ValueError(f"/TH/{kind} {name}: {len(found)} curves instead of {count * len(variables)}")
        cards[number] = (kind, name, {v: found[k::len(variables)] for k, v in enumerate(variables)})
    return columns[0], general, cards


def total(curves):
    return [sum(v) for v in zip(*curves)]


def rate(times, values):
    """mean slope between each two times, at the middle of the interval"""
    pairs = range(1, len(times))
    return ([(times[k] + times[k - 1]) / 2 for k in pairs],
            [(values[k] - values[k - 1]) / (times[k] - times[k - 1]) for k in pairs])


def energy_balance(general):
    """total energy, and its error in % of the energy put into the model"""
    parts = [general[k] for k in ("INTERNAL ENERGY", "KINETIC ENERGY", "ROTATION ENERGY", "CONTACT ENERGY", "HOURGLASS ENERGY")]
    energy = total(parts)
    work = general["EXTERNAL WORK"]
    given = [energy[0] - work[0] + w for w in work]
    # against the largest energy so far: at the start of a run from rest both are almost zero
    top, error = 0.0, []
    for e, g in zip(energy, given):
        top = max(top, abs(e), abs(g))
        error.append(100 * (e - g) / top if top > 1e-9 else 0.0)
    return energy, error


def graph_sets(times, general, cards):
    """{graph set: (label, unit, [(graph, times, values)])}"""
    sets = {}

    def add(group, label, unit, name, t, v):
        graphs = sets.setdefault(group, (label, unit, []))[2]
        names = [g[0] for g in graphs]
        graphs.append((name if name not in names else f"{name} ({len(names) + 1})", t, v))

    for kind, name, curves in (cards[k] for k in sorted(cards)):
        if kind in ("RWALL", "INTER"):
            for a in AXES:
                add("Wall forces" if kind == "RWALL" else "Contact forces", "Force", "kN", f"{name} {a}",
                    *rate(times, total(curves[f"FN{a}"] + curves[f"FT{a}"])))
        elif kind == "SPRING":
            n = len(curves["FX"])
            add("Spring forces", "Force", "kN", name, times, [v / n for v in total(curves["FX"])])
            add("Spring elongations", "Elongation", "mm", name, times, [v / n for v in total(curves["LX"])])
        elif kind == "NODE":
            for first, group, label, unit in (("D", "Displacements", "Displacement", "mm"), ("V", "Velocities", "Velocity", "m/s")):
                for a in AXES:
                    if first + a in curves:
                        values = curves[first + a]
                        add(group, label, unit, f"{name} {a}", times, [v / len(values) for v in total(values)])
            for a in AXES:
                if f"REAC{a}" in curves:
                    add("Reaction forces", "Force", "kN", f"{name} {a}", *rate(times, total(curves[f"REAC{a}"])))
    energy, error = energy_balance(general)
    add("Energy error", "Error", "%", "Energy error", times, error)
    # last: GiD shows the last graph set it reads
    for name, key in ENERGIES:
        if any(general[key]):
            add("Energies", "Energy", "J", name, times, general[key])
    add("Energies", "Energy", "J", "Total", times, energy)
    return sets


def write_grf(path, sets):
    with open(path, "w", encoding="utf-8") as f:
        for name, (label, unit, graphs) in sets.items():
            f.write(f'# GraphSet: {name}\n#\n# X: "Time" Y: "{label}"\n#\n# Coordinates type: Cartesian\n#\n# Units: ms {unit}\n#\n')
            for graph, t, v in graphs:
                f.write(f'# Graph: "{graph}"\n#\n' + "".join(f"{x:.7g} {y:.7g}\n" for x, y in zip(t, v)) + "# End\n\n")
            f.write("\n")


def main(case, model=None):
    """writes MODEL.grf and returns the largest energy error, in %"""
    times, general, cards = read_histories(case)
    sets = graph_sets(times, general, cards)
    write_grf(f"{model or case}.grf", sets)
    print(f"{sum(len(s[2]) for s in sets.values())} curves of {len(times)} points")
    return max(sets["Energy error"][2][0][2], key=abs)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(f"largest energy error: {main(*sys.argv[1:3]):.2f} %")

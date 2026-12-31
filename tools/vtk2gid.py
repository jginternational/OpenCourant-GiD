#!/usr/bin/env python3
"""Convierte los VTK ASCII de anim_to_vtk en CASO.post.msh + CASO.post.res de GiD.

Uso: vtk2gid.py SALIDA paso001.vtk paso002.vtk ...
La malla (sin deformar) se toma del primer fichero, que debe ser el instante 0.
Se omiten las entidades auxiliares (ELEMENT_ID <= 0, p. ej. el dibujo de la pared rigida).
"""
import sys

# tipo VTK -> (tipo GiD, nodos)
KINDS = {3: ("Linear", 2), 5: ("Triangle", 3), 9: ("Quadrilateral", 4),
         10: ("Tetrahedra", 4), 12: ("Hexahedra", 8)}
DIMS = {3: 1, 5: 2, 9: 2, 10: 3, 12: 3}


def read_vtk(path):
    tok = open(path).read().split()
    i, out, n = 0, {"scalars": {}, "vectors": {}}, 0

    def take(count, conv=float):
        nonlocal i
        vals = [conv(t) for t in tok[i:i + count]]
        i += count
        return vals

    while i < len(tok):
        key = tok[i]; i += 1
        if key == "TIME":
            i += 4; out["time"] = float(tok[i - 1])
        elif key == "POINTS":
            count = int(tok[i]); i += 2
            out["points"] = take(3 * count)
        elif key == "CELLS":
            count = int(tok[i]); i += 2
            out["cells"] = []
            for _ in range(count):
                size = int(tok[i]); i += 1
                out["cells"].append(take(size, int))
        elif key == "CELL_TYPES":
            count = int(tok[i]); i += 1
            out["types"] = take(count, int)
        elif key in ("POINT_DATA", "CELL_DATA"):
            n = int(tok[i]); where = key; i += 1
        elif key == "SCALARS":
            name, comps = tok[i], 1
            i += 2
            if tok[i] != "LOOKUP_TABLE":
                comps = int(tok[i]); i += 1
            i += 2
            out["scalars"][name] = (where, take(n * comps))
        elif key == "VECTORS":
            name = tok[i]; i += 2
            out["vectors"][name] = (where, take(3 * n))
        elif key == "TENSORS":
            i += 2; i += 9 * n
    return out


def main(base, paths):
    first = read_vtk(paths[0])
    elem_ids = [int(v) for v in first["scalars"]["ELEMENT_ID"][1]]
    part_ids = [int(v) for v in first["scalars"]["PART_ID"][1]]
    node_ids = [int(v) for v in first["scalars"]["NODE_ID"][1]]
    keep = {k: [c for c, t in enumerate(first["types"]) if t == k and elem_ids[c] > 0] for k in KINDS}
    keep = {k: v for k, v in keep.items() if v}
    used = sorted({p for cells in keep.values() for c in cells for p in first["cells"][c]})

    with open(base + ".post.msh", "w") as f:
        xyz, written = first["points"], False
        for kind, cells in keep.items():
            name, nn = KINDS[kind]
            f.write(f'MESH "{name}" dimension 3 ElemType {name} Nnode {nn}\nCoordinates\n')
            if not written:
                for p in used:
                    f.write(f"{node_ids[p]} {xyz[3*p]:.9g} {xyz[3*p+1]:.9g} {xyz[3*p+2]:.9g}\n")
                written = True
            f.write("End Coordinates\nElements\n")
            for c in cells:
                conn = " ".join(str(node_ids[p]) for p in first["cells"][c])
                f.write(f"{elem_ids[c]} {conn} {part_ids[c]}\n")
            f.write("End Elements\n")

    with open(base + ".post.res", "w") as f:
        f.write("GiD Post Results File 1.0\n")
        for kind in keep:
            name, _ = KINDS[kind]
            f.write(f'GaussPoints "gp_{name}" ElemType {name}\nNumber Of Gauss Points: 1\n'
                    "Natural Coordinates: Internal\nEnd GaussPoints\n")
        for path in paths:
            step = read_vtk(path)
            t = step["time"]
            for name, (_, v) in step["vectors"].items():
                f.write(f'Result "{name}" "OpenCourant" {t:.9g} Vector OnNodes\nValues\n')
                for p in used:
                    f.write(f"{node_ids[p]} {v[3*p]:.7g} {v[3*p+1]:.7g} {v[3*p+2]:.7g}\n")
                f.write("End Values\n")
            for name, (where, v) in step["scalars"].items():
                if where != "CELL_DATA" or name in ("ELEMENT_ID", "PART_ID", "EROSION_STATUS"):
                    continue
                for kind, cells in keep.items():
                    mesh = KINDS[kind][0]
                    # anim_to_vtk rellena con ceros los campos de otra dimension
                    prefix = name.split("_")[0]
                    if prefix.endswith("DELEM") and prefix != f"{DIMS[kind]}DELEM":
                        continue
                    f.write(f'Result "{name}" "OpenCourant" {t:.9g} Scalar OnGaussPoints "gp_{mesh}"\nValues\n')
                    for c in cells:
                        f.write(f"{elem_ids[c]} {v[c]:.7g}\n")
                    f.write("End Values\n")
    print(f"{len(used)} nodos, {sum(map(len, keep.values()))} elementos, {len(paths)} pasos")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])

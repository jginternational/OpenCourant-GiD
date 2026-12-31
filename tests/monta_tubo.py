"""Tcl que monta en GiD el tubo de referencia/genera_tubo.py usando el arbol del problemtype.

La malla se importa (no se genera en GiD) para conservar el orden y la conectividad de los elementos: el tubo
perfecto cambia hasta un 14 % si se reordenan (docs/fase0_windows.md).
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PT = (ROOT / "opencourant.gid").as_posix()

# ayudas Tcl comunes a las pruebas del problemtype
AYUDAS = f"""
GiD_Process Mescape Data Defaults ProblemType {{{PT}}} escape
proc Pon {{ xpath args }} {{
  set nodos [[$::gid_groups_conds::doc documentElement] selectNodes $xpath]
  if {{ [llength $nodos] != 1 }} {{ error "xpath $xpath: [llength $nodos] nodos" }}
  foreach {{ n v u }} $args {{
    set x [$nodos selectNodes "./value\\[@n='$n'\\]"]
    if {{ $x eq "" }} {{ error "no existe $n en $xpath" }}
    $x setAttribute v $v
    if {{ $u ne "" }} {{ $x setAttribute units $u }}
  }}
}}
proc Asigna {{ condicion grupo ov args }} {{
  set g [gid_groups_conds::AddConditionGroupOnXPath "//condition\\[@n='$condicion'\\]" $grupo]
  $g setAttribute ov $ov
  Pon "//condition\\[@n='$condicion'\\]/group\\[@n='$grupo'\\]" {{*}}$args
}}
"""


def malla_de_rad(rad, msh):
    """Pasa /NODE y /SHELL del .rad a un .msh de GiD. Devuelve los ids de los nodos del extremo superior."""
    lines = Path(rad).read_text().split("\n")
    a, b = lines.index("/NODE"), lines.index("/SHELL/1")
    c = next(k for k in range(b + 1, len(lines)) if lines[k].startswith("/"))
    nodes, shells = [l.split() for l in lines[a+1:b]], [l.split() for l in lines[b+1:c]]
    Path(msh).write_text("MESH dimension 3 ElemType Quadrilateral Nnode 4\nCoordinates\n" + "\n".join(map(" ".join, nodes))
                         + "\nEnd Coordinates\nElements\n" + "\n".join(map(" ".join, shells)) + "\nEnd Elements\n")
    ztop = max(float(n[3]) for n in nodes)
    return [n[0] for n in nodes if float(n[3]) == ztop]


def tcl_tubo(folder):
    """Genera la malla de referencia en folder y devuelve el Tcl que deja el modelo montado."""
    subprocess.run([sys.executable, ROOT / "referencia/genera_tubo.py"], cwd=folder, check=True, stdout=subprocess.DEVNULL)
    top = malla_de_rad(Path(folder, "TUBE_0000.rad"), Path(folder, "tubo.msh"))
    return AYUDAS + f"""
GiD_Process Mescape Files MeshRead {{{Path(folder, 'tubo.msh').as_posix()}}} escape
gid_groups_conds::set_mesh_unit mm
GiD_Groups create tubo
GiD_Groups create extremo
GiD_EntitiesGroups assign tubo elements [GiD_Mesh list element]
GiD_EntitiesGroups assign tubo nodes [GiD_Mesh list node]
GiD_EntitiesGroups assign extremo nodes {{{' '.join(top)}}}
Asigna parts tubo surface propiedad Lamina {{}} material Acero {{}}
Asigna velocidad tubo surface vx 0 m/s vy 0 m/s vz -10 m/s
Asigna masa extremo line reparto total {{}} valor 100 kg
Asigna pared tubo surface px 0 mm py 0 mm pz 0 mm nx 0 {{}} ny 0 {{}} nz 1 {{}} distancia 2 mm
"""

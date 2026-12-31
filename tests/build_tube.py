"""Tcl that builds the tube of reference/make_tube.py in GiD, using the problemtype's tree.

The mesh is imported (not generated in GiD) to keep the order and connectivity of the elements: the perfect
tube changes by up to 14% if they are reordered (docs/phase0_windows.md).
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PT = (ROOT / "opencourant.gid").as_posix()

# Tcl helpers shared by the problemtype tests
HELPERS = f"""
GiD_Process Mescape Data Defaults ProblemType {{{PT}}} escape
proc Put {{ xpath args }} {{
  set nodes [[$::gid_groups_conds::doc documentElement] selectNodes $xpath]
  if {{ [llength $nodes] != 1 }} {{ error "xpath $xpath: [llength $nodes] nodes" }}
  foreach {{ n v u }} $args {{
    set x [$nodes selectNodes "./value\\[@n='$n'\\]"]
    if {{ $x eq "" }} {{ error "$n does not exist in $xpath" }}
    $x setAttribute v $v
    if {{ $u ne "" }} {{ $x setAttribute units $u }}
  }}
}}
proc Assign {{ condition group ov args }} {{
  set g [gid_groups_conds::AddConditionGroupOnXPath "//condition\\[@n='$condition'\\]" $group]
  $g setAttribute ov $ov
  Put "//condition\\[@n='$condition'\\]/group\\[@n='$group'\\]" {{*}}$args
}}
"""


def mesh_from_rad(rad, msh):
    """Converts /NODE and /SHELL of the .rad into a GiD .msh. Returns the ids of the nodes at the upper end."""
    lines = Path(rad).read_text().split("\n")
    a, b = lines.index("/NODE"), lines.index("/SHELL/1")
    c = next(k for k in range(b + 1, len(lines)) if lines[k].startswith("/"))
    nodes, shells = [l.split() for l in lines[a+1:b]], [l.split() for l in lines[b+1:c]]
    Path(msh).write_text("MESH dimension 3 ElemType Quadrilateral Nnode 4\nCoordinates\n" + "\n".join(map(" ".join, nodes))
                         + "\nEnd Coordinates\nElements\n" + "\n".join(map(" ".join, shells)) + "\nEnd Elements\n")
    ztop = max(float(n[3]) for n in nodes)
    return [n[0] for n in nodes if float(n[3]) == ztop]


def tube_tcl(folder):
    """Generates the reference mesh in folder and returns the Tcl that builds the model."""
    subprocess.run([sys.executable, ROOT / "reference/make_tube.py"], cwd=folder, check=True, stdout=subprocess.DEVNULL)
    top = mesh_from_rad(Path(folder, "TUBE_0000.rad"), Path(folder, "tube.msh"))
    return HELPERS + f"""
GiD_Process Mescape Files MeshRead {{{Path(folder, 'tube.msh').as_posix()}}} escape
GiD_Groups create tube
GiD_Groups create end
GiD_EntitiesGroups assign tube elements [GiD_Mesh list element]
GiD_EntitiesGroups assign tube nodes [GiD_Mesh list node]
GiD_EntitiesGroups assign end nodes {{{' '.join(top)}}}
Assign parts tube surface property Shell {{}} material Steel {{}}
Assign velocity tube surface vx 0 m/s vy 0 m/s vz -10 m/s
Assign mass end line distribution total {{}} value 100 kg
Assign wall tube surface px 0 mm py 0 mm pz 0 mm nx 0 {{}} ny 0 {{}} nz 1 {{}} distance 2 mm
"""

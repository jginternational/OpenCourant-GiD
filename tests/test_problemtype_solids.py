#!/usr/bin/env python3
"""Solids, supports, loads, contact and rigid bodies built and meshed in GiD, compared with their exact solution.

Usage: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_solids.py [FOLDER]

One model with bars of 10 x 10 x 40 mm along Z, the same as in test_cards_solid.py:
  pull   tetrahedra, imposed velocity: stress = E * strain         push   hexahedra, force: stress = force / area
  tool   its lower half is a rigid body pushed by a force          hit    two equal bars, hexahedra and tetrahedra, that swap their velocities
"""
import contextlib, os, re, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import HELPERS
from vtk2gid import read_vtk

if not os.environ.get("OC"):
    sys.exit("set OC to the OpenCourant folder")
if len(sys.argv) > 1:
    base = Path(sys.argv[1]).resolve()
    shutil.rmtree(base / "bars.gid", ignore_errors=True)   # only the model this test creates
    base.mkdir(parents=True, exist_ok=True)
    folder = contextlib.nullcontext(str(base))
else:
    folder = tempfile.TemporaryDirectory()

MODEL = """
proc Box { x z height } {
  set before [GiD_Geometry list volume]
  GiD_Process Mescape Geometry Create Object Rectangle $x,0,$z [expr {$x+10}],10,$z escape
  GiD_Process Mescape Utilities Copy Surfaces Duplicate DoExtrude Volumes MaintainLayers Translation FNoJoin 0,0,0 FNoJoin 0,0,$height [lindex [GiD_Geometry list surface] end] escape Mescape
  Extruded $before
}
proc Extruded { before } {
  foreach v [GiD_Geometry list volume] { if { $v ni $before } { return $v } }
  error "no volume was created"
}
# surface whose centre is at a point
proc Surface { x y z } {
  set near {}
  foreach s [GiD_Geometry list surface] {
    lassign [GiD_Geometry get surface $s label_position] a b c
    if { abs($a-$x)+abs($b-$y)+abs($c-$z) < 0.01 } { lappend near $s }
  }
  if { [llength $near] != 1 } { error "surfaces at $x $y $z: $near" }
  return $near
}
proc Group { name over ids } { GiD_Groups create $name; GiD_EntitiesGroups assign $name $over $ids }

set pull [Box 0 0 40]
set push [Box 30 0 40]
set tool [Box 60 0 20]
set before [GiD_Geometry list volume]
GiD_Process Mescape Utilities Copy Surfaces Duplicate DoExtrude Volumes MaintainLayers Translation FNoJoin 0,0,0 FNoJoin 0,0,20 [Surface 65 5 20] escape Mescape
set tip [Extruded $before]
set hit1 [Box 90 0 40]
set hit2 [Box 90 40.2 40]
puts $log "geometry|[GiD_Info Geometry NumVolumes]"
foreach g {pull push tool tip hit1 hit2} { Group $g volumes [set $g] }
Group elastic volumes [list $pull $push $tip]
Group x0 surfaces [list [Surface 0 5 20] [Surface 30 5 20]]
Group y0 surfaces [list [Surface 5 0 20] [Surface 35 0 20]]
Group z0 surfaces [list [Surface 5 5 0] [Surface 35 5 0]]
Group pull_end surfaces [Surface 5 5 40]
Group push_end surfaces [Surface 35 5 40]
Group hit1_end surfaces [Surface 95 5 40]
Group hit2_start surfaces [Surface 95 5 40.2]

set all [GiD_Geometry list volume]
set flat {}; set long {}; set half {}
foreach l [GiD_Geometry list line] {
  lassign [lrange [GiD_Geometry get line $l] 2 3] p q
  set dz [expr {abs([lindex [GiD_Geometry get point $p] 3]-[lindex [GiD_Geometry get point $q] 3])}]
  if { $dz < 1 } { lappend flat $l } elseif { $dz < 30 } { lappend half $l } else { lappend long $l }
}
GiD_Process Mescape Meshing ElemType Hexahedra {*}$all escape
GiD_Process Mescape Meshing ElemType Tetrahedra $pull $hit2 escape
GiD_Process Mescape Meshing Structured Volumes {*}$all escape 1 {*}$flat escape 8 {*}$long escape 4 {*}$half escape escape

set r [$::gid_groups_conds::doc documentElement]
Put {//blockdata[@n='material' and @name='Steel']} law elastic {}
gid_groups_conds::copyNode {//blockdata[@n='material' and @name='Steel']} {//container[@n='materials']}
[lindex [$r selectNodes {//blockdata[@n='material']}] end] setAttribute name NoPoisson
Put {//blockdata[@name='NoPoisson']} nu 0 {}
foreach { name points } { Pulse {0 0; 0.5 1; 1 0} Ramp {0,0 ; 1,1} } {
  gid_groups_conds::copyNode {//blockdata[@n='curve' and @name='Constant']} {//container[@n='curves']}
  [lindex [$r selectNodes {//blockdata[@n='curve']}] end] setAttribute name $name
  Put "//blockdata\\[@name='$name'\\]" points $points {}
}
foreach g {pull push tool tip} { Assign solids $g volume }
foreach g {hit1 hit2} { Assign solids $g volume material NoPoisson {} }
Assign fixed x0 surface ty No {} tz No {}
Assign fixed y0 surface tx No {} tz No {}
Assign fixed z0 surface tx No {} ty No {}
Assign impvel pull_end surface value 80 mm/s curve Pulse {}
Put {//condition[@n='impvel']/group/value[@n='value']/..} value 0.08 m/s
Assign force push_end surface value 20 kN curve Ramp {}
Assign rigid tool volume
Assign force tool volume value 100 N
Assign velocity hit1 volume vz 5 m/s
# in both directions, so that faces of hexahedra and of tetrahedra are written
Assign contact hit2_start surface secondary hit1_end {} gap 0.1 mm
Assign contact hit1_end surface secondary hit2_start {} gap 0.1 mm
Put {//container[@n='analysis']} end_time 1 ms threads 2 {}
Put {//container[@n='output']} dt_anim 0.24 ms
"""

bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail)


def near(name, value, exact, tol):
    check(f"{name}: {value:.5g} (exact {exact:.5g})", abs(value - exact) <= tol * (abs(exact) or 1))


with folder as d:
    model = Path(d, "bars.gid")
    # errors on purpose, with the value restored after each one
    wrong = lambda change, restore: f"""
{change}
puts $log "error|[catch {{ OpenCourant::Write {{{Path(d).as_posix()}/bad.dat}} }} msg]|[string map {{| / \\n {{ }}}} $msg]"
{restore}
"""
    value = lambda c, g, n, v: f"Put {{//condition[@n='{c}']/group[@n='{g}']}} {n} {{{v}}} {{}}"
    rename = lambda c, a, b: f"[[$::gid_groups_conds::doc documentElement] selectNodes {{//condition[@n='{c}']/group[@n='{a}']}}] setAttribute n {b}"
    curve = lambda v: f"Put {{//blockdata[@name='Ramp']}} points {{{v}}} {{}}"
    errors = [
        ("rigid body 'tool'", rename("force", "tool", "tip"), rename("force", "tip", "tool")),
        ("all its nodes are in rigid bodies", "Assign wall tool volume", "[$r selectNodes {//condition[@n='wall']/group}] delete"),
        ("does not fix", value("fixed", "x0", "tx", "No"), value("fixed", "x0", "tx", "Yes")),
        ("increase", curve("0 0; 1 1; 1 2"), curve("0 0; 1 1")),
        ("start at 0", curve("1 0; 2 1"), curve("0 0; 1 1")),
        ("write pairs", curve("0 0; 1"), curve("0 0; 1 1")),
        ("'Gone'", value("force", "push_end", "curve", "Gone"), value("force", "push_end", "curve", "Ramp")),
        ("'nobody'", value("contact", "hit2_start", "secondary", "nobody"), value("contact", "hit2_start", "secondary", "hit1_end")),
        ("in two rigid bodies", "Assign rigid tip volume", "[$r selectNodes {//condition[@n='rigid']/group[@n='tip']}] delete"),
        ("no elements of its kind", "Assign parts tip surface", "[$r selectNodes {//condition[@n='parts']/group}] delete"),
    ]
    rows = run_tcl(HELPERS + MODEL + f"""
GiD_Process Mescape Files SaveAs {{{model.as_posix()}}} escape
GiD_Process Mescape Meshing Generate 10 MeshingParametersFrom=Preferences Mescape
puts $log "mesh|[GiD_Info Mesh NumElements Tetrahedra]|[GiD_Info Mesh NumElements Hexahedra]|[GiD_Info Mesh NumElements]"
""" + "".join(wrong(a, b) for _, a, b in errors) + f"""
puts $log "groups|[OpenCourant::ContactGroups]"
OpenCourant::Write {{{Path(d).as_posix()}/good.dat}}
GiD_Process Mescape Files Save
GiD_Process Mescape Utilities Calculate escape
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 300 }}
GiD_Process Mescape Postprocess escape
puts $log "steps|[llength [GiD_Info postprocess get all_steps OpenCourant]]"
""", timeout=80, images=False)
    info = {r[0]: r[1:] for r in rows}
    check("6 volumes", info["geometry"] == ["6"], info["geometry"])
    tets, hexas, total = map(int, info["mesh"])
    check("only tetrahedra and hexahedra", tets > 0 and hexas == 24 and total == tets + hexas, info["mesh"])
    got = [r for r in rows if r[0] == "error"]
    for (want, *_), r in zip(errors, got):
        check(f"message: {r[2]}", r[1] == "1" and want in r[2], want)
    check("the contact list offers the groups", info["groups"][0].startswith("(itself),pull,"), info["groups"])
    out = (model / "bars_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    check(f"runs with 0 errors and 0 warnings: {counts}", counts == [0, 0] and not (model / "bars.err").read_text().strip(),
          "\n".join(l for l in out.splitlines() if "WARNING ID" in l or "ERROR ID" in l))
    check("GiD reads 6 steps", info["steps"] in (["5"], ["6"]), info["steps"])

    v = read_vtk(sorted(model.glob("barsA[0-9][0-9][0-9].vtk"))[-1])
    t = v["time"]
    check(f"last frame at {t:.4g} ms", t > 0.95)
    xyz, u, w = v["points"], v["vectors"]["Displacement"][1], v["vectors"]["Velocity"][1]
    first = read_vtk(sorted(model.glob("barsA[0-9][0-9][0-9].vtk"))[0])["points"]
    part = {p: [c for c, k in enumerate(v["scalars"]["PART_ID"][1]) if k == p and v["scalars"]["ELEMENT_ID"][1][c] > 0] for p in range(1, 7)}
    stress = lambda p: [v["scalars"]["3DELEM_Von_Mises"][1][c] for c in part[p]]
    nodes = lambda p: {n for c in part[p] for n in v["cells"][c]}
    top = lambda p: [u[3 * n + 2] for n in nodes(p) if first[3 * n + 2] > max(first[3 * m + 2] for m in nodes(p)) - 0.01]
    # displacement of the pulse 0-1-0 at time t
    pulled = 0.08 * (0.5 - (1 - min(t, 1)) ** 2)
    near("pull: end displacement (mm)", sum(top(1)) / len(top(1)), pulled, 0.01)
    near("pull: min von Mises (GPa)", min(stress(1)), 210 * pulled / 40, 0.02)
    near("pull: max von Mises (GPa)", max(stress(1)), 210 * pulled / 40, 0.02)
    near("push: min von Mises (GPa)", min(stress(2)), 0.2 * min(t, 1), 0.03)
    near("push: max von Mises (GPa)", max(stress(2)), 0.2 * min(t, 1), 0.03)
    mass = 7.8e-6 * 4000
    near("tool: displacement (mm)", sum(top(3)) / len(top(3)), 0.1 * t * t / 2 / mass, 0.01)

    def mean(p):
        weight = {}
        for c in part[p]:
            for n in v["cells"][c]:
                weight[n] = weight.get(n, 0) + 1
        return sum(w[3 * n + 2] * k for n, k in weight.items()) / sum(weight.values())
    near("hit: velocity of bar 1, over 5 mm/ms", mean(5) / 5, 0, 0.05)
    near("hit: velocity of bar 2, over 5 mm/ms", mean(6) / 5, 1, 0.05)
sys.exit(1 if bad else 0)

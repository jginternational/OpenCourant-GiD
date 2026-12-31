#!/usr/bin/env python3
"""Loads, beams and springs assigned in GiD: what the examples do not cover. Usage: GID=... OC=... python tests/test_problemtype_loads.py [FOLDER]

One model with separate pieces, each with a known solution, plus the messages to the user:
  block    solid, pressure on its upper face        shortening p L / E, reaction p A
  beam     rectangular section, 10 x 20 mm          deflection F L^3 / (3 E I) with the load along the height (elastic)
  sheet    elastic shell, gravity along X in G      free fall
  spring   line meshed with two elements            message; with a mass in its nodes it is valid
"""
import math, os, re, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import HELPERS
from th2grf import graph_sets, read_histories

MODEL = r"""
proc Line { x1 y1 z1 x2 y2 z2 } {
    set p [GiD_Geometry create point append Layer0 $x1 $y1 $z1]
    set q [GiD_Geometry create point append Layer0 $x2 $y2 $z2]
    return [list [GiD_Geometry create line append stline Layer0 $p $q] $p $q]
}
proc Group { name over ids } { GiD_Groups create $name; GiD_EntitiesGroups assign $name $over $ids }
GiD_Process Mescape Geometry Create Object Rectangle 0,0,0 10,10,0 escape
GiD_Process Mescape Utilities Copy Surfaces Duplicate DoExtrude Volumes MaintainLayers Translation FNoJoin 0,0,0 FNoJoin 0,0,40 1 escape Mescape
foreach s [GiD_Geometry list surface] {
    lassign [GidUtils::GetEntityCenter surface $s] x y z
    if { $z < 1 } { set bottom $s } elseif { $z > 39 } { set top $s }
}
set edges [GiD_Geometry list line]
GiD_Process Mescape Geometry Create Object Rectangle 0,100,0 20,120,0 escape
set sheet [lindex [lsort -integer [GiD_Geometry list surface]] end]
lassign [Line 100 0 0 300 0 0] beam root tip
lassign [Line 0 200 0 50 200 0] spring hook end
Group block volumes 1
Group top surfaces $top
Group bottom surfaces $bottom
Group sheet surfaces $sheet
Group beam lines $beam
Group root points $root
Group tip points $tip
Group spring lines $spring
Group hook points $hook
GiD_Process Mescape Meshing ElemType Hexahedra 1 escape
GiD_Process Mescape Meshing Structured Volumes 1 escape 4 {*}$edges escape escape
GiD_Process Mescape Meshing Structured Lines 10 $beam escape escape
GiD_Process Mescape Meshing Structured Lines 2 $spring escape escape
GiD_Process Mescape Meshing Generate 10 MeshingParametersFrom=Preferences Mescape
if { ![GiD_Info Mesh NumElements] } { error "no mesh" }
set r [$::gid_groups_conds::doc documentElement]
gid_groups_conds::copyNode {//blockdata[@n='material' and @name='Steel']} {//container[@n='materials']}
[lindex [$r selectNodes {//blockdata[@n='material']}] end] setAttribute name Elastic
Put {//blockdata[@name='Elastic']} law elastic {}
Put {//blockdata[@name='Steel']} c 0.03 {} rate0 2 Hz failure 0.4 {}
gid_groups_conds::copyNode {//blockdata[@n='curve']} {//container[@n='curves']}
[lindex [$r selectNodes {//blockdata[@n='curve']}] end] setAttribute name Slow
Put {//blockdata[@name='Slow']} points "0 0; 7.2 1" {}
Put {//blockdata[@n='beam']} shape rectangle {} b 10 mm h 2 cm
Assign solids block volume material Elastic {}
Assign parts sheet surface material Elastic {}
Assign beams beam line hz 1 {}
Assign springs spring line
Assign fixed bottom surface tx No {} ty No {}
Assign fixed root point rx Yes {} ry Yes {} rz Yes {}
Assign fixed hook point
Assign pressure top surface value 1000 bar curve Slow {}
Assign gravity sheet surface direction X {} value 1 G
Assign force tip point direction Z {} value 500 N curve Slow {}
Assign history bottom surface displacement No {} reaction Yes {}
Assign history top surface
Assign history tip point
Assign history sheet surface velocity Yes {}
Put {//container[@n='analysis']} end_time 12.01 ms threads 2 {}
Put {//container[@n='output']} dt_anim 4 ms dt_th 0.05 ms
"""


def tcl(d):
    error = 'puts $log "error|[catch { OpenCourant::Write {%s/bad.dat} } r]|[string map {| / \\n { }} $r]|[llength [glob -nocomplain {%s/bad*}]]"\n' % (d, d)
    group = lambda cond, name: "{//condition[@n='%s']/group[@n='%s']}" % (cond, name)
    return HELPERS + MODEL + error + "Assign mass spring line distribution node {} value 1 kg\n" + "".join(
        f"Put {where} {bad}\n{error}Put {where} {good}\n" for where, bad, good in (
            (group("beams", "beam"), "hx 1 {} hz 0 {}", "hx 0 {} hz 1 {}"),
            (group("beams", "beam"), "hz 0 {}", "hz 1 {}"),
            ("{//blockdata[@n='beam']}", "shape tube {} d 10 mm t 6 mm", "shape rectangle {}"),
            (group("history", "tip"), "displacement No {}", "displacement Yes {}"))) + f"""
GiD_Process Mescape Files SaveAs {{{d}/loads.gid}} escape
rename WarnWin {{}}
proc WarnWin args {{ puts $::log "message|$args" }}
GiD_Process Mescape Utilities Calculate escape
if {{ ![info exists ::RunProcInfo] }} {{ error "it does not calculate: [catch {{ OpenCourant::Write {{{d}/bad.dat}} }} r] $r" }}
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 200 }}
GiD_Process Mescape Postprocess escape
puts $log "steps|[llength [GiD_Info postprocess get all_steps OpenCourant]]"
puts $log "sets|[join [GiD_GraphSet list] |]"
"""


bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail)


def near(name, value, exact, tol):
    check(f"{name}: {value:.5g} (exact {exact:.5g})", abs(value - exact) <= tol * (abs(exact) or 1))


with tempfile.TemporaryDirectory() as tmp:
    d = Path(sys.argv[1] if len(sys.argv) > 1 else tmp).resolve()
    d.mkdir(parents=True, exist_ok=True)
    rows = run_tcl(tcl(d.as_posix()), timeout=100, images=False)
    errors = [r for r in rows if r[0] == "error"]
    wanted = ["single element", "parallel", "parallel", "thicker", "at least one curve"]
    for r, w in zip(errors, wanted):
        check(f"message: {r[2]}", r[1] == "1" and w in r[2] and r[3] == "0", r)
    check("all the expected errors", len(errors) == len(wanted), errors)
    check("no message to the user after the run", not [r for r in rows if r[0] == "message"], rows)
    info = {r[0]: r[1:] for r in rows}
    check("GiD opens the results and the curves", info["steps"] == ["4"] and {"Displacements", "Velocities", "Reaction forces", "Spring forces",
          "Energies"} <= set(info["sets"]), info)

    m = d / "loads.gid"
    out = (m / "loads_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    lines = out.splitlines()
    check(f"runs with 0 errors and 0 warnings: {counts}", counts == [0, 0],
          "\n".join("\n".join(lines[k:k + 6]) for k in [k for k, l in enumerate(lines) if re.search("(ERROR|WARNING) ID", l)][:3]))
    rad = (m / "loads_0000.rad").read_text().splitlines()
    nums = lambda card, k: [float(x) for x in rad[rad.index(card) + k].split()]
    steel = next(l for l in rad if l.startswith("/MAT/PLAS_JOHNS/")).split("/")[-1]
    check("strain rate and failure, with 2 1/s = 0.002 1/ms", nums(f"/MAT/PLAS_JOHNS/{steel}", 5) == [0.03, 0.002, 1, 1, 10, 0]
          and nums(f"/FAIL/JOHNSON/{steel}", 1)[0] == 0.4)
    prop = next(l for l in rad if l.startswith("/PROP/BEAM/"))
    for name, value, exact in zip(("area", "Iyy", "Izz", "J"), nums(prop, 4), (200, 20 * 10**3 / 12, 10 * 20**3 / 12, 0.2287 * 20 * 10**3)):
        near(f"rectangle: {name}", value, exact, 0.002)

    sets = graph_sets(*read_histories("loads", m))
    curve = lambda group, graph: next((t, v) for g, t, v in sets[group][2] if g == graph)
    late = lambda group, graph: (lambda v: sum(v) / len(v))([v for t, v in zip(*curve(group, graph)) if t > 7.3])
    # pressure: 1000 bar = 0.1 GPa on 10 x 10 mm
    near("pressure pushes: shortening of the block (mm)", late("Displacements", "top Z"), -0.1 * 40 / 210, 0.01)
    near("pressure: reaction (kN)", late("Reaction forces", "bottom Z"), 10, 0.01)
    near("beam: deflection (mm)", late("Displacements", "tip Z"), 0.5 * 200**3 / (3 * 210 * 10 * 20**3 / 12), 0.01)
    t, v = curve("Displacements", "sheet X")
    near("gravity: fall (mm)", v[-1], 9.80665e-3 * t[-1]**2 / 2, 0.005)
    t, v = curve("Velocities", "sheet X")
    near("gravity: velocity (mm/ms)", v[-1], 9.80665e-3 * t[-1], 0.005)
sys.exit(1 if bad else 0)

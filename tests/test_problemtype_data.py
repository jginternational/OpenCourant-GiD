#!/usr/bin/env python3
"""What the tube does not cover: mesh generated in GiD, geometry in metres, several Parts, triangles, other units,
messages to the user, and saving and reopening. Usage: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_data.py
"""
import os, re, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from build_tube import HELPERS
from vtk2gid import read_vtk

RUNNER = root / "opencourant.gid/tools/run_case.py"

MODEL = """
# two 100 x 50 mm plates drawn in metres, 2 mm away from the wall z=0
GiD_Process Mescape Geometry Create Object Rectangle 0,0,0.002 0.1,0.05,0.002 escape
GiD_Process Mescape Geometry Create Object Rectangle 0.2,0,0.002 0.3,0.05,0.002 escape
foreach g {plate_quad plate_tria all {edge ñ}} { GiD_Groups create $g }
GiD_EntitiesGroups assign plate_quad surfaces 1
GiD_EntitiesGroups assign plate_tria surfaces 2
GiD_EntitiesGroups assign all surfaces {1 2}
GiD_EntitiesGroups assign {edge ñ} lines 1
puts $log "initial unit|[gid_groups_conds::give_mesh_unit]"
gid_groups_conds::set_mesh_unit m
GiD_Process Mescape Meshing ElemType Quadrilateral 1 escape
GiD_Process Mescape Meshing ElemType Triangle 2 escape
"""
DATA = """
set r [$::gid_groups_conds::doc documentElement]
gid_groups_conds::copyNode {//blockdata[@n='material' and @name='Steel']} {//container[@n='materials']}
[lindex [$r selectNodes {//blockdata[@n='material']}] end] setAttribute name Aluminium
Put {//blockdata[@name='Aluminium']} density 2.7 g/cm^3 E 70000 MPa nu 0.33 {} a 1.2e8 Pa b 0.2 GPa n 0.3 {}
gid_groups_conds::copyNode {//blockdata[@n='shell']} {//container[@n='properties']}
[lindex [$r selectNodes {//blockdata[@n='shell']}] end] setAttribute name Thin
Put {//blockdata[@name='Thin']} thickness 0.1 cm nip 3 {}
Assign parts plate_quad surface property Shell {} material Steel {}
Assign parts plate_tria surface property Thin {} material Aluminium {}
Assign velocity all surface vx 0 m/s vy 0 m/s vz -36 km/hour
Assign mass {edge ñ} line distribution node {} value 5 g
Assign wall all surface px 0 m py 0 m pz 0 m nx 0 {} ny 0 {} nz 4 {} distance 0 mm
Put {//container[@n='analysis']} end_time 0.0005 s threads 2 {}
Put {//container[@n='output']} dt_anim 250 µs vel No {}
"""


def tcl(d):
    e = 'puts $log "error|[catch { OpenCourant::Write {%s/bad.dat} } r]|[string map {| / \\n { }} $r]|[llength [glob -nocomplain {%s/bad*}]]"' % (d, d)
    g = "[$::gid_groups_conds::doc documentElement] selectNodes"
    return HELPERS + MODEL + f"""
{e}
GiD_Process Mescape Meshing Generate 0.0125 MeshingParametersFrom=Preferences Mescape
puts $log "mesh|[GiD_Info Mesh NumElements Quadrilateral]|[GiD_Info Mesh NumElements Triangle]"
{e}
{DATA}
""" + f"""
# --- errors on purpose; the value is restored after each one
set doc_ok [$::gid_groups_conds::doc asXML]
set p [{g} {{//condition[@n='parts']/group[@n='plate_tria']}}]
[$p selectNodes {{./value[@n='material']}}] setAttribute v Titanium
{e}
[$p selectNodes {{./value[@n='material']}}] setAttribute v Aluminium
$p setAttribute n all
{e}
$p setAttribute n plate_tria
$p setAttribute n deleted
{e}
$p setAttribute n plate_tria
set parent [$p parentNode]
$parent removeChild $p
{e}
$parent appendChild $p
set w [{g} {{//condition[@n='wall']/group/value[@n='nz']}}]
$w setAttribute v 0
{e}
$w setAttribute v 4
set h [{g} {{//container[@n='analysis']/value[@n='threads']}}]
$h setAttribute v 0
{e}
$h setAttribute v 2
# --- event with bad data: it cancels
GiD_Process Mescape Files SaveAs {{{d}/plates.gid}} escape
$w setAttribute v 0
GiD_Process Mescape Files WriteCalcFile
puts $log "cancels|[GiD_Info LastOutCalcFailFlag]|[llength [glob -nocomplain {{{d}/plates.gid/*.rad}}]]"
$w setAttribute v 4
# --- OpenCourant folder
puts $log "folder|[OpenCourant::Folder]|[OpenCourant::ValidFolder [OpenCourant::Folder]]"
puts $log "bad folder|[catch {{ OpenCourant::SaveFolder {{{d}}} }}]"
OpenCourant::SaveFolder $::env(OC)
puts $log "saved|[file exists [OpenCourant::PreferencesFile]]|[OpenCourant::Folder]"
# --- save, close, reopen and write
GiD_Process Mescape Files Save
GiD_Process Mescape Files New No escape
GiD_Process Mescape Files Read {{{d}/plates.gid}} escape
puts $log "reopened|$::problemtype_current(Name)|[llength [OpenCourant::Groups parts]]|[gid_groups_conds::give_mesh_unit]"
puts $log "case|[OpenCourant::Write {{{d}/plates.dat}}]"
"""


def cards(path):
    out, cur = {}, None
    for l in path.read_text(encoding="cp1252").splitlines():
        if l.startswith("/"):
            cur = out.setdefault(l, [])
        elif cur is not None:
            cur.append(l)
    return out


bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail)


nums = lambda line: [float(t) for t in line.split()]
with tempfile.TemporaryDirectory() as d:
    d = Path(d).as_posix()
    rows = run_tcl(tcl(d), images=False)
    errors = [r for r in rows if r[0] == "error"]
    wanted = ["no Parts", "no Parts", "'Titanium'", "two Parts", "'deleted'", "not in any Part", "is zero", "threads"]
    for r, w in zip(errors, wanted):
        check(f"message: {r[2]}", r[1] == "1" and w in r[2] and r[3] == "0", r)
    check("all the expected errors", len(errors) == len(wanted))
    info = {r[0]: r[1:] for r in rows}
    nq, nt = map(int, info["mesh"])
    check("the geometry starts in mm", info["initial unit"] == ["mm"], info["initial unit"])
    check("the event cancels and leaves no .rad", info["cancels"] == ["2", "0"], info["cancels"])
    check("folder from the OC variable", info["folder"][1] == "1", info["folder"])
    check("rejects a folder that is not OpenCourant", info["bad folder"] == ["1"])
    check("saves the folder", info["saved"][0] == "1", info["saved"])
    check("model saved and reopened", info["reopened"] == ["opencourant", "2", "m"], info["reopened"])

    c = cards(Path(d, "plates_0000.rad"))
    check("quadrilaterals and triangles in their Parts", nq > 0 and nt > 0 and (len(c["/SHELL/1"]), len(c["/SH3N/2"])) == (nq, nt))
    check("metres to mm", max(nums(l)[1] for l in c["/NODE"]) == 300 and {nums(l)[3] for l in c["/NODE"]} == {2.0})
    m = c["/MAT/PLAS_JOHNS/2"]
    check("aluminium in kg/mm3 and GPa", [nums(m[1])[0], *nums(m[2])[:2], *nums(m[3])[:3]] == [2.7e-6, 70, 0.33, 0.12, 0.2, 0.3], m)
    p = c["/PROP/SHELL/2"]
    check("thin shell: 3 points, 1 mm", nums(p[3])[:2] == [3, 1], p)
    check("Part 2 uses property 2 and material 2", nums(c["/PART/2"][1]) == [2, 2, 0])
    check("-36 km/h = -10 mm/ms", nums(c["/INIVEL/TRA/1"][1])[:3] == [0, 0, -10], c["/INIVEL/TRA/1"])
    check("mass per node of 5 g", nums(c["/ADMAS/0/1"][1])[0] == 0.005)
    check("title in ASCII only", c["/ADMAS/0/1"][0] == "edge _", c["/ADMAS/0/1"])
    check("unit normal", nums(c["/RWALL/PLANE/1"][4]) == [0, 0, 1])
    e = Path(d, "plates_0001.rad").read_text()
    check("Engine in ms and without velocity", "\n0.5\n" in e and "0.0 0.25" in e and "VECT/VEL" not in e, e)

    r = subprocess.run([sys.executable, RUNNER, "plates", "--oc", os.environ["OC"], "--threads", "2"], cwd=d, capture_output=True, text=True, errors="replace")
    out = Path(d, "plates_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    check(f"runs with 0 errors and 0 warnings: {counts}", r.returncode == 0 and counts == [0, 0] and not r.stderr,
          r.stderr + "\n".join(l for l in out.splitlines() if "WARNING" in l or "ERROR" in l))
    last = read_vtk(sorted(Path(d).glob("platesA0??.vtk"))[-1])
    check("the plate stops at the wall", 1.5 < max(map(abs, last["vectors"]["Displacement"][1])) < 12)

    # solver failure: message on stderr (GiD shows it) and no misleading old results
    rad = Path(d, "plates_0000.rad")
    rad.write_text(rad.read_text(encoding="cp1252").replace("/MAT/PLAS_JOHNS/2", "/MAT/PLAS_JOHNS/9"), encoding="cp1252")
    r = subprocess.run([sys.executable, RUNNER, "plates", "--oc", os.environ["OC"]], cwd=d, capture_output=True, text=True, errors="replace")
    check("a bad model gives a message and leaves no results", r.returncode != 0 and "Starter reported errors" in r.stderr
          and not Path(d, "plates.post.res").exists(), r.stderr)
sys.exit(1 if bad else 0)

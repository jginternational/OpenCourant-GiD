#!/usr/bin/env python3
"""Lo que el tubo no cubre: malla generada en GiD, geometria en metros, varias Parts, triangulos, otras unidades,
avisos al usuario y modelo guardado y reabierto. Uso: GID=<GiD> OC=<OpenCourant> python tests/test_problemtype_datos.py
"""
import os, re, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "opencourant.gid/tools"))
from gid_offscreen import run_tcl
from monta_tubo import AYUDAS
from vtk2gid import read_vtk

RUNNER = root / "opencourant.gid/tools/run_case.py"

MODELO = """
# dos placas de 100 x 50 mm dibujadas en metros, a 2 mm de la pared z=0
GiD_Process Mescape Geometry Create Object Rectangle 0,0,0.002 0.1,0.05,0.002 escape
GiD_Process Mescape Geometry Create Object Rectangle 0.2,0,0.002 0.3,0.05,0.002 escape
foreach g {placa_quad placa_tria todo {borde ñ}} { GiD_Groups create $g }
GiD_EntitiesGroups assign placa_quad surfaces 1
GiD_EntitiesGroups assign placa_tria surfaces 2
GiD_EntitiesGroups assign todo surfaces {1 2}
GiD_EntitiesGroups assign {borde ñ} lines 1
puts $log "unidad inicial|[gid_groups_conds::give_mesh_unit]"
gid_groups_conds::set_mesh_unit m
GiD_Process Mescape Meshing ElemType Quadrilateral 1 escape
GiD_Process Mescape Meshing ElemType Triangle 2 escape
"""
DATOS = """
set r [$::gid_groups_conds::doc documentElement]
gid_groups_conds::copyNode {//blockdata[@n='material' and @name='Acero']} {//container[@n='materiales']}
[lindex [$r selectNodes {//blockdata[@n='material']}] end] setAttribute name Aluminio
Pon {//blockdata[@name='Aluminio']} densidad 2.7 g/cm^3 E 70000 MPa nu 0.33 {} a 1.2e8 Pa b 0.2 GPa n 0.3 {}
gid_groups_conds::copyNode {//blockdata[@n='lamina']} {//container[@n='propiedades']}
[lindex [$r selectNodes {//blockdata[@n='lamina']}] end] setAttribute name Fina
Pon {//blockdata[@name='Fina']} espesor 0.1 cm nip 3 {}
Asigna parts placa_quad surface propiedad Lamina {} material Acero {}
Asigna parts placa_tria surface propiedad Fina {} material Aluminio {}
Asigna velocidad todo surface vx 0 m/s vy 0 m/s vz -36 km/hour
Asigna masa {borde ñ} line reparto nodo {} valor 5 g
Asigna pared todo surface px 0 m py 0 m pz 0 m nx 0 {} ny 0 {} nz 4 {} distancia 0 mm
Pon {//container[@n='analisis']} tiempo_final 0.0005 s hilos 2 {}
Pon {//container[@n='salidas']} dt_anim 250 µs vel No {}
"""


def tcl(d):
    e = 'puts $log "error|[catch { OpenCourant::Escribir {%s/malo.dat} } r]|[string map {| / \\n { }} $r]|[llength [glob -nocomplain {%s/malo*}]]"' % (d, d)
    g = "[$::gid_groups_conds::doc documentElement] selectNodes"
    return AYUDAS + MODELO + f"""
{e}
GiD_Process Mescape Meshing Generate 0.0125 MeshingParametersFrom=Preferences Mescape
puts $log "malla|[GiD_Info Mesh NumElements Quadrilateral]|[GiD_Info Mesh NumElements Triangle]"
{e}
{DATOS}
""" + f"""
# --- errores a proposito; despues de cada uno se restaura el dato
set doc_ok [$::gid_groups_conds::doc asXML]
set p [{g} {{//condition[@n='parts']/group[@n='placa_tria']}}]
[$p selectNodes {{./value[@n='material']}}] setAttribute v Titanio
{e}
[$p selectNodes {{./value[@n='material']}}] setAttribute v Aluminio
$p setAttribute n todo
{e}
$p setAttribute n placa_tria
$p setAttribute n borrado
{e}
$p setAttribute n placa_tria
set padre [$p parentNode]
$padre removeChild $p
{e}
$padre appendChild $p
set w [{g} {{//condition[@n='pared']/group/value[@n='nz']}}]
$w setAttribute v 0
{e}
$w setAttribute v 4
set h [{g} {{//container[@n='analisis']/value[@n='hilos']}}]
$h setAttribute v 0
{e}
$h setAttribute v 2
# --- evento con datos malos: cancela
GiD_Process Mescape Files SaveAs {{{d}/placas.gid}} escape
$w setAttribute v 0
GiD_Process Mescape Files WriteCalcFile
puts $log "cancela|[GiD_Info LastOutCalcFailFlag]|[llength [glob -nocomplain {{{d}/placas.gid/*.rad}}]]"
$w setAttribute v 4
# --- carpeta de OpenCourant
puts $log "carpeta|[OpenCourant::Carpeta]|[OpenCourant::CarpetaValida [OpenCourant::Carpeta]]"
puts $log "carpeta mala|[catch {{ OpenCourant::GuardarCarpeta {{{d}}} }}]"
OpenCourant::GuardarCarpeta $::env(OC)
puts $log "guardada|[file exists [OpenCourant::FicheroPreferencias]]|[OpenCourant::Carpeta]"
# --- guardar, cerrar, reabrir y escribir
GiD_Process Mescape Files Save
GiD_Process Mescape Files New No escape
GiD_Process Mescape Files Read {{{d}/placas.gid}} escape
puts $log "reabierto|$::problemtype_current(Name)|[llength [OpenCourant::Grupos parts]]|[gid_groups_conds::give_mesh_unit]"
puts $log "caso|[OpenCourant::Escribir {{{d}/placas.dat}}]"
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
    print("ok " if ok else "MAL", name, "" if ok else detail)


nums = lambda line: [float(t) for t in line.split()]
with tempfile.TemporaryDirectory() as d:
    d = Path(d).as_posix()
    rows = run_tcl(tcl(d), imagenes=False)
    errors = [r for r in rows if r[0] == "error"]
    wanted = ["ninguna Part", "ninguna Part", "'Titanio'", "dos Parts", "'borrado'", "no están en ninguna Part", "es nula", "hilos"]
    for r, w in zip(errors, wanted):
        check(f"mensaje: {r[2]}", r[1] == "1" and w in r[2] and r[3] == "0", r)
    check("todos los errores previstos", len(errors) == len(wanted))
    info = {r[0]: r[1:] for r in rows}
    nq, nt = map(int, info["malla"])
    check("la geometria empieza en mm", info["unidad inicial"] == ["mm"], info["unidad inicial"])
    check("el evento cancela y no deja .rad", info["cancela"] == ["2", "0"], info["cancela"])
    check("carpeta por la variable OC", info["carpeta"][1] == "1", info["carpeta"])
    check("rechaza una carpeta que no es OpenCourant", info["carpeta mala"] == ["1"])
    check("guarda la carpeta", info["guardada"][0] == "1", info["guardada"])
    check("modelo guardado y reabierto", info["reabierto"] == ["opencourant", "2", "m"], info["reabierto"])

    c = cards(Path(d, "placas_0000.rad"))
    check("cuadrilateros y triangulos en su Part", nq > 0 and nt > 0 and (len(c["/SHELL/1"]), len(c["/SH3N/2"])) == (nq, nt))
    check("metros a mm", max(nums(l)[1] for l in c["/NODE"]) == 300 and {nums(l)[3] for l in c["/NODE"]} == {2.0})
    m = c["/MAT/PLAS_JOHNS/2"]
    check("aluminio en kg/mm3 y GPa", [nums(m[1])[0], *nums(m[2])[:2], *nums(m[3])[:3]] == [2.7e-6, 70, 0.33, 0.12, 0.2, 0.3], m)
    p = c["/PROP/SHELL/2"]
    check("lamina fina: 3 puntos, 1 mm", nums(p[3])[:2] == [3, 1], p)
    check("Part 2 usa propiedad 2 y material 2", nums(c["/PART/2"][1]) == [2, 2, 0])
    check("-36 km/h = -10 mm/ms", nums(c["/INIVEL/TRA/1"][1])[:3] == [0, 0, -10], c["/INIVEL/TRA/1"])
    check("masa por nodo de 5 g", nums(c["/ADMAS/0/1"][1])[0] == 0.005)
    check("titulo solo ASCII", c["/ADMAS/0/1"][0] == "borde _", c["/ADMAS/0/1"])
    check("normal unitaria", nums(c["/RWALL/PLANE/1"][4]) == [0, 0, 1])
    e = Path(d, "placas_0001.rad").read_text()
    check("Engine en ms y sin velocidad", "\n0.5\n" in e and "0.0 0.25" in e and "VECT/VEL" not in e, e)

    r = subprocess.run([sys.executable, RUNNER, "placas", "--oc", os.environ["OC"], "--hilos", "2"], cwd=d, capture_output=True, text=True, errors="replace")
    out = Path(d, "placas_0000.out").read_text(errors="replace")
    counts = [int(re.search(rf"^ +(\d+) {k}\(S\)", out, re.M)[1]) for k in ("ERROR", "WARNING")]
    check(f"calcula con 0 errores y 0 avisos: {counts}", r.returncode == 0 and counts == [0, 0] and not r.stderr,
          r.stderr + "\n".join(l for l in out.splitlines() if "WARNING" in l or "ERROR" in l))
    last = read_vtk(sorted(Path(d).glob("placasA0??.vtk"))[-1])
    check("la placa se frena en la pared", 1.5 < max(map(abs, last["vectors"]["Displacement"][1])) < 12)

    # fallo del solver: mensaje en stderr (GiD lo muestra) y ningun resultado viejo que confunda
    rad = Path(d, "placas_0000.rad")
    rad.write_text(rad.read_text(encoding="cp1252").replace("/MAT/PLAS_JOHNS/2", "/MAT/PLAS_JOHNS/9"), encoding="cp1252")
    r = subprocess.run([sys.executable, RUNNER, "placas", "--oc", os.environ["OC"]], cwd=d, capture_output=True, text=True, errors="replace")
    check("un modelo malo da mensaje y no deja resultados", r.returncode != 0 and "Starter con errores" in r.stderr
          and not Path(d, "placas.post.res").exists(), r.stderr)
sys.exit(1 if bad else 0)

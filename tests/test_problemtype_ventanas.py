#!/usr/bin/env python3
"""Menu, arbol y descarga del problemtype con Tk cargado (GiD minimizado). Uso: GID=<GiD> python tests/test_problemtype_ventanas.py

No sustituye a mirar las ventanas: solo detecta errores de Tcl al crearlas.
"""
import sys
from gid_offscreen import run_tcl
from monta_tubo import AYUDAS

rows = run_tcl("""
set ::fallos [list]
proc ::bgerror { m } { lappend ::fallos $m }
proc Opciones { } {
  set n 0
  foreach k [array names ::MenuEntries] { incr n [llength [lsearch -all $::MenuEntries($k) "Carpeta de OpenCourant*"]] }
  return $n
}
proc Ventanas { w } { set r [list $w]; foreach h [winfo children $w] { lappend r {*}[Ventanas $h] }; return $r }
""" + AYUDAS + """
update; after 500; update
puts $log "tk|[GidUtils::IsTkDisabled]"
puts $log "menu|[Opciones]"
# -n2 arranca con las ventanas desactivadas
GiD_Project set disable_windows 0
GidUtils::OpenWindow CUSTOMLIB
update; after 800; update
puts $log "arbol|[GidUtils::ExistsWindow CUSTOMLIB]"
GiDMenu::UpdateMenus; OpenCourant::Menu; update
puts $log "menu repetido|[Opciones]"
set textos [list]
foreach w [Ventanas .gid] {
  if { [winfo class $w] eq "TreeCtrl" } {
    foreach i [$w item children root] { foreach j [concat $i [$w item descendants $i]] { catch { lappend textos [$w item text $j 0] } } }
  }
}
gid_groups_conds::copyNode {//blockdata[@n='material' and @name='Acero']} {//container[@n='materiales']}
[lindex [[$::gid_groups_conds::doc documentElement] selectNodes {//blockdata[@n='material']}] end] setAttribute name Aluminio
foreach n {propiedad material} {
  puts $log "lista $n|[get_domnode_attribute [[$::gid_groups_conds::doc documentElement] selectNodes "//condition\[@n='parts'\]/value\[@n='$n'\]"] values]"
}
puts $log "textos|[join $textos /]"
GiD_Process Mescape Data Defaults ProblemType Yes UNKNOWN escape
update; after 500; update
puts $log "descargado|[GiD_Info Project ProblemType]|[Opciones]"
puts $log "fallos|$::fallos"
""", imagenes=False, ventanas=True)
for r in rows:
    print(r)
info = {r[0]: r[1:] for r in rows}
ok = (info["tk"] == ["0"] and info["menu"] == ["1"] and info["menu repetido"] == ["1"] and info["arbol"] == ["1"]
      and info["lista propiedad"] == ["Lamina"] and info["lista material"] == ["Acero,Aluminio"]
      and "Parts" in info["textos"][0] and info["descargado"][1] == "0" and info["fallos"] == [""])
print("ok" if ok else "MAL")
sys.exit(0 if ok else 1)

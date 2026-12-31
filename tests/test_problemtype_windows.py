#!/usr/bin/env python3
"""Menu, toolbar, tree, icons and unloading of the problemtype with Tk loaded (GiD minimised).

Usage: GID=<GiD> python tests/test_problemtype_windows.py

It does not replace looking at the windows: it only detects Tcl errors when they are created.
"""
import sys
from gid_offscreen import run_tcl
from build_tube import HELPERS

rows = run_tcl("""
set ::failures [list]
proc ::bgerror { m } { lappend ::failures $m }
proc Options { } {
  set n 0
  foreach k [array names ::MenuEntries] { incr n [llength [lsearch -all $::MenuEntries($k) "OpenCourant folder*"]] }
  return $n
}
proc Windows { w } { set r [list $w]; foreach h [winfo children $w] { lappend r {*}[Windows $h] }; return $r }
""" + HELPERS + r"""
update; after 500; update
puts $log "tk|[GidUtils::IsTkDisabled]"
puts $log "menu|[Options]"
# -n2 starts with the windows disabled
GiD_Project set disable_windows 0
GidUtils::OpenWindow CUSTOMLIB
update; after 800; update
puts $log "tree|[GidUtils::ExistsWindow CUSTOMLIB]"
GiDMenu::UpdateMenus; OpenCourant::Menu; update
puts $log "menu repeated|[Options]"
set texts [list]
set drawn 0
foreach w [Windows .gid] {
  if { [winfo class $w] eq "TreeCtrl" } {
    foreach i [$w item children root] { foreach j [concat $i [$w item descendants $i]] {
      catch { lappend texts [$w item text $j 0] }
      catch { if { [image width [$w item element cget $j 0 e_image -image]] == 18 } { incr drawn } }
    } }
  }
}
puts $log "tree icons|$drawn|[llength $texts]"
# the menu gives GiD the files, and GiD draws them when the menu opens
set sizes [list]
foreach icon [concat $::MenuIcons([lsearch $::MenuNames OpenCourant]) $::MenuIcons([lsearch $::MenuNames OpenCourant],0)] {
  set image [gid_themes::GetImage $icon menu]
  lappend sizes [file exists $icon][expr {[image width $image] == [image height $image]}]
}
puts $log "menu icons|[join $sizes /]"
set buttons 0
foreach w [winfo children $::OpenCourant::toolbar] {
  if { [winfo class $w] eq "TButton" && [image width [$w cget -image]] > 16 } { incr buttons }
}
puts $log "toolbar|$buttons|[llength [lsearch -all -index 0 $::ToolbarsPriv(toolbars) "OpenCourant bar"]]"
OpenCourant::Toolbar; update
puts $log "toolbar repeated|[llength [lsearch -all [winfo children .gid] .gid.bitmapsOpenCourant*]]"
# the buttons that go to a branch of the tree
set selected [list]
foreach branch {materials properties parts solids loads contacts} {
  OpenCourant::OpenTree $branch; update
  set t [lindex [OpenCourant::TreeWidgets .gid.central.boundaryconds] 0]
  lappend selected [$t item text [$t selection get] 0][$t item state get [$t selection get] open]
}
puts $log "branches|[join $selected /]"
gid_groups_conds::copyNode {//blockdata[@n='material' and @name='Steel']} {//container[@n='materials']}
[lindex [[$::gid_groups_conds::doc documentElement] selectNodes {//blockdata[@n='material']}] end] setAttribute name Aluminium
foreach n {property material} {
  puts $log "list $n|[get_domnode_attribute [[$::gid_groups_conds::doc documentElement] selectNodes "//condition\[@n='parts'\]/value\[@n='$n'\]"] values]"
}
GiD_Groups create floor
set root [$::gid_groups_conds::doc documentElement]
foreach {c n} {solids property force curve contact secondary} {
  puts $log "list $n of $c|[get_domnode_attribute [$root selectNodes "//condition\[@n='$c'\]/value\[@n='$n'\]"] values]"
}
set law [$root selectNodes {//blockdata[@name='Steel']/value[@n='law']}]
foreach v {elastic plastic} {
  $law setAttribute v $v
  gid_groups_conds::check_node_dependencies $law
  puts $log "yield stress when $v|[get_domnode_attribute [$root selectNodes {//blockdata[@name='Steel']/value[@n='a']}] state]"
}
set shape [$root selectNodes {//blockdata[@n='beam']/value[@n='shape']}]
foreach v {"" tube rectangle general circle} {
  if { $v ne "" } { $shape setAttribute v $v; gid_groups_conds::check_node_dependencies $shape }
  set shown {}
  foreach f [[$shape parentNode] selectNodes ./value] { if { [get_domnode_attribute $f state] ne "hidden" } { lappend shown [$f @n] } }
  lappend sections $shown
}
puts $log "fields of a section|[join $sections /]"
puts $log "texts|[join $texts /]"
set k [lsearch $::MenuNames OpenCourant]
puts $log "options|[join $::MenuEntries($k) /]|[join $::MenuEntries($k,0) /]"
# without a folder, only the calculation asks for it: GiD also calls BatArguments when the Calculate menu opens
foreach p {Folder ChooseFolder} { rename OpenCourant::$p ::saved_$p }
set ::asked 0
proc OpenCourant::Folder { } { return "" }
proc OpenCourant::ChooseFolder { } { incr ::asked }
OpenCourant::BatArguments C:/model.gid model
set r [list $::asked]
lappend r [lindex [OpenCourant::BeforeRun bat model C:/model.gid pt gid] 0] $::asked
foreach p {Folder ChooseFolder} { rename OpenCourant::$p {}; rename ::saved_$p OpenCourant::$p }
puts $log "asks for the folder|[join $r /]"
# an example from the menu, over a model without changes
GiD_Process Mescape Files New No escape
GiD_Process Mescape Data Defaults ProblemType $::OpenCourant::dir escape
eval [string map {{-np- } {}} [lindex $::MenuCommands($k,0) 1]]
update; after 500; update
puts $log "example|[GiD_Info Mesh NumElements]|[GiD_Info Project ProblemType]|[Options]"
GiD_Process Mescape Data Defaults ProblemType Yes UNKNOWN escape
update; after 500; update
puts $log "unloaded|[GiD_Info Project ProblemType]|[Options]|[winfo exists .gid.bitmapsOpenCourant]|[lsearch -index 0 $::ToolbarsPriv(toolbars) "OpenCourant bar"]"
puts $log "failures|$::failures"
""", images=False, windows=True)
for r in rows:
    print(r)
info = {r[0]: r[1:] for r in rows}
ok = (info["tk"] == ["0"] and info["menu"] == ["1"] and info["menu repeated"] == ["1"] and info["tree"] == ["1"]
      and info["list property"] == ["Shell"] and info["list material"] == ["Steel,Aluminium"]
      and info["list property of solids"] == ["Solid"] and info["list curve of force"] == ["Constant"]
      and info["list secondary of contact"] == ["(itself),floor"]
      and info["yield stress when elastic"] == ["hidden"] and info["yield stress when plastic"] == ["normal"]
      and info["fields of a section"] == ["shape d/shape d t/shape b h/shape area Iyy Izz J/shape d"]
      and info["options"] == ["Examples/OpenCourant folder.../User guide",
                              "Tube against a wall/Steel bar in tension/Ball against a plate/Frame of beams/Block hanging from springs/"
                              "Plate under a pressure pulse/Ball through a plate"]
      and info["asks for the folder"] == ["0/-cancel-/1"]
      and info["example"][0] == "256" and info["example"][2] == "1"
      and "Shell parts/Solid parts/Beam parts/Springs" in info["texts"][0] and info["unloaded"][1:] == ["0", "0", "-1"]
      and info["tree icons"][0] == info["tree icons"][1] != "0" and info["menu icons"] == ["/".join(["11"] * 10)]
      and info["toolbar"] == ["11", "1"] and info["toolbar repeated"] == ["1"]
      and info["branches"] == ["Materials1/Properties1/Shell parts1/Solid parts1/Constraints and loads1/Contacts1"]
      and info["failures"] == [""])
print("ok" if ok else "BAD")
sys.exit(0 if ok else 1)

# Problemtype opencourant: GiD events and procedures called by the tree (.spd)

proc GiD_Event_InitProblemtype { dir } {
    set ::OpenCourant::dir $dir
    foreach script {writing.tcl execution.tcl examples.tcl gui.tcl} {
        uplevel #0 [list source -encoding utf-8 [file join $dir scripts $script]]
    }
    GiD_RegisterEvent GiD_Event_AfterWriteCalculationFile OpenCourant::OnWrite PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_SelectGIDBatFile OpenCourant::BatArguments PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_BeforeRunCalculation OpenCourant::BeforeRun PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_AfterLoadResults OpenCourant::LoadCurves PROBLEMTYPE opencourant
    GiD_RegisterPluginAddedMenuProc OpenCourant::Menu
    OpenCourant::Menu
    OpenCourant::Toolbar
    if { ![GidUtils::IsTkDisabled] } {
        GidUtils::OpenWindow CUSTOMLIB
    }
}

proc GiD_Event_EndProblemtype { } {
    GiD_UnRegisterEvents PROBLEMTYPE opencourant
    GiD_UnRegisterPluginAddedMenuProc OpenCourant::Menu
    OpenCourant::RemoveMenu
    OpenCourant::RemoveToolbar
    if { ![GidUtils::IsTkDisabled] } {
        GiDMenu::UpdateMenus
    }
}

namespace eval OpenCourant {
    variable dir ""
}

# names of the blockdata of one type (material, shell, solid, curve), for the drop-down lists
proc OpenCourant::Names { node type } {
    set names [list]
    foreach b [[$node ownerDocument] selectNodes [format_xpath {//blockdata[@n=%s]} $type]] {
        lappend names [$b @name]
    }
    return [join $names ,]
}

proc OpenCourant::ContactGroups { } {
    return [join [concat [list (itself)] [GiD_Groups list]] ,]
}

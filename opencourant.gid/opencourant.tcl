# Problemtype opencourant: GiD events and procedures called by the tree (.spd)

proc GiD_Event_InitProblemtype { dir } {
    set ::OpenCourant::dir $dir
    foreach script {writing.tcl execution.tcl} {
        uplevel #0 [list source -encoding utf-8 [file join $dir scripts $script]]
    }
    GiD_RegisterEvent GiD_Event_AfterWriteCalculationFile OpenCourant::OnWrite PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_SelectGIDBatFile OpenCourant::BatArguments PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_BeforeRunCalculation OpenCourant::BeforeRun PROBLEMTYPE opencourant
    GiD_RegisterPluginAddedMenuProc OpenCourant::Menu
    OpenCourant::Menu
    if { ![GidUtils::IsTkDisabled] } {
        GidUtils::OpenWindow CUSTOMLIB
    }
}

proc GiD_Event_EndProblemtype { } {
    GiD_UnRegisterEvents PROBLEMTYPE opencourant
    GiD_UnRegisterPluginAddedMenuProc OpenCourant::Menu
    OpenCourant::RemoveMenu
    if { ![GidUtils::IsTkDisabled] } {
        GiDMenu::UpdateMenus
    }
}

namespace eval OpenCourant {
    variable dir ""
    variable menu_option "OpenCourant folder..."
}

proc OpenCourant::Menu { } {
    variable menu_option
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # GiD may call this several times without rebuilding the menus first
    OpenCourant::RemoveMenu
    GiDMenu::InsertOption "Calculate" [list $menu_option] end PRE OpenCourant::ChooseFolder "" "" insertafter _
    GiDMenu::UpdateMenus
}

proc OpenCourant::RemoveMenu { } {
    variable menu_option
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # raises an error if the menu does not exist
    catch { GiDMenu::RemoveOption "Calculate" [list $menu_option] PRE _ }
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

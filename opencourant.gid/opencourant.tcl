# Problemtype opencourant: GiD events and procedures called by the tree (.spd)

proc GiD_Event_InitProblemtype { dir } {
    set ::OpenCourant::dir $dir
    foreach script {writing.tcl execution.tcl examples.tcl} {
        uplevel #0 [list source -encoding utf-8 [file join $dir scripts $script]]
    }
    GiD_RegisterEvent GiD_Event_AfterWriteCalculationFile OpenCourant::OnWrite PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_SelectGIDBatFile OpenCourant::BatArguments PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_BeforeRunCalculation OpenCourant::BeforeRun PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_AfterLoadResults OpenCourant::LoadCurves PROBLEMTYPE opencourant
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
}

proc OpenCourant::Menu { } {
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # GiD may call this several times without rebuilding the menus first
    OpenCourant::RemoveMenu
    GiDMenu::Create "OpenCourant" PRE -1 =
    # Create leaves an empty option: the first one replaces it. A submenu needs its option first
    GiDMenu::InsertOption "OpenCourant" [list "Examples"] 0 PRE "" "" "" replace =
    foreach { name proc } $OpenCourant::Examples::models {
        GiDMenu::InsertOption "OpenCourant" [list "Examples" $name] end PRE [list OpenCourant::Examples::Open $proc] "" "" insertafter =
    }
    GiDMenu::InsertOption "OpenCourant" [list "OpenCourant folder..."] end PRE OpenCourant::ChooseFolder "" "" insertafter =
    GiDMenu::InsertOption "OpenCourant" [list "User guide"] end PRE OpenCourant::Guide "" "" insertafter =
    GiDMenu::UpdateMenus
}

proc OpenCourant::RemoveMenu { } {
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # raises an error if the menu does not exist
    catch { GiDMenu::Delete "OpenCourant" PRE = }
}

proc OpenCourant::Guide { } {
    variable dir
    set file [file join $dir help guide.html]
    if { [catch { VisitWeb [file nativename $file] } msg] } {
        WarnWin "The guide could not be opened: $msg\nIt is in $file"
    }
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

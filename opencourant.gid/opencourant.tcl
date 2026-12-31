# Problemtype opencourant: eventos de GiD y procedimientos que llama el arbol (.spd)

proc GiD_Event_InitProblemtype { dir } {
    set ::OpenCourant::dir $dir
    foreach script {escritura.tcl ejecucion.tcl} {
        uplevel #0 [list source -encoding utf-8 [file join $dir scripts $script]]
    }
    GiD_RegisterEvent GiD_Event_AfterWriteCalculationFile OpenCourant::AlEscribir PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_SelectGIDBatFile OpenCourant::ArgumentosBat PROBLEMTYPE opencourant
    GiD_RegisterEvent GiD_Event_BeforeRunCalculation OpenCourant::AntesDeCalcular PROBLEMTYPE opencourant
    GiD_RegisterPluginAddedMenuProc OpenCourant::Menu
    OpenCourant::Menu
    if { ![GidUtils::IsTkDisabled] } {
        GidUtils::OpenWindow CUSTOMLIB
    }
}

proc GiD_Event_EndProblemtype { } {
    GiD_UnRegisterEvents PROBLEMTYPE opencourant
    GiD_UnRegisterPluginAddedMenuProc OpenCourant::Menu
    OpenCourant::QuitarMenu
    if { ![GidUtils::IsTkDisabled] } {
        GiDMenu::UpdateMenus
    }
}

namespace eval OpenCourant {
    variable dir ""
    variable opcion_menu "Carpeta de OpenCourant..."
}

proc OpenCourant::Menu { } {
    variable opcion_menu
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # GiD puede llamar varias veces sin rehacer antes los menus
    OpenCourant::QuitarMenu
    GiDMenu::InsertOption "Calculate" [list $opcion_menu] end PRE OpenCourant::ElegirCarpeta "" "" insertafter _
    GiDMenu::UpdateMenus
}

proc OpenCourant::QuitarMenu { } {
    variable opcion_menu
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # da error si el menu no existe
    catch { GiDMenu::RemoveOption "Calculate" [list $opcion_menu] PRE _ }
}

# nombres de los blockdata de un tipo (material, lamina), para los desplegables de Parts
proc OpenCourant::Nombres { nodo tipo } {
    set nombres [list]
    foreach b [[$nodo ownerDocument] selectNodes [format_xpath {//blockdata[@n=%s]} $tipo]] {
        lappend nombres [$b @name]
    }
    return [join $nombres ,]
}

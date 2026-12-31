# OpenCourant menu and toolbar. The icons are drawn by tools/build_icons.py

namespace eval OpenCourant {
    # global arrays that CreateOtherBitmaps needs
    variable bitmaps
    variable commands
    variable helps
    variable toolbar ""
}

# 24 px icon, for the menu and the toolbar
proc OpenCourant::Icon { name } {
    return [file join $::OpenCourant::dir images toolbar $name.svg]
}

proc OpenCourant::Menu { } {
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # GiD may call this several times without rebuilding the menus first
    OpenCourant::RemoveMenu
    GiDMenu::Create "OpenCourant" PRE -1 =
    # Create leaves an empty option: the first one replaces it. A submenu needs its option first
    GiDMenu::InsertOption "OpenCourant" [list "Examples"] 0 PRE "" "" [Icon examples] replace =
    foreach { name proc } $OpenCourant::Examples::models {
        GiDMenu::InsertOption "OpenCourant" [list "Examples" $name] end PRE [list OpenCourant::Examples::Open $proc] \
            "" [Icon example-[string tolower $proc]] insertafter =
    }
    GiDMenu::InsertOption "OpenCourant" [list "OpenCourant folder..."] end PRE OpenCourant::ChooseFolder "" [Icon folder] insertafter =
    GiDMenu::InsertOption "OpenCourant" [list "User guide"] end PRE OpenCourant::Guide "" [Icon guide] insertafter =
    GiDMenu::UpdateMenus
}

proc OpenCourant::RemoveMenu { } {
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    # raises an error if the menu does not exist
    catch { GiDMenu::Delete "OpenCourant" PRE = }
}

# GiD calls this again, with the place where the user left the bar, when it rebuilds its toolbars
proc OpenCourant::Toolbar { {type "DEFAULT INSIDELEFT"} } {
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    variable bitmaps
    variable commands
    variable helps
    variable toolbar
    set images [list]
    set actions [list]
    set texts [list]
    foreach { image command help } {
        tree        {-np- GidUtils::ToggleWindow CUSTOMLIB}   "Show or hide the data tree"
        ---         {}                                        ""
        materials   {-np- OpenCourant::OpenTree materials}    "Materials"
        properties  {-np- OpenCourant::OpenTree properties}   "Properties of shells and solids"
        shell       {-np- OpenCourant::OpenTree parts}        "Shell parts: surfaces with their property and material"
        solid       {-np- OpenCourant::OpenTree solids}       "Solid parts: volumes with their property and material"
        loads       {-np- OpenCourant::OpenTree loads}        "Constraints and loads"
        contacts    {-np- OpenCourant::OpenTree contacts}     "Contacts"
        ---         {}                                        ""
        mesh        {Meshing Generate}                        "Generate the mesh"
        calculate   {Utilities Calculate}                     "Calculate with OpenCourant"
        log         {-np- PWViewOutput}                       "Output of the calculation"
        ---         {}                                        ""
        guide       {-np- OpenCourant::Guide}                 "User guide"
    } {
        lappend images [expr {$image eq "---" ? $image : "images/toolbar/$image.svg"}]
        lappend actions $command
        lappend texts $help
    }
    set bitmaps(0) $images
    set commands(0) $actions
    set helps(0) $texts
    set toolbar [CreateOtherBitmaps OpenCourant "OpenCourant bar" ::OpenCourant::bitmaps ::OpenCourant::commands \
        ::OpenCourant::helps $::OpenCourant::dir OpenCourant::Toolbar $type Pre]
    AddNewToolbar "OpenCourant bar" PreOpenCourantWindowGeom OpenCourant::Toolbar "OpenCourant bar"
}

proc OpenCourant::RemoveToolbar { } {
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    variable toolbar
    ReleaseToolbar "OpenCourant bar"
    if { $toolbar ne "" && [winfo exists $toolbar] } {
        destroy $toolbar
    }
    set toolbar ""
}

# shows the data tree with one of its branches selected
proc OpenCourant::OpenTree { name } {
    if { [GidUtils::IsTkDisabled] } {
        return
    }
    set node [[OpenCourant::Root] selectNodes [format_xpath {/*/container[@n=%s]|/*/condition[@n=%s]} $name $name]]
    if { $node eq "" } {
        return
    }
    gid_groups_conds::open_conditions menu -select_xpath [$node toXPath]
    # GiD 18.2 opens the branch but selects its last child: select the branch itself.
    # This uses names of customLib: if they change, the selection stays as GiD leaves it
    catch {
        foreach tree [OpenCourant::TreeWidgets .gid.central.boundaryconds] {
            foreach item [$tree item children root] {
                if { [$tree item element cget $item 0 e_text -data] eq $node } {
                    $tree selection clear all
                    $tree selection add $item
                    $tree activate $item
                    $tree see $item
                }
            }
        }
    }
}

proc OpenCourant::TreeWidgets { window } {
    set found [list]
    if { [winfo exists $window] } {
        if { [winfo class $window] eq "TreeCtrl" } {
            lappend found $window
        }
        foreach child [winfo children $window] {
            lappend found {*}[OpenCourant::TreeWidgets $child]
        }
    }
    return $found
}

proc OpenCourant::Guide { } {
    variable dir
    set file [file join $dir help guide.html]
    if { [catch { VisitWeb [file nativename $file] } msg] } {
        WarnWin "The guide could not be opened: $msg\nIt is in $file"
    }
}

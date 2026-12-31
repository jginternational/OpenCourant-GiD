# Example models. Each proc draws, assigns and meshes a model that is ready to run.
# tests/test_examples.py runs them all; docs/guide.md explains them.

namespace eval OpenCourant::Examples {
    # menu name -> proc. The icon of the menu is images/toolbar/example-<proc in lower case>.svg
    variable models {
        "Tube against a wall" Tube
        "Steel bar in tension" Bar
        "Ball against a plate" Ball
    }
}

# called by the menu: starts a new model and builds the example in it
proc OpenCourant::Examples::Open { name } {
    set changes [GiD_Info Project AreChanges]
    if { $changes && ![GidUtils::IsTkDisabled] } {
        set answer [MessageBoxOptionsButtons "OpenCourant" "The current model has unsaved changes.\nClose it without saving?" \
            [list yes no] [list Yes No] question ""]
        if { $answer ne "yes" } {
            return
        }
    }
    set dir $::OpenCourant::dir
    GiD_Process Mescape Files New {*}[expr {$changes ? "No" : ""}] escape
    GiD_Process Mescape Data Defaults ProblemType $dir escape
    OpenCourant::Examples::$name
    if { ![GidUtils::IsTkDisabled] } {
        GidUtils::CloseWindow MESHPROGRESS
        GiD_Process Mescape Meshing MeshView 'Rotate Angle 30 25 escape 'Zoom Frame escape
        gid_groups_conds::actualize_conditions_window
        GidUtils::SetWarnLine "Example ready: save the model and choose Calculate > Calculate"
    }
}

# --- tools ---

# sets values of a tree node: name value units ...
proc OpenCourant::Examples::Put { xpath args } {
    set nodes [[OpenCourant::Root] selectNodes $xpath]
    if { [llength $nodes] != 1 } {
        error "xpath $xpath: [llength $nodes] nodes"
    }
    foreach { n v u } $args {
        set value [$nodes selectNodes [format_xpath {./value[@n=%s]} $n]]
        if { $value eq "" } {
            error "$n does not exist in $xpath"
        }
        $value setAttribute v $v
        if { $u ne "" } {
            $value setAttribute units $u
        }
    }
}

# assigns a group to a condition, with its values
proc OpenCourant::Examples::Assign { condition group ov args } {
    set xpath [format_xpath {//condition[@n=%s]} $condition]
    [gid_groups_conds::AddConditionGroupOnXPath $xpath $group] setAttribute ov $ov
    Put $xpath[format_xpath {/group[@n=%s]} $group] {*}$args
}

proc OpenCourant::Examples::Group { name over ids } {
    GiD_Groups create $name
    GiD_EntitiesGroups assign $name $over $ids
}

# lines whose two ends meet a condition on their coordinates: x1 y1 z1 x2 y2 z2
proc OpenCourant::Examples::Lines { condition } {
    set found [list]
    foreach l [GiD_Geometry list line] {
        lassign [lrange [GiD_Geometry get line $l] 2 3] p q
        lassign [lrange [GiD_Geometry get point $p] 1 3] x1 y1 z1
        lassign [lrange [GiD_Geometry get point $q] 1 3] x2 y2 z2
        if $condition { lappend found $l }
    }
    return $found
}

# surface whose centre is at a point
proc OpenCourant::Examples::Surface { x y z } {
    foreach s [GiD_Geometry list surface] {
        lassign [GiD_Geometry get surface $s label_position] a b c
        if { abs($a-$x)+abs($b-$y)+abs($c-$z) < 0.01 } {
            return $s
        }
    }
    error "there is no surface at $x $y $z"
}

proc OpenCourant::Examples::Mesh { size } {
    GiD_Process Mescape Meshing Generate $size MeshingParametersFrom=Preferences Mescape
}

# --- models ---

# square tube, 80 x 80 x 240 mm and 1.5 mm thick, with 100 kg on its end, against a rigid wall at 10 m/s
proc OpenCourant::Examples::Tube { } {
    foreach { x y } { 0 0 80 0 80 80 0 80 } { GiD_Geometry create point append Layer0 $x $y 1 }
    foreach { p q } { 1 2 2 3 3 4 4 1 } { GiD_Geometry create line append stline Layer0 $p $q }
    GiD_Process Mescape Utilities Copy Lines DoExtrude Surfaces MaintainLayers \
        Translation FNoJoin 0,0,0 FNoJoin 0,0,240 1:4 escape Mescape
    set surfaces [GiD_Geometry list surface]
    Group tube surfaces $surfaces
    Group end lines [Lines { $z1 > 200 && $z2 > 200 }]

    Assign parts tube surface
    Assign velocity tube surface vz -10 m/s
    Assign mass end line value 100 kg
    Assign wall tube surface distance 2 mm

    GiD_Process Mescape Meshing ElemType Quadrilateral $surfaces escape
    GiD_Process Mescape Meshing Structured Surfaces {*}$surfaces escape \
        10 {*}[Lines { $z1 == $z2 }] escape 30 {*}[Lines { $z1 != $z2 }] escape escape
    Mesh 8
}

# an eighth of a bar: 10 x 10 x 40 mm with three planes of symmetry, pulled at 2 m/s until it yields
proc OpenCourant::Examples::Bar { } {
    GiD_Process Mescape Geometry Create Object Rectangle 0,0,0 10,10,0 escape
    GiD_Process Mescape Utilities Copy Surfaces Duplicate DoExtrude Volumes MaintainLayers \
        Translation FNoJoin 0,0,0 FNoJoin 0,0,40 1 escape Mescape
    Group bar volumes 1
    Group symmetry_x surfaces [Surface 0 5 20]
    Group symmetry_y surfaces [Surface 5 0 20]
    Group symmetry_z surfaces [Surface 5 5 0]
    Group end surfaces [Surface 5 5 40]

    Put {//blockdata[@n='curve']} points "0 0; 0.2 1" {}
    [[OpenCourant::Root] selectNodes {//blockdata[@n='curve']}] setAttribute name Ramp
    Assign solids bar volume
    Assign fixed symmetry_x surface ty No {} tz No {}
    Assign fixed symmetry_y surface tx No {} tz No {}
    Assign fixed symmetry_z surface tx No {} ty No {}
    Assign impvel end surface value 2 m/s curve Ramp {}
    Put {//container[@n='analysis']} end_time 1.01 ms
    Put {//container[@n='output']} dt_anim 0.1 ms

    GiD_Process Mescape Meshing ElemType Hexahedra 1 escape
    GiD_Process Mescape Meshing Structured Volumes 1 escape \
        4 {*}[Lines { $z1 == $z2 }] escape 16 {*}[Lines { $z1 != $z2 }] escape escape
    Mesh 3
}

# rigid steel ball, 40 mm across, at 20 m/s against a clamped plate of 200 x 200 x 2 mm
proc OpenCourant::Examples::Ball { } {
    GiD_Process Mescape Geometry Create Object Rectangle -100,-100,0 100,100,0 escape
    set edges [GiD_Geometry list line]
    GiD_Process Mescape Geometry Create Object Sphere 0,0,22 20 escape escape Mescape
    Group plate surfaces 1
    Group edges lines $edges
    Group ball volumes 1
    Group ball_surface surfaces [lrange [GiD_Geometry list surface] 1 end]

    Put {//blockdata[@n='shell']} thickness 2 mm
    Assign parts plate surface
    Assign solids ball volume
    Assign rigid ball volume
    Assign velocity ball volume vz -20 m/s
    Assign fixed edges line rx Yes {} ry Yes {} rz Yes {}
    # the surface is the one of the solid: with the plate, contact would start half a thickness too soon
    Assign contact ball_surface surface secondary plate {} friction 0.1 {}
    Put {//container[@n='analysis']} end_time 3.01 ms
    Put {//container[@n='output']} dt_anim 0.15 ms

    GiD_Process Mescape Meshing ElemType Quadrilateral 1 escape
    GiD_Process Mescape Meshing Structured Surfaces 1 escape 40 {*}$edges escape escape
    Mesh 5
}

# Writes <case>_0000.rad (Starter) and <case>_0001.rad (Engine). Always in kg, mm, ms (stress in GPa).
# Fixed-width fields: integers 10 columns, reals 20. Formats checked against hm_cfg_files and docs/rad_format.md

namespace eval OpenCourant {
    # .spd magnitude -> working unit consistent with kg, mm, ms
    variable work_units
    array set work_units {L mm M kg T ms P GPa M/L^3 kg/mm^3 Velocity mm/ms F kN}
    # .spd condition -> {GiD element type, card, number of nodes}
    variable element_cards
    array set element_cards {
        parts {Quadrilateral /SHELL 4 Triangle /SH3N 3}
        solids {Hexahedra /BRICK 8 Tetrahedra /TETRA4 4}
    }
    # group of each rigid body -> main node, and node -> group of its rigid body
    variable main_nodes [dict create]
    variable rigid_nodes [dict create]
}

proc OpenCourant::OnWrite { filename error } {
    if { [catch { OpenCourant::Write $filename } msg options] } {
        if { [dict get $options -errorcode] ne "OPENCOURANT" } {
            append msg "\n[dict get $options -errorinfo]"
        }
        WarnWin $msg
        return -cancel-
    }
    return ""
}

# error in the user's data (without a Tcl trace)
proc OpenCourant::Fail { msg } {
    return -code error -errorcode OPENCOURANT $msg
}

proc OpenCourant::I { args } {
    return [format [string repeat "%10d" [llength $args]] {*}$args]
}

proc OpenCourant::F { args } {
    return [format [string repeat "%20.13g" [llength $args]] {*}$args]
}

proc OpenCourant::Line { txt } {
    GiD_WriteCalculationFile puts $txt
}

# card title: 100 columns, ASCII only
proc OpenCourant::Title { txt } {
    return [string range [regsub -all {[^ -~]} $txt _] 0 99]
}

# solver file names, without spaces or accents
proc OpenCourant::CaseName { model } {
    return [string range [regsub -all {[^A-Za-z0-9_-]} $model _] 0 39]
}

# value of <value n=...> inside a tree node, in the working unit
proc OpenCourant::Value { node n } {
    variable work_units
    set v [$node selectNodes [format_xpath {./value[@n=%s]} $n]]
    if { $v eq "" } {
        error "field $n is missing from the tree"
    }
    set magnitude [$v @unit_magnitude ""]
    if { $magnitude eq "" } {
        return [get_domnode_attribute $v v]
    }
    return [gid_groups_conds::convert_value_to $v $work_units($magnitude)]
}

proc OpenCourant::Root { } {
    return [$::gid_groups_conds::doc documentElement]
}

proc OpenCourant::Container { n } {
    return [[OpenCourant::Root] selectNodes [format_xpath {/*/container[@n=%s]} $n]]
}

proc OpenCourant::Groups { condition } {
    set nodes [list]
    foreach g [[OpenCourant::Root] selectNodes [format_xpath {//condition[@n=%s]/group} $condition]] {
        if { [$g @n] ni [GiD_Groups list] } {
            OpenCourant::Fail "Group '[$g @n]' ($condition) does not exist in the model."
        }
        lappend nodes $g
    }
    return $nodes
}

# numbers the blockdata used by some groups in order of use, starting at first: returns {name id ...}
proc OpenCourant::Number { parts field type {first 1} } {
    set ids [dict create]
    foreach p $parts {
        set name [OpenCourant::Value $p $field]
        if { [[OpenCourant::Root] selectNodes [format_xpath {//blockdata[@n=%s and @name=%s]} $type $name]] eq "" } {
            OpenCourant::Fail "Group '[$p @n]' uses '$name' ($field), which does not exist in the tree."
        }
        if { ![dict exists $ids $name] } {
            dict set ids $name [expr {[dict size $ids]+$first}]
        }
    }
    return $ids
}

proc OpenCourant::Block { type name } {
    return [[OpenCourant::Root] selectNodes [format_xpath {//blockdata[@n=%s and @name=%s]} $type $name]]
}

proc OpenCourant::Check { parts } {
    variable element_cards
    if { ![llength $parts] } {
        OpenCourant::Fail "There are no Parts: assign at least one group in 'Shell parts' or 'Solid parts'."
    }
    if { [GiD_Set Model(QuadraticType)] } {
        OpenCourant::Fail "The mesh is quadratic. Generate it with linear elements."
    }
    set assigned 0
    set seen [dict create]
    foreach p $parts {
        set group [$p @n]
        set own [list]
        foreach { type card nn } $element_cards([[$p parentNode] @n]) {
            lappend own {*}[GiD_EntitiesGroups get $group elements -element_type $type]
        }
        if { ![llength $own] } {
            OpenCourant::Fail "Part '$group' has no elements of its kind ([[$p parentNode] @pn]). Generate the mesh again."
        }
        if { [GiD_EntitiesGroups get $group elements -count] != [llength $own] } {
            OpenCourant::Fail "Part '$group' has elements that do not belong in '[[$p parentNode] @pn]'."
        }
        foreach e $own {
            if { [dict exists $seen $e] } {
                OpenCourant::Fail "Element $e is in two Parts: '[dict get $seen $e]' and '$group'."
            }
            dict set seen $e $group
        }
        incr assigned [llength $own]
    }
    set total [GiD_Info Mesh NumElements]
    if { $total != $assigned } {
        OpenCourant::Fail "[expr {$total-$assigned}] mesh elements are not in any Part."
    }
    set threads [OpenCourant::Value [OpenCourant::Container analysis] threads]
    if { ![string is integer -strict $threads] || $threads < 1 } {
        OpenCourant::Fail "The number of threads must be 1 or more."
    }
}

# nodes of a group, in a Tcl list
proc OpenCourant::Nodes { group } {
    set nodes [lrange [GiD_EntitiesGroups get $group nodes] 0 end]
    if { ![llength $nodes] } {
        OpenCourant::Fail "Group '$group' has no nodes. Generate the mesh again."
    }
    return $nodes
}

proc OpenCourant::WriteNodeGroup { id title nodes } {
    OpenCourant::Line "/GRNOD/NODE/$id"
    OpenCourant::Line [OpenCourant::Title $title]
    for { set k 0 } { $k < [llength $nodes] } { incr k 10 } {
        OpenCourant::Line [OpenCourant::I {*}[lrange $nodes $k $k+9]]
    }
}

# gives a main node, after the last one of the mesh, to each rigid body
proc OpenCourant::FindRigidBodies { } {
    variable main_nodes
    variable rigid_nodes
    set main_nodes [dict create]
    set rigid_nodes [dict create]
    set main [GiD_Info Mesh MaxNumNodes]
    foreach g [OpenCourant::Groups rigid] {
        set group [$g @n]
        foreach n [OpenCourant::Nodes $group] {
            if { [dict exists $rigid_nodes $n] } {
                OpenCourant::Fail "Node $n is in two rigid bodies: '[dict get $rigid_nodes $n]' and '$group'."
            }
            dict set rigid_nodes $n $group
        }
        dict set main_nodes $group [incr main]
    }
    if { [dict size $rigid_nodes] && [dict size $rigid_nodes] >= [GiD_Info Mesh NumNodes] } {
        OpenCourant::Fail "All the nodes are in rigid bodies. At least one deformable Part is needed: it sets the time step."
    }
}

# nodes where a constraint or load is applied: the main node if the group is a rigid body
proc OpenCourant::LoadNodes { group } {
    variable main_nodes
    variable rigid_nodes
    if { [dict exists $main_nodes $group] } {
        return [dict get $main_nodes $group]
    }
    set nodes [OpenCourant::Nodes $group]
    foreach n $nodes {
        if { [dict exists $rigid_nodes $n] } {
            set body [dict get $rigid_nodes $n]
            OpenCourant::Fail "Node $n of '$group' belongs to rigid body '$body'. To fix, push or move the body, use the group '$body'."
        }
    }
    return $nodes
}

# initial velocity: a rigid body also needs it in its main node
proc OpenCourant::VelocityNodes { group } {
    variable main_nodes
    set nodes [OpenCourant::Nodes $group]
    if { [dict size $main_nodes] } {
        set inside [dict create]
        foreach n $nodes { dict set inside $n 1 }
        dict for { body main } $main_nodes {
            set all 1
            foreach n [OpenCourant::Nodes $body] {
                if { ![dict exists $inside $n] } { set all 0; break }
            }
            if { $all } { lappend nodes $main }
        }
    }
    return $nodes
}

# faces of a surface group: shells, and faces of solids. Four nodes each; triangles repeat the last one
proc OpenCourant::Faces { group } {
    set faces [list]
    foreach { type n } { Triangle 3 Quadrilateral 4 } {
        foreach e [GiD_EntitiesGroups get $group elements -element_type $type] {
            lappend faces [lrange [GiD_Mesh get element $e connectivities] 0 $n-1]
        }
    }
    set found [dict create]
    lassign [GiD_EntitiesGroups get $group faces] elements sides
    foreach e $elements side $sides {
        set face [GiD_Mesh get element $e face $side]
        # an inner surface is a face of the solids on both sides
        set key [lsort -integer $face]
        if { [llength $face] > 2 && ![dict exists $found $key] } {
            dict set found $key 1
            # GiD orients the faces of solids inwards and the Starter wants them outwards (warning 3025)
            lappend faces [lreverse $face]
        }
    }
    if { ![llength $faces] } {
        OpenCourant::Fail "Contact surface '$group' has no shells or faces of solids. Generate the mesh again."
    }
    set out [list]
    foreach f $faces {
        lappend out [expr {[llength $f] == 3 ? [concat $f [lindex $f end]] : $f}]
    }
    return $out
}

# points of a curve: {time factor ...}, with the last factor kept (the solver would extrapolate)
proc OpenCourant::CurvePoints { name } {
    set points [list]
    set last ""
    foreach pair [split [string trim [OpenCourant::Value [OpenCourant::Block curve $name] points] "; "] ";"] {
        set pair [regexp -all -inline {[^\s,]+} $pair]
        lassign $pair t v
        if { [llength $pair] != 2 || ![string is double -strict $t] || ![string is double -strict $v] } {
            OpenCourant::Fail "Curve '$name': write pairs of time and factor separated by ';', for example: 0 0; 2 1"
        }
        if { ($last eq "" && $t != 0) || ($last ne "" && $t <= $last) } {
            OpenCourant::Fail "Curve '$name': the times must start at 0 and increase."
        }
        lappend points $t $v
        set last $t
    }
    if { $last eq "" } {
        OpenCourant::Fail "Curve '$name' has no points."
    }
    return [concat $points [expr {$last+1.0}] $v]
}

proc OpenCourant::Write { filename } {
    if { ![info exists ::gid_groups_conds::doc] } {
        OpenCourant::Fail "The data tree is not loaded."
    }
    set parts [concat [OpenCourant::Groups parts] [OpenCourant::Groups solids]]
    OpenCourant::Check $parts
    OpenCourant::FindRigidBodies
    set case [OpenCourant::CaseName [file rootname [file tail $filename]]]
    set folder [file dirname $filename]
    foreach { suffix proc } { _0000.rad WriteStarter _0001.rad WriteEngine } {
        set target [file join $folder $case$suffix]
        GiD_WriteCalculationFile init $target
        set failed [catch { OpenCourant::$proc $case $parts } msg options]
        GiD_WriteCalculationFile end
        if { $failed } {
            # do not leave a half-written file that could be run
            file delete $target
            return -options $options $msg
        }
    }
    return $case
}

proc OpenCourant::WriteStarter { case parts } {
    variable element_cards
    variable main_nodes
    variable rigid_nodes
    Line "#RADIOSS STARTER"
    Line "/BEGIN"
    Line $case
    Line [I 2026 0]
    Line [format "%20s%20s%20s" kg mm ms]
    Line [format "%20s%20s%20s" kg mm ms]
    Line "/TITLE"
    Line [Title $case]

    set materials [Number $parts material material]
    dict for { name id } $materials {
        set m [Block material $name]
        set elastic [expr {[Value $m law] eq "elastic"}]
        Line "/MAT/[expr {$elastic ? "ELAST" : "PLAS_JOHNS"}]/$id"
        Line [Title $name]
        if { $elastic } {
            Line [F [Value $m density]]
            Line [F [Value $m E] [Value $m nu]]
            continue
        }
        Line [F [Value $m density] 0]
        Line [F [Value $m E] [Value $m nu]]
        Line [F [Value $m a] [Value $m b] [Value $m n] 0 0]
        Line [F 0 0][I 0 0][F 0 0]
        Line [F 0 0 0 0 0]
    }

    set shells [Number [Groups parts] property shell]
    dict for { name id } $shells {
        set p [Block shell $name]
        Line "/PROP/SHELL/$id"
        Line [Title $name]
        Line [I 24 0 0 0]
        Line [F 0 0 0 0 0]
        Line [I [Value $p nip]][string repeat " " 10][F [Value $p thickness] 0][string repeat " " 10][I 0 1]
    }
    set solids [Number [Groups solids] property solid [expr {[dict size $shells]+1}]]
    dict for { name id } $solids {
        Line "/PROP/SOLID/$id"
        Line [Title $name]
        Line [I [Value [Block solid $name] formulation] 0 0 0 0 0 0 0][F 0]
        Line [F 0 0 0 0 0]
        Line [F 0 0 0 0 0]
        Line [I 0 0 0]
    }

    set id 0
    foreach p $parts {
        incr id
        Line "/PART/$id"
        Line [Title [$p @n]]
        set properties [expr {[[$p parentNode] @n] eq "solids" ? $solids : $shells}]
        Line [I [dict get $properties [Value $p property]] [dict get $materials [Value $p material]] 0]
    }

    Line "/NODE"
    set factor [gid_groups_conds::convert_unit_value L 1.0 [gid_groups_conds::give_mesh_unit] mm]
    GiD_WriteCalculationFile coordinates -factor $factor "%10d%20.13g%20.13g%20.13g\n"
    dict for { group main } $main_nodes {
        # at the mean of its nodes; the Starter moves it to the centre of gravity
        set sum {0.0 0.0 0.0}
        set nodes [Nodes $group]
        foreach n $nodes {
            set sum [lmap a $sum b [GiD_Mesh get node $n coordinates] { expr {$a+$b} }]
        }
        Line [I $main][F {*}[lmap a $sum { expr {$a*$factor/[llength $nodes]} }]]
    }

    set id 0
    foreach p $parts {
        incr id
        foreach { type card nn } $element_cards([[$p parentNode] @n]) {
            if { [GiD_EntitiesGroups get [$p @n] elements -count -element_type $type] } {
                Line "$card/$id"
                GiD_WriteCalculationFile connectivities -elemtype $type -elements_faces elements \
                    [dict create [$p @n] "%10d[string repeat %10d $nn]\n"]
            }
        }
    }

    # each condition first writes its own node group
    set group 0
    set id 0
    foreach g [Groups velocity] {
        WriteNodeGroup [incr group] [$g @n] [VelocityNodes [$g @n]]
        Line "/INIVEL/TRA/[incr id]"
        Line [Title [$g @n]]
        Line [F [Value $g vx] [Value $g vy] [Value $g vz]][I $group 0]
        Line [F 0][I 0]
    }
    set id 0
    foreach g [Groups mass] {
        WriteNodeGroup [incr group] [$g @n] [Nodes [$g @n]]
        Line "/ADMAS/[expr {[Value $g distribution] eq "total"}]/[incr id]"
        Line [Title [$g @n]]
        Line [F [Value $g value]][I $group]
    }
    set walls [Groups wall]
    set id 0
    foreach g $walls {
        set px [Value $g px]; set py [Value $g py]; set pz [Value $g pz]
        set nx [Value $g nx]; set ny [Value $g ny]; set nz [Value $g nz]
        set length [expr {sqrt($nx*$nx+$ny*$ny+$nz*$nz)}]
        if { $length == 0 } {
            Fail "The normal of rigid wall '[$g @n]' is zero."
        }
        # the solver cannot apply a rigid wall to the nodes of a rigid body (warning 446)
        set nodes [lmap n [Nodes [$g @n]] { if { [dict exists $rigid_nodes $n] } { continue }; set n }]
        if { ![llength $nodes] } {
            Fail "Rigid wall '[$g @n]': all its nodes are in rigid bodies, which cannot touch a rigid wall."
        }
        WriteNodeGroup [incr group] [$g @n] $nodes
        Line "/RWALL/PLANE/[incr id]"
        Line [Title [$g @n]]
        Line [I 0 0 $group 0]
        Line [F [Value $g distance] 0 0 0][I 0]
        Line [F $px $py $pz]
        Line [F [expr {$px+$nx/$length}] [expr {$py+$ny/$length}] [expr {$pz+$nz/$length}]]
    }
    if { $id } {
        Line "/TH/RWALL/1"
        Line "Walls"
        Line [format "%-10s" DEF]
        set ids [list]
        for { set k 1 } { $k <= $id } { incr k } { lappend ids $k }
        for { set k 0 } { $k < $id } { incr k 10 } { Line [I {*}[lrange $ids $k $k+9]] }
    }

    set moved [Groups impvel]
    set forces [Groups force]
    set curves [Number [concat $moved $forces] curve curve]
    dict for { name id } $curves {
        Line "/FUNCT/$id"
        Line [Title $name]
        foreach { time value } [CurvePoints $name] {
            Line [F $time $value]
        }
    }
    set id 0
    foreach g [Groups fixed] {
        set code ""
        foreach dof { tx ty tz rx ry rz } {
            append code [expr {[Value $g $dof] ? 1 : 0}]
        }
        if { $code == 0 } {
            Fail "'Fixed' of group '[$g @n]' does not fix anything."
        }
        WriteNodeGroup [incr group] [$g @n] [LoadNodes [$g @n]]
        Line "/BCS/[incr id]"
        Line [Title [$g @n]]
        Line "   [string range $code 0 2] [string range $code 3 5][I 0 $group]"
    }
    set id 0
    foreach g $moved {
        WriteNodeGroup [incr group] [$g @n] [LoadNodes [$g @n]]
        Line "/IMPVEL/[incr id]"
        Line [Title [$g @n]]
        Line [I [dict get $curves [Value $g curve]]][format %10s [Value $g direction]][I 0 0 $group 0 0]
        Line [F 1 [Value $g value] 0 0]
    }
    set id 0
    foreach g $forces {
        set nodes [LoadNodes [$g @n]]
        set value [Value $g value]
        # the main node of a rigid body takes the force of all its nodes
        if { [Value $g distribution] eq "total" } {
            set value [expr {double($value)/[llength $nodes]}]
        } elseif { [dict exists $main_nodes [$g @n]] } {
            set value [expr {$value*[llength [Nodes [$g @n]]]}]
        }
        WriteNodeGroup [incr group] [$g @n] $nodes
        Line "/CLOAD/[incr id]"
        Line [Title [$g @n]]
        Line [I [dict get $curves [Value $g curve]]][format %10s [Value $g direction]][I 0 0 $group 0][F 1 $value]
    }
    set id 0
    foreach g [Groups rigid] {
        WriteNodeGroup [incr group] [$g @n] [Nodes [$g @n]]
        Line "/RBODY/[incr id]"
        Line [Title [$g @n]]
        Line [I [dict get $main_nodes [$g @n]] 0 0 0][F [Value $g mass]][I $group 0 0 0]
        Line [F 0 0 0]
        Line [F 0 0 0]
        Line [I 0 0 0]
    }
    set id 0
    set segment 0
    foreach g [Groups contact] {
        set secondary [Value $g secondary]
        if { $secondary eq "(itself)" } {
            set secondary [$g @n]
        } elseif { $secondary ni [GiD_Groups list] } {
            Fail "Contact '[$g @n]' uses group '$secondary', which does not exist in the model."
        }
        WriteNodeGroup [incr group] $secondary [Nodes $secondary]
        Line "/SURF/SEG/[incr id]"
        Line [Title [$g @n]]
        foreach face [Faces [$g @n]] {
            Line [I [incr segment] {*}$face]
        }
        Line "/INTER/TYPE7/$id"
        Line [Title [$g @n]]
        # Igap 1 adds the half thickness of the shells on both sides. The default is a constant gap that ignores it
        set gap [Value $g gap]
        Line [I $group $id 0 0 [expr {$gap == 0}]][string repeat " " 10][I 0 0 0 0]
        Line [F 0 0 0][string repeat " " 20][I 0 0]
        Line [F 0 0 0 0][I 0 0]
        Line [F 0 [Value $g friction] $gap 0 0]
        Line "[string repeat " " 7]000[string repeat " " 20][I 0][F 0 0 0]"
        Line [I 0 0][F 0][I 0 0 0][F 0][I 0]
    }
    Line "/END"
}

proc OpenCourant::WriteEngine { case parts } {
    set s [Container output]
    Line "/RUN/$case/1"
    Line [format %.13g [Value [Container analysis] end_time]]
    Line "/VERS/2026"
    Line "/ANIM/DT"
    Line [format "0.0 %.13g" [Value $s dt_anim]]
    # always: without displacement GiD has no deformed shape
    Line "/ANIM/VECT/DISP"
    foreach { field card } { vel /ANIM/VECT/VEL vonmises /ANIM/ELEM/VONM plastic /ANIM/ELEM/EPSP } {
        if { [Value $s $field] } {
            Line $card
        }
    }
    if { [llength [Groups contact]] } {
        Line "/ANIM/VECT/CONT"
    }
    Line "/TFILE/4"
    Line [format %.13g [Value $s dt_th]]
    Line "/PRINT/-1000"
}

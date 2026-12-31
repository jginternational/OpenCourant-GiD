# Writes <case>_0000.rad (Starter) and <case>_0001.rad (Engine). Always in kg, mm, ms (stress in GPa).
# Fixed-width fields: integers 10 columns, reals 20. Formats checked against hm_cfg_files and docs/rad_format.md

namespace eval OpenCourant {
    # .spd magnitude -> working unit consistent with kg, mm, ms
    variable work_units
    array set work_units {L mm M kg T ms P GPa M/L^3 kg/mm^3 Velocity mm/ms}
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

# numbers the blockdata used by the Parts in order of use: returns {name id ...}
proc OpenCourant::Number { parts field type } {
    set ids [dict create]
    foreach p $parts {
        set name [OpenCourant::Value $p $field]
        if { [[OpenCourant::Root] selectNodes [format_xpath {//blockdata[@n=%s and @name=%s]} $type $name]] eq "" } {
            OpenCourant::Fail "Part '[$p @n]' uses '$name' ($field), which does not exist in the tree."
        }
        if { ![dict exists $ids $name] } {
            dict set ids $name [expr {[dict size $ids]+1}]
        }
    }
    return $ids
}

proc OpenCourant::Block { type name } {
    return [[OpenCourant::Root] selectNodes [format_xpath {//blockdata[@n=%s and @name=%s]} $type $name]]
}

proc OpenCourant::Check { parts } {
    if { ![llength $parts] } {
        OpenCourant::Fail "There are no Parts: assign at least one group of surfaces in 'Parts'."
    }
    if { [GiD_Set Model(QuadraticType)] } {
        OpenCourant::Fail "The mesh is quadratic. Generate it with linear elements (3 or 4 nodes)."
    }
    set assigned 0
    set seen [dict create]
    foreach p $parts {
        set group [$p @n]
        set all [GiD_EntitiesGroups get $group elements]
        set shells [concat [GiD_EntitiesGroups get $group elements -element_type Triangle] \
            [GiD_EntitiesGroups get $group elements -element_type Quadrilateral]]
        if { ![llength $shells] } {
            OpenCourant::Fail "Part '$group' has no elements. Generate the mesh again."
        }
        if { [llength $all] != [llength $shells] } {
            OpenCourant::Fail "Part '$group' has elements that are neither triangles nor quadrilaterals."
        }
        foreach e $shells {
            if { [dict exists $seen $e] } {
                OpenCourant::Fail "Element $e is in two Parts: '[dict get $seen $e]' and '$group'."
            }
            dict set seen $e $group
        }
        incr assigned [llength $shells]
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

proc OpenCourant::WriteNodeGroup { id group } {
    set nodes [GiD_EntitiesGroups get $group nodes]
    if { ![llength $nodes] } {
        OpenCourant::Fail "Group '$group' has no nodes. Generate the mesh again."
    }
    OpenCourant::Line "/GRNOD/NODE/$id"
    OpenCourant::Line [OpenCourant::Title $group]
    for { set k 0 } { $k < [llength $nodes] } { incr k 10 } {
        OpenCourant::Line [OpenCourant::I {*}[lrange $nodes $k $k+9]]
    }
}

proc OpenCourant::Write { filename } {
    if { ![info exists ::gid_groups_conds::doc] } {
        OpenCourant::Fail "The data tree is not loaded."
    }
    set parts [OpenCourant::Groups parts]
    OpenCourant::Check $parts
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
        Line "/MAT/PLAS_JOHNS/$id"
        Line [Title $name]
        Line [F [Value $m density] 0]
        Line [F [Value $m E] [Value $m nu]]
        Line [F [Value $m a] [Value $m b] [Value $m n] 0 0]
        Line [F 0 0][I 0 0][F 0 0]
        Line [F 0 0 0 0 0]
    }

    set properties [Number $parts property shell]
    dict for { name id } $properties {
        set p [Block shell $name]
        Line "/PROP/SHELL/$id"
        Line [Title $name]
        Line [I 24 0 0 0]
        Line [F 0 0 0 0 0]
        Line [I [Value $p nip]][string repeat " " 10][F [Value $p thickness] 0][string repeat " " 10][I 0 1]
    }

    set id 0
    foreach p $parts {
        incr id
        Line "/PART/$id"
        Line [Title [$p @n]]
        Line [I [dict get $properties [Value $p property]] [dict get $materials [Value $p material]] 0]
    }

    Line "/NODE"
    set factor [gid_groups_conds::convert_unit_value L 1.0 [gid_groups_conds::give_mesh_unit] mm]
    GiD_WriteCalculationFile coordinates -factor $factor "%10d%20.13g%20.13g%20.13g\n"

    set id 0
    foreach p $parts {
        incr id
        foreach { type card nn } { Quadrilateral /SHELL 4 Triangle /SH3N 3 } {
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
        WriteNodeGroup [incr group] [$g @n]
        Line "/INIVEL/TRA/[incr id]"
        Line [Title [$g @n]]
        Line [F [Value $g vx] [Value $g vy] [Value $g vz]][I $group 0]
        Line [F 0][I 0]
    }
    set id 0
    foreach g [Groups mass] {
        WriteNodeGroup [incr group] [$g @n]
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
        WriteNodeGroup [incr group] [$g @n]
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
    Line "/TFILE/4"
    Line [format %.13g [Value $s dt_th]]
    Line "/PRINT/-1000"
}

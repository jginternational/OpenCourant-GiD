# Escritura de <caso>_0000.rad (Starter) y <caso>_0001.rad (Engine). Siempre en kg, mm, ms (tension en GPa).
# Campos de ancho fijo: enteros 10 columnas, reales 20. Formatos comprobados en hm_cfg_files y en docs/formato_rad.md

namespace eval OpenCourant {
    # magnitud del .spd -> unidad de trabajo coherente con kg, mm, ms
    variable unidades
    array set unidades {L mm M kg T ms P GPa M/L^3 kg/mm^3 Velocity mm/ms}
}

proc OpenCourant::AlEscribir { filename error } {
    if { [catch { OpenCourant::Escribir $filename } msg opciones] } {
        if { [dict get $opciones -errorcode] ne "OPENCOURANT" } {
            append msg "\n[dict get $opciones -errorinfo]"
        }
        WarnWin $msg
        return -cancel-
    }
    return ""
}

# error de datos del usuario (sin traza de Tcl)
proc OpenCourant::Fallo { msg } {
    return -code error -errorcode OPENCOURANT $msg
}

proc OpenCourant::I { args } {
    return [format [string repeat "%10d" [llength $args]] {*}$args]
}

proc OpenCourant::F { args } {
    return [format [string repeat "%20.13g" [llength $args]] {*}$args]
}

proc OpenCourant::Linea { txt } {
    GiD_WriteCalculationFile puts $txt
}

# titulo de tarjeta: 100 columnas, solo ASCII
proc OpenCourant::Titulo { txt } {
    return [string range [regsub -all {[^ -~]} $txt _] 0 99]
}

# los nombres de fichero del solver, sin espacios ni acentos
proc OpenCourant::Caso { modelo } {
    return [string range [regsub -all {[^A-Za-z0-9_-]} $modelo _] 0 39]
}

# valor de <value n=...> dentro de un nodo del arbol, en la unidad de trabajo
proc OpenCourant::Valor { nodo n } {
    variable unidades
    set v [$nodo selectNodes [format_xpath {./value[@n=%s]} $n]]
    if { $v eq "" } {
        error "falta el campo $n en el arbol"
    }
    set magnitud [$v @unit_magnitude ""]
    if { $magnitud eq "" } {
        return [get_domnode_attribute $v v]
    }
    return [gid_groups_conds::convert_value_to $v $unidades($magnitud)]
}

proc OpenCourant::Raiz { } {
    return [$::gid_groups_conds::doc documentElement]
}

proc OpenCourant::Contenedor { n } {
    return [[OpenCourant::Raiz] selectNodes [format_xpath {/*/container[@n=%s]} $n]]
}

proc OpenCourant::Grupos { condicion } {
    set nodos [list]
    foreach g [[OpenCourant::Raiz] selectNodes [format_xpath {//condition[@n=%s]/group} $condicion]] {
        if { [$g @n] ni [GiD_Groups list] } {
            OpenCourant::Fallo "El grupo '[$g @n]' ($condicion) no existe en el modelo."
        }
        lappend nodos $g
    }
    return $nodos
}

# numera por orden de uso los blockdata que piden las Parts: devuelve {nombre id ...}
proc OpenCourant::Numerar { parts campo tipo } {
    set ids [dict create]
    foreach p $parts {
        set nombre [OpenCourant::Valor $p $campo]
        if { [[OpenCourant::Raiz] selectNodes [format_xpath {//blockdata[@n=%s and @name=%s]} $tipo $nombre]] eq "" } {
            OpenCourant::Fallo "La Part '[$p @n]' usa '$nombre' ($campo), que no existe en el árbol."
        }
        if { ![dict exists $ids $nombre] } {
            dict set ids $nombre [expr {[dict size $ids]+1}]
        }
    }
    return $ids
}

proc OpenCourant::Bloque { tipo nombre } {
    return [[OpenCourant::Raiz] selectNodes [format_xpath {//blockdata[@n=%s and @name=%s]} $tipo $nombre]]
}

proc OpenCourant::Comprobar { parts } {
    if { ![llength $parts] } {
        OpenCourant::Fallo "No hay ninguna Part: asigna al menos un grupo de superficies en 'Parts'."
    }
    if { [GiD_Set Model(QuadraticType)] } {
        OpenCourant::Fallo "La malla es cuadrática. Genérala con elementos lineales (3 o 4 nodos)."
    }
    set asignados 0
    set vistos [dict create]
    foreach p $parts {
        set grupo [$p @n]
        set todos [GiD_EntitiesGroups get $grupo elements]
        set laminas [concat [GiD_EntitiesGroups get $grupo elements -element_type Triangle] \
            [GiD_EntitiesGroups get $grupo elements -element_type Quadrilateral]]
        if { ![llength $laminas] } {
            OpenCourant::Fallo "La Part '$grupo' no tiene elementos. Vuelve a generar la malla."
        }
        if { [llength $todos] != [llength $laminas] } {
            OpenCourant::Fallo "La Part '$grupo' tiene elementos que no son triángulos ni cuadriláteros."
        }
        foreach e $laminas {
            if { [dict exists $vistos $e] } {
                OpenCourant::Fallo "El elemento $e está en dos Parts: '[dict get $vistos $e]' y '$grupo'."
            }
            dict set vistos $e $grupo
        }
        incr asignados [llength $laminas]
    }
    set total [GiD_Info Mesh NumElements]
    if { $total != $asignados } {
        OpenCourant::Fallo "Hay [expr {$total-$asignados}] elementos de la malla que no están en ninguna Part."
    }
    set hilos [OpenCourant::Valor [OpenCourant::Contenedor analisis] hilos]
    if { ![string is integer -strict $hilos] || $hilos < 1 } {
        OpenCourant::Fallo "El número de hilos debe ser 1 o más."
    }
}

proc OpenCourant::EscribirGrupoNodos { id grupo } {
    set nodos [GiD_EntitiesGroups get $grupo nodes]
    if { ![llength $nodos] } {
        OpenCourant::Fallo "El grupo '$grupo' no tiene nodos. Vuelve a generar la malla."
    }
    OpenCourant::Linea "/GRNOD/NODE/$id"
    OpenCourant::Linea [OpenCourant::Titulo $grupo]
    for { set k 0 } { $k < [llength $nodos] } { incr k 10 } {
        OpenCourant::Linea [OpenCourant::I {*}[lrange $nodos $k $k+9]]
    }
}

proc OpenCourant::Escribir { filename } {
    if { ![info exists ::gid_groups_conds::doc] } {
        OpenCourant::Fallo "El árbol de datos no está cargado."
    }
    set parts [OpenCourant::Grupos parts]
    OpenCourant::Comprobar $parts
    set caso [OpenCourant::Caso [file rootname [file tail $filename]]]
    set carpeta [file dirname $filename]
    foreach { sufijo proc } { _0000.rad EscribirStarter _0001.rad EscribirEngine } {
        set destino [file join $carpeta $caso$sufijo]
        GiD_WriteCalculationFile init $destino
        set fallo [catch { OpenCourant::$proc $caso $parts } msg opciones]
        GiD_WriteCalculationFile end
        if { $fallo } {
            # no dejar un fichero a medias que se pueda calcular
            file delete $destino
            return -options $opciones $msg
        }
    }
    return $caso
}

proc OpenCourant::EscribirStarter { caso parts } {
    Linea "#RADIOSS STARTER"
    Linea "/BEGIN"
    Linea $caso
    Linea [I 2026 0]
    Linea [format "%20s%20s%20s" kg mm ms]
    Linea [format "%20s%20s%20s" kg mm ms]
    Linea "/TITLE"
    Linea [Titulo $caso]

    set materiales [Numerar $parts material material]
    dict for { nombre id } $materiales {
        set m [Bloque material $nombre]
        Linea "/MAT/PLAS_JOHNS/$id"
        Linea [Titulo $nombre]
        Linea [F [Valor $m densidad] 0]
        Linea [F [Valor $m E] [Valor $m nu]]
        Linea [F [Valor $m a] [Valor $m b] [Valor $m n] 0 0]
        Linea [F 0 0][I 0 0][F 0 0]
        Linea [F 0 0 0 0 0]
    }

    set propiedades [Numerar $parts propiedad lamina]
    dict for { nombre id } $propiedades {
        set p [Bloque lamina $nombre]
        Linea "/PROP/SHELL/$id"
        Linea [Titulo $nombre]
        Linea [I 24 0 0 0]
        Linea [F 0 0 0 0 0]
        Linea [I [Valor $p nip]][string repeat " " 10][F [Valor $p espesor] 0][string repeat " " 10][I 0 1]
    }

    set id 0
    foreach p $parts {
        incr id
        Linea "/PART/$id"
        Linea [Titulo [$p @n]]
        Linea [I [dict get $propiedades [Valor $p propiedad]] [dict get $materiales [Valor $p material]] 0]
    }

    Linea "/NODE"
    set factor [gid_groups_conds::convert_unit_value L 1.0 [gid_groups_conds::give_mesh_unit] mm]
    GiD_WriteCalculationFile coordinates -factor $factor "%10d%20.13g%20.13g%20.13g\n"

    set id 0
    foreach p $parts {
        incr id
        foreach { tipo tarjeta nn } { Quadrilateral /SHELL 4 Triangle /SH3N 3 } {
            if { [GiD_EntitiesGroups get [$p @n] elements -count -element_type $tipo] } {
                Linea "$tarjeta/$id"
                GiD_WriteCalculationFile connectivities -elemtype $tipo -elements_faces elements \
                    [dict create [$p @n] "%10d[string repeat %10d $nn]\n"]
            }
        }
    }

    # cada condicion escribe antes su propio grupo de nodos
    set grupo 0
    set id 0
    foreach g [Grupos velocidad] {
        EscribirGrupoNodos [incr grupo] [$g @n]
        Linea "/INIVEL/TRA/[incr id]"
        Linea [Titulo [$g @n]]
        Linea [F [Valor $g vx] [Valor $g vy] [Valor $g vz]][I $grupo 0]
        Linea [F 0][I 0]
    }
    set id 0
    foreach g [Grupos masa] {
        EscribirGrupoNodos [incr grupo] [$g @n]
        Linea "/ADMAS/[expr {[Valor $g reparto] eq "total"}]/[incr id]"
        Linea [Titulo [$g @n]]
        Linea [F [Valor $g valor]][I $grupo]
    }
    set paredes [Grupos pared]
    set id 0
    foreach g $paredes {
        set px [Valor $g px]; set py [Valor $g py]; set pz [Valor $g pz]
        set nx [Valor $g nx]; set ny [Valor $g ny]; set nz [Valor $g nz]
        set modulo [expr {sqrt($nx*$nx+$ny*$ny+$nz*$nz)}]
        if { $modulo == 0 } {
            Fallo "La normal de la pared rígida '[$g @n]' es nula."
        }
        EscribirGrupoNodos [incr grupo] [$g @n]
        Linea "/RWALL/PLANE/[incr id]"
        Linea [Titulo [$g @n]]
        Linea [I 0 0 $grupo 0]
        Linea [F [Valor $g distancia] 0 0 0][I 0]
        Linea [F $px $py $pz]
        Linea [F [expr {$px+$nx/$modulo}] [expr {$py+$ny/$modulo}] [expr {$pz+$nz/$modulo}]]
    }
    if { $id } {
        Linea "/TH/RWALL/1"
        Linea "Paredes"
        Linea [format "%-10s" DEF]
        set ids [list]
        for { set k 1 } { $k <= $id } { incr k } { lappend ids $k }
        for { set k 0 } { $k < $id } { incr k 10 } { Linea [I {*}[lrange $ids $k $k+9]] }
    }
    Linea "/END"
}

proc OpenCourant::EscribirEngine { caso parts } {
    set s [Contenedor salidas]
    Linea "/RUN/$caso/1"
    Linea [format %.13g [Valor [Contenedor analisis] tiempo_final]]
    Linea "/VERS/2026"
    Linea "/ANIM/DT"
    Linea [format "0.0 %.13g" [Valor $s dt_anim]]
    # siempre: sin desplazamiento no hay deformada en GiD
    Linea "/ANIM/VECT/DISP"
    foreach { campo tarjeta } { vel /ANIM/VECT/VEL vonmises /ANIM/ELEM/VONM plastica /ANIM/ELEM/EPSP } {
        if { [Valor $s $campo] } {
            Linea $tarjeta
        }
    }
    Linea "/TFILE/4"
    Linea [format %.13g [Valor $s dt_th]]
    Linea "/PRINT/-1000"
}

# Carpeta de OpenCourant (una por usuario) y argumentos del .bat

proc OpenCourant::FicheroPreferencias { } {
    return [file join [file dirname [GiD_GetUserSettingsFilename]] opencourant_carpeta.txt]
}

# carpeta guardada por el usuario o, si no hay, la variable de entorno OC
proc OpenCourant::Carpeta { } {
    set fichero [OpenCourant::FicheroPreferencias]
    if { [file exists $fichero] } {
        set f [open $fichero r]
        fconfigure $f -encoding utf-8
        set carpeta [string trim [read $f]]
        close $f
        return $carpeta
    }
    if { [info exists ::env(OC)] } {
        return [file normalize $::env(OC)]
    }
    return ""
}

proc OpenCourant::CarpetaValida { carpeta } {
    if { $carpeta eq "" } {
        return 0
    }
    set starter [expr {$::tcl_platform(platform) eq "windows" ? "starter_win64.exe" : "starter_linux64_gf"}]
    return [expr {[file exists [file join $carpeta exec $starter]] && [file isdirectory [file join $carpeta hm_cfg_files]]}]
}

proc OpenCourant::GuardarCarpeta { carpeta } {
    if { ![OpenCourant::CarpetaValida $carpeta] } {
        OpenCourant::Fallo "'$carpeta' no es una carpeta de OpenCourant: debe contener 'exec' y 'hm_cfg_files'."
    }
    set f [open [OpenCourant::FicheroPreferencias] w]
    fconfigure $f -encoding utf-8
    puts $f [file normalize $carpeta]
    close $f
}

proc OpenCourant::ElegirCarpeta { } {
    set carpeta [tk_chooseDirectory -parent .gid -mustexist 1 -title "Carpeta de OpenCourant" -initialdir [OpenCourant::Carpeta]]
    if { $carpeta ne "" && [catch { OpenCourant::GuardarCarpeta $carpeta } msg] } {
        WarnWin $msg
    }
}

proc OpenCourant::Python { } {
    set python [GiD_Python_GetPythonExe]
    return [expr {$python eq "" ? "python3" : $python}]
}

# el .bat recibe, tras los cuatro argumentos de GiD: python, carpeta de OpenCourant, hilos y nombre del caso
proc OpenCourant::ArgumentosBat { directory basename } {
    set bat [expr {$::tcl_platform(platform) eq "windows" ? "opencourant.win.bat" : "opencourant.unix.bat"}]
    return [list $bat [OpenCourant::Python] [OpenCourant::Carpeta] \
        [OpenCourant::Valor [OpenCourant::Contenedor analisis] hilos] [OpenCourant::Caso $basename]]
}

proc OpenCourant::AntesDeCalcular { batfilename basename dir problemtypedir gidexe args } {
    if { ![OpenCourant::CarpetaValida [OpenCourant::Carpeta]] } {
        return [list -cancel- "No encuentro OpenCourant. Indica su carpeta en Calcular > Carpeta de OpenCourant."]
    }
    return ""
}

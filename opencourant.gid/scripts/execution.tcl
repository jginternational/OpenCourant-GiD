# OpenCourant folder (one per user) and .bat arguments

proc OpenCourant::PreferencesFile { } {
    return [file join [file dirname [GiD_GetUserSettingsFilename]] opencourant_folder.txt]
}

# folder saved by the user or, if there is none, the OC environment variable
proc OpenCourant::Folder { } {
    set file [OpenCourant::PreferencesFile]
    if { [file exists $file] } {
        set f [open $file r]
        fconfigure $f -encoding utf-8
        set folder [string trim [read $f]]
        close $f
        return $folder
    }
    if { [info exists ::env(OC)] } {
        return [file normalize $::env(OC)]
    }
    return ""
}

proc OpenCourant::ValidFolder { folder } {
    if { $folder eq "" } {
        return 0
    }
    set starter [expr {$::tcl_platform(platform) eq "windows" ? "starter_win64.exe" : "starter_linux64_gf"}]
    return [expr {[file exists [file join $folder exec $starter]] && [file isdirectory [file join $folder hm_cfg_files]]}]
}

proc OpenCourant::SaveFolder { folder } {
    if { ![OpenCourant::ValidFolder $folder] } {
        OpenCourant::Fail "'$folder' is not an OpenCourant folder: it must contain 'exec' and 'hm_cfg_files'."
    }
    set f [open [OpenCourant::PreferencesFile] w]
    fconfigure $f -encoding utf-8
    puts $f [file normalize $folder]
    close $f
}

proc OpenCourant::ChooseFolder { } {
    set folder [tk_chooseDirectory -parent .gid -mustexist 1 -title "OpenCourant folder" -initialdir [OpenCourant::Folder]]
    if { $folder ne "" && [catch { OpenCourant::SaveFolder $folder } msg] } {
        WarnWin $msg
    }
}

proc OpenCourant::Python { } {
    set python [GiD_Python_GetPythonExe]
    return [expr {$python eq "" ? "python3" : $python}]
}

# data for the .bat: python, OpenCourant folder, threads and case name.
# Windows: extra arguments, after GiD's four. Linux: environment, because GiD joins the extra arguments into a single one
proc OpenCourant::BatArguments { directory basename } {
    set data [list [OpenCourant::Python] [OpenCourant::Folder] \
        [OpenCourant::Value [OpenCourant::Container analysis] threads] [OpenCourant::CaseName $basename]]
    if { $::tcl_platform(platform) eq "windows" } {
        return [list opencourant.win.bat {*}$data]
    }
    foreach name {PYTHON FOLDER THREADS CASE} value $data {
        set ::env(OPENCOURANT_$name) $value
    }
    return [list opencourant.unix.bat]
}

proc OpenCourant::BeforeRun { batfilename basename dir problemtypedir gidexe args } {
    if { ![OpenCourant::ValidFolder [OpenCourant::Folder]] } {
        return [list -cancel- "OpenCourant was not found. Select its folder in Calculate > OpenCourant folder."]
    }
    return ""
}

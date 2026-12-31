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
    if { $folder eq "" || ![file isdirectory [file join $folder hm_cfg_files]] } {
        return 0
    }
    set suffix [expr {$::tcl_platform(platform) eq "windows" ? "win64.exe" : "linux64_gf"}]
    foreach program { starter engine anim_to_vtk } {
        if { ![file exists [file join $folder exec ${program}_$suffix]] } {
            return 0
        }
    }
    return 1
}

proc OpenCourant::SaveFolder { folder } {
    if { ![OpenCourant::ValidFolder $folder] } {
        OpenCourant::Fail "'$folder' is not an OpenCourant folder: it must contain\n'hm_cfg_files' and 'exec', with the programs for this system."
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

# data for the .bat: python, threads and case name. The folder goes in the environment: see BeforeRun.
# Windows: extra arguments, after GiD's four. Linux: environment, because GiD joins the extra arguments into a single one.
# GiD also calls this when the Calculate menu opens, to know the output file: do not ask anything here
proc OpenCourant::BatArguments { directory basename } {
    set data [list [OpenCourant::Python] [OpenCourant::Value [OpenCourant::Container analysis] threads] \
        [OpenCourant::CaseName $basename]]
    if { $::tcl_platform(platform) eq "windows" } {
        return [list opencourant.win.bat {*}$data]
    }
    foreach name {PYTHON THREADS CASE} value $data {
        set ::env(OPENCOURANT_$name) $value
    }
    return [list opencourant.unix.bat]
}

proc OpenCourant::BeforeRun { batfilename basename dir problemtypedir gidexe args } {
    # first run: ask for the folder and go on
    if { ![OpenCourant::ValidFolder [OpenCourant::Folder]] && ![GidUtils::IsTkDisabled] } {
        OpenCourant::ChooseFolder
    }
    if { ![OpenCourant::ValidFolder [OpenCourant::Folder]] } {
        return [list -cancel- "OpenCourant was not found.\nSelect its folder in OpenCourant > OpenCourant folder."]
    }
    set ::env(OPENCOURANT_FOLDER) [OpenCourant::Folder]
    return ""
}

# curves over time (<model>.grf). GiD only opens them by itself if the model also has a .vv file (saved views)
proc OpenCourant::LoadCurves { results } {
    set file [regsub {(\.post)?(\.(res|msh|bin))?$} $results {}].grf
    if { ![file exists $file] } {
        return
    }
    set loaded 0
    foreach set [GiD_GraphSet list] {
        incr loaded [llength [GiD_Graph list $set]]
    }
    if { !$loaded } {
        GiD_Process Mescape Results Graphs ReadGraph $file escape
    }
    # GiD reads the file after this event
    after 200 OpenCourant::ColourCurves 20
}

# the colours of GiD include yellow, which cannot be read on white. X, Y and Z like the axes: red, green and blue
proc OpenCourant::ColourCurves { { tries 0 } } {
    set count 0
    foreach set [GiD_GraphSet list] {
        incr count [llength [GiD_Graph list $set]]
    }
    if { !$count } {
        if { $tries } {
            after 200 OpenCourant::ColourCurves [expr {$tries-1}]
        }
        return
    }
    set shown [GiD_GraphSet current]
    foreach set [GiD_GraphSet list] {
        GiD_GraphSet current $set
        set k 0
        foreach graph [GiD_Graph list $set] {
            set colour [lindex {#d62728 #2ca02c #1f5fd0 #e07b00 #7b3fa0 #111111} [expr {$k % 6}]]
            incr k
            GiD_Process Mescape Results Graphs OptionsGraph ColorGraphs $graph $colour
            GiD_Process Mescape Results Graphs OptionsGraph StyleGraphs $graph Line
        }
    }
    GiD_GraphSet current $shown
}

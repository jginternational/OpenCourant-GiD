#!/bin/sh
# OutputFile: "$2/$1.log"
# ErrorFile: "$2/$1.err"
# WarningFile: "$2/$1.warn"
# $5 = python, $6 = OpenCourant folder, $7 = threads, $8 = case name (see scripts/execution.tcl)
# Not tested in GiD for Linux.
cd "$2" || exit 1
"$5" -E "$3/tools/run_case.py" "$8" --output "$1" --oc "$6" --threads "$7" > "$2/$1.log" 2> "$2/$1.err"

#!/bin/sh
# OutputFile: "$2/$1.log"
# ErrorFile: "$2/$1.err"
# WarningFile: "$2/$1.warn"
# $5 = python, $6 = carpeta de OpenCourant, $7 = hilos, $8 = nombre del caso (ver scripts/ejecucion.tcl)
# Sin probar en GiD para Linux.
cd "$2" || exit 1
"$5" -E "$3/tools/run_case.py" "$8" --salida "$1" --oc "$6" --hilos "$7" > "$2/$1.log" 2> "$2/$1.err"

@echo off
rem OutputFile: "%2\%1.log"
rem ErrorFile: "%2\%1.err"
rem WarningFile: "%2\%1.warn"
rem Lo interpreta GiD (scripts/command.tcl), no cmd: no admite %~1 ni otras construcciones.
rem %5 = python, %6 = carpeta de OpenCourant, %7 = hilos, %8 = nombre del caso (ver scripts/ejecucion.tcl)
"%5" -E "%3\tools\run_case.py" %8 --salida "%1" --oc "%6" --hilos %7 > "%2\%1.log" 2> "%2\%1.err"

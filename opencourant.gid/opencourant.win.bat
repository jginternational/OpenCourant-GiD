@echo off
rem OutputFile: "%2\%1.log"
rem ErrorFile: "%2\%1.err"
rem WarningFile: "%2\%1.warn"
rem Interpreted by GiD (scripts/command.tcl), not by cmd: %~1 and other constructs are not supported.
rem %5 = python, %6 = threads, %7 = case name; OPENCOURANT_FOLDER = OpenCourant folder (see scripts/execution.tcl)
"%5" -E "%3\tools\run_case.py" %7 --output "%1" --threads %6 > "%2\%1.log" 2> "%2\%1.err"

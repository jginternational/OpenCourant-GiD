#!/bin/sh
# OutputFile: "$2/$1.log"
# ErrorFile: "$2/$1.err"
# WarningFile: "$2/$1.warn"
# GiD for Linux joins all the extra arguments into $5, so scripts/execution.tcl passes the data in OPENCOURANT_* variables
cd "$2" || exit 1
"$OPENCOURANT_PYTHON" -E "$3/tools/run_case.py" "$OPENCOURANT_CASE" --output "$1" --oc "$OPENCOURANT_FOLDER" \
    --threads "$OPENCOURANT_THREADS" > "$2/$1.log" 2> "$2/$1.err"
